"""Estimări independente de dirijor, din Consum.tsv și cote.jsonl.

Minutele sunt de rulare, fără așteptare. Cotele sunt scăderi în puncte
procentuale ale contului, inclusiv orice consum neînregistrat în Consum.tsv.
Intervalele sunt extremele observate în grupul ales. Au nevoie de cel puțin
două exemple; de la cinci publicăm și mediana. Un grup mai larg poate amesteca
modele, feluri sau eforturi, dar niciodată lucrători diferiți. „Implicit” este modelul consemnat de dirijor, iar „?”
și câmpurile goale sunt necunoscute. Un fel absent poate fi aproximat după
un prefix recognoscibil din nume; altfel se caută fără fel. Rândurile vechi
fără stare și id sunt folosite la timp și tokeni, cu data tratată prudent.
„Neconfirmat”, „limita”, „eroare” și stările necunoscute nu intră în învățare
sau în scor, dar pot împiedica atribuirea cotei. Fără reset cunoscut, scăderea
cotei se bazează doar pe continuitatea observată a citirilor.

estimari.jsonl (UTF-8, numai adăugări): evenimente v=1, cu același id unic de
încercare. La pornire se salvează evenimentul „estimare”, cu momentul, profilul
și toate valorile publicate. După rulare se adaugă „rezultat”, cu starea,
momentul măsurării și valorile observate (null dacă lipsesc). Cotele se pot
completa mai târziu printr-un nou rezultat complet pentru același id. Cititorul
reține prima estimare și ultimul rezultat valid în ordinea fișierului. Orice
timp din JSON este exprimat în secunde Unix. Modulul nu scrie în aceste fișiere.
"""

import argparse
import csv
import json
import math
import re
import time
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timedelta
from pathlib import Path
from statistics import median
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


ZONA = ZoneInfo("Europe/Bucharest")
FERESTRE = {"sesiune": "5 ore", "saptamana": "săptămână"}
MARIMI = {
    "minute": ("Durată", "min"),
    "tokeni": ("Tokeni cu cache", "tokeni"),
    "tokeni_fara_cache": ("Tokeni fără cache", "tokeni"),
    "sesiune": ("Cotă 5 ore", "pp"),
    "saptamana": ("Cotă săptămânală", "pp"),
}
REUSITE = {"produs", "chei_fixate", "gata"}
DISTANTA_COTA = 30 * 60  # ca în dirijor: distanța maximă până la o citire
RITM_RECENT = 2 * 3600
PRAG_MEDIANA = 5
PRECIZIE_COTA = 1  # ±1 pp per citire; diferența dintre două citiri are ±2 pp
LUNI = "jan feb mar apr may jun jul aug sep oct nov dec".split()
RESET = re.compile(
    r"Resets (?:(?P<luna>[a-z]{3}) (?P<zi>\d{1,2}) at )?"
    r"(?P<ora>\d{1,2})(?::(?P<minut>\d{2}))?\s*(?P<jumatate>am|pm)"
    r"\s*\((?P<zona>[\w/+_-]+)\)(?:\s*·.*)?", re.IGNORECASE
)
VERIFICA_NUMERE = re.compile(r"^verific(?:are|area)-(\d+[a-z]?(?:-si-\d+[a-z]?)*)(?:-|$)", re.I)
FEL_DIN_NUME = (
    (r"^verific(?:are|area)-(?:rest-)?(?:c\d+|gril\w*|capitol\w*)(?:-|$)", "verificare-grile"),
    (r"^(?:re)?verific(?:are|area)-.*\b(?:cod|script\w*|sqlite|panou\w*|cozii|atelier\w*|jurnal\w*|punte\w*|reparati\w*)(?:-|$)", "verificare-cod"),
    (r"^(?:re)?verific(?:are|area)(?:-|$)", "verificare"),
    (r"^explicatii(?:-|$)", "explicatii"),
    (r"^comparati(?:e|a)(?:-|$)", "comparatie"),
    (r"^apis-local(?:-|$)", "apis-local"),
    (r"^(?:capitolul|productie)(?:-|$)", "productie"),
)


