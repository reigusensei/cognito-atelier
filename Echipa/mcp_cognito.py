#!/usr/bin/env python3
"""MCP Cognito (sarcina 55): coada dirijorului, văzută și condusă ca unelte, din orice asistent cu MCP.

Server MCP prin stdio (JSON-RPC 2.0, un mesaj JSON pe linie), doar cu biblioteca standard.
- Unelte de citit: `stare`, `sarcina`, `jurnal`.
- Unelte de acțiune: aceleași ca butoanele panoului, prin aceeași listă fixă (`Panou.argumente` din dirijor.py,
  care rulează doar `dirijor.py porneste|opreste|ciorna N|reia N [--fara-commit] [--forteaza]|inchide N --motiv …|
  opreste-lucrarea N|roteste-jurnalul [--proba]`), plus `sarcina_noua`, singura scriere proprie: o ciornă nouă în
  Echipa/Coada/ciorne/, numai dacă dirijorul o poate citi ca sarcină, fără suprascriere; nu o pornește.
Nicio unealtă nu rulează comenzi libere și nu atinge Sistem/.

Legătura stdio oferă doar `stare`, `sarcina` și `jurnal`. Puntea pentru Octopus (Claude Desktop) și panoul
pentru Andrei au și acțiunile. Configurările și pașii de schimbare sunt în Echipa/Atelier.md.

    COGNITO_ROOT=$HOME/Desktop/Medicina/Cognito python3 -B $HOME/Desktop/Medicina/Atelier/Echipa/mcp_cognito.py [--dosar CALE_COGNITO] [--doar-citire]

Versiunea de protocol: se întoarce cea cerută de client dacă e una din VERSIUNI, altfel 2025-11-25. Claude Code
2.1.345 sondează întâi cu `server/discover` (revizia 2026-07-28); la „metodă necunoscută” trece pe `initialize`.
"""
import argparse
from datetime import datetime
import hmac
import json
import math
import os
from pathlib import Path
import re
import secrets
import socket
import socketserver
import stat
import subprocess
import sys
import tempfile
import threading
import time
from uuid import uuid4

# Claude Desktop pornește serverele fără PATH-ul shellului: pueue (Homebrew) și uneltele din ~/.local/bin
# trebuie găsite și așa. Se adaugă la coadă, ca un PATH dat explicit (de pildă în probe) să aibă întâietate.
CAI_PATH = ("/opt/homebrew/bin", "/usr/local/bin", str(Path("~/.local/bin").expanduser()),
            "/usr/bin", "/bin", "/usr/sbin", "/sbin")


def completeaza_path():
    parti = [p for p in os.environ.get("PATH", "").split(os.pathsep) if p]
    os.environ["PATH"] = os.pathsep.join(parti + [c for c in CAI_PATH if c not in parti])


completeaza_path()
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dirijor  # noqa: E402
from punte_mcp import UNELTE_CITIRE_NUME, UNELTE_FARA_OCTOPUS, dosar_configurat  # noqa: E402

VERSIUNI = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")   # prima: cea propusă când clientul cere alta
VECHIME_MAXIMA = 30                       # după acest prag se semnalează vechimea tabloului
LIMITA_INTRARE = 30000                    # caractere dintr-o intrare de jurnal
LIMITA_TEXT_CIORNA = 100000
CAMPURI_ANTET = ("Lucrător", "Eligibili", "Verifică", dirijor.CAMP_FEL, "Efort", "Dosar", "Depinde de", "Tip", "Profil", "Număr", "Text OCR", "Pagini",
                 "Producător", "Sursa", "Părți", dirijor.CAMP_SCRIERI, dirijor.CAMP_PRIORITATE,
                 dirijor.CAMP_CONSTRUIRE, dirijor.CAMP_MODEL, dirijor.CAMP_FISIERE, dirijor.CAMP_BAZA_SEPARATA,
                 dirijor.CAMP_DATE_SEPARATE, dirijor.CAMP_TIMP_MAXIM, dirijor.CAMP_DATE)   # ca în Dirijor.sarcina
NUME_CIORNA = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
CHEI_ORA = ("inceput", "terminat", "publicat_la", "reluare", "la", "de_la")
ACTIUNE = "ACȚIUNE (schimbă starea cozii; cere acordul lui Andrei la fiecare apel). "
SERVER_INFO = {"name": "cognito", "title": "MCP Cognito", "version": "1.0"}
INSTRUCTIUNI = ("Coada Cognito: citești cu stare, sarcina, jurnal (readit: jurnal cu pentru și de_la); mesajele în "
                "jurnal doar cu jurnal_scrie; acțiunile (porneste_coada, opreste_coada, "
                "porneste_ciorna, confirma_agent, reia, reia_dupa_control, inchide, aproba, opreste_sarcina, roteste_jurnalul, "
                "sarcina_noua, preia_octopus) schimbă starea și cer acordul lui Andrei. O singură sesiune Octopus acționează "
                "odată (octopus.lock, 30 de minute).")
INSTRUCTIUNI_CITIRE = ("Coada Cognito, doar citire: stare, sarcina, jurnal (readit: jurnal cu pentru și de_la); mesajele "
                       "în jurnal doar cu jurnal_scrie. Pornirile, opririle, reluările și ciornele "
                       "le face doar Octopus (regula „Pornirile”); cere-i-le lui sau lui Andrei.")
# Puntea pentru Claude Desktop (sarcina 60): folderul ei, în afara Desktopului, doar pentru utilizator.
PUNTE = Path(__file__).resolve().with_name("punte_mcp.py")
DOSAR_PUNTE = "~/.cognito"                  # sau COGNITO_PUNTE, citit la fiecare apel (dosar_punte_implicit)
SCURGERE_CERERE_PUNTE = 16 * 1024 * 1024     # cât citește și aruncă din restul unei cereri prea mari
LIMITA_CERERE_PUNTE = 1024 * 1024          # octeți; o ciornă are cel mult 100000 de caractere
TIMP_CERERE_PUNTE = 30                      # secunde pentru citirea cererii
LIMITA_APELURI = 8                          # sarcina 118: apeluri de unelte simultane prin stdio
LIMITA_CONEXIUNI_PUNTE = 16                 # sarcina 118: conexiuni simultane la socketul punții
# Sarcina 66 (revizia GPT): un mesaj stricat primește o eroare JSON-RPC, iar serverul continuă.
LIMITA_MESAJ = 4 * 1024 * 1024              # octeți pe linie (o ciornă: 100000 de caractere, oricum escapate)
ADANCIME_MAXIMA = 32                        # imbricarea obiectelor și listelor dintr-un mesaj


def problema_json(valoare):
    """None dacă mesajul decodat se poate trata; altfel motivul (imbricare prea adâncă, surogat Unicode izolat,
    pe care UTF-8 nu-l poate scrie înapoi). Fără recursie, ca să nu cadă chiar verificarea."""
    stiva = [(valoare, 1)]
    while stiva:
        v, adancime = stiva.pop()
        if adancime > ADANCIME_MAXIMA:
            return f"imbricare mai adâncă de {ADANCIME_MAXIMA}"
        if isinstance(v, dict):
            stiva.extend((x, adancime + 1) for x in v.values())
            stiva.extend((k, adancime) for k in v)
        elif isinstance(v, list):
            stiva.extend((x, adancime + 1) for x in v)
        elif isinstance(v, str):
            try:
                v.encode("utf-8")
            except UnicodeEncodeError:
                return "text cu surogat Unicode izolat"
        elif isinstance(v, float) and not math.isfinite(v):
            return "număr nefinit"                 # sarcina 144: 1e999 ajunge inf
    return None


