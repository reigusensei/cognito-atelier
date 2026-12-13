"""Repartizarea lucrărilor între agenți, fără porniri și fără scrieri în modul.

Dirijorul (sarcina 253) pornește singur lucrarea cu `Eligibili:` la alegerea
cu starea „atribuita”; „de_confirmat” și „asteapta” rămân la „De decis”.

imparte primește lucrările în ordinea propusă, cotele ca liste de ferestre
pe agent și estimările estimeaza(...) pe opțiune. Timpurile sunt secunde Unix,
cotele și costurile sunt puncte procentuale. O fereastră fără grup se aplică
tuturor opțiunilor agentului; cele cu grup se aplică doar modelului din acel grup.
Cheia ferestrei este și cheia estimării de cost și trebuie să fie unică pe agent.
Pentru un grup declarat trebuie să existe cel puțin o fereastră a acelui grup.

Între opțiunile care încap, folosim întâi cota care expiră prima, apoi cel mai
mare buget orar de pe fereastra cea mai strânsă. Toate ferestrele aplicabile
sunt debitate în plan cu capătul superior al intervalului. O confirmare lipsă
oprește rezervările ulterioare pe aceleași ferestre. Modulul nu presupune o
reîncărcare la reset și nu deduce autorii unei verificări din simpla dependență.

Adaptorul de coadă acceptă câmpurile Lucrător, Eligibili (agenți despărțiți
prin virgulă), Fel, Model, Efort și Verifică (numere despărțite prin virgulă).
Costurile pentru cheile noi de cotă trebuie furnizate în același format ca
estimările standard; lipsa lor cere confirmare, inclusiv pentru Fable.
"""

import argparse
import csv
import json
import re
import time
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

if __package__:
    from . import estimari
else:
    import estimari


FURNIZORI = {"claude": "anthropic", "codex": "openai", "ollama": "local"}
NUME = {"claude": "Claude", "codex": "Codex", "agy": "Antigravity", "ollama": "Ollama"}
# Același prag folosit de estimari pentru prospețimea sursei.
VECHIME_MAXIMA = estimari.DISTANTA_COTA


@dataclass(frozen=True)
class Fereastra:
    cheie: str
    ramas: Optional[float]
    reset: Optional[float]
    grup: Optional[str] = None


@dataclass(frozen=True)
class Optiune:
    agent: str
    furnizor: Optional[str]
    estimari: dict
    grup: Optional[str] = None
    model: Optional[str] = None
    # Sarcina 257: limita consemnată a agentului sau fereastra modelului la 0%; opțiunea nu poate fi aleasă.
    piedica: Optional[str] = None


@dataclass(frozen=True)
class Lucrare:
    sarcina: str
    optiuni: tuple
    impus: Optional[str] = None
    verificare: bool = False
    furnizori_verificati: tuple = ()
    fel: Optional[str] = None
    cere_confirmare: bool = False
    tinte: tuple = ()


@dataclass(frozen=True)
class Alegere:
    sarcina: str
    agent: Optional[str]
    stare: str
    motiv: str
    buget_ora: Optional[float] = None
    fereastra_stransa: Optional[str] = None
    reset_prioritar: Optional[float] = None
    grup: Optional[str] = None
    model: Optional[str] = None


@dataclass
class Evaluare:
    optiune: Optiune
    ferestre: list
    costuri: dict
    intervale: list
    lipsuri: list
    piedici: list
    buget: Optional[tuple] = None
    reset: Optional[float] = None


def nume(agent):
    return NUME.get(agent, agent)


def nume_fereastra(cheie):
    return {"sesiune": "de 5 ore", "saptamana": "săptămânală"}.get(cheie, cheie)


def ora(moment):
    return datetime.fromtimestamp(moment, estimari.ZONA).strftime("%d.%m %H:%M")


def interval(estimare):
    valori = (estimare or {}).get("interval")
    if not isinstance(valori, (list, tuple)) or len(valori) != 2:
        return None
    mic, mare = map(estimari.numar, valori)
    return (mic, mare) if mic is not None and mare is not None and mic <= mare else None