def numar(valoare, tip=float):
    if isinstance(valoare, bool):
        return None
    try:
        n = tip(valoare)
        if math.isfinite(n) and n >= 0:
            return n
    except (TypeError, ValueError, OverflowError):
        pass
    return None


def camp(valoare):
    return valoare.strip() if isinstance(valoare, str) and valoare.strip() not in ("", "?") else None


def moment(valoare):
    if isinstance(valoare, str):
        try:
            dt = datetime.fromisoformat(valoare.replace("Z", "+00:00"))
            return dt.replace(tzinfo=dt.tzinfo or ZONA).timestamp()
        except (ValueError, OverflowError, OSError):
            return None
    n = numar(valoare)
    return n / 1000 if n is not None and n >= 1e11 else n


def reset_din_text(text, citita, orizont=None):
    """Ora de reset pentru formele CodexBar în engleză, relativă la ora citirii.

    Fără dată, ora cade în următoarele `orizont` secunde (implicit 5 ore, fereastra
    de sesiune); fereastra săptămânală dă o zi întreagă."""
    potrivire = RESET.fullmatch(text.strip()) if isinstance(text, str) else None
    if not potrivire:
        return None
    luna, zi, ora, minut, jumatate, zona = potrivire.groups()
    try:
        if not 1 <= int(ora) <= 12:
            return None
        ora = int(ora) % 12 + 12 * (jumatate.lower() == "pm")
        minut = int(minut or 0)
        tz = ZoneInfo(zona)
        local = datetime.fromtimestamp(citita, tz)
        if luna:
            # Fereastra săptămânală scrie ziua și luna, fără an.
            nr_luna = LUNI.index(luna.lower()) + 1
            date = [local.date() + timedelta(days=i) for i in range(8)]
            date = [d for d in date if (d.month, d.day) == (nr_luna, int(zi))]
        else:
            date = [local.date(), local.date() + timedelta(days=1)]
        for d in date:
            ceas = datetime(d.year, d.month, d.day, ora, minut)
            momente = sorted({ceas.replace(tzinfo=tz, fold=fold).timestamp() for fold in (0, 1)})
            valide = [ts for ts in momente if datetime.fromtimestamp(ts, tz).replace(tzinfo=None) == ceas]
            if not valide:
                return None
            for ts in valide:
                # Fără dată, textul descrie fereastra de 5 ore. Trecerea peste
                # miezul nopții încape în fereastră, reciclarea de ieri nu.
                if 0 < ts - citita <= (8 * 86400 if luna else orizont or 5 * 3600):
                    return ts
    except (ValueError, TypeError, ZoneInfoNotFoundError, OverflowError, OSError):
        pass
    return None


ORIZONT_TEXT = {"sesiune": 5 * 3600, "saptamana": 86400}


def reset_citire(info, la, orizont=None):
    for cheie in ("reset", "resetsAt"):
        reset = moment(info.get(cheie))
        if reset is not None:
            return reset
    return reset_din_text(info.get("resetDescription"), la, orizont)


def tokeni_fara_cache(total, cache):
    total, cache = numar(total, int), numar(cache, int)
    return total - cache if total is not None and cache is not None and cache <= total else None


def tinte_verificare(eticheta):
    nume = re.sub(r"^\d+[a-z]?-", "", eticheta, flags=re.I)
    m = VERIFICA_NUMERE.match(nume)
    return m[1].lower().replace("-si-", ",") if m else ""


@dataclass(frozen=True)
class Profil:
    lucrator: Optional[str]
    model: Optional[str]
    fel: Optional[str]
    efort: Optional[str]

    @classmethod
    def din_rand(cls, rand):
        fel = camp(rand.get("fel")) or camp(rand.get("tip"))
        if fel == "verificare" or (fel is None and rand.get("rezultat") == "chei_fixate"):
            fel = "verificare-grile"
        if fel == "cod" and tinte_verificare(camp(rand.get("sarcina")) or ""):
            fel = "verificare-cod"
        if fel is None:
            nume = re.sub(r"^\d+[a-z]?-", "", camp(rand.get("sarcina")) or "").lower()
            fel = next((f for tipar, f in FEL_DIN_NUME if re.match(tipar, nume)), None)
        return cls(camp(rand.get("lucrator")), camp(rand.get("model")), fel, camp(rand.get("efort")))