def id_valid(id_):
    """JSON-RPC: identificatorul e șir, număr finit sau null (sarcina 118: 1e999 ajunge inf)."""
    if isinstance(id_, float):
        return math.isfinite(id_)
    return id_ is None or isinstance(id_, str) or (isinstance(id_, int) and not isinstance(id_, bool))


def constanta_nefinita(nume):
    """Sarcina 118: NaN și Infinity nu sunt JSON (RFC 8259); json.loads le-ar primi."""
    raise ValueError(f"constantă nepermisă: {nume}")


def json_strict(text):
    return json.loads(text, parse_constant=constanta_nefinita)


def linii_limitate(intrare, limita=LIMITA_MESAJ):
    """Liniile intrării; o linie mai lungă decât limita se sare întreagă și apare ca None."""
    while True:
        linie = intrare.readline(limita + 1)
        if not linie:
            return
        if len(linie) > limita and not linie.endswith(b"\n"):
            while True:
                rest = intrare.readline(limita + 1)
                if not rest or rest.endswith(b"\n"):
                    break
            yield None
            continue
        yield linie


def decodeaza(linie):
    """(mesaj, None) sau (None, eroare JSON-RPC) pentru o linie din intrare (sau None, linie prea lungă)."""
    if linie is None:
        return None, Server.eroare(None, -32600, f"Mesaj prea mare (peste {LIMITA_MESAJ} octeți).")
    try:
        mesaj = json_strict(linie)
    except (ValueError, RecursionError):            # UnicodeDecodeError e tot ValueError
        return None, Server.eroare(None, -32700, "JSON nevalid.")
    motiv = problema_json(mesaj)
    if motiv:
        return None, Server.eroare(None, -32600, f"Cerere nevalidă: {motiv}.")
    return mesaj, None


class EroareUnealta(Exception):
    """Refuz sau eșec al unei unelte: ajunge la client ca rezultat cu isError, nu ca eroare de protocol."""


def ora(ts):
    try:
        return datetime.fromtimestamp(float(ts)).astimezone().isoformat(timespec="seconds")
    except (TypeError, ValueError, OverflowError, OSError):
        return ts


def numar(valoare):
    if not isinstance(valoare, str) or not dirijor.NUMAR.fullmatch(valoare):
        raise EroareUnealta("Număr de sarcină nevalid (de pildă 58 sau 58b).")
    return valoare


SIR = {"type": "string"}
NR = {"type": "string", "description": "Numărul sarcinii, de pildă 55 sau 46b.", "pattern": "^[0-9]+[a-z]?$"}


def unealta(nume, titlu, descriere, proprietati=None, obligatorii=(), citire=True, distructiva=False,
            idempotenta=False):
    return {
        "name": nume, "title": titlu,
        "description": descriere if citire else ACTIUNE + descriere,
        "inputSchema": {"type": "object", "properties": proprietati or {}, "required": list(obligatorii),
                        "additionalProperties": False},
        "annotations": {"title": titlu, "readOnlyHint": citire, "destructiveHint": distructiva,
                        "idempotentHint": idempotenta, "openWorldHint": False},
    }


UNELTE = [
    unealta("stare", "Starea cozii",
            "Tabloul cozii Cognito: agenții și cotele lor, coada, ce așteaptă decizia lui Andrei, "
            "ultimele lucrări și ciornele. Răspunsul arată vechimea tabloului salvat.",
            {"reimprospateaza": {"type": "boolean", "description": "Acceptată pentru compatibilitate. "
                                                                "Unealta citește tabloul salvat."}},
            idempotenta=True),
    unealta("sarcina", "O sarcină",
            "Antetul, titlul, starea (faza, lucrătorul, orele, încercările) și rândul pentru Andrei ale unei sarcini "
            "din Echipa/Coada/ sau din ciorne; spune și dacă dirijorul o poate citi.",
            {"numar": NR}, ("numar",), idempotenta=True),
    unealta("jurnal", "Jurnalul echipei",
            "Titlurile ultimelor N intrări din Echipa/Jurnal.md, cu numărul fiecăreia (identificatorul stabil, "
            "„<!-- id: N -->” sub titlu, care nu se schimbă la arhivare); cu `intrare`, textul întreg al intrării "
            "cu acel număr. „readit”: cu `pentru` (tu) și `de_la` (numărul ultimei intrări citite sau "
            "„mea”, implicit: după ultima ta intrare), doar intrările noi adresate ție sau tuturor, întregi. "
            "Intrările mai vechi de 7 zile sunt în Echipa/Jurnal_arhiva/ (se spune câte).",
            {"n": {"type": "integer", "minimum": 1, "maximum": 50, "description": "Câte titluri (implicit 10)."},
             "intrare": {"type": "integer", "minimum": 1, "description": "Numărul intrării de citit întreagă."},
             "pentru": {"type": "string", "enum": list(dirijor.DESTINATARI),
                        "description": "Destinatarul: intrările noi pentru el și pentru toți (toti)."},
             "de_la": {"anyOf": [{"type": "integer", "minimum": 0}, {"type": "string", "enum": ["mea"]}],
                       "description": "Numărul ultimei intrări citite (`urmatorul_de_la` din răspunsul trecut), "
                                      "sau „mea” (după ultima intrare scrisă de tine)."}},
            idempotenta=True),
    {**unealta("jurnal_scrie", "Scrie în jurnal",
               "Adaugă un mesaj („tellhim”) la sfârșitul Echipa/Jurnal.md, sub lacătul jurnalului. Titlul îl pune "
               "unealta: ora Bucureștiului și identitatea ta canonică (octopus, codex, agy, claude-code, din client "
               "sau din `de`), în forma «## AAAA-LL-ZZ HH:MM — De → Către: subiect». Cel mult 8 rânduri, fără "
               "titluri în corp; detaliile în fișiere legate. Rapoartele lucrărilor nu intră aici.",
               {"catre": {"type": "string", "maxLength": 120,
                          "description": "octopus, codex, agy, claude-code, andrei sau toți (mai mulți, cu virgulă)."},
                "subiect": {"type": "string", "maxLength": 160},
                "text": {"type": "string", "maxLength": 4000, "description": "Corpul mesajului, cel mult 8 rânduri."},
                "de": {"type": "string", "enum": list(dirijor.IDENTITATI),
                       "description": "Cine scrie, dacă clientul nu se recunoaște singur."}},
               ("catre", "subiect", "text")),
     "annotations": {"title": "Scrie în jurnal", "readOnlyHint": False, "destructiveHint": False,
                     "idempotentHint": False, "openWorldHint": False}},
    unealta("porneste_coada", "Pornește coada",
            "Pornește coada (`dirijor.py porneste`, butonul panoului): pornirea automată și sarcinile care pot porni.",
            citire=False, idempotenta=True),
    unealta("opreste_coada", "Oprește coada",
            "Oprește coada (`dirijor.py opreste`, butonul panoului): nu mai pornește nimic; ce rulează se oprește.",
            citire=False, idempotenta=True),
    unealta("porneste_ciorna", "Pornește o ciornă",
            "Trece ciorna N din Echipa/Coada/ciorne/ în coadă (`dirijor.py ciorna N`); cu coada pornită, intră la rând.",
            {"sarcina": NR}, ("sarcina",), citire=False),
    unealta("confirma_agent", "Confirmă agentul unei lucrări",
            "Alege agentul unei sarcini cu Eligibili din «De decis», în coadă sau în ciorne. "
            "Vezi propunerea cu stare sau sarcina. Dacă e ciornă, o trece în coadă, unde așteaptă să-i vină rândul.",
            {"sarcina": NR, "agent": {"type": "string", "enum": list(dirijor.FURNIZORI)},
             "motiv": {"type": "string", "maxLength": dirijor.LIMITA_MOTIV}},
            ("sarcina", "agent"), citire=False),
    unealta("reia", "Reia",
            "Reia o sarcină care așteaptă o decizie de reluare (`dirijor.py reia N`).",
            {"sarcina": NR,
             "fara_commit": {"type": "boolean", "description": "Publică fără commit când sarcina așteaptă "
                             "această decizie (`--fara-commit`)."},
             "forteaza": {"type": "boolean", "description": "Reia după control, cu `--forteaza`."}},
            ("sarcina",), citire=False, distructiva=True),
    unealta("reia_dupa_control", "Reia după control",
            "Reia o sarcină oprită, care poate avea scrieri, după ce Andrei a controlat-o (`dirijor.py reia N "
            "--forteaza`).", {"sarcina": NR}, ("sarcina",), citire=False, distructiva=True),
    unealta("aproba", "Aprobă pragul",
            "Consemnează decizia lui Andrei pentru un prag care așteaptă aprobarea. Dirijorul o aplică automat.",
            {"sarcina": NR, "motiv": {"type": "string", "maxLength": dirijor.LIMITA_MOTIV}},
            ("sarcina", "motiv"), citire=False),
    unealta("inchide", "Închide cu motiv",
            "Închide fără rezultat din coadă o sarcină care așteaptă decizia (`dirijor.py inchide N --motiv …`).",
            {"sarcina": NR, "motiv": {"type": "string", "maxLength": dirijor.LIMITA_MOTIV}},
            ("sarcina", "motiv"), citire=False, distructiva=True),
    unealta("opreste_sarcina", "Oprește o lucrare",
            "Oprește doar lucrarea N care rulează acum (`dirijor.py opreste-lucrarea N`, butonul „Oprește” din panou): "
            "jobul ei și procesele agentului; restul cozii merge mai departe, iar agentul se eliberează. Lucrarea "
            "ajunge la „De decis” ca oprită de Andrei (cu „poate avea scrieri” dacă apucase să lucreze). Veghea și "
            "paza datelor nu se opresc așa.", {"sarcina": NR}, ("sarcina",), citire=False, distructiva=True),
    unealta("roteste_jurnalul", "Arhivează jurnalul",
            "Mută în Echipa/Jurnal_arhiva/ intrările din Jurnal.md mai vechi de 7 zile (`dirijor.py roteste-jurnalul`, "
            "butonul „Arhivează jurnalul acum” din panou). Implicit doar proba (`--proba`: ce ar muta, fără să scrie "
            "nimic); cu proba=false rotește. Refuză, cu motivul, dacă rulează o sarcină, dacă una e gata să "
            "pornească sau dacă Jurnal.md s-a schimbat în ultimele 2 minute.",
            {"proba": {"type": "boolean", "description": "Implicit true: doar arată ce ar muta."}}, citire=False),
    unealta("sarcina_noua", "Ciornă nouă",
            "Scrie o ciornă nouă, Echipa/Coada/ciorne/<numar>-<nume>.md, din antet și text, doar dacă dirijorul o "
            "poate citi ca sarcină; nu suprascrie nimic și nu o pornește (pentru asta: porneste_ciorna). Antetul "
            f"primește doar câmpurile: {', '.join(CAMPURI_ANTET)}. Dă Lucrător sau Eligibili. "
            "O ciornă cu Eligibili așteaptă alegerea prin confirma_agent.",
            {"numar": NR,
             "nume": {"type": "string", "pattern": NUME_CIORNA.pattern, "maxLength": 60,
                      "description": "Partea din numele fișierului, cu litere mici, cifre și cratime."},
             "antet": {"type": "object", "additionalProperties": SIR,
                       "description": "Câmpurile antetului, de pildă {\"Lucrător\": \"claude\", \"Efort\": \"high\"}."},
             "titlu": {"type": "string", "maxLength": 200, "description": "Fără „Sarcina N:”, se pune singur."},
             "text": {"type": "string", "maxLength": LIMITA_TEXT_CIORNA, "description": "Corpul sarcinii, Markdown."}},
            ("numar", "nume", "antet", "titlu", "text"), citire=False),
    unealta("preia_octopus", "Preia Octopus",
            "Mută la sesiunea ta lacătul lui Octopus (Coada/stare/octopus.lock), ținut de altă sesiune: doar una "
            "acționează odată. Numai cu acordul lui Andrei; cealaltă sesiune rămâne doar cu citirea.",
            citire=False),
]
DUPA_NUME = {u["name"]: u for u in UNELTE}
ACTIUNI = {"porneste_coada": "porneste", "opreste_coada": "opreste", "porneste_ciorna": "ciorna",
           "confirma_agent": "confirma_agent", "reia": "reia", "reia_dupa_control": "reia_forteaza", "inchide": "inchide", "aproba": "aproba",
           "opreste_sarcina": "opreste_lucrarea", "roteste_jurnalul": "roteste_jurnalul"}