def evalueaza(optiune, ferestre, acum, nesigure):
    aplicabile = [f for f in ferestre if f.grup is None or f.grup == optiune.grup]
    e = Evaluare(optiune, aplicabile, {}, [], [], [])
    if optiune.piedica:
        e.piedici.append(optiune.piedica)
    if not aplicabile or (optiune.grup and not any(f.grup == optiune.grup for f in aplicabile)):
        e.lipsuri.append("lipsește cota pentru acest model")
    bugete, reseturi = [], []
    for f in aplicabile:
        nume_cota = nume_fereastra(f.cheie)
        cost = optiune.estimari.get(f.cheie) or {}
        limite = interval(cost)
        ramas = estimari.numar(f.ramas)
        reset = estimari.numar(f.reset)
        if reset is not None and reset <= acum:
            e.lipsuri.append(f"trebuie o citire după resetul cotei {nume_cota}")
            continue
        if ramas is None or ramas > 100:
            e.lipsuri.append(f"lipsește procentul cotei {nume_cota}")
        elif ramas == 0:
            e.piedici.append(f"cota {nume_cota} este la 0%")
        elif limite and limite[1] > ramas:
            e.piedici.append(f"estimarea de până la {limite[1]:.2f} puncte depășește cota {nume_cota} de {ramas:.2f}%")
        if reset is None:
            e.lipsuri.append(f"lipsește resetul cotei {nume_cota}")
        elif ramas is not None and ramas <= 100:
            reseturi.append(reset)
            bugete.append((ramas * 3600 / (reset - acum), f.cheie))
        if (optiune.agent, f.cheie) in nesigure:
            e.lipsuri.append(f"cota {nume_cota} are o repartizare anterioară de confirmat")
        if limite is None:
            e.lipsuri.append(f"lipsește estimarea de consum pentru cota {nume_cota}")
        else:
            e.costuri[f.cheie] = limite[1]
            if cost.get("mediana") is None:
                e.intervale.append(f"cota {nume_cota} ({limite[0]:.2f}–{limite[1]:.2f} puncte)")
    if bugete and not e.lipsuri:
        e.buget = min(bugete)
        e.reset = min(reseturi)
    return e


def optiuni_eligibile(lucrare):
    if lucrare.verificare and (not lucrare.furnizori_verificati or None in lucrare.furnizori_verificati):
        return []
    return [
        o for o in lucrare.optiuni
        if (not lucrare.impus or o.agent == lucrare.impus)
        and (not lucrare.verificare or
             (o.furnizor and o.furnizor not in lucrare.furnizori_verificati))
    ]