@dataclass
class Rulare:
    sarcina: str
    profil: Profil
    inceput: float
    sfarsit: float
    rezultat: Optional[str]
    veche: bool
    valori: dict
    disponibile: dict
    id: Optional[str] = None

    @property
    def reusita(self):
        return self.veche or self.rezultat in REUSITE


def citeste_rulari(cale, jurnal=None):
    if not cale.is_file():
        return []
    feluri = {}
    if jurnal is not None:
        # Antetul Consum.tsv rămâne citibil și de dirijorul anterior după revenire.
        for eveniment in obiecte_jsonl(jurnal):
            profil = eveniment.get("profil")
            ident = camp(eveniment.get("id"))
            if (eveniment.get("v") == 1 and eveniment.get("tip") == "estimare" and ident
                    and isinstance(profil, dict)):
                feluri.setdefault(ident, camp(profil.get("fel")))
    rulari = []
    with cale.open(encoding="utf-8", newline="") as fisier:
        for rand in csv.DictReader(fisier, delimiter="\t"):
            # Dirijorul scrie începutul rotunjit în jos la minut. Pentru formatul
            # vechi (fără rezultat și id), data ar putea fi sfârșitul rulării.
            data = moment(rand.get("data") or None)
            if data is None:
                continue
            minute = numar(rand.get("minute"))
            durata = minute * 60 if minute is not None else math.inf
            ident = camp(rand.get("incercare"))
            if not camp(rand.get("fel")) and ident in feluri:
                rand["fel"] = feluri[ident]
            veche = not (rand.get("rezultat") or ident)
            inceput = data - durata if veche and minute is not None else data
            sfarsit = data + 60 + durata
            rulari.append(Rulare(
                camp(rand.get("sarcina")) or "?", Profil.din_rand(rand), inceput, sfarsit,
                camp(rand.get("rezultat")), veche,
                {"minute": minute, "tokeni": numar(rand.get("tokeni"), int),
                 "tokeni_fara_cache": tokeni_fara_cache(rand.get("tokeni"), rand.get("cache"))},
                dict.fromkeys(("minute", "tokeni", "tokeni_fara_cache"), sfarsit), ident,
            ))
    return sorted(rulari, key=lambda r: r.inceput)


def obiecte_jsonl(cale):
    if cale.is_file():
        with cale.open(encoding="utf-8") as fisier:
            for linie in fisier:
                try:
                    obiect = json.loads(linie)
                except ValueError:
                    continue
                if isinstance(obiect, dict):
                    yield obiect


@dataclass(frozen=True)
class Fereastra:
    ramas: float
    reset: Optional[float]


@dataclass(frozen=True)
class Citire:
    la: float
    sursa: Optional[str]
    ferestre: dict


def citire_cota(rand):
    la = moment(rand.get("citita"))
    if la is None:
        return None
    ferestre = {}
    for nume in FERESTRE:
        info = rand.get(nume)
        ramas = numar(info.get("ramas")) if isinstance(info, dict) else None
        if ramas is not None and ramas <= 100:
            ferestre[nume] = Fereastra(ramas, reset_citire(info, la, ORIZONT_TEXT[nume]))
    return Citire(la, camp(rand.get("sursa")), ferestre)


def citeste_cote(cale):
    citiri = defaultdict(dict)
    for rand in obiecte_jsonl(cale):
        agent = camp(rand.get("agent"))
        citire = citire_cota(rand)
        if agent and citire is not None:
            citiri[agent][citire.la] = citire
    return {agent: [citiri[agent][la] for la in sorted(citiri[agent])] for agent in citiri}


def interval_cota(citiri, fereastra):
    """Aceeași sursă, fără creșteri, goluri mari sau semne de reset în interval."""
    a, b = citiri[0], citiri[-1]
    reseturi = set()
    ramas = 100.0
    for stanga, citire in zip([a] + citiri[:-1], citiri):
        f = citire.ferestre.get(fereastra)
        if (not a.sursa or citire.sursa != a.sursa or f is None or f.ramas > ramas
                or citire.la - stanga.la > DISTANTA_COTA):
            return None
        ramas = f.ramas
        if f.reset is not None:
            reseturi.add(f.reset)
    if len(reseturi) > 1 or any(reset <= b.la for reset in reseturi):
        return None
    return a.ferestre[fereastra].ramas - ramas