CITIRI = UNELTE_CITIRE_NUME
UNELTE_CITIRE = [u for u in UNELTE if u["name"] in UNELTE_FARA_OCTOPUS]   # și jurnal_scrie (sarcina 318)
assert all(u["annotations"]["readOnlyHint"] == (u["name"] in CITIRI) for u in UNELTE)
TIPURI = {"string": str, "boolean": bool, "object": dict}


def verifica_argumente(schema, argumente):
    if not isinstance(argumente, dict):
        raise EroareUnealta("Argumentele trebuie să fie un obiect.")
    prop = schema["properties"]
    for cheie in argumente:
        if cheie not in prop:
            raise EroareUnealta(f"Argument necunoscut: {cheie}.")
    for cheie in schema["required"]:
        if cheie not in argumente:
            raise EroareUnealta(f"Lipsește argumentul {cheie}.")
    for cheie, valoare in argumente.items():
        tip = prop[cheie].get("type")
        if tip == "integer":
            if isinstance(valoare, bool) or not isinstance(valoare, int):
                raise EroareUnealta(f"{cheie} trebuie să fie un număr întreg.")
        elif tip in TIPURI and not isinstance(valoare, TIPURI[tip]):
            raise EroareUnealta(f"{cheie} are tipul greșit.")


class Cognito:
    """Uneltele, fără protocol (ca să se poată proba direct)."""

    def __init__(self, radacina, panou=None, *, doar_citire=None):
        """`panou`: în procesul panoului, chiar obiectul lui (același lacăt pentru acțiuni ca pagina).
        `doar_citire` (sarcina 160): doar uneltele care nu schimbă nimic; restul se refuză."""
        self.d = panou.d if panou is not None else dirijor.Dirijor(radacina)
        self.panou = panou if panou is not None else dirijor.Panou(self.d, "", 0)
        self.reimprospatare = threading.Lock()
        self.doar_citire = panou is None if doar_citire is None else doar_citire

    def unelte(self):
        return UNELTE_CITIRE if self.doar_citire else UNELTE

    def instructiuni(self):
        return INSTRUCTIUNI_CITIRE if self.doar_citire else INSTRUCTIUNI

    def permisa(self, nume):
        return not self.doar_citire or nume in UNELTE_FARA_OCTOPUS

    # --- citire ------------------------------------------------------------------------------
    def vechime_tablou(self):
        return self.d.vechime_tablou()

    def reimprospateaza(self, forteaza=False):
        """Rescrie tablou.json prin `dirijor.py stare` dacă e mai vechi de 30 s. Întoarce o notă la eșec."""
        vechime = self.vechime_tablou()
        if not forteaza and vechime is not None and vechime < VECHIME_MAXIMA:
            return getattr(self.panou, "nota_stare", None)
        with self.reimprospatare:
            vechime = self.vechime_tablou()
            if not forteaza and vechime is not None and vechime < VECHIME_MAXIMA:
                return getattr(self.panou, "nota_stare", None)
            try:
                r = dirijor.comanda(*self.d.cli, "stare", timeout=180, stdin=subprocess.DEVNULL)
            except (OSError, subprocess.SubprocessError) as e:
                return f"Tabloul nu s-a putut rescrie: {e}"
            if r.returncode:
                return "Tabloul nu s-a putut rescrie: " + ((r.stderr or r.stdout).strip()[-500:] or "fără mesaj")
            if dirijor.acces_pueue_refuzat(r.stderr):
                return r.stderr.strip()[:1200]
        return getattr(self.panou, "nota_stare", None)

    def stare(self):
        nota = getattr(self.panou, "nota_stare", None)
        date = self.panou.tablou()
        if not date:
            raise EroareUnealta("Nu există încă un tablou salvat. Cere-i lui Octopus sau lui Andrei să-l "
                                "actualizeze din panou sau cu `dirijor.py stare`.")
        date["ciorne"] = self.d.ciorne()
        if self.d.baza_atelier:
            date["statistici"] = self.d.baza_atelier.statistici()
        vechime = self.vechime_tablou()
        date["vechime_secunde"] = None if vechime is None else max(0, round(vechime))
        if not nota and vechime is not None and vechime >= VECHIME_MAXIMA:
            nota = "Tabloul salvat e vechi. Panoul sau dirijorul îl actualizează."
        if nota:
            date["nota"] = nota
            if dirijor.acces_pueue_refuzat(nota):
                date["coada"] = {**(date.get("coada") or {}), "verificata": False}
                date["de_decis"] = [d for d in date.get("de_decis", [])
                                    if d["fel"] not in ("tyto_scrie", "inchide_tyto", "tyto_neverificat")]
                tyto = next((x for x in nota.splitlines() if x.startswith("Nu pot verifica dacă Tyto")), None)
                if tyto:
                    date["de_decis"].append({"fel": "tyto_neverificat", "sarcina": None, "text": tyto})
        return date

    def fisier_sarcina(self, nr):
        if self.d.baza_atelier:
            rand = self.d.baza_atelier.sarcina(nr)
            if rand:
                if rand["eroare_antet"]:
                    raise EroareUnealta(rand["eroare_antet"])
                return "coada", [self.d.coada / rand["fisier"]]
            gasite = sorted((self.d.coada / "ciorne").glob(f"{nr}-*.md"))
            return ("ciorne", gasite) if gasite else (None, [])
        for loc, dosar in (("coada", self.d.coada), ("ciorne", self.d.coada / "ciorne")):
            gasite = sorted(dosar.glob(f"{nr}-*.md"))
            if gasite:
                return loc, gasite
        return None, []

    def citibila(self, cale, nr):
        """None dacă dirijorul poate citi fișierul ca sarcina `nr`, altfel motivul."""
        try:
            self.d.sarcina_din_fisier(nr, cale)
        except ValueError as e:
            return str(e)
        return None

    def sarcina(self, numar_):
        nr = numar(numar_)
        loc, gasite = self.fisier_sarcina(nr)
        if not gasite:
            raise EroareUnealta(f"Nu există sarcina {nr} în Echipa/Coada/ sau în ciorne.")
        if len(gasite) > 1:
            raise EroareUnealta(f"Sarcina {nr} are mai multe fișiere: {', '.join(f.name for f in gasite)}.")
        f = gasite[0]
        din_baza = self.d.baza_atelier and loc == "coada"
        if din_baza:
            date = self.d.baza_atelier.sarcina(nr)
            antet = [f"{k}: {v}" for k, v in dirijor.atelier_db.obiect(date["antet"], {}).items()]
            titlu = date["titlu"]
        else:
            antet, titlu = [], None
            with f.open(encoding="utf-8") as intrare:
                for linie in intrare:
                    if linie.lstrip().startswith("#"):
                        titlu = linie.lstrip("# ").strip()
                        break
                    if linie.strip():
                        antet.append(linie.rstrip())
        st = self.d.citeste_stare(nr) if loc == "coada" else {}
        stare = {}
        for cheie, valoare in st.items():
            if isinstance(valoare, (str, int, float, bool)) or valoare is None:
                stare[cheie] = ora(valoare) if cheie in CHEI_ORA else (
                    valoare[:500] if isinstance(valoare, str) else valoare)
        if st.get("atribuire"):
            stare["atribuire"] = {**st["atribuire"], "la": ora(st["atribuire"].get("la"))}
        incercari = st.get("incercari") or []
        if incercari:
            ultima = {k: (ora(v) if k in CHEI_ORA else v) for k, v in incercari[-1].items()
                      if isinstance(v, (str, int, float, bool)) or v is None}
            stare["incercari"] = {"numar": len(incercari), "ultima": ultima}
        try:
            rand = self.d.rand_pentru_andrei(nr, st) if st else None
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            rand = None
        motiv = asteapta = None
        avertismente = []
        try:
            lucrare = self.d.sarcina(nr) if din_baza else self.d.sarcina_din_fisier(nr, f)
            avertismente = self.d.verifica_antet(lucrare)
            asteapta = self.d.asteapta_productia(lucrare) if st.get("faza") != "publicat" else None
        except ValueError as e:
            motiv = str(e)
        decizii = [x for x in self.panou.tablou().get("de_decis") or [] if x.get("sarcina") == nr]
        raport = self.raport(nr)
        return {"sarcina": nr, "fisier": self.d.cale_echipa(f), "loc": loc, "titlu": titlu,
                "antet": antet, "citibila": motiv is None, **({"de_ce_nu": motiv} if motiv else {}),
                "stare": stare or None, "pentru_andrei": rand, "de_decis": decizii,
                **({"raport": raport} if raport else {}),
                **({"asteapta": asteapta} if asteapta else {}),
                **({"avertismente": avertismente} if avertismente else {})}

    def raport(self, nr):
        """Sarcina 318: raportul lucrării, din Rapoarte.jsonl (ultimul rând al ei) și din raport.md."""
        rand = next((r for r in reversed(self.d.rapoarte()) if r["sarcina"] == nr and r.get("fel") != "capitol"), None)
        cale = self.d.cale_raport(nr)
        text = self.d.baza_atelier.text_raport(nr) if self.d.baza_atelier else None
        if rand is None and text is None and not cale.is_file():
            return None
        raport = {k: rand.get(k) for k in ("ora", "agent", "model", "pentru_andrei", "cale")} if rand else {}
        try:
            if text is None:
                text = cale.read_text(encoding="utf-8", errors="replace")
            raport["text"] = text[:LIMITA_INTRARE]
            raport.setdefault("cale", self.d.cale_echipa(cale))
            if len(text) > LIMITA_INTRARE:
                raport["trunchiat"] = True
        except OSError:
            pass
        return raport

    def intrari_jurnal(self):
        """[(id, intrare)]: identificatorul stabil, care nu se schimbă la rotire (sarcina 336)."""
        try:
            return self.d.intrari_numerotate()
        except OSError as e:
            raise EroareUnealta(f"Jurnalul nu se poate citi: {e}") from None

    def jurnal_pentru(self, pentru, de_la=None):
        try:
            r = self.d.jurnal_pentru(pentru, de_la)
        except OSError as e:
            raise EroareUnealta(f"Jurnalul nu se poate citi: {e}") from None
        except ValueError as e:
            raise EroareUnealta(str(e)) from None
        for x in r["intrari"]:
            if len(x["text"]) > LIMITA_INTRARE:
                x["text"], x["trunchiata"] = x["text"][:LIMITA_INTRARE], True
        return r

    def jurnal_scrie(self, argumente, context):
        """Sarcina 318: identitatea vine din legătură (puntea lui Octopus, numele clientului) sau din `de`."""
        context = context or {}
        din_client = "octopus" if context.get("octopus") else dirijor.identitate(context.get("client") or "")
        din_client = din_client if din_client in dirijor.IDENTITATI else None
        if din_client == "octopus" and not context.get("octopus"):
            din_client = None                        # „octopus” vine doar din puntea lui
        de = argumente.get("de")
        if de == "octopus" and not context.get("octopus"):
            raise EroareUnealta("Identitatea octopus vine doar din legătura lui Octopus. Nu am scris nimic.")
        if din_client and de and de != din_client:
            raise EroareUnealta(f"Clientul e {din_client}, nu {de}. Nu am scris nimic.")
        de = din_client or de
        if not de:
            raise EroareUnealta("Nu știu cine scrie: dă `de` (codex, agy sau claude-code). Nu am scris nimic.")
        if de == "octopus":
            # Sarcina 336: ca octopus scrie doar sesiunea care ține lacătul lui (îl ia dacă e liber), nu alta.
            sesiune = str(context.get("sesiune") or "fara-sesiune")[:80]
            client = str(context["client"])[:80] if context.get("client") else None
            ok, date = self.d.ia_octopus(sesiune, client)
            if not ok:
                cine = f"{date['client']}, " if date.get("client") else ""
                raise EroareUnealta(f"Altă sesiune Octopus e activă ({cine}din {dirijor.ora_scurta(date['de_la'])}): "
                                    "doar ea scrie în jurnal ca octopus; preia cu `preia_octopus` (cu acordul lui "
                                    "Andrei). Nu am scris nimic.")
        try:
            r = self.d.scrie_mesaj(de, argumente["catre"], argumente["subiect"], argumente["text"])
        except ValueError as e:
            raise EroareUnealta(str(e)) from None
        return {"ok": True, **r}

    def octopus(self, nume, context):
        """Sarcina 318: o singură sesiune Octopus acționează. Prima acțiune ia lacătul; o altă sesiune primește
        doar citirea, până la `preia_octopus` sau până expiră lacătul (30 de minute fără nicio acțiune)."""
        if not context or not context.get("octopus"):
            return None
        sesiune = str(context.get("sesiune") or "fara-sesiune")[:80]
        client = (str(context["client"])[:80] if context.get("client") else None)
        if nume in UNELTE_FARA_OCTOPUS:
            self.d.ia_octopus(sesiune, client, doar_daca_e_al_ei=True)
            return None
        ok, date = self.d.ia_octopus(sesiune, client, preia=nume == "preia_octopus")
        if not ok:
            client = f" ({date['client']})" if date.get("client") else ""
            raise EroareUnealta(f"Altă sesiune Octopus{client} e activă din {dirijor.ora_scurta(date['de_la'])}; "
                                "preia cu `preia_octopus` (cu acordul lui Andrei). Până atunci ai doar citirea. "
                                "Nu am făcut nimic.")
        if nume == "preia_octopus":
            vechi = date.get("preluat_de_la")
            return {"ok": True, "text": "Lacătul lui Octopus e acum al acestei sesiuni"
                    + (f" (l-a avut {vechi.get('client') or vechi.get('sesiune')})." if vechi else ".")}
        return None

    def jurnal(self, n=10, intrare=None):
        intrari = self.intrari_jurnal()
        if intrare is not None:
            gasita = next((x for n, x in intrari if n == intrare), None)
            if gasita is None:
                ids = [n for n, _ in intrari]
                interval = f" (aici sunt {min(ids)}–{max(ids)})" if ids else ""
                raise EroareUnealta(f"Nu există intrarea {intrare} în Jurnal.md{interval}; una mai veche poate fi "
                                    "în Echipa/Jurnal_arhiva/.")
            text = dirijor.text_afisat(gasita)
            return {"intrare": intrare, "din": len(intrari), "text": text[:LIMITA_INTRARE],
                    **({"trunchiata": True} if len(text) > LIMITA_INTRARE else {})}
        if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= 50:
            raise EroareUnealta("n trebuie să fie între 1 și 50.")
        inceput = max(0, len(intrari) - n)
        # Sarcina 154: intrările mai vechi de 7 zile sunt în arhivele lunare; aici doar câte sunt și unde.
        try:
            in_arhiva, fisiere = self.d.arhiva_jurnalului()
            lunare = "un fișier lunar" if fisiere == 1 else f"{fisiere} fișiere lunare"
            arhiva = (f"{dirijor.cate_intrari(in_arhiva)} mai vechi în Echipa/Jurnal_arhiva/ ({lunare}, AAAA-LL.md)"
                      if fisiere else "Nicio intrare arhivată încă (Echipa/Jurnal_arhiva/).")
        except OSError as e:
            arhiva = f"Arhiva jurnalului nu se poate citi: {e}"
        return {"din": len(intrari), "intrari": [{"intrare": n, "titlu": dirijor.text_afisat(x).split("\n", 1)[0][3:].strip()}
                                                 for n, x in intrari[inceput:]], "arhiva": arhiva}

    # --- acțiuni -----------------------------------------------------------------------------
    def actiune(self, nume, argumente):
        cerere = {"actiune": ACTIUNI[nume]}
        if nume == "reia":
            forteaza = argumente.get("forteaza", False)
            if argumente.get("fara_commit"):
                cerere.update(actiune="fara_commit", forteaza=forteaza)
            elif forteaza:
                cerere["actiune"] = "reia_forteaza"
        if "sarcina" in argumente:
            cerere["sarcina"] = numar(argumente["sarcina"])
        if "motiv" in argumente:
            cerere["motiv"] = argumente["motiv"]
        if nume == "confirma_agent":
            cerere["agent"] = argumente["agent"]
        if nume == "roteste_jurnalul":
            cerere["proba"] = argumente.get("proba", True)
        if nume in ("reia", "reia_dupa_control", "inchide", "aproba"):
            self.reimprospateaza()           # decizia se caută în tablou.json, ca la panou: să fie la zi
        try:
            ok, text = self.panou.actioneaza(cerere)
        except (ValueError, BlockingIOError) as e:
            raise EroareUnealta(str(e)) from None
        if not ok:
            raise EroareUnealta(text)
        return {"ok": True, "text": text}

    def sarcina_noua(self, numar_, nume, antet, titlu, text):
        nr = numar(numar_)
        if not isinstance(nume, str) or len(nume) > 60 or not NUME_CIORNA.fullmatch(nume):
            raise EroareUnealta("Numele are doar litere mici, cifre și cratime (cel mult 60), de pildă mcp-cognito.")
        linii = []
        for camp, valoare in antet.items():
            if camp not in CAMPURI_ANTET:
                raise EroareUnealta(f"Câmp de antet necunoscut: {camp}. Sunt permise: {', '.join(CAMPURI_ANTET)}.")
            if not isinstance(valoare, str) or not valoare.strip() or len(valoare) > 300 \
                    or any(ord(c) < 32 for c in valoare):
                raise EroareUnealta(f"Valoarea câmpului {camp} trebuie să fie un singur rând, nevid.")
            linii.append(f"{camp}: {valoare.strip()}")
        if "Lucrător" not in antet and "Eligibili" not in antet:
            raise EroareUnealta("Antetul cere câmpul Lucrător sau Eligibili.")
        if "Dosar" in antet:
            dosar = Path(antet["Dosar"].strip()).expanduser()
            if not dosar.is_absolute():
                dosar = self.d.radacina / dosar
            if dosar.resolve() != self.d.radacina.resolve():
                raise EroareUnealta(f"Dosar: se acceptă doar dosarul Cognito ({self.d.radacina}) sau câmpul lipsă; "
                                    f"„{antet['Dosar'].strip()}” nu e el. Nu am scris nimic.")
        for dep in re.split(r"[,\s]+", antet.get("Depinde de", "").strip()):
            if dep and not dirijor.NUMAR.fullmatch(dep):
                raise EroareUnealta(f"Depinde de: „{dep}” nu e un număr de sarcină.")
        titlu = " ".join(titlu.split())
        if not titlu or len(titlu) > 200:
            raise EroareUnealta("Titlul e un singur rând, nevid, de cel mult 200 de caractere.")
        if not text.strip() or len(text) > LIMITA_TEXT_CIORNA:
            raise EroareUnealta(f"Textul e nevid și are cel mult {LIMITA_TEXT_CIORNA} de caractere.")

        ciorne = self.d.coada / "ciorne"
        if self.fisier_sarcina(nr)[1] or (self.d.stari / nr).exists():
            raise EroareUnealta(f"Numărul {nr} e deja folosit (în coadă, în ciorne sau în stare/); alege altul.")
        continut = "\n".join(linii) + f"\n\n# Sarcina {nr}: {titlu}\n\n{text.strip()}\n"
        with tempfile.TemporaryDirectory(prefix="cognito-mcp-") as tmp:
            proba = Path(tmp) / f"{nr}-{nume}.md"
            proba.write_text(continut, encoding="utf-8")
            motiv = self.citibila(proba, nr)
        if motiv:
            raise EroareUnealta(f"Dirijorul n-ar putea citi ciorna ca sarcină: {motiv} Nu am scris nimic.")

        tinta = ciorne / f"{nr}-{nume}.md"
        # Sarcina 66: de la rădăcină în jos, fiecare dosar se deschide fără a urma legături simbolice, iar
        # scrierea, publicarea și curățarea se fac față de descriptorul dosarului ciorne/, nu pe drum: dosarul
        # nu poate fi redirecționat între verificare și scriere.
        fd = self.dosar_ciorne()
        temporar = f".{nr}-{nume}.{uuid4().hex}.tmp"
        try:
            try:
                ft = os.open(temporar, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644, dir_fd=fd)
                with os.fdopen(ft, "w", encoding="utf-8") as f:
                    f.write(continut)
                    f.flush()
                    os.fsync(f.fileno())
                # eșuează dacă ținta există: nicio suprascriere, nici la cursă
                os.link(temporar, tinta.name, src_dir_fd=fd, dst_dir_fd=fd, follow_symlinks=False)
            except FileExistsError:
                raise EroareUnealta(f"Există deja {tinta.name}; nu suprascriu.") from None
            finally:
                try:
                    os.unlink(temporar, dir_fd=fd)
                except FileNotFoundError:
                    pass
        finally:
            os.close(fd)
        actiune = "porneste_ciorna"
        if "Eligibili" in antet:
            actiune = "confirma_agent"
            self.reimprospateaza(forteaza=True)
        return {"ok": True, "ciorna": self.d.cale_echipa(tinta),
                "text": f"Ciorna {nr} e scrisă și nepornită; o pornește {actiune} sau butonul din panou."}

    def dosar_ciorne(self):
        """Descriptorul dosarului Echipa/Coada/ciorne/ (creat, dacă lipsește), deschis componentă cu componentă
        de la rădăcina Cognito, fără a urma vreo legătură simbolică."""
        try:
            parti = self.d.coada.relative_to(self.d.echipa.parent).parts + ("ciorne",)
        except ValueError:
            raise EroareUnealta("Coada nu e în dosarul Cognito; nu scriu.") from None
        fd = os.open(self.d.echipa.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            for i, parte in enumerate(parti):
                fanioane = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
                try:
                    nou = os.open(parte, fanioane, dir_fd=fd)
                except FileNotFoundError:
                    if i != len(parti) - 1:
                        raise
                    try:
                        os.mkdir(parte, 0o700, dir_fd=fd)
                    except FileExistsError:
                        pass
                    nou = os.open(parte, fanioane, dir_fd=fd)
                os.close(fd)
                fd = nou
        except OSError as e:
            os.close(fd)
            raise EroareUnealta(f"{'/'.join(parti)}/ nu e un dosar obișnuit (legătură simbolică sau lipsă: "
                                f"{e.strerror or e}); nu scriu.") from None
        return fd

    def apeleaza(self, nume, argumente, context=None):
        if not self.permisa(nume):
            # Sarcina 160: refuzul e și aici, nu doar în lista oferită (un client poate chema orice nume).
            raise EroareUnealta(f"Unealta {nume} schimbă starea cozii, iar legătura asta e doar pentru citire: "
                                "pornirile, opririle și reluările le face doar Octopus (regula „Pornirile”). "
                                "Nu am făcut nimic.")
        preluare = self.octopus(nume, context)
        if preluare is not None:
            return preluare
        if nume == "preia_octopus":
            raise EroareUnealta("preia_octopus e doar pentru legătura lui Octopus. Nu am făcut nimic.")
        if nume == "jurnal_scrie":
            return self.jurnal_scrie(argumente, context)
        if nume == "stare":
            return self.stare()
        if nume == "sarcina":
            return self.sarcina(argumente["numar"])
        if nume == "jurnal":
            if "pentru" in argumente:
                if "n" in argumente or "intrare" in argumente:
                    raise EroareUnealta("pentru/de_la nu merg împreună cu n sau intrare.")
                return self.jurnal_pentru(argumente["pentru"], argumente.get("de_la"))
            if "de_la" in argumente:
                raise EroareUnealta("de_la merge doar cu pentru.")
            return self.jurnal(argumente.get("n", 10), argumente.get("intrare"))
        if nume == "sarcina_noua":
            return self.sarcina_noua(argumente["numar"], argumente["nume"], argumente["antet"],
                                     argumente["titlu"], argumente["text"])
        return self.actiune(nume, argumente)


class Server:
    """Protocolul MCP prin stdio: initialize, ping, tools/list, tools/call. Răspunsurile pleacă printr-o copie a
    ieșirii standard; descriptorii 0 și 1 ai procesului se mută pe /dev/null și pe stderr, ca nimic din dirijor
    (print-uri, procese copil) să nu citească mesajele clientului sau să strice ieșirea."""

    def __init__(self, cognito, intrare, iesire):
        self.c = cognito
        self.intrare = intrare
        self.iesire = iesire
        self.scriere = threading.Lock()
        self.client = None                          # clientInfo.name de la initialize (identitatea, sarcina 318)

    def trimite(self, mesaj):
        try:
            date = (json.dumps(mesaj, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
                    + "\n").encode("utf-8")
        except UnicodeEncodeError:                  # surogat izolat într-un rezultat: escapat, tot JSON valid
            date = (json.dumps(mesaj, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
                    + "\n").encode("ascii")
        with self.scriere:
            self.iesire.write(date)
            self.iesire.flush()

    @staticmethod
    def eroare(id_, cod, mesaj):
        return {"jsonrpc": "2.0", "id": id_, "error": {"code": cod, "message": mesaj}}

    def apel_unealta(self, params, context=None):
        nume = params.get("name")
        unealta_ = DUPA_NUME.get(nume) if isinstance(nume, str) else None
        if unealta_ is None:
            return None
        argumente = params.get("arguments")
        argumente = {} if argumente is None else argumente   # sarcina 118: [], "", 0, false sunt tipuri greșite
        try:
            if context is None:
                context = {"client": self.client, "octopus": False}
            if not self.c.permisa(nume):
                self.c.apeleaza(nume, argumente, context)   # refuzul (sarcina 160), înaintea oricărei verificări
            verifica_argumente(unealta_["inputSchema"], argumente)
            rezultat = self.c.apeleaza(nume, argumente, context)
        except EroareUnealta as e:
            return {"content": [{"type": "text", "text": str(e)}], "isError": True}
        except Exception as e:                      # serverul rămâne pornit; clientul vede eroarea
            return {"content": [{"type": "text", "text": f"Eroare neașteptată: {type(e).__name__}: {e}"}],
                    "isError": True}
        text = rezultat if isinstance(rezultat, str) else json.dumps(rezultat, ensure_ascii=False, indent=1)
        return {"content": [{"type": "text", "text": text}], "isError": False}

    def raspuns(self, mesaj):
        """Răspunsul la un mesaj (None pentru notificări)."""
        if not isinstance(mesaj, dict) or mesaj.get("jsonrpc") != "2.0" or not isinstance(mesaj.get("method"), str):
            if isinstance(mesaj, dict) and "method" not in mesaj and ("result" in mesaj or "error" in mesaj):
                return None                         # răspuns al clientului la ceva ce n-am cerut: ignorat
            id_ = mesaj.get("id") if isinstance(mesaj, dict) else None
            return self.eroare(id_ if id_valid(id_) else None, -32600, "Cerere nevalidă.")
        if "id" not in mesaj:
            return None                             # notificare (initialized, cancelled…)
        id_, metoda, params = mesaj["id"], mesaj["method"], mesaj.get("params")
        params = {} if params is None else params
        if not id_valid(id_):
            return self.eroare(None, -32600, "id trebuie să fie șir, număr sau null.")
        if not isinstance(params, dict):
            return self.eroare(id_, -32602, "params trebuie să fie un obiect.")
        if metoda == "initialize":
            info = params.get("clientInfo")
            if isinstance(info, dict) and isinstance(info.get("name"), str):
                self.client = info["name"][:100]
            cerut = params.get("protocolVersion")
            rezultat = {"protocolVersion": cerut if cerut in VERSIUNI else VERSIUNI[0],
                        "capabilities": {"tools": {"listChanged": False}},
                        "serverInfo": SERVER_INFO, "instructions": self.c.instructiuni()}
        elif metoda == "ping":
            rezultat = {}
        elif metoda == "tools/list":
            rezultat = {"tools": self.c.unelte()}
        elif metoda == "tools/call":
            rezultat = self.apel_unealta(params)
            if rezultat is None:
                return self.eroare(id_, -32602, f"Unealtă necunoscută: {str(params.get('name'))[:100]!r}.")
        else:
            return self.eroare(id_, -32601, f"Metodă necunoscută: {metoda}.")
        return {"jsonrpc": "2.0", "id": id_, "result": rezultat}

    def raspuns_sigur(self, mesaj):
        """Ca raspuns, dar orice excepție devine eroare JSON-RPC: un mesaj nu poate opri serverul."""
        try:
            return self.raspuns(mesaj)
        except Exception as e:
            id_ = mesaj.get("id") if isinstance(mesaj, dict) else None
            return self.eroare(id_ if id_valid(id_) and problema_json(id_) is None else None, -32603,
                               f"Eroare internă: {type(e).__name__}.")

    def trateaza(self, mesaj):
        if isinstance(mesaj, list):                 # lot JSON-RPC (2025-03-26)
            raspunsuri = [r for r in map(self.raspuns_sigur, mesaj) if r is not None] if mesaj else \
                [self.eroare(None, -32600, "Lot gol.")]
            if raspunsuri:
                self.trimite(raspunsuri)
            return
        r = self.raspuns_sigur(mesaj)
        if r is not None:
            self.trimite(r)

    def apel_in_fir(self, mesaj):
        try:
            self.trateaza(mesaj)
        finally:
            self.locuri.release()

    def ruleaza(self):
        fire = []
        self.locuri = threading.BoundedSemaphore(LIMITA_APELURI)
        for linie in linii_limitate(self.intrare):
            if linie is not None and not linie.strip():
                continue
            mesaj, eroare = decodeaza(linie)
            if eroare:
                self.trimite(eroare)
                continue
            # Apelurile de unelte (o acțiune poate dura minute) rulează separat; restul, pe loc.
            if isinstance(mesaj, dict) and mesaj.get("method") == "tools/call":
                if not self.locuri.acquire(blocking=False):     # sarcina 118: fire limitate
                    id_ = mesaj.get("id")
                    if "id" in mesaj:
                        self.trimite(self.eroare(id_ if id_valid(id_) else None, -32000,
                                                 f"Prea multe apeluri deodată ({LIMITA_APELURI}); "
                                                 "încearcă după ce se termină unul."))
                    continue
                fir = threading.Thread(target=self.apel_in_fir, args=(mesaj,))
                fir.start()
                fire.append(fir)
                fire = [f for f in fire if f.is_alive()]
            else:
                self.trateaza(mesaj)
        for fir in fire:                            # clientul a plecat: acțiunile începute se termină
            fir.join()


# --- Puntea pentru Claude Desktop (sarcina 60), partea panoului -----------------------------------
def scrie_privat(cale, continut):
    """Scriere atomică, cu drepturi 0600 de la creare."""
    temporar = cale.with_name(f".{cale.name}.{uuid4().hex}.tmp")
    fd = os.open(temporar, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(continut)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temporar, cale)
    except BaseException:
        temporar.unlink(missing_ok=True)
        raise


def dosar_punte_implicit():
    """Sarcina 69: COGNITO_PUNTE și HOME se citesc acum, nu la importul modulului (o probă care le schimbă după
    import nu mai ajunge în ~/.cognito/ real)."""
    return Path(dosar_configurat(DOSAR_PUNTE))


def dosar_punte(dosar=None):
    """Folderul punții, creat cu 0700; refuză un link simbolic sau un folder al altui utilizator."""
    dosar = Path(dosar).expanduser() if dosar else dosar_punte_implicit()
    dosar.mkdir(mode=0o700, parents=True, exist_ok=True)
    st = os.lstat(dosar)
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid():
        raise OSError(f"{dosar} nu e un folder al tău; puntea nu se instalează.")
    if stat.S_IMODE(st.st_mode) != 0o700:
        os.chmod(dosar, 0o700)
    return dosar


def citeste_privat(cale, limita=16 * 1024 * 1024):
    """Sarcina 118: conținutul lui `cale` dacă e un fișier obișnuit al tău, cu o singură legătură fizică și 0600;
    altfel None. Nu urmează legături simbolice și nu se blochează pe un FIFO."""
    try:
        fd = os.open(cale, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    try:
        st = os.fstat(fd)
        if (not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_nlink != 1
                or stat.S_IMODE(st.st_mode) != 0o600 or st.st_size > limita):
            return None
        bucati = []
        while True:
            bucata = os.read(fd, 1024 * 1024)
            if not bucata:
                return b"".join(bucati)
            bucati.append(bucata)
    except OSError:
        return None
    finally:
        os.close(fd)


def instaleaza_punte(dosar=None, cod=None):
    """Pune (sau aduce la zi) copia punții, lista uneltelor și codul de acces; întoarce folderul. Un fișier care nu
    e al tău, 0600, cu o singură legătură (legătură simbolică, FIFO, drepturi slăbite) se rescrie atomic. Cu `cod`,
    acesta e scris ca nou cod de acces; fără, codul bun de pe disc rămâne."""
    dosar = dosar_punte(dosar)
    for nume, continut in (
            ("punte_mcp.py", PUNTE.read_bytes()),
            ("unelte.json", json.dumps({"versiuni": list(VERSIUNI), "serverInfo": SERVER_INFO,
                                        "instructions": INSTRUCTIUNI, "tools": UNELTE},
                                       ensure_ascii=False, indent=1).encode("utf-8"))):
        if citeste_privat(dosar / nume) != continut:
            scrie_privat(dosar / nume, continut)
    if cod is None:
        try:
            cod = (citeste_privat(dosar / "cod", 4096) or b"").decode("utf-8").strip()
        except ValueError:                          # UTF-8 stricat: cod nou
            cod = ""
        if len(cod) >= 32:
            return dosar
        cod = secrets.token_urlsafe(32)
    scrie_privat(dosar / "cod", (cod + "\n").encode())
    return dosar


class CererePunte(socketserver.StreamRequestHandler):
    """O cerere pe conexiune: {"cod", "unealta", "argumente"} pe un rând; răspunsul {"rezultat"} sau {"eroare"}."""

    def handle(self):
        self.connection.settimeout(TIMP_CERERE_PUNTE)
        try:
            linie = self.rfile.readline(LIMITA_CERERE_PUNTE + 1)
        except OSError:
            return
        if not linie:                              # proba de ascultare închide fără să trimită o cerere
            return
        self.connection.settimeout(None)
        try:
            raspuns = self.server.raspunde(linie)
        except Exception as e:                      # o cerere stricată nu oprește firul cu o excepție nefinisată
            raspuns = {"eroare": f"Eroare internă: {type(e).__name__}."}
        try:
            text = json.dumps(raspuns, ensure_ascii=True, allow_nan=False)
        except ValueError:                          # sarcina 118: un rezultat cu NaN nu iese ca JSON nevalid
            text = json.dumps({"eroare": "Rezultat cu număr nefinit."})
        self.wfile.write((text + "\n").encode("ascii"))
        if len(linie) > LIMITA_CERERE_PUNTE:
            self.scurge()

    def scurge(self):
        """Sarcina 69: după răspunsul la o cerere prea mare, restul ei se citește și se aruncă (cel mult 16 MB, cu
        limita de timp a cererii). Altfel clientul primește EPIPE la scriere, iar pe Linux și ECONNRESET după
        răspuns (socket Unix închis cu date necitite), deci „legătura s-a rupt” în loc de „Cerere prea mare”."""
        try:
            self.wfile.flush()
            self.connection.shutdown(socket.SHUT_WR)
            self.connection.settimeout(TIMP_CERERE_PUNTE)
            citit = 0
            while citit < SCURGERE_CERERE_PUNTE:
                bucata = self.rfile.read1(65536)
                if not bucata:
                    break
                citit += len(bucata)
        except OSError:
            pass


class ServerPunte(socketserver.ThreadingUnixStreamServer):
    """Sarcina 118: codul de acces stă în memorie (cel scris de porneste_punte la pornire), nu se recitește de pe
    disc; conexiunile simultane sunt cel mult LIMITA_CONEXIUNI_PUNTE, peste ea refuz pe loc."""
    daemon_threads = True

    def __init__(self, cale, cognito, cod, leaga=True):
        self.mcp = Server(cognito, None, None)
        self.cod = cod
        self.locuri = threading.BoundedSemaphore(LIMITA_CONEXIUNI_PUNTE)
        super().__init__(str(cale), CererePunte, bind_and_activate=leaga)

    def process_request(self, request, client_address):
        if not self.locuri.acquire(blocking=False):
            try:
                request.settimeout(1)
                request.sendall(b'{"eroare": "Prea multe cereri deodat\\u0103."}\n')
            except OSError:
                pass
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.locuri.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.locuri.release()

    def raspunde(self, linie):
        if len(linie) > LIMITA_CERERE_PUNTE:
            return {"eroare": "Cerere prea mare."}
        try:
            cerere = json_strict(linie.decode("utf-8"))      # sarcina 118: UTF-8 stricat se refuză
        except (ValueError, RecursionError):
            cerere = {}
        if not isinstance(cerere, dict):
            cerere = {}
        if problema_json(cerere):
            return {"eroare": "Cerere nevalidă."}
        cod = self.cod if isinstance(self.cod, str) and len(self.cod) >= 32 else ""
        trimis = cerere.get("cod")
        if not cod or not isinstance(trimis, str) or not hmac.compare_digest(trimis.encode(), cod.encode()):
            return {"eroare": "Cod lipsă sau greșit."}
        nume, argumente = cerere.get("unealta"), cerere.get("argumente")
        if isinstance(cerere.get("sesiune"), str):
            context = {"sesiune": cerere["sesiune"][:80], "octopus": cerere.get("octopus") is True,
                       "client": cerere["client"][:100] if isinstance(cerere.get("client"), str) else None}
        else:
            # O punte de dinainte de 318 (fără sesiune) filtrează singură citirea: ce ajunge aici e al lui Octopus.
            context = {"sesiune": "punte-veche", "octopus": True, "client": None}
        rezultat = self.mcp.apel_unealta({"name": nume, "arguments": {} if argumente is None else argumente}, context)
        if rezultat is None:
            return {"eroare": f"Unealtă necunoscută: {nume!r}."}
        return {"rezultat": rezultat}


def porneste_punte(panou, dosar=None, inlocuieste=False):
    """În procesul panoului: instalează puntea și ascultă pe socketul ei, într-un fir separat. Întoarce o funcție
    de oprire (închide serverul și șterge socketul, dacă e tot al lui). Un socket rămas de la un panou oprit se
    șterge; unul la care răspunde alt proces se lasă în pace (OSError), afară de `inlocuieste`: panoul care ține
    panou.lock e singurul legitim, deci orice socket găsit acolo e străin și se înlocuiește (sarcina 118).
    Sarcina 118: fiecare pornire scrie un cod de acces nou, ținut în memoria serverului; puntea îl recitește la
    fiecare apel, deci rămâne legată."""
    dosar = dosar_punte(dosar)
    cale = dosar / "mcp.sock"
    if cale.exists() or cale.is_symlink():
        if inlocuieste:
            cale.unlink()                   # sarcina 144: și legătura simbolică sau fișierul (nu ținta legăturii)
        elif not stat.S_ISSOCK(os.lstat(cale).st_mode):
            raise OSError(f"{cale} există și nu e un socket; nu-l ating.")
        else:
            proba = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            try:
                proba.settimeout(2)
                proba.connect(str(cale))
                raise OSError(f"Pe {cale} ascultă deja alt panou.")
            except (ConnectionRefusedError, FileNotFoundError):
                cale.unlink(missing_ok=True)
            finally:
                proba.close()
    # Sarcina 118: socketul se naște 0600 (umask 0177 la bind), nu doar după chmod. Panoul pornește puntea
    # înaintea firelor lui, deci umask-ul (al întregului proces) nu atinge alte scrieri.
    cod = secrets.token_urlsafe(32)
    umask = os.umask(0o177)
    try:
        server = ServerPunte(cale, Cognito(panou.d.radacina, panou), cod)
    finally:
        os.umask(umask)
    inod = os.lstat(cale).st_ino

    def inchide():
        server.server_close()
        try:
            if os.lstat(cale).st_ino == inod:
                cale.unlink()
        except OSError:
            pass

    try:
        os.chmod(cale, 0o600)
        # Publicăm codul numai după ce am obținut socketul; o pornire refuzată lasă codul activ citibil.
        instaleaza_punte(dosar, cod=cod)
        threading.Thread(target=server.serve_forever, daemon=True).start()
    except BaseException:
        inchide()
        raise

    def opreste():
        server.shutdown()
        inchide()

    return opreste


def serveste_stdio(cognito):
    intrare = os.fdopen(os.dup(0), "rb")
    iesire = os.fdopen(os.dup(1), "wb")
    nul = os.open(os.devnull, os.O_RDONLY)
    os.dup2(nul, 0)
    os.close(nul)
    os.dup2(2, 1)
    sys.stdout = sys.stderr
    Server(cognito, intrare, iesire).ruleaza()
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dosar", type=Path, default=dirijor.COGNITO)
    parser.add_argument("--doar-citire", action="store_true", help="opțiune păstrată pentru clienții existenți")
    a = parser.parse_args()
    radacina = a.dosar.expanduser().resolve()
    cognito = Cognito(radacina, doar_citire=True)
    if not radacina.is_dir() or not cognito.d.echipa.is_dir():
        parser.error(f"Nu găsesc Cognito sau Echipa: {radacina}, {cognito.d.echipa}.")
    return serveste_stdio(cognito)


if __name__ == "__main__":
    sys.exit(main())