def imparte(lucrari, cote, acum):
    """Întoarce o Alegere per lucrare, fără a muta sau modifica intrările."""
    ramase = {}
    for agent, ferestre in cote.items():
        ramase[agent] = {f.cheie: f for f in ferestre}
        if len(ramase[agent]) != len(ferestre):
            raise ValueError(f"{nume(agent)} are două ferestre cu aceeași cheie.")
    nesigure = set()
    rezultat = []
    propuneri = {}

    def tine_minte(alegere):
        rezultat.append(alegere)
        if alegere.agent and lucrare.fel == "productie":
            propuneri[numar_sarcina(alegere.sarcina)] = furnizor_si_grup(alegere.agent, alegere.model)[0]

    for lucrare in lucrari:
        if lucrare.tinte and None in lucrare.furnizori_verificati:
            furnizori = set(lucrare.furnizori_verificati) - {None}
            furnizori.update(propuneri.get(tinta) for tinta in lucrare.tinte)
            lucrare = replace(lucrare, furnizori_verificati=tuple(furnizori))
        motive = [f"antetul cere {nume(lucrare.impus)}"] if lucrare.impus else []
        if lucrare.verificare:
            if not all(lucrare.furnizori_verificati) or not lucrare.furnizori_verificati:
                tine_minte(Alegere(lucrare.sarcina, None, "asteapta",
                                        "Verificarea așteaptă confirmarea furnizorilor care au făcut lucrarea."))
                continue
            motive.append("verificarea cere alt furnizor")
        optiuni = optiuni_eligibile(lucrare)
        unicul_verificator = lucrare.cere_confirmare and lucrare.verificare and len(optiuni) == 1
        if unicul_verificator:
            motive[-1] = "este singurul agent eligibil de la alt furnizor"
        evaluate = [evalueaza(o, ramase.get(o.agent, {}).values(), acum, nesigure) for o in optiuni]
        posibile = [e for e in evaluate if not e.piedici]
        fara_estimare = lucrare.cere_confirmare and any(
            interval(e.optiune.estimari.get("minute")) is None
            or not e.ferestre or any(f.cheie not in e.costuri for f in e.ferestre)
            for e in posibile
        )
        sigure = [e for e in posibile if e.buget is not None and not fara_estimare]
        if sigure:
            ales = min(sigure, key=lambda e: (e.reset, -e.buget[0], e.optiune.agent, e.optiune.grup or ""))
            agent, grup, model = ales.optiune.agent, ales.optiune.grup, ales.optiune.model
            for cheie, cost in ales.costuri.items():
                f = ramase[agent][cheie]
                ramase[agent][cheie] = replace(f, ramas=f.ramas - cost)
            buget, cheie = ales.buget
            motive.append(f"prima cotă se resetează la {ora(ales.reset)}, iar bugetul cel mai strâns este "
                          f"{buget:.2f} puncte procentuale pe oră (cota {nume_fereastra(cheie)})")
            if ales.intervale:
                motive.append("pentru " + ", ".join(ales.intervale) + " avem doar intervalul și am rezervat maximul")
            nume_model = f" pe {model}" if model else ""
            motiv = f"Propun {nume(agent)}{nume_model} pentru că " + ", ".join(motive) + "."
            tine_minte(Alegere(lucrare.sarcina, agent, "atribuita", motiv, buget, cheie,
                                    ales.reset, grup, model))
            continue
        if fara_estimare:
            ferestre = [
                (f.reset, -f.ramas, e.optiune.agent, f.cheie, e)
                for e in posibile for f in e.ferestre
                if f.reset is not None and f.reset > acum and f.ramas is not None and 0 < f.ramas <= 100
            ]
            if ferestre:
                reset, minus_ramas, agent, cheie, ales = min(ferestre, key=lambda x: x[:4])
                nesigure.update((agent, f.cheie) for f in ales.ferestre)
                motiv = (f"Propun {nume(agent)} pentru că "
                         + ("este singurul agent eligibil de la alt furnizor, iar " if unicul_verificator else "")
                         + f"estimarea lipsește și are {-minus_ramas:g}% din cota care expiră prima "
                           f"(fereastra {nume_fereastra(cheie)}, reset la {ora(reset)}).")
                tine_minte(Alegere(lucrare.sarcina, agent, "de_confirmat", motiv,
                                        fereastra_stransa=cheie, reset_prioritar=reset,
                                        grup=ales.optiune.grup, model=ales.optiune.model))
                continue
        if unicul_verificator and not posibile:
            posibile = evaluate
        agenti_posibili = {e.optiune.agent for e in posibile}
        if len(agenti_posibili) == 1:
            agent = next(iter(agenti_posibili))
            nesigure.update((agent, f.cheie) for e in posibile for f in e.ferestre)
            lipsuri = list(dict.fromkeys(l for e in posibile for l in (*e.piedici, *e.lipsuri)))
            if fara_estimare and not any("estimarea" in l for l in lipsuri):
                lipsuri.append("lipsește estimarea duratei")
            context = f" ({', '.join(motive)})" if motive else ""
            motiv = f"Propun {nume(agent)} spre confirmare{context}, fiindcă " + ", ".join(lipsuri) + "."
            grup, model = (posibile[0].optiune.grup, posibile[0].optiune.model) if len(posibile) == 1 else (None, None)
            tine_minte(Alegere(lucrare.sarcina, agent, "de_confirmat", motiv, grup=grup, model=model))
            continue
        detalii = [f"{nume(e.optiune.agent)} ({', '.join(e.piedici or e.lipsuri)})" for e in evaluate]
        motiv = ", ".join(motive + detalii) if detalii else ", ".join(motive + ["niciun agent eligibil"])
        tine_minte(Alegere(lucrare.sarcina, None, "asteapta", f"Lucrarea așteaptă, deoarece {motiv}."))
    return rezultat