def adauga_masuratori(rulari, cote):
    """Întoarce rulările îmbogățite cu scăderi atribuibile din cotele primite."""
    rulari = [replace(r, valori={k: v for k, v in r.valori.items() if k not in FERESTRE},
                      disponibile={k: v for k, v in r.disponibile.items() if k not in FERESTRE})
              for r in rulari]
    pe_agent = defaultdict(list)
    for r in rulari:
        pe_agent[r.profil.lucrator].append(r)
    for agent, citiri in cote.items():
        momente = [c.la for c in citiri]
        for r in pe_agent[agent]:
            if r.veche or not r.reusita or not math.isfinite(r.sfarsit):
                continue
            i = bisect_right(momente, r.inceput) - 1
            j = bisect_left(momente, r.sfarsit)
            if i < 0 or j >= len(citiri):
                continue
            a, b = citiri[i], citiri[j]
            if r.inceput - a.la > DISTANTA_COTA or b.la - r.sfarsit > DISTANTA_COTA:
                continue
            if any(x is not r and x.inceput < b.la and x.sfarsit > a.la for x in pe_agent[agent]):
                continue
            for f in FERESTRE:
                limita = 5 * 3600 if f == "sesiune" else 7 * 86400
                delta = interval_cota(citiri[i:j + 1], f) if b.la - a.la < limita else None
                if delta is not None:
                    r.valori[f] = delta
                    # Delta devine cunoscută abia după cea de-a doua citire.
                    r.disponibile[f] = b.la
    return rulari


GRUPURI = (
    ("model", "fel", "efort"), ("model", "fel"), ("fel", "efort"), ("fel",),
    ("model", "efort"), ("model",), ("efort",), (),
)


def durata_estimarii(estimare):
    """Mediana când este disponibilă, altfel mijlocul intervalului observat."""
    interval = estimare.get("interval")
    mediana = estimare.get("mediana")
    return mediana if mediana is not None else sum(interval) / 2 if interval else None


def p95_durata(rulari, profil, la):
    """Percentila empirică (rangul superior) pe rulări reușite din același profil."""
    minute = sorted(r.valori["minute"] for r in rulari
                    if r.profil == profil and r.reusita and r.valori.get("minute") is not None
                    and r.disponibile["minute"] < la)
    return minute[math.ceil(0.95 * len(minute)) - 1] if len(minute) >= PRAG_MEDIANA else None


def estimeaza(rulari, profil, la, minute_trecute=0):
    """Estimări pe mărime; la o lucrare în curs, durata este cea rămasă."""
    verificare = (profil.fel or "").startswith("verificare")
    grupuri = list(dict.fromkeys(
        tuple(k for k in ("lucrator", *grup) if getattr(profil, k) is not None)
        for grup in GRUPURI
    ))
    istoric = [
        r for r in rulari if profil.lucrator and r.profil.lucrator == profil.lucrator and r.reusita
        and profil.fel != "verificare"
        and (r.profil.fel == profil.fel if verificare else not (r.profil.fel or "").startswith("verificare"))
    ]
    estimari = {}
    for marime in MARIMI:
        valori = [(r, r.valori[marime]) for r in istoric
                  if r.valori.get(marime) is not None and r.disponibile[marime] < la]
        scadere = minute_trecute if marime == "minute" else 0
        if scadere:
            valori = [(r, v - scadere) for r, v in valori if v > scadere]
        ales = {"n": 0, "grup": None, "interval": None, "mediana": None}
        for grup in grupuri:
            baza = {k: getattr(profil, k) for k in grup}
            probe = [v for r, v in valori if all(getattr(r.profil, k) == b for k, b in baza.items())]
            n = len(probe)
            if n > ales["n"]:
                ales = {
                    "n": n, "grup": baza,
                    "interval": [min(probe), max(probe)] if n >= 2 else None,
                    "mediana": median(probe) if n >= PRAG_MEDIANA else None,
                }
            if n >= PRAG_MEDIANA:
                break
        estimari[marime] = ales
    return estimari


def proiecteaza_agent(citiri, acum):
    """Ritmul include pauzele observate. Se oprește la o discontinuitate a cotei.

    Cu ritm estimat, `ritm_zero` prelungește ritmul de acum până la 0%: ora, intervalul
    din rotunjirea citirilor și dacă ține până la reset (None când intervalul îl cuprinde).
    `zero_la` rămâne ora observată a epuizării."""
    citiri = [c for c in citiri if c.la <= acum]
    proiectii = {}
    for f in FERESTRE:
        if not citiri or f not in citiri[-1].ferestre:
            proiectii[f] = {"stare": "fara_citire"}
            continue
        ultima = citiri[-1]
        cot = ultima.ferestre[f]
        reset = cot.reset
        rezultat = {
            "ramas": cot.ramas, "citita": ultima.la, "reset": reset, "ritm_pp_ora": None,
            "buget_pp_ora": None, "zero_la": None, "citiri_ritm": 0,
        }
        proiectii[f] = rezultat
        if reset is not None and reset <= acum:
            rezultat["stare"] = "reset_trecut"
            continue
        if acum - ultima.la > DISTANTA_COTA:
            rezultat["stare"] = "citire_veche"
            continue
        if reset is not None:
            rezultat["buget_pp_ora"] = cot.ramas * 3600 / (reset - acum)
        probe = [ultima]
        delta = 0.0
        for c in reversed(citiri[:-1]):
            if ultima.la - c.la > RITM_RECENT:
                break
            candidat = interval_cota([c, *probe], f)
            if candidat is None:
                break
            probe.insert(0, c)
            delta = candidat
        secunde = ultima.la - probe[0].la
        rezultat["citiri_ritm"] = len(probe)
        rezultat["stare"] = "prea_putine_date"
        if cot.ramas == 0:
            rezultat.update(stare="epuizat", zero_la=ultima.la)
            continue
        if secunde <= 0:
            continue
        incertitudine = 2 * PRECIZIE_COTA
        mic, mare = (max(0, d) * 3600 / secunde for d in (delta - incertitudine, delta + incertitudine))
        rezultat["ritm_interval"] = [mic, mare]
        # Rotunjirea dă un interval pentru ritmul observat. Ritmul viitor poate fi diferit.
        if len(probe) >= 3 and secunde >= 20 * 60 and mic > 0:
            ritm = delta * 3600 / secunde
            rezultat.update(stare="estimat", ritm_pp_ora=ritm)
            # Ritmul de acum, prelungit: o proiecție, nu ora sigură a epuizării.
            interval = [ultima.la + cot.ramas * 3600 / mare, ultima.la + cot.ramas * 3600 / mic]
            ajunge = None
            if reset is not None:
                ajunge = True if interval[0] >= reset else False if interval[1] < reset else None
            rezultat["ritm_zero"] = {"la": ultima.la + cot.ramas * 3600 / ritm, "interval": interval,
                                     "tine_pana_la_reset": ajunge}
    return proiectii


def estimeaza_coada(rulari, lucrari, acum):
    """Listă serială, de la acum, fără pauze sau așteptare pentru cote/dependențe.

    Fiecare obiect are sarcina, lucrator, model, fel sau tip, efort. Prima lucrare
    poate avea minute_trecute dacă rulează deja. Costul rămâne pentru toată rularea.
    """
    iesire = []
    interval = [acum, acum]
    for i, lucrare in enumerate(lucrari):
        profil = Profil.din_rand(lucrare)
        trecute = numar(lucrare.get("minute_trecute", 0))
        if trecute is None or (i and trecute > 0):
            raise ValueError("Numai prima lucrare poate avea minute_trecute, ca număr nenegativ.")
        estimari = estimeaza(rulari, profil, acum, trecute)
        durata = estimari["minute"]["interval"]
        interval = [t + d * 60 for t, d in zip(interval, durata)] if interval and durata else None
        iesire.append({
            "sarcina": camp(lucrare.get("sarcina")) or "?",
            "profil": asdict(profil), "minute_trecute": trecute,
            "estimari": estimari, "sfarsit": interval,
        })
    return {"lucrari": iesire, "sfarsit": interval}