def citeste_cote(cale):
    """Formatul vechi are ferestre la rădăcină; cel extins are o listă ferestre."""
    citiri = defaultdict(dict)
    for rand in estimari.obiecte_jsonl(cale):
        agent = estimari.camp(rand.get("agent"))
        la = estimari.moment(rand.get("citita"))
        if not agent or la is None:
            continue
        ferestre = rand.get("ferestre")
        if not isinstance(ferestre, list):
            ferestre = [
                dict(v, cheie=k, grup="gemini" if agent == "agy" else None)
                for k, v in rand.items() if k in estimari.FERESTRE and isinstance(v, dict)
            ]
        lista = {}
        for f in ferestre:
            cheie = estimari.camp(f.get("cheie")) if isinstance(f, dict) else None
            if not cheie:
                continue
            reset = estimari.reset_citire(f, la, estimari.ORIZONT_TEXT.get(cheie))
            lista[cheie] = Fereastra(cheie, estimari.numar(f.get("ramas")), reset, estimari.camp(f.get("grup")))
        citiri[agent][la] = list(lista.values())
    return {agent: sorted(pe_momente.items()) for agent, pe_momente in citiri.items()}


def cote_la(citiri, acum):
    return {
        agent: next((ferestre for la, ferestre in reversed(istoric)
                     if acum - VECHIME_MAXIMA <= la <= acum), [])
        for agent, istoric in citiri.items()
    }


def furnizor_si_grup(agent, model):
    model = (model or "").lower()
    if agent == "claude" and "fable" in model:
        return "anthropic", "fable"
    if agent == "agy":
        if model.startswith("gemini"):
            return "google", "gemini"
        if model.startswith("claude"):
            return "anthropic", "claude-gpt"
        if model.startswith(("gpt", "codex")):
            return "openai", "claude-gpt"
        return None, "model-necunoscut"
    return FURNIZORI.get(agent), None


def antet(cale):
    if not cale.is_file():
        return {}
    campuri = {}
    with cale.open(encoding="utf-8") as f:
        for linie in f:
            if linie.startswith("#"):
                campuri["titlu"] = linie.strip()
                break
            if linie.startswith("---"):
                break
            cheie, separator, valoare = linie.partition(":")
            if separator:
                campuri[cheie.strip().lower()] = valoare.strip()
    return campuri


NUMAR_SARCINA = re.compile(r"^\d+[a-z]?$", re.IGNORECASE)
ETICHETA_DISCUTIE = re.compile(r"^\d{8}-\d{6}-")


def numar_sarcina(eticheta):
    nr, _, _ = eticheta.partition("-")
    return nr if NUMAR_SARCINA.fullmatch(nr) and not ETICHETA_DISCUTIE.match(eticheta) else None


def furnizori_lucrari(rulari, acum):
    autori = defaultdict(set)
    for r in rulari:
        nr = numar_sarcina(r.sarcina)
        if nr and not r.veche and r.reusita and r.sfarsit <= acum:
            furnizor, _ = furnizor_si_grup(r.profil.lucrator, r.profil.model)
            autori[nr].add(furnizor)
    return autori


def lucrare_din_antet(eticheta, campuri, rulari, autori, acum, profil_agent=None):
    impus = estimari.camp(campuri.get("lucrător"))
    profil = estimari.Profil.din_rand({
        "sarcina": eticheta, "model": campuri.get("model"),
        "efort": campuri.get("efort"), "fel": campuri.get("fel"), "tip": campuri.get("tip"),
    })
    titlu = campuri.get("titlu", "").lower()
    tinte_din_nume = estimari.tinte_verificare(eticheta)
    verificare = profil.fel != "productie" and (campuri.get("verifică") is not None or bool(tinte_din_nume)
                  or (profil.fel or "").startswith("verificare")
                  or "-verificare-" in eticheta or "-reverificarea-" in eticheta
                  or "verificarea de la alt furnizor" in titlu or "verificate la corectitudine" in titlu)
    text_tinte = campuri.get("verifică", "")
    if verificare and not text_tinte:
        text_tinte = tinte_din_nume
    tinte = [s.strip() for s in text_tinte.split(",") if s.strip()]
    furnizori = set().union(*(autori.get(t) or {None} for t in tinte))
    agenti = [a.strip() for a in campuri["eligibili"].split(",")] if "eligibili" in campuri else [impus]
    optiuni = []
    for agent in dict.fromkeys(a for a in agenti if a):
        concret = replace(profil, lucrator=agent)
        if profil_agent is not None:
            concret = profil_agent(concret)
        model = concret.model
        furnizor, grup = furnizor_si_grup(agent, model)
        costuri = estimari.estimeaza(rulari, concret, acum)
        optiuni.append(Optiune(agent, furnizor, costuri, grup, model))
    return Lucrare(eticheta, tuple(optiuni), impus, verificare,
                   tuple(sorted(furnizori, key=lambda f: f or "")), profil.fel,
                   cere_confirmare=not impus and "eligibili" in campuri,
                   tinte=tuple(t for t in tinte if not autori.get(t)))