def eveniment_estimare(id_incercare, la, profil, estimari):
    return {"v": 1, "tip": "estimare", "id": id_incercare, "la": la,
            "profil": asdict(profil), "estimari": estimari}


def eveniment_rezultat(id_incercare, la, rezultat, valori):
    return {"v": 1, "tip": "rezultat", "id": id_incercare, "la": la, "rezultat": rezultat,
            "valori": {k: valori.get(k) for k in MARIMI}}


def abateri(perechi):
    """Ultimele 20 de prognoze emise pe mărime, inclusiv cele încă fără rezultat."""
    erori = {k: [] for k in MARIMI}
    for estimari, valori in perechi:
        for k in MARIMI:
            esti = estimari.get(k)
            if not isinstance(esti, dict):
                continue
            interval = esti.get("interval")
            if not isinstance(interval, list) or len(interval) != 2:
                continue
            minim, maxim = (numar(v) for v in interval)
            if minim is None or maxim is None or minim > maxim:
                continue
            real = numar(valori.get(k))
            punct = numar(esti.get("mediana"))
            eroare = abs(real - punct) if real is not None and punct is not None else None
            distanta = max(minim - real, real - maxim, 0) if real is not None else None
            erori[k].append((eroare, distanta))

    def rezumat(lista):
        puncte = [e for e, _ in lista if e is not None]
        intervale = [d for _, d in lista if d is not None]
        return {
            "emise": len(lista), "comparate": len(intervale), "cu_mediana": len(puncte),
            "abatere_mediana": median(puncte) if puncte else None,
            "distanta_mediana_interval": median(intervale) if intervale else None,
            "in_interval": intervale.count(0),
        }

    return {k: {"total": rezumat(lista), "ultimele_20": rezumat(lista[-20:])}
            for k, lista in erori.items()}


def proba_istorica(rulari):
    return abateri(
        (estimeaza(rulari, r.profil, r.inceput), r.valori if r.reusita else {})
        for r in sorted(rulari, key=lambda r: r.inceput)
    )


def abateri_jurnal(cale, acum):
    estimari, rezultate = {}, {}
    for e in obiecte_jsonl(cale):
        ident, la = camp(e.get("id")), numar(e.get("la"))
        if e.get("v") != 1 or ident is None or la is None or la > acum:
            continue
        if e.get("tip") == "estimare" and isinstance(e.get("estimari"), dict):
            estimari.setdefault(ident, (la, e["estimari"]))
        elif e.get("tip") == "rezultat" and isinstance(e.get("valori"), dict):
            if ident in estimari and la >= estimari[ident][0]:
                rezultate[ident] = e["valori"] if e.get("rezultat") in REUSITE else {}
    if not estimari:
        return None
    return abateri((esti, rezultate.get(ident, {}))
                  for ident, (_, esti) in sorted(estimari.items(), key=lambda p: p[1][0]))


def perechi_jurnal(cale, acum):
    """[(la, profil, estimări, valori)] în ordinea estimărilor; valorile sunt None până la rezultat."""
    estimari_, rezultate = {}, {}
    for e in obiecte_jsonl(cale):
        ident, la = camp(e.get("id")), numar(e.get("la"))
        if e.get("v") != 1 or ident is None or la is None or la > acum:
            continue
        if e.get("tip") == "estimare" and isinstance(e.get("estimari"), dict):
            profil = e.get("profil") if isinstance(e.get("profil"), dict) else {}
            estimari_.setdefault(ident, (la, profil, e["estimari"]))
        elif e.get("tip") == "rezultat" and isinstance(e.get("valori"), dict):
            if ident in estimari_ and la >= estimari_[ident][0]:
                rezultate[ident] = e["valori"] if e.get("rezultat") in REUSITE else {}
    return [(la, profil, esti, rezultate.get(ident))
            for ident, (la, profil, esti) in sorted(estimari_.items(), key=lambda p: p[1][0])]