def coada_curenta(echipa, rulari, acum):
    cale = echipa / "Coada/stare/tablou.json"
    if not cale.is_file():
        raise ValueError(f"Lipsește imaginea cozii din {cale}.")
    tablou = json.loads(cale.read_text(encoding="utf-8"))
    coada = tablou.get("coada") or {}
    if not coada.get("verificata"):
        raise ValueError("Ultima imagine a cozii nu este verificată.")
    actualizat = estimari.moment(tablou.get("actualizat"))
    if actualizat is None or not 0 <= acum - actualizat <= VECHIME_MAXIMA:
        raise ValueError("Imaginea cozii lipsește la ora cerută sau are peste 30 de minute.")
    autori = furnizori_lucrari(rulari, acum)
    joburi = sorted(coada.get("joburi") or [], key=lambda j: j["id"])
    etichete = dict.fromkeys(j["eticheta"] for j in joburi if j.get("stare") == "Queued")
    return [
        lucrare_din_antet(et, antet(echipa / "Coada" / (et + ".md")), rulari, autori, acum)
        for et in etichete
    ]


def minute_libere(asteptari, rulari):
    """Măsura reuniunii așteptărilor consemnate din care scădem rulările observate."""
    evenimente = defaultdict(lambda: [0, 0])
    for categorie, intervale in enumerate((asteptari, rulari)):
        for a, b in intervale:
            evenimente[a][categorie] += 1
            evenimente[b][categorie] -= 1
    asteapta = ocupat = total = 0
    anterior = None
    for la, (sosiri, porniri) in sorted(evenimente.items()):
        if asteapta and not ocupat:
            total += la - anterior
        asteapta += sosiri
        ocupat += porniri
        anterior = la
    return round(total / 60, 2)