def abatere_masurata(perechi, marime, ultimele=20):
    """Abaterea semnată (real − estimat) pe ultimele estimări comparate ale unei mărimi.

    Estimatul este mediana sau, fără ea, mijlocul intervalului. De la PRAG_MEDIANA
    exemple publicăm mediana abaterilor; sub prag, doar intervalul lor."""
    diferente = []
    for _, _, esti, valori in perechi:
        e = esti.get(marime) if isinstance(esti, dict) else None
        limite = e.get("interval") if isinstance(e, dict) else None
        real = numar((valori or {}).get(marime))
        if real is None or not isinstance(limite, list) or len(limite) != 2:
            continue
        mic, mare = (numar(v) for v in limite)
        if mic is None or mare is None or mic > mare:
            continue
        punct = numar(e.get("mediana"))
        diferente.append((real - (punct if punct is not None else (mic + mare) / 2), mic <= real <= mare))
    diferente = diferente[-ultimele:]
    valori = [d for d, _ in diferente]
    return {
        "n": len(valori), "in_interval": sum(i for _, i in diferente),
        "abatere": median(valori) if len(valori) >= PRAG_MEDIANA else None,
        "interval": [min(valori), max(valori)] if valori and len(valori) < PRAG_MEDIANA else None,
    }


def abateri_pe_grupe(cale, acum):
    """Abaterile măsurate pe felul lucrării, pe agent și pe toată coada, pe fiecare mărime."""
    perechi = perechi_jurnal(cale, acum)
    feluri, agenti = defaultdict(list), defaultdict(list)
    for p in perechi:
        feluri[camp(p[1].get("fel")) or ""].append(p)
        if camp(p[1].get("lucrator")):
            agenti[p[1]["lucrator"]].append(p)

    def pe_marimi(lista):
        return {k: abatere_masurata(lista, k) for k in MARIMI}

    return {"fel": {f: pe_marimi(l) for f, l in feluri.items()},
            "agent": {a: pe_marimi(l) for a, l in agenti.items()},
            "toate": pe_marimi(perechi)}


def raport(rulari, cote, lucrari, acum, jurnal=None):
    cote = {agent: [c for c in citiri if c.la <= acum] for agent, citiri in cote.items()}
    trecute = adauga_masuratori([r for r in rulari if r.inceput <= acum], cote)
    incheiate = [r for r in trecute if r.sfarsit <= acum]
    agenti = sorted(set(cote) | {r.profil.lucrator for r in incheiate if r.profil.lucrator})
    return {
        "la": acum,
        "istoric": {
            "rulari": len(incheiate),
            "rezultate": dict(Counter(r.rezultat or ("vechi" if r.veche else "necunoscut") for r in incheiate)),
            "masuratori": {k: sum(r.reusita and r.valori.get(k) is not None for r in incheiate) for k in MARIMI},
            "abateri": proba_istorica(incheiate),
        },
        "agenti": {a: proiecteaza_agent(cote.get(a, []), acum) for a in agenti},
        "coada": estimeaza_coada(incheiate, lucrari, acum) if lucrari is not None else None,
        "abateri_jurnal": abateri_jurnal(jurnal, acum) if jurnal is not None else None,
    }


STARI_COTA = {
    "fara_citire": "fără citire", "citire_veche": "citire veche", "reset_trecut": "reset trecut",
    "prea_putine_date": "prea puține date",
    "epuizat": "epuizată la citire", "estimat": "estimat",
}


def tabel(antet, randuri):
    randuri = [antet, *(tuple(map(str, r)) for r in randuri)]
    latimi = [max(map(len, coloana)) for coloana in zip(*randuri)]
    return "\n".join("  ".join(c.ljust(l) for c, l in zip(r, latimi)).rstrip() for r in randuri)


def numeric(n):
    return "—" if n is None else f"{n:,.2f}".rstrip("0").rstrip(".").replace(",", " ").replace(".", ",")


def ora(la):
    return "—" if la is None else datetime.fromtimestamp(la, ZONA).strftime("%d.%m %H:%M")


def interval_text(interval, formatat):
    return "date insuficiente" if interval is None else " – ".join(map(formatat, interval))