def proba(echipa, zi, rulari, citiri):
    """Regula în umbră la pornirile observate, cu date disponibile la acel minut.

    Estimarea folosește doar măsurători disponibile până la decizie. Citirile
    observate rămân cele ale zilei reale, deci după o alegere diferită ele nu
    pot fi folosite pentru a pretinde o altă traiectorie a cotei.
    """
    inceput = datetime.combine(zi, datetime.min.time(), estimari.ZONA).timestamp()
    sfarsit = datetime.combine(zi + timedelta(days=1), datetime.min.time(), estimari.ZONA).timestamp()
    cu_rulari, cu_asteptari, urma = defaultdict(list), defaultdict(list), []
    terminate, limite = defaultdict(set), defaultdict(list)
    antete = {}
    with (echipa / "Consum.tsv").open(encoding="utf-8", newline="") as f:
        for rand in csv.DictReader(f, delimiter="\t"):
            la = estimari.moment(rand.get("data"))
            agent = estimari.camp(rand.get("lucrator"))
            et = estimari.camp(rand.get("sarcina"))
            durata = estimari.numar(rand.get("minute"))
            if la is None or agent is None:
                continue
            status = rand.get("rezultat")
            gata = la + durata * 60 if durata is not None else None
            if gata is not None and la < sfarsit and gata > inceput:
                cu_rulari[agent].append((max(inceput, la), min(sfarsit, gata)))
            if (status in estimari.REUSITE and et and numar_sarcina(et)
                    and gata is not None and inceput <= gata < sfarsit):
                terminate[agent].add(et)
            if not inceput <= la < sfarsit:
                continue
            if status == "limita":
                limite[agent].append({"inceput": la, "sfarsit_aproximativ": gata, "sarcina": et})
            asteptare = estimari.numar(rand.get("asteptare_min"))
            if et is None or not numar_sarcina(et):
                continue
            if asteptare is not None:
                cu_asteptari[agent].append((max(inceput, la - asteptare * 60), la))
            if et not in antete:
                antete[et] = antet(echipa / "Coada" / (et + ".md"))
            # Folosim modelul din antet, disponibil înainte de lansare.
            lucrare = lucrare_din_antet(et, antete[et], rulari, furnizori_lucrari(rulari, la), la)
            alegere, = imparte([lucrare], cote_la(citiri, la), la)
            urma.append({"la": la, "agent_observat": agent, "impus": lucrare.impus,
                         "asteptare_min": asteptare, "rezultat_observat": status, **asdict(alegere)})
    agenti = sorted(set(cu_rulari) | set(citiri) | set(cu_asteptari))
    asteptari = [i for lista in cu_asteptari.values() for i in lista]
    observat = {}
    for agent in agenti:
        istoricul_zilei = [(la, fs) for la, fs in citiri.get(agent, []) if inceput <= la < sfarsit]
        prima_zero, ultima_pozitiva = {}, {}
        for la, ferestre in istoricul_zilei:
            for f in ferestre:
                if f.ramas == 0:
                    prima_zero.setdefault(f.cheie, {"la": la, "dupa": ultima_pozitiva.get(f.cheie)})
                elif f.ramas is not None and f.ramas > 0:
                    ultima_pozitiva[f.cheie] = la
        observat[agent] = {
            "minute_fara_rulare_cu_asteptare_consemnata": minute_libere(asteptari, cu_rulari[agent]),
            "minute_fara_rulare_cu_asteptare_proprie": minute_libere(cu_asteptari[agent], cu_rulari[agent]),
            "primele_citiri_la_zero": prima_zero,
            "acoperirea_cotei": [istoricul_zilei[0][0], istoricul_zilei[-1][0]] if istoricul_zilei else None,
            "rulari_oprite_la_limita": sorted(limite[agent], key=lambda l: l["inceput"]),
            "lucrari_terminate": len(terminate[agent]),
        }
    urma.sort(key=lambda u: u["la"])
    masurate = [u for u in urma if u["asteptare_min"] is not None]

    def comparatie(urma):
        confirmate = [
            u for u in urma if u["stare"] == "atribuita" and u["agent"] == u["agent_observat"]
        ]
        return {
            "porniri_rejucate": len(urma),
            "cu_agent_impus": sum(u["impus"] is not None for u in urma),
            "confirmate_la_acelasi_agent": len(confirmate),
            "lucrari_observate_reusite_dintre_confirmate": len({
                u["sarcina"] for u in confirmate if u["rezultat_observat"] in estimari.REUSITE
            }),
            "cu_alt_agent": sum(u["agent"] is not None and u["agent"] != u["agent_observat"] for u in urma),
            "decizii": dict(Counter(u["stare"] for u in urma)),
        }

    return {
        "zi": zi.isoformat(), "observat": observat,
        "lucrari_distincte_terminate": len(set().union(*terminate.values())),
        "regula": {
            **comparatie(urma), "esantion_cu_asteptare_masurata": comparatie(masurate),
            "minute_libere": None, "momente_limita": None, "lucrari_terminate": None,
        },
        "urma": urma,
        "limite": [
            "Minutele măsoară lipsa unei rulări consemnate în intervalele de așteptare cunoscute, inclusiv blocaje "
            "și pauze; intrările sunt rotunjite la minut și pot lipsi rulări și așteptări.",
            "Se numără o dată fiecare sarcină numerotată cu rezultat reușit în Consum.tsv; publicarea nu se deduce.",
            "Proba citește antetele copiate la pornirile lucrărilor numerotate; nu sunt cunoscute toate intrările "
            "în coadă, alternativele permise, starea porților sau consumul și durata la alți agenți.",
            "Citirile sunt instantanee ale zilei observate, cu ferestre și reseturi lipsă; nu susțin o simulare "
            "a timpilor, limitelor sau totalului de lucrări sub noua regulă.",
        ],
    }