def arata_text(date):
    randuri = []
    for agent, ferestre in date["agenti"].items():
        for f, p in ferestre.items():
            ramas = numeric(p.get("ramas"))
            randuri.append((agent, FERESTRE[f], ramas + ("%" if ramas != "—" else ""),
                            ora(p.get("citita")), interval_text(p["ritm_interval"], numeric) if "ritm_interval" in p else "—",
                            ora(p.get("zero_la")), ora(p.get("reset")), STARI_COTA[p["stare"]]))
    print(tabel(("Agent", "Cotă", "Rămas", "Citită", "pp/oră", "0% observat", "Reset", "Date"), randuri))
    print("Orele sunt în fusul Bucureștiului. pp = puncte procentuale.")
    print(f"\nRulări în istoric {date['istoric']['rulari']}. Abaterile folosesc doar date cunoscute înainte de pornire.")
    for titlu, erori in (("Probă pe istoric", date["istoric"]["abateri"]),
                         ("Estimări înregistrate", date["abateri_jurnal"])):
        if erori is None:
            continue
        print(f"\n{titlu}")
        randuri = []
        for k, (nume, unitate) in MARIMI.items():
            for perioada, e in erori[k].items():
                randuri.append((f"{nume} ({unitate})", "Toate" if perioada == "total" else "Ultimele 20",
                                f"{e['comparate']}/{e['emise']}", numeric(e["abatere_mediana"]),
                                e["cu_mediana"], numeric(e["distanta_mediana_interval"]),
                                e["in_interval"]))
        print(tabel(("Mărime", "Estimări", "Comparate/emise", "Abatere mediană", "Cu mediană",
                     "Abatere de la interval", "În interval"), randuri))
    if date["coada"] is None:
        print("\nPentru lucrări la rând, dă lista cu --coada.")
    else:
        coada = date["coada"]
        randuri = []
        for lucrare in coada["lucrari"]:
            for k, (nume, unitate) in MARIMI.items():
                e = lucrare["estimari"][k]
                baza = ", ".join(f"{cheie}={v}" for cheie, v in (e["grup"] or {}).items())
                eticheta = "Durată rămasă" if k == "minute" and lucrare["minute_trecute"] else nume
                randuri.append((lucrare["sarcina"], f"{eticheta} ({unitate})",
                                interval_text(e["interval"], numeric), numeric(e["mediana"]),
                                e["n"], baza, interval_text(lucrare["sfarsit"], ora) if k == "minute" else ""))
        print("\nLucrări în ordine, fără pauze. Cota este pentru întreaga rulare.")
        print(tabel(("Lucrare", "Mărime", "Interval observat", "Mediană", "Probe", "Din rulări cu", "Se termină"),
                    randuri))
        print("Sfârșitul cozii " + interval_text(coada["sfarsit"], ora))


def main(argv=None):
    echipa = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Estimări pentru lucrări, cote și coadă.")
    parser.add_argument("comanda", choices=["arata"])
    parser.add_argument("--json", action="store_true", help="Rezultatul pentru panou, în JSON.")
    parser.add_argument("--consum", type=Path, default=echipa / "Consum.tsv")
    parser.add_argument("--cote", type=Path, default=echipa / "Coada/stare/cote.jsonl")
    parser.add_argument("--jurnal", type=Path, default=echipa / "Coada/stare/estimari.jsonl")
    parser.add_argument("--coada", type=Path,
                        help="Listă JSON de lucrări cu sarcina, lucrator, model, fel sau tip și efort. "
                             "Prima poate avea minute_trecute.")
    parser.add_argument("--acum", help="Ora de referință ISO 8601, implicit ora curentă.")
    opt = parser.parse_args(argv)
    acum = moment(opt.acum) if opt.acum is not None else time.time()
    if acum is None:
        parser.error("--acum cere o dată și o oră ISO 8601.")
    try:
        lucrari = None
        if opt.coada is not None:
            lucrari = json.loads(opt.coada.read_text(encoding="utf-8"))
            if not isinstance(lucrari, list) or any(not isinstance(x, dict) for x in lucrari):
                raise ValueError("--coada cere o listă JSON de obiecte cu lucrări.")
        date = raport(citeste_rulari(opt.consum, opt.jurnal), citeste_cote(opt.cote), lucrari, acum, opt.jurnal)
    except (OSError, ValueError) as eroare:
        parser.error(str(eroare))
    if opt.json:
        print(json.dumps(date, ensure_ascii=False, allow_nan=False))
    else:
        arata_text(date)


if __name__ == "__main__":
    main()