def arata_proba(date_proba):
    print(f"Proba din {date_proba['zi']}")
    for agent, d in date_proba["observat"].items():
        zero = ", ".join(
            f"0% la {ora(t['la'])}" + (f", după o citire pozitivă la {ora(t['dupa'])}" if t["dupa"] else "")
            for t in d["primele_citiri_la_zero"].values()
        ) or "fără citire la zero"
        opriri = ", ".join(ora(l["sfarsit_aproximativ"] or l["inceput"])
                           for l in d["rulari_oprite_la_limita"]) or "fără oprire consemnată"
        print(f"{nume(agent)} — {d['minute_fara_rulare_cu_asteptare_consemnata']:.2f} min fără rulare "
              f"cu lucrări în așteptare, dintre care {d['minute_fara_rulare_cu_asteptare_proprie']:.2f} "
              f"cu lucrări proprii în așteptare, {d['lucrari_terminate']} lucrări terminate, {zero} "
              f"(opriri: {opriri}).")
    r = date_proba["regula"]
    print(f"În total, {date_proba['lucrari_distincte_terminate']} lucrări distincte terminate în evidență.")
    print(f"Regula confirmă {r['confirmate_la_acelasi_agent']} porniri la același agent și propune "
          f"{r['cu_alt_agent']} mutări din {r['porniri_rejucate']} porniri observate "
          f"({r['cu_agent_impus']} cu agent fixat, {r['decizii'].get('de_confirmat', 0)} de confirmat și "
          f"{r['decizii'].get('asteapta', 0)} în așteptare).")
    esantion = r["esantion_cu_asteptare_masurata"]
    print(f"Dintre {esantion['porniri_rejucate']} porniri cu așteptare măsurată, "
          f"{esantion['cu_agent_impus']} au agent fixat și {esantion['confirmate_la_acelasi_agent']} "
          f"ar primi confirmare la același agent.")
    for limita in date_proba["limite"]:
        print(f"– {limita}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Propune împărțirea lucrărilor din coadă sau reia o zi din istoric.")
    parser.add_argument("comanda", choices=["arata", "proba"])
    parser.add_argument("--json", action="store_true", help="Rezultat structurat, fără text suplimentar.")
    parser.add_argument("--dosar", type=Path, default=Path(__file__).resolve().parents[1],
                        help="Dosarul Cognito sau o copie cu aceeași structură.")
    parser.add_argument("--acum", help="Ora ISO 8601 pentru «arata», implicit ora curentă.")
    parser.add_argument("--zi", type=date.fromisoformat, help="Ziua ISO 8601 pentru «proba».")
    opt = parser.parse_args(argv)
    acum = estimari.moment(opt.acum) if opt.acum is not None else time.time()
    if acum is None or (opt.comanda == "proba" and opt.zi is None):
        parser.error("Dă o oră ISO 8601 validă pentru --acum sau ziua ISO 8601 pentru «proba».")
    echipa = opt.dosar / "Echipa"
    try:
        cale_cote = echipa / "Coada/stare/cote.jsonl"
        clasic = estimari.citeste_cote(cale_cote)
        rulari = estimari.adauga_masuratori(
            estimari.citeste_rulari(echipa / "Consum.tsv", echipa / "Coada/stare/estimari.jsonl"), clasic)
        citiri = citeste_cote(cale_cote)
        if opt.comanda == "proba":
            rezultat = proba(echipa, opt.zi, rulari, citiri)
        else:
            lucrari = coada_curenta(echipa, rulari, acum)
            rezultat = [asdict(a) for a in imparte(lucrari, cote_la(citiri, acum), acum)]
    except (OSError, ValueError, KeyError) as eroare:
        parser.error(str(eroare))
    if opt.json:
        print(json.dumps(rezultat, ensure_ascii=False, allow_nan=False))
    elif opt.comanda == "proba":
        arata_proba(rezultat)
    else:
        for a in rezultat:
            print(f"{a['sarcina']} — {a['motiv']}")
        if not rezultat:
            print("Coada nu are lucrări în așteptare.")


if __name__ == "__main__":
    main()
