#!/usr/bin/env python3
"""Coadă Cognito peste Pueue. Starea locală păstrează încercările și publicarea."""
import argparse
import base64
from collections import Counter
from contextlib import ExitStack, closing, contextmanager, nullcontext
import csv
import ctypes
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
import difflib
import errno
import fcntl
import gzip
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import runpy
import secrets
import select
import shlex
import shutil
import signal
import socket
import stat
import struct
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
from typing import Optional
from uuid import uuid4
from zoneinfo import ZoneInfo

SCRIPT = Path(__file__).resolve()
VAR_COGNITO = "COGNITO_ROOT"
COGNITO_CONFIGURAT = os.environ.get(VAR_COGNITO)
COGNITO = Path(COGNITO_CONFIGURAT).expanduser().resolve() if COGNITO_CONFIGURAT else SCRIPT.parent.parent
# Sarcina 179: Echipa/ din atelier, dată de dirijor scripturilor din Sistem/ (pregateste.py) și agenților.
VAR_ECHIPA = "COGNITO_ECHIPA"
VAR_ATELIER_DB = "COGNITO_ATELIER_DB"
# Sarcina 179: marcajul pus în Cognito/Echipa veche la mutare; primul rând e calea Echipa/ din atelier.
MARCAJ_MUTARE = "MUTAT_IN_ATELIER.md"
# Sarcina 179: marcajul din rădăcina atelierului (lângă Echipa/), pus la mutare: dirijorul de acolo cere COGNITO_ROOT.
MARCAJ_ATELIER = "ATELIER_COGNITO.md"
# Un dirijor rămas lângă marcaj trebuie să dea mesajul de mutare chiar dacă modulele sunt deja în atelier.
if not os.path.lexists(SCRIPT.with_name(MARCAJ_MUTARE)):
    if __package__:
        from . import estimari, impartire
    else:
        import estimari
        import impartire

atelier_db = None

NUMAR = re.compile(r"[0-9]+[a-z]?")
LIMITA_CONT = re.compile(
    r"usage[ _-]limit|rate.limit(?:ed| exceeded)?|quota[ _-](?:has been )?exceeded|insufficient[ _-]quota|try again at|"
    r"hit your (?:[\w-]+ )?limit",
    re.I)
LIMITA = re.compile(LIMITA_CONT.pattern + r"|(?:HTTP |status(?: code)? )429\b", re.I)
# Sarcina 255: supraîncărcarea trecătoare a furnizorului (Codex, 12.12: „exceeded retry limit, last status: 429 Too
# Many Requests”, cu cota la 63%), nu limita contului. În coadă se aplică pauzele de reîncercare.
# Când textul spune și limita contului (LIMITA_CONT), încercarea așteaptă resetul cotei.
SUPRAINCARCARE = re.compile(r"\btoo[ _-]+many[ _-]+requests\b|\bretry[ _-]+limit\b|\bstatus(?: code)?:\s*429\b", re.I)
ERORI_TRECATOARE = re.compile(
    SUPRAINCARCARE.pattern + r"|\b(?:429|connection|ECONNRESET|timeout|socket hang up|fetch failed|"
    r"overloaded|server error|5xx)\b|\b(?:HTTP|status(?: code)?:?) +5[0-9]{2}\b", re.I)
ERORI_PERMANENTE = re.compile(
    r"no such file or directory|(?:file|directory) (?:not found|does not exist)|CLI lipsă|"
    r"fișierul .* lipsește|dosarul .* lipsește", re.I)
PAUZE_REINCERCARE = (5 * 60, 15 * 60)
TIMP_IMPLICIT = {"cod": 90, "verificare-cod": 60, "productie": 45, "verificare": 30,
                 "explicatii": 30, "import": 20, "raport": 30, "apis-local": 240}
CAMP_TIMP_MAXIM = "Timp maxim"
CAMP_DATE = "Date"
SUPRAINCARCARE_PAUZA = 5 * 60
SUPRAINCARCARE_MAX = 30 * 60
# Rezultatul lui `claude` la limita contului (11.12, 20:42): aceste câmpuri spun limita, oricare ar fi textul.
LIMITA_API = {"api_error_status": 429, "api_error_type": "rate_limit_error", "api_error": "usage_limit_reached"}
ORA = re.compile(r"(?:try again at|resets? (?:at )?)[ \t]*(\d{1,2}):(\d{2})\s*(am|pm)?\s*(utc|gmt)?\b", re.I)
COLOANE_VECHI = "data\tsarcina\tlucrator\tefort\ttokeni\tminute"
CAMPI_CONSUM = ("intrare_fara_cache", "cache", "iesire", "rationament")
COLOANE_V2 = "\t".join((COLOANE_VECHI, *CAMPI_CONSUM, "rezultat", "incercare"))
COLOANE_V3 = COLOANE_V2 + "\tapeluri\ttokeni_pe_apel"
COLOANE_V4 = COLOANE_V3 + "\tmodel"
# Sarcina 62: de câte ori a scris agentul claude `rtk bypass` / `rtk proxy` (RTK i-a ascuns ceva de care avea nevoie).
COLOANE_V5 = COLOANE_V4 + "\tocoliri_rtk"
# Sarcina 159: cât a așteptat rularea înainte să pornească (minute) și de ce; rândurile vechi se citesc completate.
COLOANE = COLOANE_V5 + "\tasteptare_min\tmotiv_asteptare"
COL_INCERCARE = COLOANE.split("\t").index("incercare")
RELUA = ("Continuă sarcina din această sesiune după expirarea limitei. "
         "Verifică rezultatele și importurile deja făcute înainte de orice scriere. "
         "Finalizează raportul cerut o singură dată.")
VERDICTE = "verdicte.json"
CHEIE = re.compile(r"A?B?C?D?E?")
IMAGINE = re.compile(r"!\[[^\]\n]*\]\(\s*(?:<([^>\n]+)>|([^\s)]+))")
PROMPT_VERIFICARE = """Ești verificatorul orb al grilelor din pachetul de mai jos. Ai în acest mesaj
tot textul pachetului; nu căuta, nu rula și nu edita fișiere. Răspunzi o singură dată, numai cu
JSON după schema dată; dirijorul scrie verdicte.json din răspunsul tău, așa că pașii din pachet
care spun să scrii în verdicte.json se îndeplinesc prin acest răspuns. Păstrează ID-urile exact.
"""
PROMPT_CHEI = """Etapa 1 — rezolvă fiecare grilă numai din sursă (pasul 1 din pachet). Pentru fiecare ID dai
cheia_din_sursa: literele corecte în ordine alfabetică, de exemplu AC, sau "" dacă sursa nu
susține nicio variantă. Propunerea producătorului nu îți este arătată în această etapă.
"""
PROMPT_COMPARA = """Etapa 2 — cheile tale din sursă sunt fixate mai jos și nu le mai schimbi. Compară-le cu
propunerea producătorului (pașii 2 și 3 din pachet). Pentru fiecare ID dai verdict (ok, corectura
sau respinsa), motiv, pagina (numărul tipărit) și variante_corectate: lista variantelor schimbate
la corectura, altfel null.
"""
PROMPT_CORECTIE = """Răspunsul anterior nu respectă schema. Erorile:
{erori}
Trimite din nou întregul răspuns JSON, corectat, pentru aceeași etapă. Nu adăuga alt text.
"""
IMAGINI_ATASATE = "Scanurile citate în pachet sunt atașate acestui mesaj, în ordine: {nume}.\n"
IMAGINI_AGY = ("Scanurile citate în pachet sunt fișiere în directorul curent: {nume}. Citește-le pe toate "
               "într-un singur pas, cu citiri în paralel, și nu deschide alte fișiere.\n")
# agy nu poate atașa imagini în -p: citește doar PNG-urile; scrierea, comenzile și rețeaua sunt refuzate.
SETARI_AGY = json.dumps({"permissions": {"deny": ["command(*)", "write_file(**)", "read_url(*)"]}})
VERIFICATORI = {"agy": "Gemini Neon", "claude": "Claude Opus", "codex": "GPT (Codex)"}
LITERE = ["A", "B", "C", "D", "E"]
# Semnalele de format, pagină (și orice categorie necunoscută) opresc promovarea; cele de justificare
# sunt indicii pe care verificatorul le cântărește. Semnalul OCR apare doar când scanul paginii e în
# pachet (verificatorul rezolvă din scan): nu oprește promovarea, dar grila intră la „de sondat pe scan”.
SEMNALE_INDICII = ("justificare", "OCR")
# API-urile (Claude, OpenAI) cer chei de schemă de forma ^[a-zA-Z0-9_.-]{1,64}$; ID-urile vechi au „:”.
CHEIE_SIGURA = re.compile(r"[A-Za-z0-9_.-]{1,64}")
UNELTE_CLAUDE = ("Bash", "Read", "Edit", "Write", "Glob", "Grep")
# Sarcina 49: singurele unelte pe care sesiunea le primește (--tools; --allowedTools doar le scutește de întrebări).
# Copiile de lucru se fac cu EnterWorktree/ExitWorktree, încărcate prin ToolSearch (39, 44, 46, 46b, 47, 47b).
# Restul (Agent, Workflow, ScheduleWakeup, Skill, lista de skills și de agenți) costa ~17 k tokeni la fiecare apel.
UNELTE_SESIUNE = UNELTE_CLAUDE + ("EnterWorktree", "ExitWorktree", "ToolSearch")
# Memoria automată (instrucțiunile și indexul ei) nu intră în sesiunile din coadă: comunicarea e în Echipa/.
FARA_MEMORIE = {"autoMemoryEnabled": False}

# Unde scrie o sarcină de cod, pe lângă folderul de deasupra lui Cognito (Tyto-nou, worktree-urile):
# copiile de test din /tmp, pachetele Node și construcțiile Tyto, cache-ul npm, $TMPDIR (electron-packager).
SCRIERI_COD = tuple(dict.fromkeys(str(Path(x).expanduser()) for x in (
    "/tmp", "/private/tmp", "~/.tyto-build", "~/.tyto-nou-build", "~/.npm",
    os.environ.get("TMPDIR") or "/tmp")))
NODE_LOCAL = Path("~/.local/node/bin").expanduser()
# Sarcina 62: evidența RTK a sesiunilor claude. Baza implicită (~/Library/Application Support/rtk) e în afara
# sandboxului („unable to open database file”); RTK_DB_PATH o mută în Lucru/ (în Git nu intră).
RTK_BAZA = "Lucru/rtk/evidenta.db"
OCOLIRE_RTK = re.compile(r"\brtk\s+(?:bypass|proxy)\b")


def mediu_lucrator():
    """Node-ul local în PATH și arhiva Electron din cache (construie-nou.sh o ia din TYTO_ELECTRON_ZIP_DIR):
    sandboxul n-are rețea, iar electron-packager ar descărca altfel Electron de pe github.com (proba din 11.12)."""
    mediu = {**os.environ, "PATH": f"{NODE_LOCAL}:{os.environ.get('PATH', '')}"}
    if "TYTO_ELECTRON_ZIP_DIR" not in mediu:
        arhive = sorted(Path("~/Library/Caches/electron").expanduser().glob("*/electron-v*-darwin-arm64.zip"),
                        key=lambda f: f.stat().st_mtime)
        if arhive:
            mediu["TYTO_ELECTRON_ZIP_DIR"] = str(arhive[-1].parent)
    return mediu


def mediu_rtk(radacina):
    """Mediul sesiunilor claude: RTK își scrie evidența în Lucru/rtk/ (sandboxul are voie acolo)."""
    baza = Path(radacina).resolve() / RTK_BAZA
    try:
        baza.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    return {**mediu_lucrator(), "RTK_DB_PATH": str(baza)}


def total_rtk(radacina):
    """Totalul din evidența RTK a cozii: {comenzi, intrare, scutiti}; None fără `rtk`, fără bază sau cu baza goală."""
    baza = Path(radacina) / RTK_BAZA
    if not shutil.which("rtk") or not baza.is_file():
        return None
    try:
        # Nu mode=ro: baza e în WAL, iar fără -shm pe disc SQLite refuză deschiderea doar pentru citire.
        con = sqlite3.connect(baza, timeout=2)
        try:
            con.execute("PRAGMA query_only = ON")
            comenzi, intrare, scutiti = con.execute(
                "SELECT COUNT(*), COALESCE(SUM(input_tokens), 0), COALESCE(SUM(saved_tokens), 0) "
                "FROM commands").fetchone()
        finally:
            con.close()
    except sqlite3.Error:
        return None
    if not comenzi:
        return None
    return {"comenzi": comenzi, "intrare": intrare, "scutiti": scutiti}


def setari_claude(*scrieri, interzise=()):
    """Sandboxul lui Bash: fără comenzi în afara lui; scrie doar în directoarele de lucru și în `scrieri`
    (--add-dir nu ajunge: proba din 11.12 a refuzat `mkdir /tmp/…` până la filesystem.allowWrite).
    `interzise` (sarcina 46b): directoare în care nu scrie nici Bash (sandbox.filesystem.denyWrite, care
    bate allowWrite), nici Edit/Write (regula de refuz Edit(//cale/**), care bate --allowedTools)."""
    setari = {**FARA_MEMORIE,
              "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True, "allowUnsandboxedCommands": False,
                          "filesystem": {"allowWrite": list(scrieri)}}}
    if interzise:
        setari["sandbox"]["filesystem"]["denyWrite"] = list(interzise)
        setari["permissions"] = {"deny": [f"Edit(/{cale}/**)" for cale in interzise]}
    return json.dumps(setari)


def setari_agy_doar_citire(interzise):
    """Sarcina 159: agy nu scrie în dosarele interzise, nici cu unealta de scriere, nici din comenzi (regulile
    write_file intră și în sandboxul terminalului). Aceeași formă de regulă ca la verificare (`write_file(**)`)."""
    return json.dumps({"permissions": {"deny": [f"write_file({cale}/**)" for cale in interzise]}})


# Marcajul sesiunii din coadă este citit și de copia independentă punte_mcp.py.
VAR_MCP_DOAR_CITIRE = "COGNITO_MCP_DOAR_CITIRE"


def in_dosar(cale, dosar):
    """`cale` e `dosar` sau e în el, fără deosebire de majuscule (APFS nu le deosebește)."""
    a, b = str(cale).casefold().rstrip("/"), str(dosar).casefold().rstrip("/")
    return a == b or a.startswith(b + "/")


# Sarcinile cu text liber încheie răspunsul cu această linie (Echipa/Coada/_comun.md).
LINIE_REZULTAT = re.compile(r"REZULTAT:\s*(făcut|nefăcut)\b\s*(?:[—–-]\s*)?(.*)", re.I)
# Câmpul din antet prin care o sarcină cu text liber își declară scrierile în Sistem/ (cere Tyto închis).
CAMP_SCRIERI = "Scrie în Sistem"
CAMP_BAZA_SEPARATA = "Bază separată"
CAMP_DATE_SEPARATE = "Date separate"
DATE_SEPARABILE = ("cognito.db", "lexic.json", "registru_apis.json", "date.json")
FURNIZORI = {"codex": "openai", "claude": "anthropic", "agy": "google", "ollama": "local"}
AGENTI = (("claude", "Claude"), ("codex", "GPT/Codex"), ("agy", "Gemini/agy"), ("ollama", "Model local"))
# Două benzi (sarcina 44, hotărârea din 11.12). Banda de date: tot ce scrie în Sistem/ (promovarea după verificare,
# aplicarea producției, sarcinile cu „Scrie în Sistem: da”), o sarcină odată. Banda de lucru: un grup Pueue pe agent,
# cu câte o sarcină, deci agenții lucrează în paralel; pasul de scriere al unei sarcini trece prin banda de date.
BANDA_DATE = "date"
GRUPURI_LUCRU = {agent: f"lucru-{agent}" for agent, _ in AGENTI}
# Comparația verificatorilor (sarcina 56) cheamă pe rând mai mulți agenți, fiecare sub lacătul lui: are grupul ei din
# banda de lucru, ca să nu țină locul unui agent cât lucrează altul.
GRUP_COMPARATIE = "lucru-comparatie"
GRUPURI_BANDA_LUCRU = (*GRUPURI_LUCRU.values(), GRUP_COMPARATIE)
NUME_BANDA = {"date": "banda de date", "lucru": "banda de lucru"}
CU_PAS_DE_SCRIERE = ("verificare", "productie")     # lucrul fără unelte de scriere, apoi o scriere a dirijorului
SUFIX_SCRIERE = " · scriere"                         # eticheta Pueue a pasului de scriere
SUFIX_PAZA = " · paza datelor"                      # eticheta Pueue a pazei amânate din banda de lucru (150)
CAMP_PRIORITATE = "Prioritate"                       # „Prioritate: sistem” pornește înaintea celorlalte
FAZE_OPRITE = ("neconfirmat",)
RAMURA_PRINCIPALA = "main"                           # unde trebuie să fie munca unei copii de lucru ca să se șteargă
# Construirea și instalarea aplicațiilor le face dirijorul, în afara sandboxului (sarcina 46): „Construiește: …” în
# antet. Scripturile se pot înlocui în probe cu variabilele de mediu din a treia coloană (fără instalări reale).
CAMP_CONSTRUIRE = "Construiește"
CAMP_REZOLVA = "Rezolvă"
JURNALE_SEMNALARI = ("semnalari.jsonl", "idei.jsonl")
ISTORIC_SEMNALARI = "semnalari-rezolvate.jsonl"
# Sarcina 343: aplicația din ../Tyto-nou se numește „Cognito” (lucrarea 341); cheia „tyto-nou” rămâne, „cognito” e
# sinonimul ei în antet (după cheia „tyto-nou”, ca s-o găsească întâi campuri_construire).
CONSTRUIRI = {"tyto": ("tyto",), "tyto-nou": ("tyto-nou",), "cognito": ("tyto-nou",), "ambele": ("tyto", "tyto-nou")}
APLICATII = {"tyto": ("Tyto", "Aplicatia/construieste.sh", "COGNITO_CONSTRUIESTE_TYTO"),
             "tyto-nou": ("Cognito", "../Tyto-nou/construieste-nou.sh", "COGNITO_CONSTRUIESTE_TYTO_NOU")}
RAMURA_TYTO_NOU = "interfata-noua"
# Sarcina 46b: scriptul construiește cu --fara-instalare (fără lacătul datelor) și spune unde („construit: …”);
# înlocuirea din /Applications o face dirijorul, cu banda de date ținută. În probe, alt folder prin variabilă.
CONSTRUIT = re.compile(r"^construit: (.+\.app)\s*$", re.M)
# Sarcina 58: după construire, dirijorul face commitul în depozitul aplicației (doar fișierele schimbate de sarcină,
# față de starea de dinainte) și rulează proba Electron, dacă există, pe o copie a datelor, pentru capturi.
OPERATII_GIT = (("MERGE_HEAD", "un merge"), ("rebase-merge", "un rebase"), ("rebase-apply", "un rebase sau am"),
                ("CHERRY_PICK_HEAD", "un cherry-pick"), ("REVERT_HEAD", "un revert"), ("BISECT_LOG", "un bisect"),
                ("index.lock", "altă comandă git (index.lock)"))
LIPSA = "-"
PROBA_ELECTRON = "test_electron_nou.cjs"
DATE_PROBA = ("registru_apis.json", "lexic.json", "date.json")     # ce citește proba din Sistem/ (pe copie)
VAR_ELECTRON = "COGNITO_ELECTRON"
TIMP_PROBA = 300
VAR_APLICATII = "COGNITO_APLICATII"
# „Model: …” în antet (sarcina 46b): merge la CLI ca --model (claude) sau -m (codex); fără câmp, modelul implicit.
CAMP_MODEL = "Model"
CU_MODEL = ("claude", "codex")
MODEL_VALID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:\[\]-]*")
MODEL_IMPLICIT = "implicit"
# Sarcina 153: „Fel: …” în antet alege modelul și efortul din Echipa/modele.json; „Model:” și „Efort:” rămân peste
# tabel. Sarcinile cu „Tip:” își păstrează tipul drept fel (comparația și Apis local n-au rând: le aleg configurațiile,
# respectiv modelul local).
CAMP_FEL = "Fel"
FELURI = ("cod", "verificare-cod", "explicatii", "import", "raport")
FELURI_TIP = ("verificare", "productie")
MODELE = "modele.json"
AGENTI_TABEL = ("claude", "codex", "agy")
# Agentul liber (sarcina 153): după câte minute libere și peste ce cotă rămasă (%) e întrebat Andrei.
PRAGURI_LIBER = {"minute": 5, "sesiune": 50, "saptamana": 30}
COTE_ISTORIC = "cote.jsonl"          # citirile cotei, pentru consumul pe model (Coada/stare/)
ESTIMARI_ISTORIC = "estimari.jsonl"  # estimările de la pornire și rezultatele, pe încercare (Coada/stare/)
COTE_ISTORIC_ZILE = 14
COTE_DISTANTA = 30 * 60              # o citire „înainte” sau „după” o rulare: cel mult atât de departe de ea
TIMP_CONSTRUIRE = 1800
# „Tip: comparatie” (sarcina 56): același pachet orb, rezolvat de mai multe configurații, comparate cu cheia verificată.
# „Configurații: agy/high, claude/medium/sonnet, codex/high”: agent/efort[/model]; modelul doar la claude și codex.
CAMP_CONFIGURATII = "Configurații"
EFORTURI = ("low", "medium", "high", "xhigh")
EFORT_ROMANESC = {"low": "efort mic", "medium": "efort mediu", "high": "efort mare", "xhigh": "efort foarte mare"}
COMPARATII = "Lucru/comparatii"
RANDURI_EROARE = 12
# Rândul pentru Andrei din răspunsul lucrătorului (Echipa/Coada/_comun.md), înaintea liniei REZULTAT.
LINIE_ANDREI = re.compile(r"PENTRU ANDREI:\s*(.+)", re.I)
ULTIMELE = 5
# Sarcina 132: jurnalele de încercare ale sarcinilor publicate de peste 7 zile păstrează doar ultimele 200 de rânduri.
JURNALE_ZILE = 7
JURNALE_RANDURI = 200
# Copiile de lucru ale sarcinilor: .claude/worktrees/sarcina-N, ramura worktree-sarcina-N (sau sarcina-N).
COPIE_SARCINA = re.compile(r"(?:worktree-)?sarcina-([0-9]+[a-z]?)(?:-[A-Za-z0-9][A-Za-z0-9._-]*)?")
COPIE_SARCINA_SCURTA = re.compile(r"(?:worktree-)?s([0-9]+[a-z]?)(?:-[A-Za-z0-9][A-Za-z0-9._-]*)?")
# Sarcina 131: și cu un nume după număr (`sarcina-62-rtk`), cum le face Claude Code; altfel nu se curățau.
JOBURI_NEINCEPUTE = ("Queued", "Stashed", "Locked")   # stările Pueue ale unui job care n-a pornit încă
# Cât de des (secunde) se uită veghea dacă dirijor.py s-a schimbat pe disc.
PAS_VEGHE = float(os.environ.get("COGNITO_VEGHE_PAS", "10"))
# Un eșec al CLI-ului fără fișiere schimbate, în acest interval, se poate relua fără control.
PRAG_FARA_SCRIERI = 120
PILOT_EXPLICATII = "82-explicatii-pragul-pilotului"
APROBARE_PILOT_0426 = "Decizia lui Andrei (12.12, 04:26), după prima rulare (54/72 = 75%, 0 greșeli de fapt)"
REPAUS_COADA = 300
VEGHE = int(os.environ.get("COGNITO_VEGHE", "300"))
ASTEAPTA_IMPORT = "așteaptă recuperarea importului întrerupt"
# Panoul de control (sarcina 47): o pagină locală, doar pe 127.0.0.1, la o adresă fixă.
GAZDA_PANOU = "127.0.0.1"
PORT_PANOU = int(os.environ.get("COGNITO_PANOU_PORT", "8747"))
ADRESA_PANOU = f"http://{GAZDA_PANOU}:{PORT_PANOU}/"
PAGINA_PANOU = Path(__file__).resolve().with_name("panou.html")
# Panoul ține și puntea MCP pentru Claude Desktop (sarcina 60) și se repornește când se schimbă oricare din acestea.
FISIERE_PANOU = (SCRIPT, SCRIPT.with_name("mcp_cognito.py"), SCRIPT.with_name("punte_mcp.py"))
# Panoul se oprește singur după atâtea verificări la rând (una pe minut) în care daemonul Pueue nu răspunde.
PANOU_FARA_COADA = 3
COPII_PASTRATE = 10
FISIERE_DATE = ("Sistem/cognito.db", "Sistem/cognito.db-wal", "Sistem/registru_apis.json",
                "Sistem/date.json", "Sistem/lexic.json")
# Arhiva jurnalului (sarcina 154) o scrie numai dirijorul, la rotire: nu e o scriere a vreunei sarcini.
FARA_AMPRENTA = ("Echipa/Stare.md", "Echipa/Consum.tsv", "Echipa/Coada/stare/", "Echipa/PAUZA",
                 "Echipa/Jurnal_arhiva/", "Echipa/Rapoarte.jsonl")
# Sarcina 66: sandboxul lui Codex nu scrie în .git, deci commitul unei sarcini codex cu text liber îl face dirijorul,
# doar dacă sarcina a schimbat numai fișierele permise: jurnalul (raportul) și cele din „Schimbă: a, b/”
# (căi față de dosarul sarcinii; cu „/” la final, tot dosarul). Ce scrie dirijorul însuși, datele (păzite separat)
# și urmele sesiunilor (.claude/) nu se socotesc ale sarcinii.
CAMP_FISIERE = "Schimbă"
PERMISE_CODEX = ("Echipa/Jurnal.md",)
NESOCOTITE_CODEX = FARA_AMPRENTA + FISIERE_DATE + (".claude/",)
# Sarcina 159: „Doar citire: da” în antet. Lucrarea schimbă doar jurnalul și ce are în „Schimbă:” (care nu poate
# numi dosarele de mai jos), nu ține banda de date și rulează în banda agentului, în paralel cu scrierile. După ea,
# dirijorul caută ce a schimbat: datele și fișierele din afara celor permise o opresc la „De decis”.
CAMP_DOAR_CITIRE = "Doar citire"
DOSARE_PROTEJATE = ("Sistem", "Harta", "Materii")
# Sarcina 184: o lucrare Codex cu text liber lucrează în copia ei de Git (`stare/N/copie`, un worktree al dosarului),
# deci ce s-a schimbat acolo e numai al ei; ce scriu între timp alții în dosarul comun nu i se mai pune în seamă.
# Din copie se aduc înapoi doar fișierele din „Schimbă:” și intrările ei din jurnal. Fișierele ignorate de Git din
# Lucru/ (clonele, probele) rămân cele reale, prin legături; datele (cognito.db) sunt o copie de citit.
COPIE_LUCRARE = "copie"
JURNAL_COPIE = "jurnal-inainte.md"
# În atelier, fișierele pe care le scriu Octopus și dirijorul cât rulează o lucrare: nu se pun în seama ei. Codex nu
# le poate scrie oricum (atelierul nu e printre dosarele lui cu drept de scriere când lucrează în copie).
ATELIER_AL_ALTORA = ("Echipa/De_facut.md", "Echipa/Coada/", "Echipa/Jurnal.md")
# Titlul unei intrări din jurnal numește lucrarea: „… → Claude (Octopus): sarcina 184”, „sarcinile 181 și 182”.
SARCINI_TITLU = re.compile(r"\bsarcin(?:a|ii|ile|ilor)?\s+([0-9]+[a-z]?(?:\s*(?:,|și|si)\s*[0-9]+[a-z]?)*)",
                           re.IGNORECASE)
# Cât de departe (secunde) de o ținere a benzii de date poate fi ora unei schimbări ca s-o socotim a acelei scrieri.
TOLERANTA_BANDA = 2.0
ISTORIC_BANDA = "banda_date_istoric.jsonl"
ISTORIC_BANDA_ZILE = 3
# Ce scrie Tyto (și Tyto nou) cât e deschis: lexic.json și runda în curs, în cognito.db (Aplicatia/fisiere.js, runde.js).
SCRIE_TYTO = ("Sistem/lexic.json", "Sistem/cognito.db", "Sistem/cognito.db-wal")
# Motivul așteptării unei lucrări (Consum.tsv): cel mult atâtea caractere.
LIMITA_MOTIV_ASTEPTARE = 300
# Producția în apeluri fără unelte (sarcina 36). Numele merg în `generat_de`, ca verificarea să afle furnizorul.
PRODUCATORI = {"agy": "Gemini", "claude": "Claude", "codex": "GPT (Codex)"}
# Câmpurile capitolului pe părți: „una” cere tot capitolul într-un răspuns; „feluri” îl cere în trei apeluri.
PARTI = {
    "tot": (("materie", "sectiuni", "lot", "cerinte", "grile", "date"), ("surse", "texte")),
    "structura": (("materie", "sectiuni", "lot"), ("surse", "texte")),
    "grile": (("cerinte", "grile"), ()),
    "date": (("date",), ()),
}
IMPARTIRI = {"una": ("tot",), "feluri": ("structura", "grile", "date")}
# Măsurat 11.12 (sarcina 36): agy (gemini-4-neon-high) se oprește la ~65,5 k tokeni de ieșire într-un răspuns,
# cu ERROR și fără nimic parțial, după ~28 min (~38 tokeni/s). Capitolul XII are ~110 KB JSON (~31 k tokeni plus
# raționamentul): un singur răspuns e la limită, deci implicit trei apeluri; „una” pentru capitole mici.
IMPARTIRE_IMPLICITA = "feluri"
CORECTURI_PROBA = 2
CAPITOL = "capitol.json"
TIPURI_APIS = ["parte", "termen", "notiune", "capcana"]      # apis.TIPURI
TIPURI_DATE = ["valoare", "nume", "lista", "ordine", "formula"]  # tyto.verifica_banca
RANGURI_GRILA = [r + s for r in ("D", "C", "B", "A", "S") for s in ("", "!")]
SCAN = re.compile(r"\]\(\s*<?(pagini/[^)>\s]+\.png)>?\s*\)")
PROMPT_PRODUCTIE = """Ești producătorul capitolului din pachetul de mai jos. Ai în acest mesaj tot textul pachetului;
nu căuta, nu rula și nu edita fișiere. Răspunzi numai cu JSON după schema dată. Dirijorul scrie
capitol.json din răspunsurile tale și rulează el proba importului: pașii din pachet și din instrucțiune
care spun să scrii capitol.json sau să rulezi importa.py se îndeplinesc prin răspunsul tău. Dacă proba
găsește erori, primești înapoi doar lista lor.
Câmpurile pe care le completează dirijorul: `generat_de` la fiecare grilă ({producator}) și `profil`
(`{profil}`, cu secțiunile de vârf ale capitolului). Nu le trimite. Grilele intră ca nesigure.
"""
PROMPT_PARTE = {
    "tot": "## Ce trimiți acum\n\nCapitolul întreg, într-un singur răspuns: materie, sectiuni, lot (Apis), "
           "cerinte, grile și date; surse și texte doar dacă adaugi ceva nou.\n",
    "structura": "## Ce trimiți acum (partea 1 din 3)\n\nMateria, secțiunile și lotul Apis (surse și texte doar "
                 "dacă adaugi ceva nou). Cerințele, grilele și datele le ceri în apelurile următoare; "
                 "lotul cuprinde toți termenii de care vor avea nevoie.\n",
    "grile": "## Ce trimiți acum (partea 2 din 3)\n\nCerințele și grilele capitolului. Secțiunile și lotul Apis "
             "de mai jos sunt fixate: folosește-le ID-urile.\n",
    "date": "## Ce trimiți acum (partea 3 din 3)\n\nDatele capitolului (`date`). Restul capitolului, de mai jos, "
            "e fixat.\n",
}
PROMPT_CORECTIE_PROBA = """Proba importului (`importa.py --proba`) a refuzat capitolul. Erorile și avertismentele:
{erori}
Trimite numai ce schimbi, ca JSON după schema dată. La sectiuni, cerinte, grile, texte și date.itemi,
fiecare obiect trimis îl înlocuiește întreg pe cel cu același `id` (sau se adaugă); la lot.elemente,
pe cel cu același `element`. În `elimina` dai ID-urile (sau, la Apis, numele elementelor) de scos.
Restul capitolului rămâne cum l-ai trimis. Nu adăuga alt text.
"""


def comanda(*args, **kw):
    kw.setdefault("timeout", 30)
    return subprocess.run(args, text=True, capture_output=True, **kw)


def eroare_la_incarcare(cale):
    """Sarcina 68 (defectul 7): None dacă scriptul se încarcă (importurile și definițiile, fără main) într-un
    proces separat; altfel ultima linie a erorii. Compilarea singură nu prinde un import stricat, care după
    os.execv omora veghea sau panoul."""
    try:
        r = comanda(sys.executable, "-c", "import runpy, sys; runpy.run_path(sys.argv[1], run_name='proba')",
                    str(cale), cwd=Path(cale).parent, timeout=60, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError) as e:
        return str(e) or type(e).__name__
    if r.returncode == 0:
        return None
    return (r.stderr.strip().splitlines() or [f"cod {r.returncode}"])[-1]


def cheie_nr(nr):
    m = re.fullmatch(r"([0-9]+)([a-z]?)", nr)
    return (int(m[1]), m[2]) if m else (10 ** 9, nr)


def chei_schema(ids):
    """ID → cheia din schema JSON. ID-urile refuzate de API (de ex. cu „:”) primesc g1, g2…"""
    folosite = {i for i in ids if CHEIE_SIGURA.fullmatch(i)}
    harta, n = {}, 0
    for i in ids:
        if i in folosite and i not in harta.values():
            harta[i] = i
            continue
        n += 1
        while f"g{n}" in folosite:
            n += 1
        harta[i] = f"g{n}"
        folosite.add(harta[i])
    return harta


def amprenta_fisier(cale):
    """Conținutul unui fișier din copia de lucru, ca sumă (LIPSA dacă nu există), pentru starea depozitului."""
    try:
        if cale.is_symlink():
            return "legatura:" + os.readlink(cale)
        if cale.is_dir():
            return "dosar"
        h = hashlib.sha1()
        with cale.open("rb") as f:
            for bucata in iter(lambda: f.read(1 << 20), b""):
                h.update(bucata)
        return h.hexdigest()
    except FileNotFoundError:
        return LIPSA


def git_depozit(top, *args, timeout=120):
    r = comanda("git", "-C", str(top), *args, timeout=timeout, env={**os.environ, "GIT_LITERAL_PATHSPECS": "1"})
    if r.returncode != 0:
        raise RuntimeError(f"git {args[0]} în {top}: " + (r.stderr.strip() or r.stdout.strip())[-400:])
    return r.stdout


def comite_fisiere_adaugate(top, mesaj, cai):
    """Comite numai căile lucrării deja adăugate în index. None dacă sunt deja în Git."""
    if not git_depozit(top, "diff", "--cached", "--name-only", "-z", "--", *cai):
        return None
    git_depozit(top, "commit", "-q", "--only", "-m", mesaj, "--", *cai)
    return git_depozit(top, "rev-parse", "HEAD").strip()


def cale_copie_lucrare(cale):
    """Căile rezervate copiilor de lucru ale agenților și dirijorului."""
    return (cale.startswith(".claude/worktrees/") or
            re.match(r"(?:Echipa/)?Coada/stare/[0-9]+[a-z]?/copie(?:/|$)", cale) is not None)


def stare_depozit(top):
    """{ramura, fisiere: {cale: amprentă}}: fișierele modificate, șterse sau neurmărite (nu cele ignorate)."""
    iesire = git_depozit(top, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames")
    fisiere = {}
    for intrare in iesire.split("\0"):
        if len(intrare) > 3 and not cale_copie_lucrare(intrare[3:]):
            fisiere[intrare[3:]] = amprenta_fisier(Path(top) / intrare[3:])
    return {"ramura": git_depozit(top, "rev-parse", "--abbrev-ref", "HEAD").strip(), "fisiere": fisiere}


def instantaneu_dosar_git(dosar):
    """Sarcina 66: {top, ramura, fisiere} al depozitului Git al dosarului, sau None dacă dosarul nu e în Git."""
    r = comanda("git", "-C", str(dosar), "rev-parse", "--show-toplevel", timeout=60)
    if r.returncode:
        return None
    top = r.stdout.strip()
    return {"top": top, **stare_depozit(top)}


def operatie_git(top):
    """Ce operație Git e în mijloc în depozit (merge, rebase…), sau None."""
    dosar = Path(git_depozit(top, "rev-parse", "--absolute-git-dir").strip())
    return next((nume for marcaj, nume in OPERATII_GIT if (dosar / marcaj).exists()), None)


def worktree_git(top):
    """Căile, commiturile și ramurile copiilor Git, inclusiv copia principală."""
    for intrare in git_depozit(top, "worktree", "list", "--porcelain", "-z").split("\0\0"):
        campuri = dict(linie.partition(" ")[::2] for linie in intrare.split("\0") if linie)
        if "worktree" in campuri and "HEAD" in campuri:
            yield Path(campuri["worktree"]), campuri["HEAD"], campuri.get("branch", "")


class PublicareGitImposibila(RuntimeError):
    """Git nu poate identifica sau compara stările necesare publicării."""


def stramos_git(top, stramos, tinta):
    r = comanda("git", "-C", str(top), "merge-base", "--is-ancestor", stramos, tinta, timeout=60)
    if r.returncode not in (0, 1):
        raise PublicareGitImposibila(f"Git nu poate compara {stramos} cu {tinta}: {r.stderr.strip()}")
    return r.returncode == 0


def aduce_commit_git(top, commit, ramura, mesaj):
    """Aduce commitul pe ramura țintă sub lacătul comun al depozitului."""
    ref = f"refs/heads/{ramura}"
    with lacat_publicare_git(top):
        if stramos_git(top, commit, ref):
            return
        cale = next((cale for cale, _, branch in worktree_git(top) if branch == ref), None)

        def imbina(cale, baza):
            if operatie := operatie_git(cale):
                raise RuntimeError(f"`{ramura}` are o operație Git în desfășurare ({operatie}).")
            optiuni = ("--ff-only",) if stramos_git(cale, baza, commit) else ("--no-ff", "-m", mesaj)
            try:
                git_depozit(cale, "merge", "--no-overwrite-ignore", *optiuni, commit)
            except RuntimeError as e:
                conflicte = git_depozit(cale, "diff", "--name-only", "--diff-filter=U", "-z").strip("\0").split("\0")
                if operatie_git(cale) == "un merge":
                    git_depozit(cale, "merge", "--abort")
                if conflicte[0]:
                    raise RuntimeError(f"conflict la integrarea pe `{ramura}`: " + ", ".join(conflicte)) from e
                baza_comuna = comanda("git", "-C", str(cale), "merge-base", baza, commit, timeout=60)
                if baza_comuna.returncode == 1:
                    raise PublicareGitImposibila(f"Commitul {commit[:9]} și `{ramura}` nu au o bază comună.") from e
                raise

        if cale is not None:
            imbina(cale, ref)
        else:
            baza = git_depozit(top, "rev-parse", "--verify", ref).strip()
            with tempfile.TemporaryDirectory(prefix="cognito-merge-") as tmp:
                cale = Path(tmp) / "copie"
                git_depozit(top, "worktree", "add", "--detach", "--quiet", str(cale), baza)
                try:
                    imbina(cale, baza)
                    nou = git_depozit(cale, "rev-parse", "HEAD").strip()
                    git_depozit(top, "update-ref", "-m", mesaj, ref, nou, baza)
                finally:
                    git_depozit(top, "worktree", "remove", "--force", str(cale))
        if not stramos_git(top, commit, ref):
            raise RuntimeError(f"Commitul {commit[:9]} nu a ajuns pe `{ramura}`.")


def ramura_commitului(top, commit, ramuri, dupa_cale):
    """În depozitul comun Tyto/Tyto-nou, alege ramura din care se desprinde copia."""
    baze = {r: git_depozit(top, "merge-base", commit, f"refs/heads/{r}").strip() for r in ramuri}
    for r, baza in baze.items():
        if all(r == alta or (baza != alta_baza and stramos_git(top, alta_baza, baza))
               for alta, alta_baza in baze.items()):
            return r
    if all(baza == commit for baza in baze.values()):
        return next(iter(ramuri))                       # commitul este deja în ambele ramuri
    if dupa_cale:
        return dupa_cale
    raise PublicareGitImposibila(f"Nu se poate stabili ramura commitului {commit[:9]} între "
                                + " și ".join(sorted(ramuri)))


def ramura_dosarului(top):
    return RAMURA_TYTO_NOU if Path(top).name == "Tyto-nou" else RAMURA_PRINCIPALA


@contextmanager
def lacat_publicare_git(top):
    """Același lacăt pentru toate publicările în depozit, inclusiv din worktree-uri."""
    comun = git_depozit(top, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    fd = os.open(comun, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def git_cu_intrare(top, intrare, *args, env=None):
    r = subprocess.run(["git", "-C", str(top), *args], input=intrare, text=True, capture_output=True, timeout=120,
                       env={**os.environ, "GIT_LITERAL_PATHSPECS": "1", **(env or {})})
    if r.returncode != 0:
        raise RuntimeError(f"git {args[0]} în {top}: " + (r.stderr.strip() or r.stdout.strip())[-400:])
    return r.stdout


def comite_continut(top, rel, continut_pentru, mesaj, incercari=8):
    return comite_continuturi(top, {rel: continut_pentru}, mesaj, incercari)


def comite_continuturi(top, continuturi, mesaj, incercari=8):
    """Ca `comite_continut`, pentru mai multe fișiere într-un singur commit (sarcina 318): {rel: continut_pentru}.
    Fișierele neschimbate față de HEAD nu intră; fără niciunul schimbat, None.

    Sarcina 184: un commit care schimbă doar fișierul `rel`, la `continut_pentru(textul din HEAD)`, fără să
    atingă copia de lucru: arborele e al lui HEAD plus noul conținut, făcut cu un index temporar. HEAD avansează
    numai dacă nu l-a mișcat altcineva între timp (update-ref cu valoarea veche); altfel se reface pe noul HEAD.
    Apoi indexul depozitului primește același conținut, ca un commit al altcuiva să nu-l readucă la forma veche.
    Întoarce commitul, sau None dacă HEAD are deja acest conținut."""
    for _ in range(incercari):
        head = git_depozit(top, "rev-parse", "--verify", "HEAD").strip()
        schimbate = []
        for rel, continut_pentru in continuturi.items():
            arbore = git_depozit(top, "ls-tree", "-z", head, "--", rel)
            mod, _, rest = arbore.partition(" ")
            vechi_blob = rest.split("\t", 1)[0].split(" ")[-1] if arbore else None
            vechi = git_depozit(top, "cat-file", "blob", vechi_blob) if vechi_blob else ""
            blob = git_cu_intrare(top, continut_pentru(vechi), "hash-object", "-w", "--stdin").strip()
            if blob != vechi_blob:
                schimbate.append((mod if arbore else "100644", blob, rel))
        if not schimbate:
            return None
        with tempfile.TemporaryDirectory(prefix="cognito-index-") as tmp:
            index = {"GIT_INDEX_FILE": str(Path(tmp) / "index")}
            git_cu_intrare(top, "", "read-tree", head, env=index)
            for mod, blob, rel in schimbate:
                git_cu_intrare(top, "", "update-index", "--add", "--cacheinfo", f"{mod},{blob},{rel}", env=index)
            arbore_nou = git_cu_intrare(top, "", "write-tree", env=index).strip()
        commit = git_cu_intrare(top, mesaj, "commit-tree", arbore_nou, "-p", head, "-F", "-").strip()
        r = comanda("git", "-C", str(top), "update-ref", "-m", mesaj, "HEAD", commit, head, timeout=60)
        if r.returncode != 0:
            time.sleep(0.2)                       # HEAD s-a mișcat (commitul altcuiva): refac pe noul HEAD
            continue
        for mod, blob, rel in schimbate:
            for _ in range(50):
                r = comanda("git", "-C", str(top), "update-index", "--add", "--cacheinfo", f"{mod},{blob},{rel}",
                            timeout=60)
                if r.returncode == 0:
                    break
                time.sleep(0.2)                       # index.lock al altui proces git
            else:
                raise RuntimeError(f"commitul {commit[:9]} e făcut, dar indexul nu s-a putut pune la zi pentru {rel}: "
                                   + (r.stderr.strip() or r.stdout.strip())[-200:])
        return commit
    raise RuntimeError(f"HEAD din {top} s-a mișcat la fiecare din cele {incercari} încercări")


def sarcinile_intrarii(intrare):
    """Numerele lucrărilor numite în titlul unei intrări din jurnal."""
    titlu = intrare.split("\n", 1)[0]
    return {n for m in SARCINI_TITLU.finditer(titlu) for n in re.findall(r"[0-9]+[a-z]?", m[1])}


def jurnal_de_comis(text_head, text_acum, ale_lucrarii):
    """Sarcina 184: textul jurnalului de pus în commitul unei lucrări: cel din HEAD, plus intrările noi sau
    schimbate din copia de lucru pentru care `ale_lucrarii(intrare)` spune da. Intrările altora rămân necomise
    în copia de lucru (le comite lucrarea lor), iar ce au schimbat sau șters alții din intrările deja comise rămâne
    ca în HEAD. Intrările neschimbate se iau din copia de lucru, ca rândurile goale dintre ele să fie aceleași."""
    cap_h, vechi = bucati_jurnal(text_head)
    cap_a, noi = bucati_jurnal(text_acum)
    potrivire = difflib.SequenceMatcher(None, [cheie_intrare(x) for x in vechi], [cheie_intrare(x) for x in noi],
                                        autojunk=False)
    rezultat = []
    for fel, i1, i2, j1, j2 in potrivire.get_opcodes():
        if fel == "equal":
            rezultat += noi[j1:j2]
            continue
        ale = [x for x in noi[j1:j2] if ale_lucrarii(x)]
        # O intrare a lucrării deja comisă și schimbată acum (ora din titlu, sarcina 132) se înlocuiește.
        rezultat += [x for x in vechi[i1:i2] if not (ale and ale_lucrarii(x))]
        rezultat += ale
    text = cap_a if cheie_intrare(cap_a) == cheie_intrare(cap_h) else cap_h
    for x in rezultat:
        if text and not text.endswith("\n"):
            text += "\n"
        if text.strip() and not text.endswith("\n\n"):
            text += "\n"
        text += x
    return text


def stat_fisier(cale):
    try:
        st = cale.stat()
    except OSError:
        return None
    return [st.st_mtime_ns, st.st_size]


def instantaneu_date(dosar):
    """Fișierele de date și copiile bazei: semnul că o sarcină a scris în date."""
    copii = dosar / "Sistem/.copii"
    return {"fisiere": {f: stat_fisier(dosar / f) for f in FISIERE_DATE},
            "copii": sorted(x.name for x in copii.glob("cognito-*.db")) if copii.is_dir() else []}


def amprenta(dosar):
    """Ce s-a schimbat în dosar: Git (Cognito și Aplicatia), datele și Lucru/."""
    rezultat = dict(instantaneu_date(dosar)["fisiere"])
    for repo in (dosar, dosar / "Aplicatia"):
        if not (repo / ".git").exists():
            continue
        try:
            head = comanda("git", "-C", str(repo), "rev-parse", "HEAD").stdout.strip()
            status = comanda("git", "-C", str(repo), "status", "--porcelain", "-z",
                             "--untracked-files=all").stdout
        except (OSError, subprocess.SubprocessError):
            rezultat[f"{repo}?"] = uuid4().hex          # necunoscut: se socotește schimbat
            continue
        rezultat[f"{repo}@HEAD"] = head
        for intrare in filter(None, status.split("\0")):
            cale = intrare[3:] if intrare[2:3] == " " else intrare
            if cale_copie_lucrare(cale) or repo == dosar and cale.startswith(FARA_AMPRENTA):
                continue
            rezultat[f"{repo}/{intrare}"] = stat_fisier(repo / cale)
    lucru = dosar / "Lucru"
    if lucru.is_dir():
        for cale in lucru.rglob("*"):
            # Evidența RTK (sarcina 62) se scrie la orice comandă a sesiunii: nu e o scriere a sarcinii.
            if cale.relative_to(dosar).as_posix().startswith(str(Path(RTK_BAZA).parent)):
                continue
            rezultat[str(cale)] = stat_fisier(cale)
    return rezultat


# Sarcina 236: ora pe care o scrie și o afișează dirijorul este ora României, oricare ar fi fusul procesului
# (VM-ul lui Octopus e în UTC). Excepție: reluare_la, care citește ora din mesajul CLI-ului pornit de dirijor,
# cu același fus ca el.
FUS = ZoneInfo("Europe/Bucharest")


def ora_locala(ts=None):
    """Momentul `ts` (implicit acum) în ora României, cu fus (ora de vară inclusă)."""
    return datetime.fromtimestamp(time.time() if ts is None else ts, FUS)


def ora_locala_fara_fus(ts=None):
    """Ca ora_locala, fără fus: pentru comparațiile cu orele scrise fără fus (titlurile jurnalului, Consum.tsv)."""
    return ora_locala(ts).replace(tzinfo=None)


def ora_scurta(ts, acum=None):
    moment = ora_locala(ts)
    azi = ora_locala(acum or time.time()).date()
    return f"{moment:%H:%M}" if moment.date() == azi else f"{moment:%d.%m %H:%M}"


def tokeni_scurt(n):
    if not isinstance(n, int):
        return "?"
    return f"{n / 1e6:.1f} M" if n >= 10 ** 6 else f"{n / 1e3:.0f} k" if n >= 1000 else str(n)


def ora_sursa(ts=None):
    return ora_locala(ts).strftime("%H:%M:%S %z")


def obiect(text):
    try:
        rezultat = json.loads(text)
    except ValueError:
        return {}
    return rezultat if isinstance(rezultat, dict) else {}


def obiect_fara_dubluri(perechi):
    rezultat = {}
    for cheie, valoare in perechi:
        if cheie in rezultat:
            raise ValueError(f"Câmp duplicat în verdicte: {cheie!r}")
        rezultat[cheie] = valoare
    return rezultat


def scrie(cale, continut):
    temporar = cale.with_name(f".{cale.name}.{uuid4().hex}.tmp")
    with temporar.open("x", encoding="utf-8") as f:
        f.write(continut)
        f.flush()
        os.fsync(f.fileno())
    # Păstrează fișierele existente în caz de întrerupere în timpul scrierii.
    temporar.replace(cale)


def randuri_semnalari(cale):
    """Păstrează și liniile fără JSON valid, ca rescrierea să le lase la locul lor."""
    try:
        with cale.open(encoding="utf-8", newline="") as intrare:
            return [(linie, obiect(linie)) for linie in intrare]
    except FileNotFoundError:
        return []


def arhiveaza_semnalari(radacina, instalare, cereri):
    sistem = radacina / "Sistem"
    # Tyto și scripturile din Sistem folosesc același lexic.json.lock, cu recuperarea lacătelor părăsite.
    lacat_lexic = runpy.run_path(str(sistem / "tyto.py"))["lacat_lexic"]
    scrie_atomic = runpy.run_path(str(sistem / "apis.py"))["scrie_atomic"]
    try:
        with lacat_lexic(radacina, reinnoieste=True):
            istoric = sistem / ISTORIC_SEMNALARI
            vechi = randuri_semnalari(istoric)
            arhivate = {(r["jurnal"], r["id"]) for _, r in vechi
                        if r.get("jurnal") in JURNALE_SEMNALARI and isinstance(r.get("id"), str)}
            numarate = {r["id"] for _, r in vechi
                        if r.get("instalata_de") == instalare and isinstance(r.get("id"), str)}
            la = datetime.now(timezone.utc).isoformat(timespec="seconds")
            noi, rescrieri = [], {}
            for nume in JURNALE_SEMNALARI:
                cale = sistem / nume
                ramase, scos = [], False
                for linie, rand in randuri_semnalari(cale):
                    id_ = rand.get("id")
                    if not isinstance(id_, str) or id_ not in cereri:
                        ramase.append(linie)
                        continue
                    scos = True
                    if (nume, id_) not in arhivate:
                        noi.append(json.dumps({**rand, "semnalata_la": rand.get("la"), "la": la, "jurnal": nume,
                                               "rezolvata_de": cereri[id_], "instalata_de": instalare},
                                              ensure_ascii=False) + "\n")
                        numarate.add(id_)
                if scos:
                    rescrieri[cale] = "".join(ramase)
            # Istoricul se scrie primul. Dacă o rescriere cade, reluarea găsește deja toate rândurile arhivate.
            if noi:
                text = "".join(linie for linie, _ in vechi)
                separator = "\n" if text and not text.endswith("\n") else ""
                scrie_atomic(istoric, text + separator + "".join(noi))
            for cale, text in rescrieri.items():
                scrie_atomic(cale, text)
            return len(numarate)
    except SystemExit as e:
        raise RuntimeError(str(e)) from e


def recupereaza_jurnalul(log, cale):
    """Sarcina 146: dacă fișierul de la `cale` nu mai e cel deschis în `log` (înlocuit sau șters cât a rulat
    procesul), ieșirea procesului, rămasă în fișierul deschis, se pune înapoi la `cale`. Întoarce True atunci."""
    deschis = os.fstat(log.fileno())
    try:
        acum = os.stat(cale)
        if (acum.st_dev, acum.st_ino) == (deschis.st_dev, deschis.st_ino):
            return False
    except FileNotFoundError:
        pass
    bucati, pozitie = [], 0
    while bucata := os.pread(log.fileno(), 1 << 20, pozitie):
        bucati.append(bucata)
        pozitie += len(bucata)
    scrie_binar(cale, b"".join(bucati))
    return True


def continut_fd(fd):
    """Tot conținutul fișierului deschis `fd` (și dacă între timp numele lui arată spre alt fișier)."""
    bucati, pozitie = [], 0
    while bucata := os.pread(fd, 1 << 20, pozitie):
        bucati.append(bucata)
        pozitie += len(bucata)
    return b"".join(bucati)


def scrie_binar(cale, continut):
    """Ca `scrie`, pentru octeți."""
    temporar = cale.with_name(f".{cale.name}.{uuid4().hex}.tmp")
    with temporar.open("xb") as f:
        f.write(continut)
        f.flush()
        os.fsync(f.fileno())
    temporar.replace(cale)


def ultimele_randuri(cale, n, bloc=1 << 16):
    """Ultimele `n` rânduri ale unui fișier (octeți), citite de la sfârșit."""
    with open(cale, "rb") as f:
        f.seek(0, os.SEEK_END)
        poz = f.tell()
        bucati, linii = [], 0
        while poz > 0 and linii <= n:
            pas = min(bloc, poz)
            poz -= pas
            f.seek(poz)
            bucata = f.read(pas)
            bucati.append(bucata)
            linii += bucata.count(b"\n")
    text = b"".join(reversed(bucati))
    final = text.endswith(b"\n")
    parti = (text[:-1] if final else text).split(b"\n")
    return b"\n".join(parti[-n:]) + (b"\n" if final else b"") if text else b""


# --- Rotirea jurnalului (sarcinile 154 și 157) ---------------------------------------------------
# În Echipa/Jurnal.md rămân intrările din ultimele JURNAL_ZILE zile; cele mai vechi trec în
# Echipa/Jurnal_arhiva/AAAA-LL.md (luna din titlul intrării), fără să se șteargă nimic.
JURNAL_ZILE = 7
JURNAL_ARHIVA = "Jurnal_arhiva"
ARHIVA_LUNA = re.compile(r"(\d{4})-(\d{2})\.md")
# Data (și ora) de la începutul titlului: „2026-12-12 14:46”, „12.12.2026 15:06”, „2026-12-11 23:40 EET”,
# „2026-12-09” (fără oră), opțional între paranteze drepte („## [2026-12-12 14:46] — …”).
TITLU_DATA = re.compile(r"##[ \t]+\[?[ \t]*(?:(\d{4})-(\d{1,2})-(\d{1,2})|(\d{1,2})\.(\d{1,2})\.(\d{4}))"
                        r"(?:(?:[ \t]+|T|,[ \t]*)(\d{1,2}):(\d{2})(?::(\d{2}))?)?(?![\d.:-])")
TITLURI_FIXE = ("## Rezumat",)          # secțiuni care nu se mută niciodată, chiar dacă ar avea o dată
# După înlocuirea jurnalului, cât se mai urmărește pe loc fișierul vechi (restul îl fac trecerile veghei).
JURNAL_URMARIRE = float(os.environ.get("COGNITO_JURNAL_URMARIRE", "1"))
# Jurnalele scoase din cale la rotire rămân accesibile cât timp un scriitor le-ar putea ține deschise.
# Veghea recuperează și scrierile făcute pe descriptori deschiși înaintea mutării.
JURNAL_VECHI = "jurnal-vechi"
JURNAL_ADAUGARE = "jurnal-adaugare.json"
JURNAL_LINISTE = float(os.environ.get("COGNITO_JURNAL_LINISTE", "120"))
# Blocurile de cod îngrădite (CommonMark): ``` sau ~~~, cel mult trei spații în față.
GARD = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
GARD_INCHIS = re.compile(r" {0,3}(`{3,}|~{3,})[ \t]*")
# Arhiva lunară (sarcina 157): fiecare intrare are în față lungimea ei în octeți, iar la sfârșit stă un rând cu
# numărul intrărilor și amprenta a tot ce e deasupra. Așa se păstrează orice intrare octet cu octet (și fără rând
# nou la final), iar o arhivă trunchiată sau scrisă de mână se recunoaște și se refuză.
MARCAJ_INTRARE = "<!-- intrare: {} octeți -->\n"
RE_MARCAJ = re.compile(r"<!-- intrare: (\d+) octeți -->\n".encode("utf-8"))
SFARSIT_ARHIVA = "<!-- sfârșitul arhivei; intrări: {}; sha256: {} -->\n"
INCEPUT_SFARSIT = "<!-- sfârșitul arhivei;".encode("utf-8")
RE_SFARSIT = re.compile(r"<!-- sfârșitul arhivei; intrări: (\d+); sha256: ([0-9a-f]{64}) -->\n".encode("utf-8"))


class ArhivaStricata(ValueError):
    """O arhivă lunară care nu e întreagă (trunchiată, schimbată de mână, alt format): rotirea n-o atinge."""


def moment_titlu(titlu):
    """Momentul din titlul unei intrări (datetime local, fără fus) sau None dacă nu are o dată citibilă.
    O intrare fără oră se socotește la sfârșitul zilei ei."""
    m = TITLU_DATA.match(titlu)
    if not m:
        return None
    an, luna, zi = (m[1], m[2], m[3]) if m[1] else (m[6], m[5], m[4])
    try:
        if m[7] is None:
            return datetime(int(an), int(luna), int(zi)) + timedelta(days=1) - timedelta(microseconds=1)
        return datetime(int(an), int(luna), int(zi), int(m[7]), int(m[8]), int(m[9] or 0))
    except ValueError:
        return None


def randuri(text):
    """Rândurile textului, fiecare cu „\\n”-ul lui (doar „\\n” desparte; lipite, dau exact textul)."""
    parti = text.split("\n")
    return [p + "\n" for p in parti[:-1]] + ([parti[-1]] if parti[-1] else [])


def randuri_de_cod(linii):
    """Indicii rândurilor din blocurile de cod îngrădite, cu tot cu garduri. Un gard fără pereche mai jos nu
    deschide niciun bloc (rămâne text)."""
    cod, i, n = set(), 0, len(linii)
    while i < n:
        m = GARD.fullmatch(linii[i].rstrip("\r\n"))
        if m and not (m[1][0] == "`" and "`" in m[2]):
            semn, lungime = m[1][0], len(m[1])
            for j in range(i + 1, n):
                z = GARD_INCHIS.fullmatch(linii[j].rstrip("\r\n"))
                if z and z[1][0] == semn and len(z[1]) >= lungime:
                    cod.update(range(i, j + 1))
                    i = j
                    break
        i += 1
    return cod


def e_titlu(linie, anterioara):
    """Un titlu de raport are expeditor și destinatar. Mai sunt recunoscute secțiunile fixe și titlul istoric
    de revenire din atelier. Titlurile urmează după un rând gol sau încep fișierul."""
    if not linie.startswith("## ") or (anterioara is not None and anterioara.strip()):
        return False
    return (linie.startswith(TITLURI_FIXE) or "→" in linie or "->" in linie
            or bool(TITLU_DATA.match(linie) and linie.rstrip().endswith(" — Revenirea din atelier")))


def bucati_jurnal(text):
    """(cap, [intrare]): o intrare ține de la titlul ei până la titlul următor. Rândurile „## …” din blocurile
    de cod și subtitlurile (vezi `e_titlu`) rămân în intrarea lor. Fără pierderi: cap + intrările, lipite, dau
    exact textul."""
    linii = randuri(text)
    cod = randuri_de_cod(linii)
    cap, intrari = [], []
    for i, linie in enumerate(linii):
        if i not in cod and e_titlu(linie, linii[i - 1] if i else None):
            intrari.append([linie])
        else:
            (intrari[-1] if intrari else cap).append(linie)
    return "".join(cap), ["".join(x) for x in intrari]


def cheie_intrare(intrare):
    """Identitatea unei intrări: textul ei, fără rândurile noi de la sfârșit, și doar ele (sarcina 157). Cine
    scrie o intrare după ultima lasă întâi un rând gol, care cade la sfârșitul intrării de deasupra: e aceeași
    intrare. Spațiile de la sfârșit contează: două intrări care diferă prin ele sunt două intrări. Textul mutat
    rămâne oricum octet cu octet; cheia servește doar la recunoaștere."""
    return intrare.rstrip("\n")


def cheie_arhivare(intrare):
    """Un rând gol suplimentar separă rapoartele. Lipsa terminatorului de rând face parte din text."""
    return cheie_intrare(intrare), intrare.endswith("\n")


def amprenta_text(text):
    return hashlib.sha256(text if isinstance(text, bytes) else text.encode("utf-8")).hexdigest()


# --- Comunicarea (sarcina 318): rapoartele în afara jurnalului, mesajele prin lacăt, un singur Octopus -------
RAPOARTE = "Rapoarte.jsonl"                 # în Echipa/: un rând JSON pe lucrare publicată
RAPORT = "raport.md"                        # în Coada/stare/N/: raportul lucrării
VAR_RAPORT = "COGNITO_RAPORT"               # unde scrie agentul raportul (dat de dirijor)
RAPOARTE_SEPARATE = True                    # lucrările pornite de acum; cele pornite înainte rămân cu raportul în jurnal
JURNAL_SCRIERI = "jurnal-scrieri.json"      # ce s-a scris sub lacăt: amprentele intrărilor și ultima stare a fișierului
OCTOPUS_LOCK = "octopus.lock"
OCTOPUS_EXPIRA = 30 * 60                    # secunde fără nicio acțiune după care lacătul lui Octopus se eliberează
OCTOPUS_ASTEPTARE = 24 * 60 * 60
SUBIECT_PENTRU_ANDREI = re.compile(r"Pentru Andrei ([0-9a-f]{12})")
RANDURI_MESAJ = 8
IDENTITATI = ("octopus", "codex", "agy", "claude-code")
DESTINATARI = IDENTITATI + ("toti", "andrei")
NUME_DESTINATAR = {"toti": "toți"}
NIMIC_NOU = re.compile(r"nimic nou\W*", re.I)
CAP_JURNAL_RAPOARTE = ("- **Rapoartele lucrărilor** sunt în `Coada/stare/N/raport.md` și în `Rapoarte.jsonl`; "
                       "aici doar mesaje.")
CAP_JURNAL_READIT = ("- **„readit”** = unealta MCP `jurnal` cu `pentru` (tu) și `de_la` (ultima intrare citită sau "
                     "`mea`); scrierea doar prin `jurnal_scrie` sau `dirijor.py adauga-mesaj`, niciodată cu `cat >>`.")
TITLU_MESAJ = re.compile(r"##[ \t]+\[?(\d{4}-\d{1,2}-\d{1,2})[ T](\d{1,2}):(\d{2})\]?[ \t]*[—–-]+[ \t]*(.+?)"
                         r"[ \t]*(?:→|->)[ \t]*(.*)$")
CAPITOL_STEM = re.compile(r"[0-9]+[a-z]?-([a-z]+)-c([0-9]+)-")


def fara_diacritice(text):
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


def identitate(nume):
    """Numele canonic al unui expeditor sau destinatar din jurnal (cele 14 nume vechi ajung la câteva)."""
    t = " ".join(fara_diacritice(nume or "").replace("-", " ").replace("_", " ").strip("*` ").split())
    if not t:
        return None
    if "octopus" in t:
        return "octopus"
    if "claude code" in t:
        return "claude-code"
    if "codex" in t or t.startswith("gpt"):
        return "codex"
    if t == "agy" or t.startswith("agy ") or "antigravity" in t or "gemini" in t:
        return "agy"
    if t in ("toti", "toata echipa", "echipa", "all", "toata lumea"):
        return "toti"
    if "andrei" in t:
        return "andrei"
    if t.startswith("claude"):
        return "octopus"                        # „Claude” din jurnalul vechi e Claude Desktop, adică Octopus
    return t


def parti_titlu(titlu):
    """{ora, de, catre, subiect} din titlul unei intrări („## AAAA-LL-ZZ HH:MM — De → Către: subiect”), sau None."""
    m = TITLU_MESAJ.match(titlu.strip())
    if not m:
        return None
    catre, _, subiect = m[5].partition(":")
    destinatari = {identitate(x) for x in re.split(r",|/|&|\+|\bși\b|\bsi\b|\band\b", catre)}
    return {"ora": f"{m[1]} {int(m[2]):02d}:{m[3]}", "de": identitate(m[4]),
            "catre": sorted(x for x in destinatari if x), "subiect": subiect.strip()}


def intrari_simple(text):
    """Intrările jurnalului numerotate ca în unealta MCP `jurnal`: de la un rând „## ” până la următorul."""
    intrari, curenta = [], None
    for linie in text.splitlines():
        if linie.startswith("## "):
            curenta = [linie]
            intrari.append(curenta)
        elif curenta is not None:
            curenta.append(linie)
    return ["\n".join(x).strip() for x in intrari]


def intrari_pentru(numerotate, pentru, de_la=None, limita=20):
    """„readit”: din [(id, intrare)], intrările cu identificatorul mai mare decât `de_la` (al ultimei intrări
    citite; None sau „mea”: al ultimei intrări scrise de `pentru`) adresate lui `pentru` sau tuturor, fără cele
    scrise de el. (de_la, [(id, text)], mai_sunt). Identificatorul nu se schimbă la rotire (sarcina 336)."""
    if de_la is None or de_la == "mea":
        de_la = max((n for n, x in numerotate
                     if (p := parti_titlu(x.split("\n", 1)[0])) and p["de"] == pentru), default=0)
    gasite = []
    for n, x in numerotate:
        p = parti_titlu(x.split("\n", 1)[0])
        if n > de_la and p and p["de"] != pentru and (pentru in p["catre"] or "toti" in p["catre"]):
            gasite.append((n, x))
    return de_la, gasite[:limita], max(0, len(gasite) - limita)


# Sarcina 336: identificatorul stabil al unei intrări, pe rândul de sub titlu. Îl pune scrierea sub lacăt
# (`jurnal_scrie`, `adauga-mesaj`) din contorul din Coada/stare/jurnal.json; rândul pleacă odată cu intrarea în
# arhivă, deci numărul nu se mai schimbă la rotire. Intrările vechi îl primesc o singură dată (numerotarea).
MARCAJ_ID = "<!-- id: {} -->"
RE_ID = re.compile(r"<!-- id: ([0-9]{1,12}) -->[ \t]*")


def id_intrare(intrare):
    """Identificatorul de pe rândul de sub titlu, sau None."""
    parti = intrare.split("\n", 2)
    m = RE_ID.fullmatch(parti[1].rstrip("\r")) if len(parti) > 1 else None
    return int(m[1]) if m else None


def cu_id(intrare, n):
    """Intrarea cu rândul identificatorului `n` sub titlu (unul pus de altcineva se înlocuiește)."""
    titlu, _, rest = intrare.partition("\n")
    if id_intrare(intrare) is not None:
        rest = rest.partition("\n")[2]
    return f"{titlu}\n{MARCAJ_ID.format(n)}\n{rest}"


def fara_id(intrare):
    """Textul intrării fără rândul identificatorului (identificatorul se dă separat)."""
    if id_intrare(intrare) is None:
        return intrare
    titlu, _, rest = intrare.partition("\n")
    return titlu + "\n" + rest.partition("\n")[2]


def amprenta_mesaj(intrare):
    """Amprenta unei intrări pentru „scrisă sub lacăt sau direct” (sarcina 318), fără rândul identificatorului:
    numerotarea unei intrări scrise direct nu o face „scrisă sub lacăt”, iar una deja știută rămâne știută."""
    return amprenta_text(cheie_intrare(fara_id(intrare)).encode("utf-8", errors="surrogateescape"))


def text_afisat(intrare):
    """Intrarea cum o primește cititorul: fără rândul identificatorului, UTF-8 valid, fără spațiile de la capete."""
    return fara_id(intrare).encode("utf-8", errors="surrogateescape").decode("utf-8", errors="replace").strip()


def amprenta_scurta(intrare):
    return amprenta_mesaj(intrare)[:16]


def numeroteaza(text, contor=None, harta_veche=None):
    """(intrări, identificatori, contor, hartă) pentru Jurnal.md. Textul nu se schimbă: o intrare fără rândul
    identificatorului (una veche sau una scrisă direct) își ia numărul din harta salvată (amprenta ei → numerele,
    în ordine, pentru textele identice); altfel primește unul acum. Prima dată (fără contor, fără hartă și fără
    niciun identificator) fiecare intrare primește numărul pe care îl avea până acum în unealta `jurnal` (al
    câtelea rând „## ” e titlul ei), ca un `de_la` vechi să rămână bun; apoi câte unul după cel mai mare dat
    vreodată. Harta întoarsă are doar intrările fără identificator de acum."""
    cap, intrari = bucati_jurnal(text)
    ids = [id_intrare(x) for x in intrari]
    harta_veche = harta_veche or {}
    pana_acum = max([contor or 0, *(i for i in ids if i is not None)])
    vechi = contor is None and not harta_veche and all(i is None for i in ids)
    titluri = sum(x.startswith("## ") for x in randuri(cap))
    folosite, harta, rezultat = Counter(), {}, []
    for x, i in zip(intrari, ids):
        if i is None:
            cheie = amprenta_scurta(x)
            stiute = harta_veche.get(cheie) or []
            k = folosite[cheie]
            folosite[cheie] += 1
            i = stiute[k] if k < len(stiute) else titluri + 1 if vechi else pana_acum + 1
            pana_acum = max(pana_acum, i)
            harta.setdefault(cheie, []).append(i)
        titluri += sum(y.startswith("## ") for y in randuri(x))
        rezultat.append(i)
    return intrari, rezultat, pana_acum, harta


def destinatari_mesaj(catre):
    """Destinatarii canonici ai unui mesaj nou, scriși cum apar în titlu; ValueError pentru un nume necunoscut."""
    parti = [x.strip() for x in re.split(r",|\bși\b", " ".join(str(catre).split())) if x.strip()]
    nume = []
    for x in parti:
        canonic = identitate(x)
        if canonic not in DESTINATARI:
            raise ValueError(f"Destinatar necunoscut: „{x}”. Folosește: {', '.join(NUME_DESTINATAR.get(d, d) for d in DESTINATARI)}.")
        if NUME_DESTINATAR.get(canonic, canonic) not in nume:
            nume.append(NUME_DESTINATAR.get(canonic, canonic))
    if not nume:
        raise ValueError("Lipsește destinatarul (catre).")
    return ", ".join(nume)


def text_mesaj(de, catre, subiect, text, acum=None):
    """Intrarea de jurnal a unui mesaj, cu titlul pus aici: ora Bucureștiului și identitatea canonică. Refuză
    (ValueError) un text de peste RANDURI_MESAJ rânduri și un titlu scris de mână în corp."""
    if de not in IDENTITATI:
        raise ValueError(f"Expeditor necunoscut: „{de}”. Identitățile sunt: {', '.join(IDENTITATI)}.")
    catre = destinatari_mesaj(catre)
    subiect = " ".join(str(subiect).split())
    if not subiect or len(subiect) > 160:
        raise ValueError("Subiectul e un singur rând, nevid, de cel mult 160 de caractere.")
    corp = str(text).replace("\r\n", "\n").strip("\n")
    linii = [x for x in corp.split("\n") if x.strip()]
    if not linii:
        raise ValueError("Textul mesajului e gol.")
    if len(linii) > RANDURI_MESAJ:
        raise ValueError(f"Mesajul are {len(linii)} rânduri; cel mult {RANDURI_MESAJ}. Detaliile intră într-un "
                         "fișier legat din mesaj. Nu am scris nimic.")
    if any(re.match(r"[ \t]*#{1,2}([ \t]|$)", x) or TITLU_DATA.match(x.strip()) for x in linii):
        raise ValueError("Corpul nu are titluri: titlul (ora, expeditorul, destinatarul) îl pune unealta; pentru "
                         "subtitluri folosește „###”. Nu am scris nimic.")
    if any(ord(c) < 32 and c not in "\n\t" for c in corp):
        raise ValueError("Textul are caractere de control.")
    acum = acum or ora_locala()
    return f"## {acum:%Y-%m-%d %H:%M} — {de} → {catre}: {subiect}\n\n{corp}\n"


def cap_jurnal_nou(text):
    """Capul jurnalului cu rândurile din sarcina 318 (rapoartele în altă parte; „readit” prin unealtă)."""
    cap, intrari = bucati_jurnal(text)
    linii = cap.split("\n")
    if CAP_JURNAL_RAPOARTE in linii and CAP_JURNAL_READIT in linii:
        return text
    linii = [x for x in linii if x not in (CAP_JURNAL_RAPOARTE, CAP_JURNAL_READIT)]
    i = next((k for k, x in enumerate(linii) if x.startswith("- **„readit”**")), None)
    if i is not None:
        linii[i:i + 1] = [CAP_JURNAL_RAPOARTE, CAP_JURNAL_READIT]
    else:
        i = next((k for k, x in enumerate(linii) if x.startswith("- ")), len(linii))
        linii[i:i] = [CAP_JURNAL_RAPOARTE, CAP_JURNAL_READIT]
    return "\n".join(linii) + "".join(intrari)


def cu_de(n, unu, multe):
    """„o grilă”, „5 grile”, „39 de grile”."""
    if n == 1:
        return unu
    return f"{n} de {multe}" if n % 100 >= 20 or (n and n % 100 == 0) else f"{n} {multe}"


def capitol_din(stem, titlu=""):
    """Capitolul unei lucrări din numele fișierului („306-banescu-c5-apis”): {cheie, carte, numar} sau None."""
    m = CAPITOL_STEM.match(stem)
    if not m:
        return None
    carte = next((w.strip(",.:;—()") for w in (titlu or "").split()
                  if fara_diacritice(w.strip(",.:;—()")) == m[1]), m[1].capitalize())
    return {"cheie": f"{m[1]}-c{int(m[2])}", "carte": carte, "numar": int(m[2])}


def cate_intrari(n):
    """„o intrare”, „6 intrări”, „32 de intrări” (româna cere „de” de la 20 în sus)."""
    if n == 1:
        return "o intrare"
    return f"{n} de intrări" if n % 100 >= 20 or (n and n % 100 == 0) else f"{n} intrări"


def scrise_puse(n):
    """„o intrare scrisă”, „3 intrări scrise”."""
    return "o intrare scrisă" if n == 1 else f"{cate_intrari(n)} scrise"


def mutabila(intrare, prag):
    """Momentul intrării, dacă e mai veche decât `prag` și se poate muta; altfel None."""
    titlu = intrare.split("\n", 1)[0]
    if titlu.startswith(TITLURI_FIXE):
        return None
    moment = moment_titlu(titlu)
    return moment if moment is not None and moment < prag else None


def text_arhiva(cap, intrari):
    """Textul unei arhive lunare: capul, apoi fiecare intrare, exact, cu lungimea ei în față (și un rând nou
    după ea dacă nu se termina cu unul), apoi rândul de sfârșit cu numărul intrărilor și amprenta."""
    corp = "".join(MARCAJ_INTRARE.format(len(x.encode("utf-8"))) + x + ("" if x.endswith("\n") else "\n")
                   for x in intrari)
    continut = cap + corp
    return continut + SFARSIT_ARHIVA.format(len(intrari), amprenta_text(continut))


def citeste_arhiva(brut):
    """(cap, [intrare]) dintr-o arhivă lunară (octeți), verificată întreagă: rândul de sfârșit, amprenta,
    lungimile și numărul intrărilor. Altfel ArhivaStricata."""
    poz_sfarsit = brut.rfind(INCEPUT_SFARSIT)
    m = RE_SFARSIT.fullmatch(brut, poz_sfarsit) if poz_sfarsit >= 0 else None
    if m is None or (poz_sfarsit and brut[poz_sfarsit - 1:poz_sfarsit] != b"\n"):
        raise ArhivaStricata("nu se termină cu rândul de sfârșit al arhivei (trunchiată sau scrisă de mână)")
    continut = brut[:poz_sfarsit]
    if amprenta_text(continut) != m[2].decode():
        raise ArhivaStricata("amprenta nu se potrivește (textul a fost schimbat)")
    primul = re.search(rb"(?m)^<!-- intrare: ", continut)
    poz = primul.start() if primul else len(continut)
    cap, intrari = continut[:poz], []
    while poz < len(continut):
        mm = RE_MARCAJ.match(continut, poz)
        if not mm or mm.end() + int(mm[1]) > len(continut):
            raise ArhivaStricata(f"intrarea {len(intrari) + 1} nu are lungimea întreagă")
        x = continut[mm.end():mm.end() + int(mm[1])]
        poz = mm.end() + len(x)
        if not x.endswith(b"\n"):
            if continut[poz:poz + 1] != b"\n":
                raise ArhivaStricata(f"după intrarea {len(intrari) + 1} lipsește rândul nou")
            poz += 1
        intrari.append(x)
    if len(intrari) != int(m[1]):
        raise ArhivaStricata(f"are {len(intrari)} intrări, iar rândul de sfârșit spune {int(m[1])}")
    try:
        return cap.decode("utf-8"), [x.decode("utf-8") for x in intrari]
    except UnicodeDecodeError as e:
        raise ArhivaStricata(f"nu e UTF-8 valid ({e})") from None


def cap_arhiva(luna):
    return (f"# Jurnalul echipei Cognito — arhiva {luna}\n\n"
            "Intrările din `Echipa/Jurnal.md` mai vechi de 7 zile, mutate de `dirijor.py roteste-jurnalul`, "
            "în ordinea orei din titlu. Nu se scrie de mână aici: fiecare intrare are în față lungimea ei, iar "
            "rândul de la sfârșit verifică tot fișierul (o arhivă schimbată nu mai e primită de rotire).\n\n")


def schimba_nume(a, b):
    """Schimbă între ele, atomic, numele `a` și `b` (amândouă există): niciun fișier nu rămâne fără nume, deci
    nimic din ce era la `b` (oricine l-ar fi pus acolo o clipă înainte) nu se pierde. macOS: renamex_np
    (RENAME_SWAP); Linux: renameat2 (RENAME_EXCHANGE)."""
    libc = ctypes.CDLL(None, use_errno=True)
    x, y = os.fsencode(a), os.fsencode(b)
    if sys.platform == "darwin" and hasattr(libc, "renamex_np"):
        f = libc.renamex_np
        f.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
        r = f(x, y, 0x2)
    elif hasattr(libc, "renameat2"):
        f = libc.renameat2
        f.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
        r = f(-100, x, -100, y, 0x2)
    else:
        raise OSError(errno.ENOTSUP, "schimbul atomic de nume nu e disponibil pe acest sistem", str(a))
    if r != 0:
        e = ctypes.get_errno()
        raise OSError(e, os.strerror(e), str(a))


def fsync_dosar(dosar):
    """Numele noi (după `replace`) ajung pe disc și după o cădere a sistemului."""
    try:
        fd = os.open(dosar, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


@contextmanager
def lacat(cale, impartit=False):
    with cale.open("a") as f:
        fcntl.flock(f, fcntl.LOCK_SH if impartit else fcntl.LOCK_EX)
        yield


def lacat_liber_acum(cale):
    """True dacă lacătul exclusiv e liber în clipa asta (îl ia și îl lasă pe loc); False dacă îl ține altcineva."""
    try:
        with lacat_liber(cale) as liber:
            return liber
    except OSError:
        return True


def lacat_impartit_liber(cale):
    """True dacă lacătul împărțit se poate lua acum (nimeni nu-l ține exclusiv)."""
    try:
        with cale.open("a") as f:
            try:
                fcntl.flock(f, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError:
                return False
            return True
    except OSError:
        return True


def obiect_sigur(text):
    """Un obiect JSON dintr-un rând, sau {} dacă rândul nu e unul."""
    try:
        x = json.loads(text)
    except ValueError:
        return {}
    return x if isinstance(x, dict) else {}


@contextmanager
def lacat_liber(cale):
    """Lacătul exclusiv, fără așteptare: dă True dacă l-a luat, False dacă îl ține alt proces."""
    with cale.open("a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
            return
        yield True


class Pauza(RuntimeError):
    """Marcajul Echipa/PAUZA: oprește tot, dar nu e o eroare a sarcinii (care rămâne cum era)."""


TYTO_DETALIU = threading.local()


TYTO_PROCESE = ("Tyto", "Tyto nou", "Cognito")


def tyto_deschis():
    """True dacă o aplicație rulează, False dacă sunt ambele închise, None dacă nu se poate verifica."""
    erori = []
    for nume in TYTO_PROCESE:
        try:
            r = subprocess.run(["pgrep", "-l", "-x", nume], text=True, capture_output=True, timeout=5)
        except (OSError, subprocess.SubprocessError) as e:
            erori.append(str(e))
            continue
        gasite = [x.strip() for x in r.stdout.splitlines()
                  if x.strip() and not re.fullmatch(r"\d+\s+pgrep(?:\s.*)?", x.strip())]
        if r.returncode not in (0, 1):
            erori.append(f"pgrep -x {nume}: cod {r.returncode}, {' '.join(r.stderr.split())[:300]}")
        elif gasite:
            TYTO_DETALIU.text = f"pgrep -x {nume}: cod 0, " + " | ".join(gasite[:3])
            return True
    TYTO_DETALIU.text = " / ".join(erori)
    return None if erori else False


def motiv_tyto(stare):
    baza = ("Nu pot verifica dacă Tyto, Tyto nou și Cognito sunt închise" if stare is None
            else "Tyto, Tyto nou sau Cognito este deschis")
    detalii = getattr(TYTO_DETALIU, "text", "")
    return baza + (f" ({detalii})" if detalii else "")


def proces_viu(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


# --- Oprirea unei singure lucrări (sarcina 160) -----------------------------------------------
class OpritaDeAndrei(BaseException):
    """Jobul unei lucrări a primit SIGTERM (de la `opreste-lucrarea` sau din afară). BaseException, ca niciun
    `except Exception` din drum (pregătiri, citiri) să n-o înghită: ajunge la `ruleaza`, care o oprește la
    „De decis” și face paza datelor înainte să elibereze banda de date."""

    def __init__(self, text, de_andrei):
        super().__init__(text)
        self.de_andrei = de_andrei


VAR_LUCRARE_PROCES = "COGNITO_LUCRARE_PROCES"
OPRIRE_RAGAZ = 5                 # secunde între SIGTERM și SIGKILL pentru procesele agentului
OPRIRE_ASTEPTARE = 120           # cât așteaptă `opreste-lucrarea` să se încheie jobul (cu paza datelor)


_LIBPROC = []


def libproc():
    """libproc (macOS), pentru copiii și starea proceselor fără `ps` (pe care sandboxul nu-l lasă să ruleze);
    None în altă parte."""
    if not _LIBPROC:
        try:
            lib = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
            lib.proc_listpids.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_int]
            lib.proc_listchildpids.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
            lib.proc_pidinfo.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_int]
            _LIBPROC.append(lib)
        except (OSError, AttributeError):
            _LIBPROC.append(None)
    return _LIBPROC[0]


def tabel_procese():
    """{pid: (ppid, stare)} pentru procesele văzute de `ps` (stare: Z = zombi); rezerva fără libproc."""
    r = comanda("/bin/ps", "-axo", "pid=,ppid=,stat=", timeout=15)
    tabel = {}
    for linie in r.stdout.splitlines():
        p = linie.split()
        if len(p) >= 2 and p[0].isdigit() and p[1].isdigit():
            tabel[int(p[0])] = (int(p[1]), p[2] if len(p) > 2 else "")
    return tabel


def info_proces(pid):
    """(ppid, pornit) pentru un proces viu (nu zombi), cu `pornit` = ora pornirii (secunde, microsecunde);
    None dacă nu (mai) există. Fără libproc: ora pornirii None."""
    lib = libproc()
    if lib is None:
        try:
            rand = tabel_procese().get(pid)
        except (OSError, subprocess.SubprocessError):
            return (None, None) if proces_viu(pid) else None
        return None if rand is None or rand[1].startswith("Z") else (rand[0], None)
    info = ctypes.create_string_buffer(136)                     # struct proc_bsdinfo
    if lib.proc_pidinfo(pid, 3, 0, info, 136) != 136:           # PROC_PIDTBSDINFO; 0 la zombi sau mort
        return None
    return struct.unpack_from("I", info.raw, 16)[0], list(struct.unpack_from("QQ", info.raw, 120))


def copii_directi(pid):
    lib = libproc()
    if lib is None:
        return [p for p, (pp, _) in tabel_procese().items() if pp == pid]
    loc = 256
    while True:
        buf = (ctypes.c_int * loc)()
        n = lib.proc_listchildpids(pid, buf, ctypes.sizeof(buf))
        if n < loc or loc >= 65536:
            return [x for x in buf[:max(0, min(n, loc))] if x > 0]
        loc *= 4


def descendenti(pid):
    """Toți urmașii procesului `pid` (copii, nepoți…), în ordinea găsirii."""
    gasiti, stiva = [], [pid]
    while stiva:
        for c in copii_directi(stiva.pop()):
            if c not in gasiti and c != pid:
                gasiti.append(c)
                stiva.append(c)
    return gasiti


def identitate_proces(pid):
    """Pe macOS: identitățile unice ale procesului și părintelui la lansare, păstrate și după adopție."""
    lib = libproc()
    if lib is not None:
        info = ctypes.create_string_buffer(56)    # PROC_PIDUNIQIDENTIFIERINFO, struct proc_uniqidentifierinfo
        if lib.proc_pidinfo(pid, 17, 0, info, len(info)) == len(info):
            return struct.unpack_from("=QQ", info.raw, 16)
    return None


@contextmanager
def urmareste_procesele_lucrarii(vazute):
    """Urmărește fork-urile când macOS poate ascunde mediul unui executabil de sistem."""
    if libproc() is None or (identitate := identitate_proces(os.getpid())) is None:
        yield
        return
    try:
        coada = select.kqueue()
    except OSError:
        yield
        return

    oprita = threading.Event()
    urmarite = {}

    def urmareste(pid, unic):
        vazute.add(unic)
        if urmarite.get(pid) == unic:
            return
        try:
            coada.control([select.kevent(pid, filter=select.KQ_FILTER_PROC, flags=select.KQ_EV_ADD,
                                         fflags=select.KQ_NOTE_FORK | select.KQ_NOTE_EXIT)], 0)
        except OSError:
            return
        urmarite[pid] = unic

    def asculta():
        while not oprita.is_set():
            try:
                evenimente = coada.control(None, 64, 0.1)
            except OSError:
                return
            for ev in evenimente:
                if ev.fflags & select.KQ_NOTE_FORK:
                    # Evenimentul nu conține PID-ul copilului. Citim arborele cât părintele încă e al lucrării.
                    parinte = identitate_proces(ev.ident)
                    if parinte is not None and parinte[0] == urmarite.get(ev.ident):
                        for copil in descendenti(ev.ident):
                            info = identitate_proces(copil)
                            if info is not None:
                                urmareste(copil, info[0])
                if ev.fflags & select.KQ_NOTE_EXIT:
                    urmarite.pop(ev.ident, None)

    urmareste(os.getpid(), identitate[0])
    fir = threading.Thread(target=asculta, daemon=True)
    fir.start()
    try:
        yield
    finally:
        oprita.set()
        fir.join()
        coada.close()


def pids_utilizator():
    lib = libproc()
    if lib is not None:
        # PROC_UID_ONLY: proc_listpids întoarce octeți, nu numărul de PID-uri.
        loc = 1024
        while True:
            buf = (ctypes.c_int * loc)()
            n = lib.proc_listpids(4, os.geteuid(), buf, ctypes.sizeof(buf))
            if n < ctypes.sizeof(buf):
                return set(buf[:max(0, n // ctypes.sizeof(ctypes.c_int))])
            loc *= 2
    proc = Path("/proc")
    return {int(p.name) for p in proc.iterdir() if p.name.isdecimal()} if proc.is_dir() else set()


def are_marcaj_proces(pid, marcaj):
    """Verifică doar marcajul moștenit la lansare. Mediul citit nu se salvează și nu se afișează."""
    if libproc() is None:
        try:
            cale = Path(f"/proc/{pid}/environ")
            return cale.stat().st_uid == os.geteuid() and marcaj in cale.read_bytes().split(b"\0")
        except OSError:
            return False
    # CTL_KERN, KERN_PROCARGS2: argc, executabil, padding NUL, argumente și apoi variabile.
    sysctl = ctypes.CDLL(None, use_errno=True).sysctl
    nume = (ctypes.c_int * 3)(1, 49, pid)
    # Interogarea fără buffer raportează doar spațiul pentru argumente, fără mediu.
    n = ctypes.c_size_t(os.sysconf("SC_ARG_MAX"))
    buf = ctypes.create_string_buffer(n.value)
    if sysctl(nume, len(nume), buf, ctypes.byref(n), None, 0) or n.value < 5:
        return False
    date = buf.raw[:n.value]
    argc = struct.unpack_from("i", date)[0]
    _, _, rest = date[4:].partition(b"\0")
    campuri = rest.lstrip(b"\0").split(b"\0")
    return marcaj in campuri[argc:]


def procesele_lucrarii(vazute, doar_desprinse=False, marcaj=None):
    """Procesele din arbore, din grupul propriu al jobului sau cu marcajul moștenit de la el."""
    eu = os.getpid()
    grup_propriu = marcaj is None and os.getpgrp() == eu
    marcaj = marcaj or os.environ.get(VAR_LUCRARE_PROCES)
    atasate = set(descendenti(eu))
    gasite = set() if doar_desprinse else atasate.copy()
    pornit = (info_proces(eu) or (None, None))[1]
    if marcaj:
        marcaj = f"{VAR_LUCRARE_PROCES}={marcaj}".encode()
        genealogie = {}
        for pid in pids_utilizator() - atasate - {0, 1, eu}:
            info = info_proces(pid)
            if info is None or (pornit is not None and info[1] < pornit):
                continue
            try:
                in_grup = grup_propriu and os.getpgid(pid) == eu
            except (ProcessLookupError, PermissionError):
                continue
            if in_grup or are_marcaj_proces(pid, marcaj):
                gasite.add(pid)
            elif (identitate := identitate_proces(pid)) is not None and identitate[0]:
                genealogie[pid] = identitate
        parinti = vazute.copy()
        while genealogie:
            ale_lucrarii = {pid for pid, (unic, parinte) in genealogie.items()
                            if unic in parinti or parinte in parinti}
            if not ale_lucrarii:
                break
            gasite.update(ale_lucrarii)
            for pid in ale_lucrarii:
                parinti.add(genealogie.pop(pid)[0])
    return gasite


@contextmanager
def urmareste_arbore_cli():
    """Reține PID-ul și identitatea urmașilor înainte ca subprocess.run să oprească procesul și să îi colecteze codul de ieșire."""
    oprita = threading.Event()
    pid = os.getpid()
    vechi = set(descendenti(pid))
    observate = {}

    def urmareste():
        while not oprita.wait(0.1):
            for copil in set(descendenti(pid)) - vechi:
                if (info := info_proces(copil)) is not None:
                    observate[copil] = info[1]

    fir = threading.Thread(target=urmareste, daemon=True)
    fir.start()
    try:
        yield observate
    finally:
        oprita.set()
        fir.join()


def opreste_procesele(gaseste, ragaz=None):
    """SIGTERM și SIGCONT, apoi SIGKILL după răgaz. Recaută urmașii care se desprind în timpul opririi."""
    ragaz = OPRIRE_RAGAZ if ragaz is None else ragaz
    semnalate = {}

    def trimite(pid, semnal):
        try:
            os.kill(pid, semnal)
        except (ProcessLookupError, PermissionError):
            pass

    termen = time.monotonic() + ragaz
    while True:
        for pid in gaseste() - {0, 1, os.getpid()}:
            info = info_proces(pid)
            if info is not None and (pid not in semnalate or semnalate[pid] != info[1]):
                semnalate[pid] = info[1]
                trimite(pid, signal.SIGTERM)
                trimite(pid, signal.SIGCONT)
        vii = [pid for pid, pornit in semnalate.items() if (info := info_proces(pid)) is not None
               and info[1] == pornit]
        if not vii:
            return 0
        if time.monotonic() >= termen:
            for pid in vii:
                trimite(pid, signal.SIGKILL)
            return len(vii)
        time.sleep(0.1)


def linie_verdict_lucrator(text):
    linii = [x.strip().strip("*`_ ") for x in (text or "").splitlines() if x.strip()]
    return LINIE_REZULTAT.fullmatch(linii[-1]) if linii else None


def verdict_lucrator(text):
    """(True, "") la „REZULTAT: făcut” pe ultima linie nevidă; altfel (False, motivul)."""
    m = linie_verdict_lucrator(text)
    if not m:
        return False, "Răspunsul nu se încheie cu „REZULTAT: făcut” sau „REZULTAT: nefăcut — motivul”."
    if m[1].casefold() == "făcut":
        return True, ""
    return False, "Lucrătorul raportează: nefăcut" + (f" — {m[2].strip()}" if m[2].strip() else "") + "."


def reluare_la(text, acum):
    # Ora fără fus din mesaj e în fusul procesului: CLI-ul care a scris-o e pornit de dirijor, cu același mediu.
    m = ORA.search(text)
    if m:
        h, minut = map(int, m.group(1, 2))
        ampm, zona = (x.lower() if x else None for x in m.group(3, 4))
        if minut < 60 and (1 <= h <= 12 if ampm else h < 24):
            h = h if not ampm else h % 12 + (12 if ampm == "pm" else 0)
            fus = timezone.utc if zona else None
            zi = datetime.fromtimestamp(acum, fus).date()
            # Sarcina 246: prima dată când ceasul arată h:minut după `acum`. Toamna, ora repetată apare de două ori
            # (fold 0 și 1): „at 03:10” citit la 03:50 ora de vară e 03:10 ora de iarnă, peste 20 de minute, nu
            # mâine. Primăvara, o oră care nu există se ia ca înainte (cu fusul de dinaintea trecerii).
            momente = []
            for zile in range(3):
                ceas = datetime.combine(zi + timedelta(days=zile), datetime.min.time()).replace(hour=h, minute=minut)
                ale_zilei = [ts for ts in (ceas.replace(fold=f, tzinfo=fus).timestamp() for f in (0, 1))
                             if datetime.fromtimestamp(ts, fus).replace(tzinfo=None) == ceas]
                momente += ale_zilei or [ceas.replace(tzinfo=fus).timestamp()]
            return min(ts for ts in momente if ts > acum)
    return acum + 30 * 60


@dataclass
class Sarcina:
    nr: str
    fisier: Path
    lucrator: str
    efort: str
    dosar: Path
    depinde: list
    tip: str = ""
    profil: str = ""
    numar: str = ""
    text_ocr: str = ""
    pagini: str = ""
    producator: str = ""
    sursa: str = ""
    impartire: str = ""
    scrie_sistem: bool = False
    prioritate: bool = False
    construieste: tuple = ()
    model: str = ""
    configuratii: tuple = ()
    fisiere: tuple = ()                   # „Schimbă:” (sarcina 66)
    fel: str = ""                         # „Fel:” sau tipul (sarcina 153)
    model_din: str = ""                   # de unde vin modelul și efortul: „antet”, „tabel” sau „implicit”
    efort_din: str = ""
    doar_citire: bool = False             # „Doar citire: da” (sarcina 159)
    baza_separata: bool = False
    date_separate: tuple = ()
    optiuni_agent: tuple = ()
    verifica: str = ""
    timp_maxim: Optional[int] = None
    date: str = ""
    rezolva: dict = field(default_factory=dict)

    @property
    def asteapta_agent(self):
        return bool(self.optiuni_agent and not self.lucrator)

    @property
    def text_liber(self):
        return self.tip not in ("verificare", "productie", "apis-local", "comparatie")

    @property
    def pas_de_scriere(self):
        """După lucrul agentului, dirijorul programează scrierea în banda de date."""
        return self.baza_separata or self.tip in CU_PAS_DE_SCRIERE

    def cli(self, prompt, sesiune, interzise=(), rtk=None, reluare_apis=None, atelier=None, blocate=(),
            in_copie=None):
        """`interzise`: directoarele de date în care sesiunea nu are voie să scrie. Claude le exclude din sandbox;
        agy, doar la „Doar citire” (sarcina 159), prin regulile lui de refuz; la codex rămâne paza de după sarcină.
        Sarcina 179: `atelier` (rădăcina atelierului separat) devine dosar cu drept de scriere la toți trei, ca
        raportul să ajungă în jurnalul de acolo; `blocate` (Echipa veche din Cognito) se interzice la Claude și la
        agy, oricare ar fi felul lucrării; Codex nu are reguli de refuz, deci acolo o blochează drepturile pe disc.
        Sarcina 184: `in_copie` (lista dosarelor reale în care scrie, pe lângă copie: Lucru/ ignorat) înseamnă că
        Codex lucrează în copia lui (`self.dosar`); atelierul nu mai e printre dosarele lui, raportul merge în
        jurnalul din copie."""
        if in_copie is not None:
            adaugate = [str(x) for x in in_copie]
        else:
            adaugate = [str(atelier)] if atelier and not Path(atelier).is_relative_to(self.dosar) else []
        if self.lucrator == "ollama":
            reluare = ["--reluare", str(reluare_apis)] if reluare_apis is not None else []
            return [sys.executable, "-B", str(self.dosar / "Sistem/local/apis_local.py"),
                    "--text-ocr", self.text_ocr, "--pagini", self.pagini, *reluare,
                    "--registru", str(self.dosar / "Sistem/registru_apis.json")]
        if self.lucrator == "codex":
            opt = ["--json", "--skip-git-repo-check", "-c", 'approval_policy="never"',
                   "-c", f'model_reasoning_effort="{self.efort}"'] + (
                       ["-m", self.model] if self.model else [])
            scrieri = ["--sandbox", "workspace-write", "-C", str(self.dosar)]
            scrieri += [x for cale in adaugate for x in ("--add-dir", cale)]
            if sesiune:
                return ["codex", "exec", *scrieri, "resume", *opt, sesiune, RELUA]
            return ["codex", "exec", *scrieri, *opt, prompt]
        if self.lucrator == "claude":
            # 11.12 (sarcina 39): în dontAsk, fără unelte permise, sesiunea n-a avut Bash și Edit. Acum are
            # uneltele de lucru, fără întrebări; Bash rulează în sandbox și scrie doar în directoarele de lucru.
            # --add-dir: folderul de deasupra (Tyto-nou, worktree-urile Cognito-sNN) și /tmp (testele, pe copii).
            # Sarcina 49: --tools, --disable-slash-commands și --strict-mcp-config scot din pornire ce sesiunea
            # nu folosește (~30,7 k → ~13 k tokeni la primul apel). --disable-slash-commands fără --tools ar umfla
            # descrierea lui Workflow (5,7 k → 23,5 k caractere). Opțiunile variadice stau înaintea lui --effort.
            permise, mcp = list(UNELTE_CLAUDE), []
            if not self.baza_separata:
                permise.extend(f"mcp__cognito__{nume}" for nume in ("stare", "sarcina", "jurnal"))
                server = {"type": "stdio", "command": sys.executable,
                          "args": ["-B", str(SCRIPT.with_name("mcp_cognito.py")), "--doar-citire"]}
                mcp = ["--mcp-config", json.dumps({"mcpServers": {"cognito": server}})]
            opt = ["claude", "-p", "--output-format", "stream-json", "--verbose",
                   "--permission-mode", "dontAsk", "--allowedTools", ",".join(permise),
                   "--add-dir", *([str(self.dosar)] if self.baza_separata
                                  else [str(self.dosar.parent), "/tmp", *adaugate]),
                   "--tools", ",".join(UNELTE_SESIUNE), "--disable-slash-commands", "--strict-mcp-config", *mcp,
                   "--effort", self.efort,
                   "--settings", setari_claude(*((str(self.dosar),) if self.baza_separata
                                                  else (str(self.dosar.parent), *SCRIERI_COD, *adaugate)),
                                               *([str(Path(rtk).parent)] if rtk else []),
                                               interzise=tuple(dict.fromkeys((*interzise, *blocate))))]
            if self.model:
                opt += ["--model", self.model]
            return opt + (["--resume", sesiune, RELUA] if sesiune else [prompt])
        verificare = self.tip == "verificare"
        mod = "accept-edits" if verificare else "auto"
        opt = ["--output-format", "stream-json", "--mode", mod, "--sandbox", "--effort", self.efort]
        refuzate = tuple(interzise) if self.doar_citire and not verificare else ()
        refuzate = tuple(dict.fromkeys((*refuzate, *blocate)))
        if refuzate:
            # Sarcina 159: regulile write_file(…) ale lui agy opresc și unealta de scriere, și sandboxul comenzilor.
            opt += ["--settings", setari_agy_doar_citire(refuzate)]
        if not verificare:
            opt += [x for cale in adaugate for x in ("--add-dir", cale)]
        if verificare:
            opt += ["--model", f"gemini-4-neon-{self.efort}"]
            if sesiune:
                opt += ["--conversation", sesiune]
            return ["agy", f"-p={prompt}", *opt]
        # agy: promptul se lipește de opțiune (-p=…); separat, -p ia opțiunea următoare drept prompt (sarcina 17, 11.12)
        return ["agy", f"-p={RELUA if sesiune else prompt}", *opt] + (["--conversation", sesiune] if sesiune else [])

    def cli_verificare(self, pachet, prompt, imagini, schema, sesiune):
        """Un apel fără unelte de scriere: promptul pe stdin, răspunsul JSON după schemă."""
        if self.lucrator == "claude":
            continut = [{"type": "text", "text": prompt}]
            for cale in [] if sesiune else imagini:
                tip = "image/png" if cale.suffix.lower() == ".png" else "image/jpeg"
                continut.append({"type": "image", "source": {"type": "base64", "media_type": tip,
                                 "data": base64.b64encode((pachet / cale).read_bytes()).decode()}})
            intrare = json.dumps({"type": "user", "message": {"role": "user", "content": continut}})
            argv = ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json",
                    "--verbose", "--tools", "", "--strict-mcp-config", "--disable-slash-commands",
                    "--permission-mode", "dontAsk", "--effort", self.efort, "--settings", json.dumps(FARA_MEMORIE),
                    "--json-schema", schema.read_text(encoding="utf-8")] + (["--model", self.model] if self.model else [])
            return argv + (["--resume", sesiune] if sesiune else []), intrare + "\n"
        if self.lucrator == "codex":
            opt = ["--json", "--skip-git-repo-check", "-c", 'approval_policy="never"',
                   "-c", f'model_reasoning_effort="{self.efort}"',
                   "--output-schema", str(schema)]
            opt += ["-m", self.model] if self.model else []
            if sesiune:
                return ["codex", "exec", "resume", "-c", 'sandbox_mode="read-only"', *opt, sesiune, prompt], None
            atasate = [x for cale in imagini for x in ("-i", str(cale))]
            return ["codex", "exec", "--sandbox", "read-only", *opt, *atasate, "-"], prompt
        argv = ["agy", "-p=", "--input-format", "stream-json", "--output-format", "stream-json",
                "--mode", "plan", "--sandbox", "--effort", self.efort, "--model", f"gemini-4-neon-{self.efort}",
                "--settings", SETARI_AGY, "--json-schema", str(schema)]
        intrare = json.dumps({"event": "user", "message": {"content": prompt}}, ensure_ascii=False)
        return argv + (["--conversation", sesiune] if sesiune else []), intrare + "\n"


def consum_tokeni(uz, lucrator):
    """Separă câmpurile care se suprapun în rapoartele native ale CLI-urilor."""
    intrare = uz.get("input_tokens")
    cache = uz.get("cache_read_input_tokens" if lucrator == "claude" else
                   "cached_input_tokens" if lucrator == "codex" else "cache_read_tokens")
    iesire = uz.get("output_tokens")
    rationament = uz.get("reasoning_output_tokens" if lucrator == "codex" else "thinking_tokens")
    if lucrator == "codex" and intrare is not None and cache is not None:
        intrare = max(0, intrare - cache)
    if lucrator == "claude" and intrare is not None:
        intrare += uz.get("cache_creation_input_tokens", 0)
    total = uz.get("total_tokens")
    if intrare is not None and iesire is not None:
        total = intrare + (cache or 0) + iesire
    if iesire is not None and rationament is not None:
        iesire = max(0, iesire - rationament)
    return {"tokeni": total, **dict(zip(CAMPI_CONSUM, (intrare, cache, iesire, rationament)))}


def model_folosit(st):
    """Modelul ultimei încercări a unei sarcini (cel raportat de CLI sau cel cerut), altfel cel cerut la pornire."""
    for incercare in reversed(st.get("incercari") or []):
        if isinstance(incercare, dict) and incercare.get("model"):
            return incercare["model"]
    return st.get("model")


def alegere_text(st):
    """„model sonnet (din tabel, fel explicatii)”: modelul unei sarcini și de unde vine (sarcina 153)."""
    model = model_folosit(st) or MODEL_IMPLICIT
    din = st.get("model_din")
    if din == "tabel":
        return f"model {model} (din tabel" + (f", fel {st['fel']}" if st.get("fel") else "") + ")"
    return f"model {model}" + (" (din antet)" if din == "antet" else "")


def ocoliri_rtk(mesaj):
    """De câte ori scrie agentul `rtk bypass` / `rtk proxy` în comenzile Bash ale unui mesaj (sarcina 62)."""
    continut = mesaj.get("content") if isinstance(mesaj, dict) else None
    numar = 0
    for parte in continut if isinstance(continut, list) else []:
        if isinstance(parte, dict) and parte.get("type") == "tool_use" and isinstance(parte.get("input"), dict):
            comanda_bash = parte["input"].get("command")
            if isinstance(comanda_bash, str):
                numar += len(OCOLIRE_RTK.findall(comanda_bash))
    return numar


def citeste_log(cale, lucrator):
    """Evenimentul terminal al CLI certifică rezultatul, inclusiv după întrerupere."""
    date = {"sesiune": None, "rezultat": None, "limita": "", "supraincarcare": False, "sfarsit": False,
            "structurat": None,
            "citire_esuata": False, "apeluri": None, "model": None, **consum_tokeni({}, lucrator),
            "ocoliri_rtk": 0 if lucrator == "claude" else None, "jurnal_gol": True}
    ture = 0
    mesaj = ""
    usage_final = {}
    usage_partial = {}
    limita_api = False
    if not cale.exists():
        return date
    with cale.open(encoding="utf-8", errors="replace") as f:
        for linie in f:
            if linie.strip():
                date["jurnal_gol"] = False
            e = obiect(linie)
            tip = e.get("type")
            eroare = ""
            uz = None
            # Modelul folosit, când CLI-ul îl spune (claude: evenimentul init și mesajele; ollama: raportul).
            m = e.get("message")
            for model in (e.get("model"), m.get("model") if isinstance(m, dict) else None):
                if isinstance(model, str) and MODEL_VALID.fullmatch(model):
                    date["model"] = model
            if lucrator == "ollama":
                if {"model", "pagini", "candidati", "respinse"} <= e.keys():
                    date.update(rezultat=linie.strip(), sfarsit=True)
                    uz = e.get("tokeni_incercare", {"input_tokens": e.get("tokeni_intrare"),
                                                    "output_tokens": e.get("tokeni_iesire")})
                elif isinstance(e.get("eroare_apis"), str):
                    date["diagnostic"] = e["eroare_apis"]
                    uz = e.get("tokeni_incercare")
                elif linie.strip():
                    date["diagnostic"] = linie.strip()
            elif lucrator == "codex" and (tip or isinstance(e.get("error"), dict)):
                if tip == "thread.started":
                    date["sesiune"] = e.get("thread_id")
                item = e.get("item")
                if tip == "item.completed" and isinstance(item, dict) and item.get("type") == "agent_message":
                    mesaj = item.get("text", "")
                if tip == "turn.completed":
                    date.update(rezultat=mesaj or None, sfarsit=True, succes=True)
                elif tip == "turn.failed":
                    date.update(rezultat=None, succes=False)
                if tip in ("error", "turn.failed", None):
                    eroare = e.get("error") or e.get("message", "")
                    if isinstance(eroare, dict) and isinstance(eroare.get("message"), str):
                        cod_eroare = eroare.get("code") or eroare.get("type") or ""
                        if cod_eroare not in ("usage_limit_reached", "quota_exceeded", "insufficient_quota"):
                            eroare = eroare["message"]
                if tip in ("turn.completed", "turn.failed", "error"):
                    uz = e.get("usage")
                if tip in ("turn.completed", "turn.failed"):
                    ture += 1
            elif lucrator == "claude" and tip:
                date["sesiune"] = e.get("session_id") or date["sesiune"]
                if any(e.get(k) == v for k, v in LIMITA_API.items()):
                    limita_api = True
                    parametri = e.get("api_error_params")
                    parametri = parametri if isinstance(parametri, dict) else {}
                    info = parametri.get("rate_limit_info")
                    resetare = info.get("resetsAt") if isinstance(info, dict) else None
                    text = next((x for x in (e.get("result"), parametri.get("plan_limit_line"))
                                 if isinstance(x, str) and x.strip()), "")
                    if not date["limita"] or date["supraincarcare"] or ORA.search(text):
                        date["limita"] = text or "usage limit (" + str(e.get("api_error") or 429) + ")"
                        date["supraincarcare"] = False
                    if type(resetare) in (int, float) and resetare > 0:
                        date["reluare"] = float(resetare)
                if e.get("error"):
                    eroare = e.get("message") or e["error"]
                if tip == "result":
                    date["sfarsit"] = True
                    uz = e.get("usage")
                    if e.get("is_error") or e.get("subtype") != "success":
                        date.update(rezultat=None, structurat=None, succes=False)
                        eroare = e.get("errors") or e.get("result") or eroare
                    else:
                        date["succes"] = True
                        date["rezultat"] = e.get("result") or None
                        date["structurat"] = e.get("structured_output")
                elif tip == "assistant":
                    m = e.get("message")
                    if isinstance(m, dict) and m.get("id") and isinstance(m.get("usage"), dict):
                        usage_partial[m["id"]] = m["usage"]
                    date["ocoliri_rtk"] += ocoliri_rtk(m)
            elif lucrator == "agy" and e.get("event"):
                if e["event"] == "init":
                    date["sesiune"] = e.get("conversation_id")
                if e["event"] == "step_update" and isinstance(e.get("step_update"), dict):
                    pas = e["step_update"]
                    instrument = pas.get("tool_name")
                    if not instrument and isinstance(pas.get("tool_info"), dict):
                        instrument = pas["tool_info"].get("name")
                    if pas.get("state") == "ERROR" and instrument == "read_file":
                        date["citire_esuata"] = True
                    # Și pasul oprit cu ERROR (de pildă la plafonul de ieșire) a consumat tokeni.
                    if (pas.get("state") in ("DONE", "ERROR") and isinstance(pas.get("usage"), dict)
                            and type(pas.get("step_index")) is int):
                        usage_partial[pas["step_index"]] = pas["usage"]
                if e["event"] == "result" and isinstance(e.get("result"), dict):
                    e = e["result"]
                    date["sesiune"] = e.get("conversation_id") or date["sesiune"]
                    date["sfarsit"] = True
                    uz = e.get("usage")
                    refuzuri = e.get("denied_actions")
                    if isinstance(refuzuri, list) and any(
                        (actiune.get("action") if isinstance(actiune, dict) else actiune) == "read_file"
                        for actiune in refuzuri
                    ):
                        date["citire_esuata"] = True
                    if e.get("status") == "SUCCESS":
                        date.update(rezultat=e.get("response") or None, succes=True,
                                    structurat=e.get("structured_output"))
                    else:
                        date.update(rezultat=None, structurat=None, succes=False)
                        eroare = e.get("error") or ""
            elif not e:
                eroare = linie
            if isinstance(uz, dict):
                usage_final.update({k: v for k, v in uz.items() if type(v) is int and v >= 0})
            diagnostic = str(date.get("diagnostic", "") if lucrator == "ollama" else eroare)
            if diagnostic.strip():
                if ERORI_PERMANENTE.search(diagnostic):
                    date["eroare_permanenta"] = True
                if ERORI_TRECATOARE.search(diagnostic):
                    date["eroare_trecatoare"] = diagnostic.strip()[:500]
            text_final = date.get("rezultat") or (mesaj if lucrator == "codex" else "")
            if re.search(r"^\s*[*`_ ]*REZULTAT:", diagnostic, re.M | re.I) or (
                    isinstance(text_final, str) and re.search(r"^\s*[*`_ ]*REZULTAT:", text_final, re.M | re.I)):
                date["are_verdict"] = True
            if isinstance(text_final, str) and re.search(
                    r"^\s*[*`_ ]*REZULTAT:\s*nefăcut\b", text_final, re.M | re.I):
                date["eroare_permanenta"] = True
            limita_cont = LIMITA_CONT.search(diagnostic)
            if SUPRAINCARCARE.search(diagnostic) and not limita_cont:
                # O linie generică despre HTTP 429 poate însoți mesajul concret din aceeași încercare.
                if not limita_api and not LIMITA_CONT.search(date["limita"]):
                    date.update(limita=diagnostic, supraincarcare=True)
            elif LIMITA.search(diagnostic) and (not date["limita"] or (limita_cont and date["supraincarcare"])
                                                or ORA.search(diagnostic)):
                date.update(limita=diagnostic, supraincarcare=False)
    partial = Counter()
    for uz in usage_partial.values():
        partial.update({k: v for k, v in uz.items() if type(v) is int and v >= 0})
    # La agy, `usage` final al unei conversații reluate (--conversation) cumulează toate turele ei
    # (măsurat 11.12, sarcina 36): consumul apelului e suma pașilor lui, când există.
    uz = dict(partial) if lucrator == "agy" and partial else {**partial, **usage_final}
    date.update(consum_tokeni(uz, lucrator))
    # Apelurile la model: pașii cu consum propriu (agy, claude), turele (codex), altfel unul pe rezultat.
    date["apeluri"] = len(usage_partial) or ture or (1 if date["sfarsit"] or usage_final else None)
    if date.get("succes"):
        date.update(limita="", supraincarcare=False)
        date.pop("reluare", None)
    return date


def tokeni_ccusage(lucrator, incercari):
    surse = ("antigravity", "gemini") if lucrator == "agy" else (lucrator,)
    zi = datetime.fromtimestamp(incercari[0]["inceput"]).strftime("%Y%m%d")
    sesiuni = {x["sesiune"] for x in incercari if x["sesiune"]}
    gasite = {}
    for sursa in surse if sesiuni else ():
        try:
            r = comanda("ccusage", sursa, "session", "--json", "--offline", "--since", zi)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if r.returncode == 0:
            for rand in obiect(r.stdout).get("sessions", []):
                sid, total = rand.get("sessionId"), rand.get("totalTokens")
                if sid in sesiuni and isinstance(total, int) and total > 0:
                    gasite.setdefault(sid, total)
        if sesiuni <= gasite.keys():
            break
    valori = list(gasite.values())
    valori += [x["tokeni"] for x in incercari if x["sesiune"] not in gasite]
    cunoscute = [valoare for valoare in valori if valoare is not None]
    return sum(cunoscute) if cunoscute else "?"


def imagini_pachet(pachet):
    pachet = pachet.resolve()
    markdown = (pachet / "pachet.md").read_text(encoding="utf-8")
    imagini = []
    for link in IMAGINE.finditer(markdown):
        referinta = Path(link[1] or link[2])
        cale = (pachet / referinta).resolve()
        if referinta.is_absolute() or ".." in referinta.parts or pachet not in cale.parents or not cale.is_file():
            raise ValueError(f"Imagine citată indisponibilă în pachet: {referinta}")
        if referinta not in imagini:
            imagini.append(referinta)
    return imagini


def citeste_verdicte(pachet, sablon, fixe=None):
    cale = pachet / VERDICTE
    if cale.is_symlink() or not cale.is_file():
        raise ValueError(f"{cale} trebuie să fie un fișier din pachet.")
    verdicte = json.loads(cale.read_text(encoding="utf-8"), object_pairs_hook=obiect_fara_dubluri)
    if not isinstance(verdicte, dict) or verdicte.keys() != sablon.keys() or any(
        not isinstance(rand, dict)
        or rand.get("amprenta") != sablon[id_]["amprenta"]
        or not isinstance(rand.get("cheia_din_sursa"), str)
        or not CHEIE.fullmatch(rand["cheia_din_sursa"])
        for id_, rand in verdicte.items()
    ):
        raise ValueError(f"{cale} are ID-uri, amprente sau chei incomplete ori nevalide.")
    if fixe is not None and any(
        rand["cheia_din_sursa"] != fixe[id_]
        or rand.get("verdict") not in ("ok", "corectura", "respinsa")
        or not isinstance(rand.get("motiv"), str) or not rand["motiv"].strip()
        or type(rand.get("pagina")) is not int or rand["pagina"] < 1
        for id_, rand in verdicte.items()
    ):
        raise ValueError(f"{cale} are chei modificate ori verdicte incomplete sau nevalide.")
    return verdicte


def schema_etapa(ids, etapa):
    text = {"type": "string"}
    if etapa == 1:
        rand = {"type": "object", "properties": {"cheia_din_sursa": {"type": "string", "pattern": "^A?B?C?D?E?$"}},
                "required": ["cheia_din_sursa"], "additionalProperties": False}
    else:
        varianta = {"type": "object", "properties": {
            "litera": {"type": "string", "enum": LITERE}, "text": text, "corecta": {"type": "boolean"},
            "justificare": text, "pagina": {"type": "integer"}},
            "required": ["litera", "text", "corecta", "justificare", "pagina"], "additionalProperties": False}
        rand = {"type": "object", "properties": {
            "verdict": {"type": "string", "enum": ["ok", "corectura", "respinsa"]}, "motiv": text,
            "pagina": {"type": "integer"},
            "variante_corectate": {"anyOf": [{"type": "array", "items": varianta}, {"type": "null"}]}},
            "required": ["verdict", "motiv", "pagina", "variante_corectate"], "additionalProperties": False}
    return {"type": "object", "properties": {i: rand for i in ids}, "required": list(ids),
            "additionalProperties": False}


def configuratii_comparatie(text, nume):
    """„agy/high, claude/medium/sonnet, codex/high” → ((agent, efort, model), …); modelul "" = implicit."""
    rezultat = []
    for bucata in filter(None, (x.strip() for x in re.split(r"[,;]", text))):
        parti = [x.strip() for x in bucata.split("/")]
        agent, efort, model = (parti + ["", ""])[:3] if len(parti) <= 3 else ("", "", "")
        if agent not in VERIFICATORI or efort not in EFORTURI or (
                model and not (agent in CU_MODEL and MODEL_VALID.fullmatch(model))):
            raise ValueError(f"Configurație nevalidă „{bucata}” în {nume}: agent/efort[/model], cu agentul agy, "
                             f"claude sau codex, efortul {', '.join(EFORTURI)} și modelul doar la claude sau codex.")
        if (agent, efort, model) in rezultat:
            raise ValueError(f"Configurația „{bucata}” apare de două ori în {nume}.")
        rezultat.append((agent, efort, model))
    if len(rezultat) < 2:
        raise ValueError(f"Comparația cere cel puțin două configurații în câmpul {CAMP_CONFIGURATII}, în {nume}.")
    return tuple(rezultat)


def setari_comparatie(s):
    """Ce trebuie să rămână la fel într-o comparație pornită: profilul, numărul, dosarul, configurațiile."""
    return [s.profil, s.numar, str(s.dosar), [list(c) for c in s.configuratii]]


def eticheta_configuratie(agent, efort, model):
    return "/".join(filter(None, (agent, efort, model)))


def nume_configuratie(agent, efort, model):
    """Numele pentru Andrei: „Claude (sonnet), efort mediu”."""
    return f"{VERIFICATORI[agent].split(' (')[0].split()[0]}{f' ({model})' if model else ''}, {EFORT_ROMANESC[efort]}"


def nota_chei(harta):
    """Lista cheilor de schemă care diferă de ID-urile grilelor (sau nimic)."""
    if all(i == k for i, k in harta.items()):
        return []
    return ["## Cheile răspunsului\n\nÎn răspuns și mai jos, grila se numește după cheia din stânga; "
            "ID-ul ei din pachet e în dreapta.\n" + "\n".join(f"- {k} = {i}" for i, k in harta.items() if i != k) + "\n"]


def nota_imagini(imagini, lucrator):
    if not imagini:
        return []
    return [(IMAGINI_AGY if lucrator == "agy" else IMAGINI_ATASATE).format(nume=", ".join(str(x) for x in imagini))]


def durata_scurta(secunde):
    secunde = round(secunde or 0)
    return f"{secunde // 60} min {secunde % 60:02d} s" if secunde >= 60 else f"{secunde} s"


def durata_asteptare(secunde):
    """Sarcina 159: „40 s”, „12 min”, „2 h 05 min”."""
    secunde = round(max(0, secunde or 0))
    if secunde < 60:
        return f"{secunde} s"
    minute = secunde // 60
    return f"{minute // 60} h {minute % 60:02d} min" if minute >= 60 else f"{minute} min"


def schema_productie(parte):
    """Schema răspunsului pentru o parte a capitolului; „corectie” are toate câmpurile opționale."""
    text, intreg, da_nu = {"type": "string"}, {"type": "integer"}, {"type": "boolean"}

    def ob(cerute, optionale=None, inchis=True):
        s = {"type": "object", "properties": {**cerute, **(optionale or {})}, "required": list(cerute)}
        if inchis:
            s["additionalProperties"] = False
        return s

    def lista(element, n=None):
        return {"type": "array", "items": element, **({"minItems": n, "maxItems": n} if n else {})}

    texte = lista(text)
    varianta = ob({"text": text, "corecta": da_nu, "justificare": text, "pagina": intreg})
    fisa = ob({}, {"glosa": text, "definitie": text, "clasa": text, "categorie": text, "forma_lunga": text,
                   "nume_lexic": text, "origine": text, "descompunere": text, "sinonime": texte, "lexic": da_nu},
              inchis=False)
    campuri = {
        "materie": text,
        "surse": lista(ob({"id": text, "fisier": text, "autor": text, "titlu": text, "fel": text},
                          {"an": intreg, "editia": text, "limba": text, "are_text": da_nu}, inchis=False)),
        "sectiuni": lista(ob({"id": text, "sursa": text, "titlu": text, "pagina_de": intreg, "pagina_la": intreg},
                             {"parinte": text, "decalaj_pdf": intreg, "ordine": intreg})),
        "lot": ob({"surse": text, "elemente": lista(ob(
            {"element": text, "tip": {"type": "string", "enum": TIPURI_APIS}, "sens": text, "sursa": text},
            {"subtip": text, "completare": da_nu, "alt_sens": da_nu, "lexic": da_nu, "forma_lunga": text,
             "sinonime": texte, "fisa": fisa}, inchis=False))}, {"presupune": text}),
        "texte": lista(ob({"sursa": text, "pagina": intreg, "text": text})),
        "cerinte": lista(ob({"id": text, "sectiune": text, "pagina": intreg, "text": text, "tip": text},
                            {"element": text})),
        "grile": lista(ob({"id": text, "rang": {"type": "string", "enum": RANGURI_GRILA}, "cerinte": texte,
                           "enunt": text, "pas_decisiv": text, "variante": lista(varianta, 5)})),
        "date": ob({"itemi": lista(ob({"id": text, "modul": text}, {
            "tip": {"type": "string", "enum": TIPURI_DATE}, "intrebare": text, "raspuns": text, "variante": texte, "leg": text, "context": text,
            "sursa": text, "ref": text, "accepta": texte, "surse": texte}, inchis=False))}, {
            "module": {"type": "object"}, "casete": {"type": "object"}, "surse": texte,
            "proveniente": lista(ob({"id": text, "sursa": text}, {"surse": texte}))}),
    }
    if parte == "corectie":
        return ob({}, {**campuri, "elimina": texte})
    cerute, optionale = PARTI[parte]
    return ob({k: campuri[k] for k in cerute}, {k: campuri[k] for k in optionale})


def schema_codex(schema):
    """În schema strictă, câmpurile opționale cer null. Dicționarele cu chei libere vin ca șiruri JSON."""
    if schema.get("type") == "array":
        return {**schema, "items": schema_codex(schema["items"])}
    if schema.get("type") != "object":
        return schema
    if "properties" not in schema:
        return {"type": "string", "description": "Dicționar ca obiect JSON serializat într-un șir."}
    campuri = {}
    for cheie, valoare in schema["properties"].items():
        strict = schema_codex(valoare)
        campuri[cheie] = strict if cheie in schema["required"] else {"anyOf": [strict, {"type": "null"}]}
    return {"type": "object", "properties": campuri, "required": list(campuri), "additionalProperties": False}


def raspuns_productie_codex(doc, schema):
    """Revine la formatul comun al pachetului după decodarea schemei Codex."""
    if isinstance(doc, list) and schema.get("type") == "array":
        return [raspuns_productie_codex(x, schema["items"]) for x in doc]
    if schema.get("type") != "object":
        return doc
    if "properties" not in schema:
        if isinstance(doc, str):
            return raspuns_json({"rezultat": doc})
        return doc
    if not isinstance(doc, dict):
        return doc
    return {k: raspuns_productie_codex(v, schema["properties"].get(k, {}))
            for k, v in doc.items() if v is not None or k in schema["required"]}


def erori_parte(doc, parte):
    """Controlul de formă al unei părți; conținutul îl judecă proba importului."""
    if parte == "corectie":
        cerute, optionale = PARTI["tot"]
        permise = {*cerute, *optionale, "elimina"}
        erori = [f"câmp necunoscut {k}" for k in doc if k not in permise]
        if not any(k in doc for k in permise):
            erori.append("corectura nu schimbă nimic")
        return erori
    cerute, optionale = PARTI[parte]
    erori = [f"lipsește câmpul {k}" for k in cerute if k not in doc]
    erori += [f"câmp nepermis în această parte: {k}" for k in doc if k not in (*cerute, *optionale)]
    for k in ("sectiuni", "cerinte", "grile"):
        if k in doc and (not isinstance(doc[k], list) or not doc[k]):
            erori.append(f"{k} trebuie să fie o listă nevidă")
    return erori


def uneste_lista(vechi, noi, cheie, elimina):
    rezultat = [x for x in vechi if not (isinstance(x, dict) and cheie(x) in elimina)]
    pozitii = {cheie(x): i for i, x in enumerate(rezultat) if isinstance(x, dict)}
    for x in noi if isinstance(noi, list) else []:
        if isinstance(x, dict) and cheie(x) in pozitii:
            rezultat[pozitii[cheie(x)]] = x
        else:
            rezultat.append(x)
    return rezultat


def aplica_corectie(doc, cor):
    """Corectura trimite doar obiectele schimbate; le pune în locul celor cu același ID."""
    elimina = set(x for x in cor.get("elimina", []) if isinstance(x, str))
    id_ = lambda x: x.get("id")
    for k in ("sectiuni", "cerinte", "grile", "surse"):
        if k in cor or elimina:
            doc[k] = uneste_lista(doc.get(k, []), cor.get(k, []), id_, elimina)
    if "texte" in cor:
        doc["texte"] = uneste_lista(doc.get("texte", []), cor["texte"], lambda x: (x.get("sursa"), x.get("pagina")), ())
    if "materie" in cor:
        doc["materie"] = cor["materie"]
    if "lot" in cor or elimina:
        lot, nou = doc.setdefault("lot", {"surse": "", "elemente": []}), cor.get("lot", {})
        lot.update({k: v for k, v in nou.items() if k != "elemente"})
        lot["elemente"] = uneste_lista(lot.get("elemente", []), nou.get("elemente", []),
                                       lambda x: x.get("element"), elimina)
    if "date" in cor or elimina:
        date, nou = doc.setdefault("date", {"itemi": []}), cor.get("date", {})
        for k in ("itemi", "proveniente"):
            if k in nou or elimina:
                date[k] = uneste_lista(date.get(k, []), nou.get(k, []), id_, elimina)
        for k in ("module", "casete"):
            if isinstance(nou.get(k), dict):
                date[k] = {**date.get(k, {}), **nou[k]}
        if "surse" in nou:
            date["surse"] = nou["surse"]
    for k in ("surse", "texte"):
        if k in doc and not doc[k]:
            doc.pop(k)
    return doc


def scanuri_pachet(pachet):
    """Scanurile la care trimite pachetul de producție (legături spre pagini/*.png)."""
    pachet = pachet.resolve()
    imagini = []
    for link in SCAN.finditer((pachet / "pachet.md").read_text(encoding="utf-8")):
        cale = Path(link[1])
        if ".." in cale.parts or not (pachet / cale).is_file():
            raise ValueError(f"Scan citat indisponibil în pachet: {cale}")
        if cale not in imagini:
            imagini.append(cale)
    return imagini


def raspuns_json(citit):
    """Răspunsul structurat al CLI ori textul final ca JSON; altfel ValueError."""
    if isinstance(citit.get("structurat"), dict):
        return citit["structurat"]
    text = (citit.get("rezultat") or "").strip()
    gard = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.S)
    if gard:
        text = gard[1]
    if not text:
        raise ValueError("răspunsul este gol")
    try:
        doc = json.loads(text, object_pairs_hook=obiect_fara_dubluri)
    except ValueError as e:
        raise ValueError(f"răspunsul nu este JSON valid ({e})") from None
    if not isinstance(doc, dict):
        raise ValueError("răspunsul trebuie să fie un obiect JSON indexat după ID-ul grilei")
    return doc


def erori_raspuns(doc, ids, etapa):
    erori = [f"lipsește ID-ul {i}" for i in ids if i not in doc]
    erori += [f"ID necunoscut {i}" for i in doc if i not in ids]
    campuri = {"cheia_din_sursa"} if etapa == 1 else {"verdict", "motiv", "pagina", "variante_corectate"}
    for i in [i for i in ids if i in doc]:
        v = doc[i]
        if not isinstance(v, dict):
            erori.append(f"{i}: valoarea trebuie să fie un obiect")
            continue
        straine = set(v) - campuri
        if straine:
            erori.append(f"{i}: câmpuri nepermise {sorted(straine)}")
        if etapa == 1:
            if not isinstance(v.get("cheia_din_sursa"), str) or not CHEIE.fullmatch(v["cheia_din_sursa"]):
                erori.append(f"{i}: cheia_din_sursa cere litere distincte A–E în ordine alfabetică sau \"\"")
            continue
        verdict, corectate = v.get("verdict"), v.get("variante_corectate")
        if verdict not in ("ok", "corectura", "respinsa"):
            erori.append(f"{i}: verdict trebuie să fie ok, corectura sau respinsa")
        if not isinstance(v.get("motiv"), str) or not v["motiv"].strip():
            erori.append(f"{i}: motiv lipsă")
        if type(v.get("pagina")) is not int or v["pagina"] < 1:
            erori.append(f"{i}: pagina trebuie să fie un întreg pozitiv")
        if verdict == "corectura":
            if not isinstance(corectate, list) or not corectate or any(
                not isinstance(x, dict) or set(x) != {"litera", "text", "corecta", "justificare", "pagina"}
                or x["litera"] not in LITERE or type(x["corecta"]) is not bool or type(x["pagina"]) is not int
                for x in corectate
            ):
                erori.append(f"{i}: corectura cere variante_corectate cu litera, text, corecta, justificare, pagina")
        elif corectate not in (None, []):
            erori.append(f"{i}: variante_corectate se dau doar la corectura")
    return erori


def cheie_model_limita(agent, model):
    if not isinstance(model, str) or not model.strip() or model == MODEL_IMPLICIT:
        return None
    cheie = re.sub(r"[^a-z0-9]+", "-", model.casefold().split("[", 1)[0]).strip("-")
    if agent == "claude":
        familie = re.fullmatch(r"(?:claude-)?(?:\d+-)?(fable|opus|sonnet|haiku)(?:-\d+)*", cheie)
        if familie:
            return familie[1]
    return cheie or None


def model_limita_cli(agent, citit, model):
    text = citit["limita"]
    if agent == "claude":
        explicit = re.search(r"\b(fable|opus|sonnet|haiku)(?:[ .-]\d+)* (?:only|limit)\b", text, re.I)
        if explicit:
            return explicit[1].casefold()
    for nume in (citit["model"], model):
        cheie = cheie_model_limita(agent, nume)
        if cheie and re.search(rf"(?<![\w-]){re.escape(nume)} (?:only|limit)\b", text, re.I):
            return cheie
    return None


def termen_limita(citit, acum):
    reset = citit.get("reluare", 0)
    return reset if acum < reset <= acum + 7 * 86400 else reluare_la(citit["limita"], acum)


def pauza_supraincarcare(incercari):
    """Sarcina 255: câte secunde se așteaptă după o supraîncărcare: SUPRAINCARCARE_PAUZA pentru fiecare încercare
    supraîncărcată la rând de la sfârșitul listei (cu cea de acum), cel mult SUPRAINCARCARE_MAX."""
    la_rand = 0
    for x in reversed(incercari):
        if not x.get("supraincarcare"):
            break
        la_rand += 1
    return min(SUPRAINCARCARE_MAX, SUPRAINCARCARE_PAUZA * max(1, la_rand))


def text_supraincarcare(agent, pana, acum=None):
    return f"{agent}: furnizorul e supraîncărcat (429), reiau la {ora_scurta(pana, acum)}"


def text_limita(agent, model, pana, acum=None):
    nume = model.capitalize() if model in ("fable", "opus", "sonnet", "haiku") else model
    cine = f"{agent}, model {nume}" if model else agent
    return f"{cine} la limită până la {ora_scurta(pana, acum)}"


def fereastra(nume, ramas, reset, acum):
    """„5 h: 50% (reset 17:45)”; fereastra trecută e plină din nou."""
    if reset and reset <= acum:
        return f"{nume}: plină (resetată la {ora_scurta(reset, acum)})"
    return f"{nume}: {ramas:.0f}%" + (f" (reset {ora_scurta(reset, acum)})" if reset else "")


# Cotele (sarcina 47): {"sesiune": {"ramas": %, "reset": ts}|None, "saptamana": …, "sursa", "citita", "lipsa"}.
# „lipsa” spune, pe înțeles, de ce lipsește cota și ce o rezolvă; Stare.md primește textul din cota_text().
FERESTRE = (("sesiune", "5 h"), ("saptamana", "săpt."))
CODEXBAR_APP = Path("/Applications/CodexBar.app/Contents/Helpers/CodexBarCLI")
# Agentul → furnizorii CodexBar (`codexbar usage --format json`), în ordinea preferinței.
PROVIDERI_CODEXBAR = {"claude": ("claude",), "codex": ("codex",), "agy": ("antigravity", "gemini")}


def cota(sursa, sesiune=None, saptamana=None, citita=None, lipsa=None, modele=None):
    rezultat = {"sesiune": sesiune, "saptamana": saptamana, "sursa": sursa, "citita": citita or time.time(),
                "lipsa": lipsa}
    if modele:
        rezultat["modele"] = modele
    return rezultat


def cota_text(c, acum=None):
    """Textul de o linie din Stare.md: „5 h: 97% (reset 21:10) · săpt.: 6% (reset 15.12 16:37)”."""
    if not isinstance(c, dict):
        return None
    acum = acum or time.time()
    parti = [fereastra(nume, c[cheie]["ramas"], c[cheie].get("reset"), acum)
             for cheie, nume in FERESTRE if isinstance(c.get(cheie), dict)]
    if not parti:
        return None
    text = " · ".join(parti)
    if c.get("sursa") == "jurnalele Codex" and c.get("citita"):
        text += f"; citită {ora_scurta(c['citita'], acum)}"
    return text


def moment(valoare):
    """Ora unui reset: secunde (sau milisecunde) epoch ori text ISO 8601; altfel None."""
    if isinstance(valoare, (int, float)) and not isinstance(valoare, bool):
        return valoare / 1000 if valoare > 1e11 else float(valoare)
    if isinstance(valoare, str) and valoare:
        try:
            return datetime.fromisoformat(valoare.replace("Z", "+00:00")).timestamp()
        except ValueError:
            return None
    return None


def cale_codexbar():
    """Comanda CodexBar: COGNITO_CODEXBAR (gol = fără), `codexbar` din PATH, apoi binarul din aplicație."""
    ales = os.environ.get("COGNITO_CODEXBAR")
    if ales is not None:
        return ales or None
    return shutil.which("codexbar") or (str(CODEXBAR_APP) if os.access(CODEXBAR_APP, os.X_OK) else None)


def cota_fereastra_codexbar(cadru, citita=None, orizont=None):
    """Fereastra {ramas, reset}. Fără `resetsAt`, resetul se citește din `resetDescription`, în fusul scris
    acolo, față de ora citirii (sarcina 253); un text de necitit lasă resetul necunoscut."""
    if not isinstance(cadru, dict) or cadru.get("usageKnown") is False:
        return None
    w = cadru["window"] if isinstance(cadru.get("window"), dict) else cadru
    if w.get("usageKnown") is False:
        return None
    ramas = estimari.numar(w.get("remainingPercent"))
    folosit = estimari.numar(w.get("usedPercent"))
    if ramas is None and folosit is None:
        return None
    if ramas is None:
        ramas = 100.0 - folosit
    reset = estimari.moment(w.get("resetsAt"))
    if reset is None:
        reset = estimari.moment(cadru.get("resetsAt"))
    text = estimari.camp(w.get("resetDescription")) or estimari.camp(cadru.get("resetDescription"))
    if reset is None and text:
        minute = estimari.numar(w.get("windowMinutes"))
        reset = estimari.reset_din_text(text, citita or time.time(), minute * 60 if minute else orizont)
    f = {"ramas": max(0.0, min(100.0, ramas)), "reset": reset}
    if estimari.moment(w.get("resetsAt")) is None and estimari.moment(cadru.get("resetsAt")) is None and text:
        f["resetDescription"] = text
    return f


def ferestre_codexbar(usage, citita=None):
    """Fereastra de sesiune (≤ o zi) și cea săptămânală din `usage` (primary, secondary, tertiary)."""
    gasite = {}
    for pozitie, cheie in enumerate(("primary", "secondary", "tertiary")):
        cadru = usage.get(cheie)
        orizont = estimari.ORIZONT_TEXT.get(("sesiune", "saptamana", None)[pozitie])
        f = cota_fereastra_codexbar(cadru, citita, orizont)
        if f is None:
            continue
        w = cadru["window"] if isinstance(cadru.get("window"), dict) else cadru
        minute = estimari.numar(w.get("windowMinutes"))
        if minute:
            fel = "sesiune" if minute <= 24 * 60 else "saptamana" if minute >= 6 * 24 * 60 else None
        else:
            fel = ("sesiune", "saptamana", None)[pozitie]
        if fel:
            gasite.setdefault(fel, f)
    return gasite


def modele_codexbar(agent, usage, citita=None):
    extra = usage.get("extraRateWindows")
    if not isinstance(extra, list):
        return {}
    modele = {}
    for cadru in extra:
        if not isinstance(cadru, dict):
            continue
        titlu = estimari.camp(cadru.get("title")) or ""
        ident = estimari.camp(cadru.get("id")) or ""
        nume = cadru.get("model")
        if not isinstance(nume, str):
            # Ferestrele suplimentare pot descrie și funcții fără legătură cu modelele.
            scoped = re.fullmatch(r"claude-weekly-scoped-(.+)", ident) if agent == "claude" else None
            only = re.fullmatch(r"(.+) only", titlu, re.I)
            spark = agent == "codex" and re.match(r"^(?:GPT[- ]5[. -]3[- ]Codex[- ]Spark|Codex Spark|Spark)\b",
                                                  titlu, re.I)
            nume = scoped[1] if scoped else only[1] if only else "gpt-5.3-codex-spark" if spark else None
        cheie = cheie_model_limita(agent, nume)
        f = cota_fereastra_codexbar(cadru, citita)
        if cheie and f:
            modele.setdefault(cheie, []).append(f)
    return modele


def cote_codexbar():
    """Cotele din `codexbar usage --format json`: {agent: cota}. Agentul fără cotă primește „lipsa”.
    None dacă CodexBar nu e instalat."""
    cli = cale_codexbar()
    if not cli:
        return None
    try:
        r = comanda(cli, "usage", "--format", "json", timeout=90)
        intrari = json.loads(r.stdout)
    except (OSError, subprocess.SubprocessError, ValueError):
        intrari = None
    if not isinstance(intrari, list):
        motiv = "CodexBar nu a răspuns; deschide aplicația CodexBar din bara de meniu"
        return {agent: cota("CodexBar", lipsa=motiv) for agent in PROVIDERI_CODEXBAR}
    pe_furnizor = {x.get("provider"): x for x in intrari if isinstance(x, dict)}
    rezultat = {}
    for agent, furnizori in PROVIDERI_CODEXBAR.items():
        erori = []
        for furnizor in furnizori:
            x = pe_furnizor.get(furnizor)
            if not x:
                continue
            usage = x.get("usage") if isinstance(x.get("usage"), dict) else {}
            citita = estimari.moment(usage.get("updatedAt")) or time.time()
            ferestre = ferestre_codexbar(usage, citita)
            modele = modele_codexbar(agent, usage, citita)
            if ferestre or modele:
                c = cota("CodexBar", citita=citita, modele=modele, **ferestre)
                primara = usage.get("primary") or {}
                if isinstance(primara, dict):
                    primara = primara.get("window") or primara
                minute = estimari.numar(primara.get("windowMinutes")) if isinstance(primara, dict) else None
                if (agent == "codex" and ferestre.keys() == {"saptamana"} and minute is not None
                        and minute >= 6 * 24 * 60 and not usage.get("secondary") and not usage.get("tertiary")):
                    c["doar_saptamanala"] = True
                rezultat[agent] = c
                break
            eroare = x.get("error", {}).get("message") if isinstance(x.get("error"), dict) else None
            erori.append(" ".join(str(eroare or x.get("diagnostic") or "fără date de cotă").split())[:160].rstrip("."))
        else:
            motiv = (f"CodexBar: {erori[0]}. Deschide CodexBar și verifică autentificarea"
                     if erori else "CodexBar nu urmărește acest agent; activează-l în setările CodexBar")
            rezultat[agent] = cota("CodexBar", lipsa=motiv)
    return rezultat


def cota_codex():
    """Ultimul `rate_limits` pe care Codex l-a scris în jurnalele lui (~/.codex/sessions)."""
    sesiuni = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "sessions"
    try:
        fisiere = sorted(sesiuni.rglob("*.jsonl"), key=lambda f: f.stat().st_mtime, reverse=True)[:15]
    except OSError:
        return None
    for f in fisiere:
        try:
            linii = f.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for linie in reversed(linii):
            if '"rate_limits"' not in linie or '"limit_id":"codex"' not in linie.replace(" ", ""):
                continue
            e = obiect(linie)
            stiva, limite = [e], None
            while stiva and limite is None:
                x = stiva.pop()
                if isinstance(x, dict):
                    if isinstance(x.get("rate_limits"), dict):
                        limite = x["rate_limits"]
                    stiva.extend(x.values())
            if not limite or not isinstance(limite.get("primary"), dict):
                continue
            ferestre = {}
            for cheie, implicit in (("primary", "sesiune"), ("secondary", "saptamana")):
                fer = limite.get(cheie)
                if isinstance(fer, dict) and isinstance(fer.get("used_percent"), (int, float)):
                    minute = estimari.numar(fer.get("window_minutes"))
                    fel = ("saptamana" if minute >= 6 * 24 * 60 else "sesiune") if minute else implicit
                    ferestre[fel] = {"ramas": 100 - fer["used_percent"], "reset": moment(fer.get("resets_at"))}
            if ferestre:
                citita = estimari.moment(e.get("timestamp")) or f.stat().st_mtime
                c = cota("jurnalele Codex", citita=citita, **ferestre)
                if ferestre.keys() == {"saptamana"} and not limite.get("secondary"):
                    c["doar_saptamanala"] = True
                return c
    return None


def cota_agy(dosar):
    """`agy usage --json`: cota contului, fără apel la model."""
    if not shutil.which("agy"):
        return None
    try:
        r = comanda("agy", "usage", "--json", cwd=dosar if dosar.is_dir() else None, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    date = obiect(r.stdout).get("command", {})
    grupuri = date.get("data", {}).get("groups") if isinstance(date, dict) and isinstance(date.get("data"), dict) else None
    if r.returncode or not isinstance(grupuri, list):
        return None
    for grup in grupuri:
        if not isinstance(grup, dict) or not str(grup.get("name", "")).startswith("Gemini"):
            continue
        ferestre = {}
        for fereastra_id, fel in (("5h", "sesiune"), ("weekly", "saptamana")):
            for b in grup.get("buckets", []):
                if isinstance(b, dict) and b.get("window") == fereastra_id \
                        and isinstance(b.get("remaining_fraction"), (int, float)):
                    ferestre[fel] = {"ramas": 100 * b["remaining_fraction"], "reset": moment(b.get("reset_time"))}
        if ferestre:
            return cota("agy usage", **ferestre)
    return None


LIPSA_COTA = {
    "claude": "Claude nu-și scrie cota pe disc; o dă doar CodexBar. Instalează CodexBar sau verifică-l în bara de meniu",
    "codex": "Nicio sesiune Codex recentă în ~/.codex/sessions; cota apare după prima sarcină Codex sau din CodexBar",
    "agy": "`agy usage` n-a răspuns; verifică autentificarea în Antigravity sau folosește CodexBar",
}


def cote_agenti(dosar):
    """Cota fiecărui agent: întâi CodexBar, apoi sursele vechi (jurnalele Codex, agy usage)."""
    din_codexbar = cote_codexbar()
    rezultat = {}
    for agent, _ in AGENTI:
        if agent == "ollama":
            rezultat[agent] = cota("local", lipsa="model local, fără cotă")
            continue
        c = (din_codexbar or {}).get(agent)
        if c and not c.get("lipsa"):
            if agent == "codex" and c.get("saptamana") and not c.get("sesiune") and not c.get("doar_saptamanala"):
                rezerva = cota_codex()
                if rezerva and 0 <= time.time() - rezerva["citita"] <= estimari.DISTANTA_COTA:
                    if rezerva.get("sesiune"):
                        c = {**c, "sesiune": rezerva["sesiune"], "citita": min(c["citita"], rezerva["citita"])}
                    elif (rezerva.get("doar_saptamanala")
                          and rezerva["saptamana"]["reset"] == c["saptamana"]["reset"]):
                        c = {**c, "doar_saptamanala": True}
            rezultat[agent] = c
            continue
        rezerva = cota_codex() if agent == "codex" else cota_agy(dosar) if agent == "agy" else None
        if rezerva:
            rezultat[agent] = rezerva
        elif c:
            rezultat[agent] = c
        else:
            rezultat[agent] = cota("—", lipsa=LIPSA_COTA[agent] + (
                "" if din_codexbar is not None else " (CodexBar nu e instalat)"))
    return rezultat


def text_simplu(text, limita=220):
    """Textul unui punct din „De decis”, fără marcajele Markdown, pentru notificare."""
    text = " ".join(re.sub(r"\*\*|`", "", text).split())
    return text if len(text) <= limita else text[:limita].rsplit(" ", 1)[0] + "…"


def anunta(titlu, text):
    """Notificarea macOS (osascript; textul merge ca argument, nu în script). True dacă a plecat."""
    if os.environ.get("COGNITO_FARA_ANUNT"):
        return False
    try:
        r = comanda("osascript", "-e", "on run argv", "-e",
                    "display notification (item 2 of argv) with title (item 1 of argv)", "-e", "end run",
                    titlu, text, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0


class AntetGresit(ValueError):
    pass


class AtelierGresit(ValueError):
    """Sarcina 179: Echipa/ pe care ar folosi-o dirijorul nu e cea bună (atelier fără COGNITO_ROOT, Echipa mutată)."""


def in_atelier():
    """Sarcina 179: dirijorul rulează dintr-un atelier separat: rădăcina de deasupra Echipa/ lui are marcajul
    atelierului (Cognito, clonele și copiile de probă nu-l au)."""
    return (SCRIPT.parent.parent / MARCAJ_ATELIER).is_file()


def citeste_marcaj_mutare(echipa):
    """Ținta scrisă pe primul rând al marcajului de mutare din `echipa` sau None, dacă nu e marcaj."""
    marcaj = Path(echipa) / MARCAJ_MUTARE
    if not (marcaj.exists() or marcaj.is_symlink()):
        return None
    try:
        return marcaj.read_text(encoding="utf-8").partition("\n")[0].strip() or "(necunoscut)"
    except (OSError, UnicodeDecodeError):
        return "(marcaj necitibil)"


def echipa_pentru(radacina):
    """Sarcina 179: Echipa/ a dirijorului pentru Cognito-ul `radacina`, după aceeași regulă în toate scripturile.
    - Dirijorul din atelier (cu marcajul atelierului) lucrează numai cu COGNITO_ROOT setat și numai pe acel Cognito;
      altfel refuză: fără variabilă ar fi lucrat în tăcere pe `radacina/Echipa` (verificarea 176).
    - Altfel (Cognito, o clonă, o copie de probă): `radacina/Echipa`. Înainte, o clonă cu COGNITO_ROOT setat își
      lua în tăcere Echipa/ de lângă script; acum numai atelierul marcat face asta.
    O Echipa/ cu marcajul de mutare (Cognito/Echipa veche, cât coexistă cu atelierul) e refuzată mereu."""
    radacina = Path(radacina)
    if in_atelier():
        if not COGNITO_CONFIGURAT:
            raise AtelierGresit(
                f"dirijorul din atelierul {SCRIPT.parent.parent} lucrează numai cu {VAR_COGNITO} setat la calea "
                f"lui Cognito (`export {VAR_COGNITO}=…`). Fără el ar fi folosit {radacina / 'Echipa'}; nu pornesc.")
        if radacina != COGNITO:
            raise AtelierGresit(
                f"--dosar {radacina} nu e Cognito-ul din {VAR_COGNITO} ({COGNITO}). Dirijorul din atelier lucrează "
                f"numai pe acela; pentru o probă pe copie, setează {VAR_COGNITO} la copie.")
        echipa = SCRIPT.parent
    else:
        echipa = radacina / "Echipa"
        control = radacina / ".git/cognito-atelier/curent.json"
        if not echipa.exists() and control.is_file():
            raise AtelierGresit(f"{echipa} este retrasă în timpul mutării sau revenirii. "
                                "Continuă comanda de mutare înainte de a porni dirijorul.")
    if citeste_marcaj_mutare(SCRIPT.parent) is not None:
        echipa = SCRIPT.parent
    tinta = citeste_marcaj_mutare(echipa)
    if tinta is not None:
        raise AtelierGresit(f"{echipa} s-a mutat în {tinta} (marcajul {MARCAJ_MUTARE}); nu mai scriu aici. "
                            f"Rulează dirijorul din atelier, cu {VAR_COGNITO} setat.")
    return echipa


def acces_pueue_refuzat(eroare):
    return isinstance(eroare, PermissionError) or any(
        text in str(eroare).lower() for text in
        ("permission denied", "operation not permitted", "os error 1)", "os error 13)", "acces refuzat")
    )


class Dirijor:
    def __init__(self, radacina):
        self.radacina = radacina
        self.echipa = echipa_pentru(radacina)
        self.coada = self.echipa / "Coada"
        self.stari = self.coada / "stare"
        self.config = self.stari / "pueue.yml"
        self.baza_atelier = None
        if os.environ.get(VAR_ATELIER_DB) == "1":
            global atelier_db
            if __package__:
                from . import atelier_db
            else:
                import atelier_db
            self.baza_atelier = atelier_db.Baza(self.stari / "atelier.db")
            try:
                self.baza_atelier.verifica_importul()
            except sqlite3.Error as e:
                raise AtelierGresit(f"Baza atelierului nu se poate citi: {e}") from e
            except RuntimeError as e:
                raise AtelierGresit(str(e)) from e
        self.cli = [sys.executable, str(SCRIPT), "--dosar", str(radacina)]
        # Banda jobului Pueue în care rulează procesul („lucru”, „date”) sau None (rulare directă, joburi vechi):
        # fără bandă, sarcina face totul, iar scrierea ei în Sistem/ ia oricum lacătul benzii de date.
        self.banda_curenta = None
        self._date_tinut = False
        self._paza = None                    # paza datelor a rulării curente (`ruleaza`, sarcina 67)
        self._rulare_nr = None               # lucrarea care încă așteaptă să pornească în procesul ăsta (sarcina 159)
        self._lucrare = None                 # lucrarea jobului `_ruleaza` din procesul ăsta (sarcina 160)
        self._procese_observate = set()      # identități macOS păstrate dacă un părinte iese
        self._oprire = None                  # ora SIGTERM-ului primit (sarcina 160)
        self._fara_intrerupere = 0           # >0 cât rulează paza datelor: SIGTERM-ul n-o întrerupe

    def citeste_coordonare(self, nume, implicit=None):
        implicit = {} if implicit is None else implicit
        if self.baza_atelier:
            return self.baza_atelier.configuratie(nume, implicit)
        cale = self.stari / (nume + ".json")
        return json.loads(cale.read_text(encoding="utf-8")) if cale.is_file() else implicit

    def salveaza_coordonare(self, nume, date):
        if self.baza_atelier:
            self.baza_atelier.configureaza(nume, date)
        else:
            scrie(self.stari / (nume + ".json"), json.dumps(date, ensure_ascii=False) + "\n")

    def sursa_consum(self):
        if self.baza_atelier:
            return self.baza_atelier.sursa_consum(COLOANE.split("\t"))
        return self.echipa / "Consum.tsv"

    def sursa_istoric(self, nume):
        if self.baza_atelier:
            randuri = self.baza_atelier.cote() if nume == COTE_ISTORIC else self.baza_atelier.istoric_estimari()
            return atelier_db.TextCitibil("".join(atelier_db.serial(r) + "\n" for r in randuri))
        return self.stari / nume

    def tablou_salvat(self):
        if self.baza_atelier:
            return self.baza_atelier.configuratie("tablou", {})
        try:
            return obiect((self.stari / "tablou.json").read_text(encoding="utf-8"))
        except OSError:
            return {}

    def vechime_tablou(self):
        if self.baza_atelier:
            actualizat = estimari.moment(self.tablou_salvat().get("actualizat"))
            return time.time() - actualizat if actualizat is not None else None
        try:
            return time.time() - (self.stari / "tablou.json").stat().st_mtime
        except OSError:
            return None

    def sincronizeaza_coada(self):
        if self.baza_atelier:
            with lacat(self.stari / "antete.lock"):
                self.baza_atelier.sincronizeaza(atelier_db.definitii_coada(self.coada))

    # --- Atelierul separat (sarcina 179) -------------------------------------------------------
    @property
    def atelier(self):
        """Rădăcina atelierului (dosarul cu Echipa/ mutată) sau None când Echipa/ stă în Cognito."""
        if self.echipa.resolve() == (self.radacina / "Echipa").resolve():
            return None
        return self.echipa.parent.resolve()

    def echipa_veche(self):
        """Cognito/Echipa veche, cât coexistă cu atelierul: agenții nu mai scriu acolo. () fără atelier."""
        vechi = self.radacina / "Echipa"
        return (str(vechi.resolve()),) if self.atelier and vechi.is_dir() else ()

    def mediu_echipa(self, mediu=None):
        """Mediul unui subproces cu Echipa/ din atelier în COGNITO_ECHIPA (pregateste.py, agenții)."""
        mediu = dict(os.environ if mediu is None else mediu)
        if self.atelier:
            mediu[VAR_ECHIPA] = str(self.echipa)
        return mediu

    def nota_atelier(self, raport=None):
        """Ce află agentul despre atelier: căile `Echipa/…` din _comun.md și din sarcină sunt în atelier.
        Sarcina 318: cu `raport`, unde își scrie raportul (raport.md), iar jurnalul rămâne pentru mesaje."""
        comanda_ = f"`COGNITO_ROOT={shlex.quote(str(self.radacina))} {shlex.join(self.cli)} adauga-mesaj`"
        if raport is not None:
            text = (f"Raportul îl scrii în `{raport}` (variabila `{VAR_RAPORT}`), nu în jurnal. În `Echipa/Jurnal.md` "
                    f"nu scrii direct: un mesaj pentru alt asistent (cel mult {RANDURI_MESAJ} rânduri) trece prin "
                    f"unealta MCP `jurnal_scrie` sau pe intrarea standard a comenzii {comanda_}; o scriere directă "
                    "oprește lucrarea la „De decis”.")
            if not self.atelier:
                return f"\n\n---\n\nDirijorul: {text}\n"
        if not self.atelier:
            return ""
        if raport is None:
            text = ("Adaugă raportul complet pe intrarea standard a comenzii "
                    f"`COGNITO_ROOT={shlex.quote(str(self.radacina))} {shlex.join(self.cli)} adauga-raport`. "
                    "Folosește comanda pentru jurnalul comun.")
        return (f"\n\n---\n\nDirijorul: Echipa/ nu mai e în Cognito, ci în atelier, la `{self.echipa}`. Orice cale "
                f"`Echipa/…` din regulile comune și din sarcină (jurnalul, coada, imaginile) "
                f"înseamnă `{self.echipa}/…`. În `{self.radacina / 'Echipa'}` nu scrii nimic: e Echipa veche, "
                f"blocată. {text}\n")

    # --- Benzile -------------------------------------------------------------------------------
    @contextmanager
    def banda_date(self, sarcina="", pas=""):
        """Lacătul benzii de date: o singură scriere în Sistem/ odată, între toate procesele dirijorului.
        Reintrant în același proces (sarcina cu scrieri își ține banda și la paza datelor)."""
        if self._date_tinut:
            yield
            return
        self.stari.mkdir(mode=0o700, parents=True, exist_ok=True)
        ocupata = self.stari / "banda_date.json"
        if not lacat_liber_acum(self.stari / "date.lock"):
            # Sarcina 159: cine așteaptă banda știe după cine (motivul așteptării, în Consum.tsv și în Stare.md).
            ocupant = self.ocupant_date() or {}
            self.noteaza_asteptarea_curenta(f"banda de date, ținută de {ocupant.get('sarcina') or 'altă lucrare'}"
                                            + (f" ({ocupant['pas']})" if ocupant.get("pas") else ""))
        with lacat(self.stari / "date.lock"):
            self._date_tinut = True
            inceput = time.time()
            scrie(ocupata, json.dumps({"sarcina": sarcina, "pas": pas, "inceput": inceput},
                                      ensure_ascii=False) + "\n")
            try:
                yield
            finally:
                self._date_tinut = False
                ocupata.unlink(missing_ok=True)
                self.noteaza_tinerea_benzii(sarcina, pas, inceput, time.time())

    def noteaza_tinerea_benzii(self, sarcina, pas, inceput, sfarsit):
        """Sarcina 159: istoricul ținerilor benzii de date (ultimele zile), ca paza unei lucrări „doar citire” să
        deosebească o scriere din bandă de una a ei. O eroare aici nu oprește nimic."""
        cale = self.stari / ISTORIC_BANDA
        rand = json.dumps({"sarcina": sarcina, "pas": pas, "inceput": inceput, "sfarsit": sfarsit},
                          ensure_ascii=False) + "\n"
        try:
            with lacat(self.stari / "banda_istoric.lock"):
                with cale.open("a", encoding="utf-8") as f:
                    f.write(rand)
                if cale.stat().st_size > 256 * 1024:
                    prag = time.time() - ISTORIC_BANDA_ZILE * 86400
                    pastrate = [x for x in cale.read_text(encoding="utf-8").splitlines()
                                if (obiect_sigur(x).get("sfarsit") or 0) >= prag]
                    scrie(cale, "".join(x + "\n" for x in pastrate))
        except OSError as e:
            print(f"Istoricul benzii de date nu s-a scris: {e}", flush=True)

    def ferestre_banda(self, de_la, pana_la, fara=""):
        """Ținerile benzii de date de către alte lucrări decât `fara` care se suprapun cu [de_la, pana_la]:
        [(început, sfârșit, sarcina, pas)], cu ținerea de acum (neîncheiată) până la `pana_la`."""
        ferestre = []
        cale = self.stari / ISTORIC_BANDA
        if cale.is_file():
            for x in cale.read_text(encoding="utf-8", errors="replace").splitlines():
                f = obiect_sigur(x)
                a, b = f.get("inceput"), f.get("sfarsit")
                if isinstance(a, (int, float)) and isinstance(b, (int, float)) and f.get("sarcina") != fara \
                        and a - TOLERANTA_BANDA <= pana_la and b + TOLERANTA_BANDA >= de_la:
                    ferestre.append((a, b, f.get("sarcina") or "?", f.get("pas") or ""))
        if not self._date_tinut:
            ocupant = self.ocupant_date()
            if ocupant and ocupant.get("sarcina") != fara and isinstance(ocupant.get("inceput"), (int, float)) \
                    and ocupant["inceput"] - TOLERANTA_BANDA <= pana_la:
                ferestre.append((ocupant["inceput"], pana_la, ocupant.get("sarcina") or "?", ocupant.get("pas") or ""))
        return ferestre

    # --- Așteptarea (sarcina 159) ----------------------------------------------------------------
    # Pentru fiecare lucrare, de când a intrat în coadă până pornește agentul: cât a așteptat și de ce. Motivul îl
    # notează cine vede așteptarea (planificarea, punerea în Pueue, Stare.md, rularea care stă la o bandă sau la
    # agent, amânarea); la pornirea agentului, totalul trece în încercare (Consum.tsv), iar evidența se închide.
    def cale_asteptare(self, nr):
        return self.marcaj(nr).parent / "asteptare.json"

    def citeste_asteptarea(self, nr):
        if self.baza_atelier:
            return self.baza_atelier.asteptare(nr)
        cale = self.cale_asteptare(nr)
        try:
            return obiect_sigur(cale.read_text(encoding="utf-8")) if cale.is_file() else {}
        except OSError:
            return {}

    def noteaza_asteptarea(self, nr, motiv, acum=None):
        """Lucrarea `nr` așteaptă acum din `motiv`. Prima notare pornește ceasul; un motiv nou îl închide pe cel
        de dinainte. O eroare aici nu oprește nimic."""
        if not nr or not motiv:
            return
        acum = acum or time.time()
        motiv = " ".join(str(motiv).split())[:LIMITA_MOTIV_ASTEPTARE]
        if self.baza_atelier:
            self.baza_atelier.asteapta(nr, motiv, acum)
            return
        cale = self.cale_asteptare(nr)
        try:
            cale.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with lacat(cale.with_name("asteptare.lock")):
                rec = self.citeste_asteptarea(nr)
                if not isinstance(rec.get("de_la"), (int, float)):
                    rec = {"de_la": acum, "motive": {}, "curent": None}
                curent = rec.get("curent")
                if isinstance(curent, list) and len(curent) == 2 and curent[0] == motiv:
                    return
                if isinstance(curent, list) and len(curent) == 2:
                    rec["motive"][curent[0]] = rec["motive"].get(curent[0], 0) + max(0.0, acum - curent[1])
                rec["curent"] = [motiv, acum]
                scrie(cale, json.dumps(rec, ensure_ascii=False) + "\n")
        except (OSError, TypeError, AttributeError) as e:
            print(f"Așteptarea lucrării {nr} nu s-a notat: {e}", flush=True)

    def noteaza_asteptarea_curenta(self, motiv):
        """Motivul așteptării lucrării pe care o rulează acum procesul (dacă rulează una)."""
        nr = getattr(self, "_rulare_nr", None)
        if nr:
            self.noteaza_asteptarea(nr, motiv)

    def incheie_asteptarea(self, nr, acum=None):
        """La pornirea agentului: (secunde, motiv) — totalul așteptării și motivele, cel mai lung întâi — și
        evidența se șterge. (0, "") dacă lucrarea n-a așteptat (sau nu s-a văzut așteptând)."""
        acum = acum or time.time()
        if self.baza_atelier:
            rec = self.baza_atelier.inchide_asteptarea(nr, acum)
        else:
            cale = self.cale_asteptare(nr)
            try:
                with lacat(cale.with_name("asteptare.lock")):
                    rec = self.citeste_asteptarea(nr)
                    cale.unlink(missing_ok=True)
            except OSError:
                rec = {}
        if not isinstance(rec.get("de_la"), (int, float)):
            return 0.0, ""
        return max(0.0, acum - rec["de_la"]), self.text_motive(rec, acum)

    def renunta_la_asteptare(self, nr):
        """Lucrarea nu mai așteaptă să pornească (publicată, închisă, reluată de la capăt): evidența se șterge."""
        if self.baza_atelier:
            self.baza_atelier.inchide_asteptarea(nr, time.time())
            return
        try:
            self.cale_asteptare(nr).unlink(missing_ok=True)
        except OSError:
            pass

    @staticmethod
    def motive_asteptare(rec, acum):
        """{motiv: secunde}, cu motivul de acum socotit până la `acum`."""
        motive = {k: v for k, v in (rec.get("motive") or {}).items() if isinstance(v, (int, float))}
        curent = rec.get("curent")
        if isinstance(curent, list) and len(curent) == 2 and isinstance(curent[1], (int, float)):
            motive[curent[0]] = motive.get(curent[0], 0) + max(0.0, acum - curent[1])
        return motive

    def text_motive(self, rec, acum):
        motive = sorted(self.motive_asteptare(rec, acum).items(), key=lambda x: -x[1])
        text = "; ".join(f"{motiv} ({durata_asteptare(sec)})" for motiv, sec in motive if sec >= 1 or len(motive) == 1)
        return " ".join(text.split())[:LIMITA_MOTIV_ASTEPTARE]

    def asteptari(self, acum=None):
        """Lucrările care așteaptă acum să pornească: [{sarcina, de_la, minute, motiv, motive}], cea mai veche întâi.
        Evidențele lucrărilor publicate, oprite la „De decis” sau ieșite din coadă se șterg aici."""
        acum = acum or time.time()
        rezultat = []
        if not self.stari.is_dir():
            return rezultat
        in_coada = set(self.numere_coada())
        numere = (self.baza_atelier.asteptari() if self.baza_atelier
                  else (cale.parent.name for cale in self.stari.glob("*/asteptare.json")))
        for nr in numere:
            st = self.citeste_stare(nr) if NUMAR.fullmatch(nr) else {}
            if nr not in in_coada or st.get("faza") in ("publicat", "neconfirmat"):
                self.renunta_la_asteptare(nr)
                continue
            rec = self.citeste_asteptarea(nr)
            if not isinstance(rec.get("de_la"), (int, float)):
                continue
            curent = rec.get("curent") if isinstance(rec.get("curent"), list) else [None, None]
            rezultat.append({"sarcina": nr, "eticheta": self.eticheta(nr), "de_la": rec["de_la"],
                             "minute": round((acum - rec["de_la"]) / 60, 1), "motiv": curent[0],
                             "motiv_de_la": curent[1], "motive": self.text_motive(rec, acum)})
        return sorted(rezultat, key=lambda x: x["de_la"])

    def ocupant_date(self):
        """Ce ține acum banda de date ({sarcina, pas, inceput}) sau None."""
        cale = self.stari / "banda_date.json"
        if self._date_tinut:
            return obiect(cale.read_text(encoding="utf-8")) if cale.is_file() else {}
        if not cale.is_file() or not self.stari.is_dir():
            return None
        with lacat_liber(self.stari / "date.lock") as liber:
            if liber:
                return None                  # fișier rămas de la un proces oprit
        try:
            return obiect(cale.read_text(encoding="utf-8"))
        except OSError:
            return None

    def grup_lucru(self, s):
        if s.tip == "comparatie":
            return GRUP_COMPARATIE
        stare = self.citeste_stare(s.nr)
        return GRUPURI_LUCRU[stare["lucrator"] if stare.get("inlocuit") else s.lucrator]

    def pregateste_grupuri(self, status):
        """Grupurile Pueue ale benzilor, fiecare cu câte o sarcină odată (și grupul vechi, „default”)."""
        for grup in ("default", BANDA_DATE, *GRUPURI_BANDA_LUCRU):
            if grup not in status["groups"]:
                self.pueue("group", "add", grup)
            if status["groups"].get(grup, {}).get("parallel_tasks") != 1:
                self.pueue("parallel", "1", "--group", grup)

    def pueue(self, *args, timeout=30):
        rezultat = comanda("pueue", "--color", "never", "-c", str(self.config), *args, timeout=timeout)
        if rezultat.returncode:
            raise RuntimeError(rezultat.stderr.strip() or rezultat.stdout.strip() or "Pueue indisponibil.")
        return rezultat.stdout

    def stare_daemon(self):
        return json.loads(self.pueue("status", "--json"))

    def director_pueue(self):
        # Configurația este comună panoului, veghei, comenzilor din Terminal și callbackului Pueue.
        try:
            for linie in self.config.read_text(encoding="utf-8").splitlines():
                if linie.startswith("  pueue_directory: "):
                    return Path(json.loads(linie.split(": ", 1)[1]))
        except (FileNotFoundError, ValueError):
            pass
        return self.stari / "pueue"

    def pid_pueue_viu(self):
        try:
            pid = int((self.director_pueue() / "pueue.pid").read_text())
        except (FileNotFoundError, ValueError):
            return False
        return pid > 0 and proces_viu(pid)

    def porneste_daemon(self):
        if (self.stari / "servicii-oprite").exists():
            raise RuntimeError(f"Serviciile sunt oprite pentru mutare în {self.echipa}.")
        self.stari.mkdir(mode=0o700, parents=True, exist_ok=True)
        with lacat(self.stari / "pueue_pornire.lock"):
            if (self.stari / "servicii-oprite").exists():
                raise RuntimeError(f"Serviciile sunt oprite pentru mutare în {self.echipa}.")
            cale = os.environ.get("COGNITO_STARE")
            baza = Path(cale).expanduser().resolve() if cale else self.stari
            if cale and self.config.exists() and self.director_pueue() != baza / "pueue":
                raise RuntimeError(f"COGNITO_STARE diferă de {self.config}. Vezi mutarea Pueue în Atelier.md.")
            if not self.config.exists():
                baza.mkdir(mode=0o700, parents=True, exist_ok=True)
                mediu = ["env", f"{VAR_ATELIER_DB}=1"] if self.baza_atelier else []
                callback = shlex.join([*mediu, *self.cli, "_stare"])
                scrie(self.config, "shared:\n"
                      f"  pueue_directory: {json.dumps(str(baza / 'pueue'))}\n"
                      f"  unix_socket_path: {json.dumps(str(baza / 'p.sock'))}\n"
                      f"daemon:\n  callback: {json.dumps(callback)}\n")
            try:
                return self.stare_daemon()
            except (RuntimeError, subprocess.TimeoutExpired) as e:
                if acces_pueue_refuzat(e) or self.pid_pueue_viu():
                    raise
            # Lipsa socketului poate ascunde un sandbox care interzice bind(). Proba are o cale
            # proprie și nu atinge socketul sau fișierele daemonului.
            with tempfile.TemporaryDirectory(prefix="pueue-") as tmp, socket.socket(socket.AF_UNIX) as sonda:
                try:
                    sonda.bind(str(Path(tmp) / "p.sock"))
                except PermissionError as e:
                    raise RuntimeError(f"Acces refuzat la socketul Pueue: {e}") from e
            with (self.stari / "pueue.log").open("a") as log:
                subprocess.run(["pueued", "-c", str(self.config), "-d"], check=True,
                               stdout=log, stderr=log, timeout=10)
            for _ in range(25):
                try:
                    return self.stare_daemon()
                except (RuntimeError, subprocess.TimeoutExpired):
                    time.sleep(0.2)
            raise RuntimeError(f"Pueue nu a pornit. Vezi {self.stari / 'pueue.log'}.")

    def este_lot_apis(self, nr):
        if self.baza_atelier:
            rand = self.baza_atelier.sarcina(nr)
            return rand is not None and atelier_db.obiect(rand["antet"], {}).get("Tip") == "apis-local"
        if not NUMAR.fullmatch(nr):
            return False
        fisiere = list(self.coada.glob(f"{nr}-*.md"))
        if len(fisiere) != 1:
            return False
        with fisiere[0].open(encoding="utf-8") as f:
            for rand in f:
                if rand.lstrip().startswith("#"):
                    break
                camp, _, valoare = rand.partition(":")
                if camp == "Tip":
                    return valoare.strip() == "apis-local"
        return False

    def sarcina(self, nr):
        if not NUMAR.fullmatch(nr):
            raise ValueError(f"Număr de sarcină nevalid: {nr}")
        if self.baza_atelier:
            rand = self.baza_atelier.sarcina(nr)
            if not rand or rand["eroare_antet"]:
                raise ValueError(rand["eroare_antet"] if rand else f"Sarcina {nr} lipsește din coadă.")
            s = self.sarcina_din_fisier(nr, self.coada / rand["fisier"], atelier_db.obiect(rand["antet"], {}))
            return replace(s, depinde=atelier_db.obiect(rand["depinde_de"], []))
        fisiere = list(self.coada.glob(f"{nr}-*.md"))
        if len(fisiere) != 1:
            raise ValueError(f"Sarcina {nr} trebuie să aibă un singur fișier în Coada/.")
        return self.sarcina_din_fisier(nr, fisiere[0])

    @staticmethod
    def antet_sarcina(f):
        antet = {}
        with f.open(encoding="utf-8") as intrare:
            for linie in intrare:
                if linie.lstrip().startswith("#"):
                    break
                camp, _, valoare = linie.partition(":")
                if camp in ("Lucrător", "Efort", "Dosar", "Depinde de", "Tip", "Profil", "Număr",
                            "Text OCR", "Pagini", "Producător", "Sursa", "Părți", CAMP_SCRIERI,
                            CAMP_PRIORITATE, CAMP_CONSTRUIRE, CAMP_MODEL, CAMP_CONFIGURATII, CAMP_FISIERE,
                            CAMP_FEL, CAMP_DOAR_CITIRE, CAMP_BAZA_SEPARATA, CAMP_DATE_SEPARATE,
                            CAMP_TIMP_MAXIM, CAMP_DATE, CAMP_REZOLVA, "Eligibili", "Verifică"):
                    antet[camp] = valoare.strip()
        return antet

    def sarcina_din_fisier(self, nr, f, antet=None):
        antet = self.antet_sarcina(f) if antet is None else antet
        rezolva = self.iduri_de_rezolvat(nr, f, antet[CAMP_REZOLVA]) if CAMP_REZOLVA in antet else {}
        verifica = antet.get("Verifică", "")
        if "Verifică" in antet and (not NUMAR.fullmatch(verifica) or verifica == nr):
            raise ValueError(f"Verifică cere numărul altei sarcini, în {f.name}.")
        if "Eligibili" not in antet:
            return replace(self.interpreteaza_sarcina(nr, f, antet), verifica=verifica, rezolva=rezolva)
        if "Lucrător" in antet or antet.get("Tip") == "comparatie":
            raise ValueError(f"Eligibili se dă în loc de Lucrător, la o sarcină cu un singur agent, în {f.name}.")
        agenti = tuple(x.strip() for x in antet["Eligibili"].split(","))
        if set(agenti) - set(FURNIZORI) or len(agenti) != len(set(agenti)):
            raise ValueError(f"Eligibili cere agenți cunoscuți și distincți, despărțiți prin virgulă, în {f.name}.")
        optiuni = tuple(replace(self.interpreteaza_sarcina(nr, f, {**antet, "Lucrător": a}), rezolva=rezolva)
                        for a in agenti)
        confirmare = self.citeste_stare(nr).get("atribuire") or {}
        ales = next((o for o in optiuni if o.lucrator == confirmare.get("agent")), None)
        # O confirmare pregătită înaintea mutării ciornei se aplică abia după ce fișierul intră în coadă.
        if f.parent != self.coada or confirmare.get("fisier") != f.name or confirmare.get("verifica") != verifica:
            ales = None
        return replace(ales or optiuni[0], optiuni_agent=optiuni, verifica=verifica,
                       lucrator=ales.lucrator if ales else "", model=ales.model if ales else "",
                       efort=ales.efort if ales else "")

    def iduri_de_rezolvat(self, nr, fisier, camp):
        prefixe = dict.fromkeys(x.strip() for x in camp.split(","))
        if "" in prefixe:
            raise ValueError(f"{CAMP_REZOLVA}: sunt necesare ID-uri despărțite prin virgulă, în {fisier.name}.")
        # La reluare, intrările pot fi deja în istoric. Refolosim ID-urile validate la pornire.
        validate = self.citeste_stare(nr).get("rezolva", {}) if fisier.parent == self.coada else {}
        if prefixe.keys() == validate.keys():
            return validate
        try:
            existente = {r["id"] for nume in JURNALE_SEMNALARI
                         for _, r in randuri_semnalari(self.radacina / "Sistem" / nume)
                         if isinstance(r.get("id"), str)}
        except (OSError, UnicodeError) as e:
            raise ValueError(f"{CAMP_REZOLVA}: jurnalele nu se pot citi ({e}), în {fisier.name}.") from e
        rezultat = {}
        for id_ in prefixe:
            potriviri = ({id_} if id_ in existente else
                         {x for x in existente if len(id_) == 8 and x.startswith(id_)})
            if len(potriviri) != 1:
                motiv = "ambiguu" if potriviri else "necunoscut"
                raise ValueError(f"{CAMP_REZOLVA}: ID {motiv} „{id_}”, în {fisier.name}.")
            rezultat[id_] = next(iter(potriviri))
        return rezultat

    def interpreteaza_sarcina(self, nr, f, antet):
        tip = antet.get("Tip", "")
        fel = antet.get(CAMP_FEL, "")
        if fel and fel not in FELURI:
            raise ValueError(f"{CAMP_FEL}: „{fel}” nu e un fel de lucrare cunoscut, în {f.name}. Felurile sunt: "
                             f"{', '.join(FELURI)} (sarcinile cu Tip: își păstrează tipul drept fel).")
        if fel and tip:
            raise ValueError(f"{CAMP_FEL} se dă doar la o sarcină fără Tip (felul ei e tipul), în {f.name}.")
        fel = fel or tip
        profil = antet.get("Profil", "")
        numar = antet.get("Număr", "")
        configuratii = ()
        if tip == "comparatie":
            configuratii = configuratii_comparatie(antet.get(CAMP_CONFIGURATII, ""), f.name)
            agenti = [c[0] for c in configuratii]
            if antet.get("Lucrător") and antet["Lucrător"] not in agenti:
                raise ValueError(f"La comparație, Lucrător (dacă e dat) trebuie să fie unul dintre agenții din "
                                 f"{CAMP_CONFIGURATII} în {f.name}.")
            # Lucrătorul și efortul sarcinii (Consum.tsv, tabloul agenților până la pornire): ale primei configurații
            # a agentului numit, altfel ale primei configurații.
            prima = next(c for c in configuratii if c[0] == (antet.get("Lucrător") or agenti[0]))
            antet["Lucrător"], antet["Efort"] = prima[:2]
            if not profil:
                raise ValueError(f"Comparația cere câmpul Profil în {f.name}.")
            if numar and not re.fullmatch(r"[1-9][0-9]*", numar):
                raise ValueError(f"Număr trebuie să fie un întreg pozitiv în {f.name}.")
        elif CAMP_CONFIGURATII in antet:
            raise ValueError(f"{CAMP_CONFIGURATII} se dă doar la Tip: comparatie, în {f.name}.")
        lucrator = antet.get("Lucrător") or {"verificare": "agy", "apis-local": "ollama"}.get(tip, "codex")
        # Sarcina 153: rândul tabelului pentru lucrător și fel; antetul rămâne peste el.
        rand = self.alegere_tabel(lucrator, fel, f.name) if fel and tip not in ("comparatie", "apis-local") else {}
        efort = antet.get("Efort") or rand.get("efort") or "medium"
        efort_din = "antet" if antet.get("Efort") else "tabel" if rand.get("efort") else "implicit"
        if lucrator not in ("codex", "claude", "agy", "ollama") or not re.fullmatch(r"[a-z]+", efort):
            raise ValueError(f"Lucrător sau efort nevalid în {f.name}.")
        text_ocr, pagini = antet.get("Text OCR", ""), antet.get("Pagini", "")
        if tip == "apis-local" and (lucrator != "ollama" or not text_ocr or not pagini):
            raise ValueError(f"Apis local cere Ollama, Text OCR și Pagini în {f.name}.")
        if lucrator == "ollama" and tip != "apis-local":
            raise ValueError(f"Ollama se folosește pentru Tip: apis-local în {f.name}.")
        if tip == "verificare":
            if lucrator not in VERIFICATORI or efort not in ("low", "medium", "high", "xhigh"):
                raise ValueError(f"Verificarea cere agy, claude sau codex și efort low, medium, high "
                                 f"sau xhigh în {f.name}.")
            if not profil:
                raise ValueError(f"Verificarea cere câmpul Profil în {f.name}.")
            if numar and not re.fullmatch(r"[1-9][0-9]*", numar):
                raise ValueError(f"Număr trebuie să fie un întreg pozitiv în {f.name}.")
        sursa, impartire = antet.get("Sursa", ""), antet.get("Părți", "")
        if tip == "productie":
            if lucrator not in PRODUCATORI or efort not in ("low", "medium", "high", "xhigh"):
                raise ValueError(f"Producția cere agy, claude sau codex și efort low, medium, high sau xhigh în {f.name}.")
            if not (re.fullmatch(r"[a-z0-9][a-z0-9_.-]*", sursa) and re.fullmatch(r"[0-9]+-[0-9]+", pagini)
                    and re.fullmatch(r"[a-z0-9][a-z0-9:._-]*", profil)):
                raise ValueError(f"Producția cere Sursa (ID), Pagini (DE-LA) și Profil (ID) în {f.name}.")
            impartire = impartire or IMPARTIRE_IMPLICITA
            if impartire not in IMPARTIRI:
                raise ValueError(f"Părți trebuie să fie {' sau '.join(IMPARTIRI)} în {f.name}.")
        dosar = Path(antet.get("Dosar") or self.radacina).expanduser()
        if not dosar.is_absolute():
            dosar = self.radacina / dosar
        depinde = re.split(r"[,\s]+", antet.get("Depinde de", "").strip())
        # Loturile locale consumă OCR și registrul. Grupul Ollama le serializează fără lanț între loturi.
        if tip == "apis-local":
            depinde = [dep for dep in depinde if dep == nr or not self.este_lot_apis(dep)]
        producator = antet.get("Producător", "")
        if producator and producator not in FURNIZORI:
            raise ValueError(f"Producător trebuie să fie codex, claude, agy sau ollama în {f.name}.")
        scrieri = antet.get(CAMP_SCRIERI, "nu").casefold()
        if scrieri not in ("da", "nu"):
            raise ValueError(f"{CAMP_SCRIERI} trebuie să fie da sau nu în {f.name}.")
        prioritate = antet.get(CAMP_PRIORITATE, "").casefold()
        if prioritate not in ("", "sistem", "normală", "normala"):
            raise ValueError(f"{CAMP_PRIORITATE} trebuie să fie sistem sau normală în {f.name}.")
        construire = antet.get(CAMP_CONSTRUIRE, "").casefold()
        if construire and (construire not in CONSTRUIRI or tip in ("verificare", "productie", "apis-local",
                                                                   "comparatie")):
            raise ValueError(f"{CAMP_CONSTRUIRE} trebuie să fie {', '.join(CONSTRUIRI)}, la o sarcină cu text "
                             f"liber, în {f.name}.")
        model = antet.get(CAMP_MODEL, "")
        if model and not (MODEL_VALID.fullmatch(model) and lucrator in CU_MODEL
                          and tip not in ("verificare", "productie", "apis-local", "comparatie")):
            raise ValueError(f"{CAMP_MODEL} se dă doar la claude sau codex, la o sarcină cu text liber, ca nume "
                             f"de model fără spații (de pildă sonnet), în {f.name}.")
        if model:
            model_din = "antet"
        elif rand.get("model"):
            model, model_din = rand["model"], "tabel"
        else:
            model_din = "implicit"
        model = "" if model == MODEL_IMPLICIT else model
        fisiere =tuple(dict.fromkeys(filter(None, (x.strip() for x in antet.get(CAMP_FISIERE, "").split(",")))))
        for cale in fisiere:
            parti = cale.split("/")
            if cale.startswith(("/", "~")) or ".." in parti or "." in parti[:-1] or "\\" in cale:
                raise ValueError(f"{CAMP_FISIERE}: „{cale}” trebuie să fie o cale relativă, în dosarul sarcinii, "
                                 f"în {f.name}.")
        if fisiere and tip in ("verificare", "productie", "apis-local", "comparatie"):
            raise ValueError(f"{CAMP_FISIERE} se dă doar la o sarcină cu text liber, în {f.name}.")
        doar_citire = antet.get(CAMP_DOAR_CITIRE, "nu").casefold()
        if doar_citire not in ("da", "nu"):
            raise ValueError(f"{CAMP_DOAR_CITIRE} trebuie să fie da sau nu în {f.name}.")
        if doar_citire == "da":
            self.verifica_doar_citire_antet(f.name, tip, scrieri == "da", construire, dosar, fisiere)
        baza_separata = antet.get(CAMP_BAZA_SEPARATA, "nu").casefold()
        if baza_separata not in ("da", "nu"):
            raise ValueError(f"{CAMP_BAZA_SEPARATA} trebuie să fie da sau nu în {f.name}.")
        date_separate = tuple(n.strip() for n in antet[CAMP_DATE_SEPARATE].split(",")) \
            if CAMP_DATE_SEPARATE in antet else ()
        if date_separate and (set(date_separate) - set(DATE_SEPARABILE)
                              or len(set(date_separate)) != len(date_separate) or baza_separata == "da"):
            raise ValueError(f"{CAMP_DATE_SEPARATE}: enumeră fișierele distincte din {', '.join(DATE_SEPARABILE)} "
                             f"în {f.name}. Pentru SQLite singur rămâne valid «{CAMP_BAZA_SEPARATA}: da».")
        baza_separata = baza_separata == "da" or bool(date_separate)
        if baza_separata and (fisiere or construire):
            raise ValueError("o lucrare pe copie de date cere doar date; fișierele merg într-o lucrare separată")
        date = antet.get(CAMP_DATE, "").casefold()
        if CAMP_DATE in antet and (date != "sqlite" or set(date_separate) - {"cognito.db"} or doar_citire == "da"):
            raise ValueError(f"{CAMP_DATE} cere sqlite și declară numai scrieri în Sistem/cognito.db, în {f.name}.")
        timp_maxim = antet.get(CAMP_TIMP_MAXIM)
        if timp_maxim is not None and not re.fullmatch(r"[1-9][0-9]*", timp_maxim):
            raise ValueError(f"{CAMP_TIMP_MAXIM} cere un număr întreg pozitiv de minute, în {f.name}.")
        if baza_separata and (
            tip or lucrator not in ("codex", "claude") or (scrieri != "da" and not date)
            or dosar.resolve() != self.radacina.resolve()
        ):
            raise ValueError(f"Importul pe copie cere un text liber, Claude sau Codex, "
                             f"«{CAMP_SCRIERI}: da», și dosarul Cognito.")
        return Sarcina(nr, f, lucrator, efort, dosar, list(dict.fromkeys(filter(None, depinde))),
                       tip, profil, numar, text_ocr, pagini, producator, sursa, impartire, scrieri == "da",
                       prioritate == "sistem", CONSTRUIRI.get(construire, ()), model, configuratii, fisiere,
                       fel=fel, model_din=model_din, efort_din=efort_din, doar_citire=doar_citire == "da",
                       baza_separata=baza_separata, date_separate=date_separate,
                       timp_maxim=int(timp_maxim) if timp_maxim else None, date=date)

    def dosare_protejate(self, dosar):
        """Dosarele de date ale lui Cognito (și ale dosarului sarcinii, dacă le are), ca și căi absolute."""
        dosare = [self.radacina / x for x in DOSARE_PROTEJATE]
        dosare += [Path(dosar) / x for x in DOSARE_PROTEJATE if (Path(dosar) / x).is_dir()]
        return tuple(dict.fromkeys(str(x.resolve()) for x in dosare))

    def verifica_doar_citire_antet(self, nume, tip, scrieri, construire, dosar, fisiere):
        """Sarcina 159: „Doar citire: da” se dă doar la o sarcină cu text liber, fără scrieri în Sistem/ și fără
        construire, iar „Schimbă:” nu poate numi nimic din Sistem/, Harta/ sau Materii/ (nici un dosar care le
        cuprinde). Altfel antetul e refuzat."""
        if tip in ("verificare", "productie", "apis-local", "comparatie"):
            raise ValueError(f"{CAMP_DOAR_CITIRE} se dă doar la o sarcină cu text liber, în {nume} (verificarea, "
                             "producția și comparația au deja pasul lor de scriere).")
        if scrieri or construire:
            raise ValueError(f"{CAMP_DOAR_CITIRE}: da nu merge cu „{CAMP_SCRIERI}: da” sau cu „{CAMP_CONSTRUIRE}:”, "
                             f"în {nume}.")
        protejate = self.dosare_protejate(dosar)
        for cale in fisiere:
            tinta = (Path(dosar) / cale.rstrip("/")).resolve()
            atinse = [p for p in protejate if in_dosar(tinta, p) or in_dosar(p, tinta)]
            if atinse:
                raise ValueError(f"{CAMP_FISIERE}: „{cale}” cuprinde date ({Path(atinse[0]).name}/), iar o lucrare "
                                 f"„{CAMP_DOAR_CITIRE}” nu are voie să le schimbe, în {nume}. Scoate calea din "
                                 f"„{CAMP_FISIERE}:” sau scrie lucrarea fără „{CAMP_DOAR_CITIRE}: da”.")

    # --- Tabelul modelelor (sarcina 153) ----------------------------------------------------------
    def tabel_modele(self):
        """Echipa/modele.json, verificat: {"alegeri": {lucrător: {fel: {"model", "efort"}}}, "agent_liber": {…}}.
        None dacă fișierul lipsește; ValueError, cu mesaj pe înțeles, dacă e greșit."""
        cale = self.echipa / MODELE
        if not cale.is_file():
            return None
        try:
            date = json.loads(cale.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise ValueError(f"Echipa/{MODELE} nu se poate citi: {e}.") from None
        alegeri = date.get("alegeri", {}) if isinstance(date, dict) else None
        if not isinstance(alegeri, dict):
            raise ValueError(f"Echipa/{MODELE} trebuie să aibă „alegeri”: {{lucrător: {{fel: {{model, efort}}}}}}.")
        for lucrator, feluri in alegeri.items():
            if lucrator not in AGENTI_TABEL or not isinstance(feluri, dict):
                raise ValueError(f"Echipa/{MODELE}: lucrătorul „{lucrator}” nu are rând în tabel "
                                 f"(doar {', '.join(AGENTI_TABEL)}, fiecare cu feluri).")
            for fel, rand in feluri.items():
                unde = f"Echipa/{MODELE}, {lucrator}/{fel}"
                if fel not in FELURI + FELURI_TIP:
                    raise ValueError(f"{unde}: fel necunoscut; felurile sunt {', '.join(FELURI + FELURI_TIP)}.")
                if not isinstance(rand, dict) or set(rand) - {"model", "efort"}:
                    raise ValueError(f"{unde}: rândul are doar „model” și „efort”.")
                model, efort = rand.get("model"), rand.get("efort")
                if efort is not None and efort not in EFORTURI:
                    raise ValueError(f"{unde}: efortul trebuie să fie {', '.join(EFORTURI)}.")
                if model is not None and not (isinstance(model, str) and MODEL_VALID.fullmatch(model)):
                    raise ValueError(f"{unde}: modelul e un nume fără spații (sau „{MODEL_IMPLICIT}”).")
                if model not in (None, MODEL_IMPLICIT) and (
                        lucrator not in CU_MODEL or fel in FELURI_TIP and lucrator != "codex"):
                    raise ValueError(f"{unde}: modelul se alege doar la claude sau codex la feluri fără Tip, "
                                     "iar la Tip: verificare/productie doar la codex.")
        return date

    def alegere_tabel(self, lucrator, fel, nume=""):
        """Rândul tabelului pentru lucrător și fel ({} dacă nu există)."""
        try:
            date = self.tabel_modele()
        except ValueError as e:
            raise ValueError(f"{str(e).rstrip('.')} (citit pentru {nume}).") from None
        rand = ((date or {}).get("alegeri") or {}).get(lucrator, {}).get(fel)
        return {k: v for k, v in rand.items() if v is not None} if isinstance(rand, dict) else {}

    def praguri_liber(self):
        """Pragurile agentului liber din modele.json; cele de pornire dacă lipsesc sau sunt greșite."""
        try:
            date = (self.tabel_modele() or {}).get("agent_liber")
        except ValueError:
            date = None
        praguri = dict(PRAGURI_LIBER)
        for cheie in praguri:
            valoare = (date or {}).get(cheie) if isinstance(date, dict) else None
            if isinstance(valoare, (int, float)) and not isinstance(valoare, bool) and 0 <= valoare <= (
                    10 ** 4 if cheie == "minute" else 100):
                praguri[cheie] = valoare
        return praguri

    def pregateste_verificare(self, s):
        rezultat = comanda(sys.executable, str(s.dosar / "Sistem/pachet_verificare.py"),
                           "pregateste", "--dosar", str(s.dosar), f"--profil={s.profil}",
                           "--fara-propunere", f"--verificator={VERIFICATORI[s.lucrator]}",
                           *(["--numar", s.numar] if s.numar else []), cwd=s.dosar)
        if rezultat.returncode:
            raise RuntimeError(rezultat.stderr.strip() or rezultat.stdout.strip() or "Pregătirea a eșuat.")
        prima_linie = rezultat.stdout.partition("\n")[0].strip()
        pachet = Path(prima_linie)
        if (not pachet.is_absolute() or pachet.resolve().parent != (s.dosar / "Lucru").resolve()
                or not all((pachet / f).is_file() for f in ("pachet.md", VERDICTE))
                or (pachet / "propunere.json").exists()):
            raise RuntimeError(f"Pregătirea nu a întors un dosar de pachet valid: {prima_linie!r}")
        return pachet

    def pregateste_etapa(self, s, stare):
        """Întoarce dosarul de lucru, comanda CLI și textul pentru stdin al etapei curente."""
        if "pachet" not in stare:
            pachet = self.pregateste_verificare(s)
            stare["pachet"] = str(pachet)
            stare["sablon_verdicte"] = obiect((pachet / VERDICTE).read_text(encoding="utf-8"))
        pachet = Path(stare["pachet"])
        sablon = stare.get("sablon_verdicte")
        if not sablon:
            raise ValueError(f"{pachet}: lipsește șablonul verificării în două etape.")
        imagini = imagini_pachet(pachet)
        chei = stare.get("chei_fixate")
        etapa = 1 if chei is None else 2
        cale_propunere = pachet / "propunere.json"
        if chei is None and (cale_propunere.exists() or cale_propunere.is_symlink()):
            raise ValueError(f"{pachet}: propunerea a devenit vizibilă înainte de fixarea cheilor.")
        harta = chei_schema(list(sablon))
        schema = self.marcaj(s.nr).parent / f"schema-etapa{etapa}.json"
        scrie(schema, json.dumps(schema_etapa(list(harta.values()), etapa), ensure_ascii=False, indent=2) + "\n")
        corectie = stare.get("corectie")
        if corectie and corectie.get("sesiune"):
            # Retrimiterea continuă conversația: doar lista erorilor.
            prompt = PROMPT_CORECTIE.format(erori="\n".join(f"- {e}" for e in corectie["erori"]))
            argv, intrare = s.cli_verificare(pachet, prompt, imagini, schema, corectie["sesiune"])
            return pachet, argv, intrare
        verdicte = {i: {**v, "cheia_din_sursa": chei[i]} for i, v in sablon.items()} if chei else sablon
        scrie(pachet / VERDICTE, json.dumps(verdicte, ensure_ascii=False, indent=2) + "\n")
        parti = [PROMPT_VERIFICARE, PROMPT_CHEI if etapa == 1 else PROMPT_COMPARA, *nota_chei(harta)]
        if etapa == 2:
            if not cale_propunere.is_file():
                r = comanda(sys.executable, str(s.dosar / "Sistem/pachet_verificare.py"),
                            "dezvaluie", "--dosar", str(s.dosar), str(pachet), cwd=s.dosar)
                if r.returncode:
                    raise RuntimeError(r.stderr.strip() or r.stdout.strip() or "Dezvăluirea a eșuat.")
                doc = obiect(r.stdout)
                grile = doc.get("grile")
                if not isinstance(grile, dict) or grile.keys() != sablon.keys():
                    raise ValueError(f"{pachet}: propunerea nu corespunde șablonului.")
                scrie(cale_propunere, json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
            grile = json.loads(cale_propunere.read_text(encoding="utf-8"))["grile"]
            parti += ["## Cheile tale fixate\n\n" + json.dumps({harta[i]: v for i, v in chei.items()},
                                                               ensure_ascii=False),
                      # Semnalele mecanice apar o dată, pe grilă (lista globală le dublează).
                      "## Propunerea producătorului\n\n" + json.dumps(
                          {harta.get(i, i): v for i, v in grile.items()}, ensure_ascii=False,
                          separators=(",", ":"))]
        parti += nota_imagini(imagini, s.lucrator)
        if corectie:
            parti.append(PROMPT_CORECTIE.format(erori="\n".join(f"- {e}" for e in corectie["erori"])))
        parti.append("## Pachetul\n\n" + (pachet / "pachet.md").read_text(encoding="utf-8"))
        argv, intrare = s.cli_verificare(pachet, "\n".join(parti), imagini, schema, stare.get("sesiune_reincercare"))
        return pachet, argv, intrare

    # --- Comparația verificatorilor (sarcina 56) ------------------------------------------------
    def pregateste_comparatia(self, s, cmp):
        """Pachetul orb al grilelor deja verificate, din copia bazei (pachet_verificare.py comparatie), în
        Lucru/comparatii/<sarcina>/; cheile verificate, în dosarul de stare al sarcinii (nu le vede niciun agent)."""
        radacina = s.dosar / COMPARATII / s.fisier.stem
        for n in range(1, 1000):
            pachet = radacina / ("pachet" if n == 1 else f"pachet-{n}")
            if not pachet.exists():
                break
        referinta = self.marcaj(s.nr).parent / "referinta.json"
        r = comanda(sys.executable, str(s.dosar / "Sistem/pachet_verificare.py"), "comparatie",
                    "--dosar", str(s.dosar), f"--profil={s.profil}", "--destinatie", str(pachet),
                    "--referinta", str(referinta), *(["--numar", s.numar] if s.numar else []),
                    cwd=s.dosar, timeout=600)
        if r.returncode:
            raise RuntimeError(r.stderr.strip() or r.stdout.strip() or "Pregătirea comparației a eșuat.")
        sablon = obiect((pachet / VERDICTE).read_text(encoding="utf-8"))
        ref = obiect(referinta.read_text(encoding="utf-8"))
        if not sablon or sablon.keys() != ref.keys() or (pachet / "propunere.json").exists():
            raise RuntimeError(f"Pregătirea nu a întors un pachet de comparație valid: {pachet}")
        cmp.update(pachet=str(pachet), sablon=sablon, referinta=ref)

    def ruleaza_comparatia(self, s, stare, amana):
        """Fiecare configurație rezolvă orb același pachet (doar etapa „cheile din sursă”), într-un dosar temporar
        al ei, sub lacătul agentului ei. Nu promovează și nu scrie în Sistem/. Un agent la limită se sare."""
        nr, dosar = s.nr, self.marcaj(s.nr).parent
        setari = setari_comparatie(s)
        cmp = stare.setdefault("comparatie", {})
        if stare.get("incercari") and cmp.get("setari") != setari_comparatie(s):
            raise ValueError("Profilul, dosarul sau configurațiile comparației s-au schimbat după pornire.")
        cmp["setari"] = setari
        stare.setdefault("incercari", [])
        rezultate = cmp.setdefault("rezultate", {})
        if "pachet" not in cmp or not Path(cmp["pachet"]).is_dir():
            try:
                self.pregateste_comparatia(s, cmp)
            except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as e:
                stare.update(faza="neconfirmat", motiv=f"Pregătirea comparației a eșuat: {e}", fara_scrieri=True)
                self.salveaza(nr, stare)
                print(stare["motiv"], flush=True)
                return 1
            self.salveaza(nr, stare)
        pachet = Path(cmp["pachet"])
        harta = chei_schema(list(cmp["sablon"]))
        schema = dosar / "schema-comparatie.json"
        scrie(schema, json.dumps(schema_etapa(list(harta.values()), 1), ensure_ascii=False, indent=2) + "\n")
        for agent, efort, model in s.configuratii:
            eticheta = eticheta_configuratie(agent, efort, model)
            if eticheta in rezultate:
                continue
            self.verifica_pauza()
            rand = {"agent": agent, "efort": efort, "model": model}
            if not shutil.which(agent):
                rand.update(stare="sărită", motiv=f"CLI lipsă: {agent}")
            elif (limita := self.detaliu_limita(agent, model))[1]:
                motiv = text_limita(agent, *limita) if limita[0] else f"la limită până la {ora_scurta(limita[1])}"
                rand.update(stare="sărită", motiv=motiv)
            else:
                if self.agent_ocupat(agent):
                    print(f"{agent} lucrează la altă sarcină; aștept să se elibereze.", flush=True)
                with lacat(self.stari / f"agent-{agent}.lock"):
                    rand.update(self.ruleaza_configuratia(s, stare, pachet, harta, schema, agent, efort, model))
            rezultate[eticheta] = rand
            stare.pop("faza", None)
            self.salveaza(nr, stare)
            print(f"{eticheta}: {rand['stare']}" + (f" ({rand['motiv']})" if rand.get("motiv") else ""), flush=True)
        text = self.text_comparatie(s, stare)
        iesire = s.dosar / COMPARATII
        iesire.mkdir(parents=True, exist_ok=True)
        scrie(iesire / f"{s.fisier.stem}.md", text + "\n")
        scrie(iesire / f"{s.fisier.stem}.json", json.dumps(
            {"profil": s.profil, "pachet": str(pachet), "referinta": cmp["referinta"],
             "configuratii": rezultate}, ensure_ascii=False, indent=2) + "\n")
        stare.update(faza="produs", rezultat=text, terminat=time.time())
        self.salveaza(nr, stare)
        return self.publica(s, stare)

    def ruleaza_configuratia(self, s, stare, sursa, harta, schema, agent, efort, model):
        """Cel mult două apeluri (al doilea doar la un răspuns nevalid). Întoarce starea, cheile și consumul."""
        nr, dosar = s.nr, self.marcaj(s.nr).parent
        config = replace(s, lucrator=agent, efort=efort, model=model, tip="verificare")
        corectie, proprii = None, []
        with tempfile.TemporaryDirectory(prefix=f"cognito-comparatie-{nr}-") as tmp:
            # Dosarul configurației: doar pachet.md și scanurile, fără verdictele sau cheile celorlalte.
            lucru = Path(tmp)
            shutil.copy2(sursa / "pachet.md", lucru / "pachet.md")
            imagini = imagini_pachet(sursa)
            for cale in imagini:
                (lucru / cale).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(sursa / cale, lucru / cale)
            for apel in (1, 2):
                if corectie and corectie.get("sesiune"):
                    prompt = PROMPT_CORECTIE.format(erori="\n".join(f"- {e}" for e in corectie["erori"]))
                    argv, intrare = config.cli_verificare(lucru, prompt, imagini, schema, corectie["sesiune"])
                else:
                    parti = [PROMPT_VERIFICARE, PROMPT_CHEI, *nota_chei(harta), *nota_imagini(imagini, agent)]
                    if corectie:
                        parti.append(PROMPT_CORECTIE.format(erori="\n".join(f"- {e}" for e in corectie["erori"])))
                    parti.append("## Pachetul\n\n" + (lucru / "pachet.md").read_text(encoding="utf-8"))
                    argv, intrare = config.cli_verificare(lucru, "\n".join(parti), imagini, schema, None)
                with lacat(self.echipa / "modele.lock", impartit=True):
                    self.verifica_pauza()
                    stare.update(faza="in_lucru", inceput=time.time(), log=f"{uuid4().hex}.log",
                                 lucrator=agent, efort=efort, model=model or MODEL_IMPLICIT, banda="lucru")
                    self.salveaza(nr, stare)
                    self.noteaza_estimare(config, stare)
                    cod = None
                    with (dosar / stare["log"]).open("x") as log:
                        try:
                            r = subprocess.run(argv, cwd=lucru, stdout=log, stderr=subprocess.STDOUT, text=True,
                                               env=mediu_lucrator(), input=intrare)
                            cod = r.returncode
                        except OSError as e:
                            print(f"Pornirea CLI a eșuat: {e}", file=log, flush=True)
                        os.fsync(log.fileno())
                log = dosar / stare["log"]
                citit = citeste_log(log, agent)
                sfarsit = log.stat().st_mtime if log.exists() else time.time()
                chei, erori, rezultat, motiv = None, [], "neconfirmat", ""
                reluare, model_limita = None, None
                if citit["limita"] and citit["supraincarcare"]:
                    # Sarcina 255: agentul nu e trecut la limită; configurația e sărită, cu motivul ei.
                    rezultat = "limita"
                    motiv = f"{agent}: furnizorul e supraîncărcat (429): {citit['limita'][:200]}"
                elif citit["limita"]:
                    rezultat = "limita"
                    reluare = termen_limita(citit, sfarsit)
                    model_limita = model_limita_cli(agent, citit, model)
                    if not self.baza_atelier:
                        self.noteaza_limita(agent, reluare, nr, model_limita)
                    motiv = text_limita(agent, model_limita, reluare)
                elif citit["citire_esuata"]:
                    erori, motiv = None, "verificatorul a raportat o citire eșuată"
                elif not (citit.get("succes") or citit["rezultat"] is not None or citit["structurat"] is not None
                          or cod == 0):
                    motiv = citit.get("diagnostic") or f"fără rezultat terminal (cod CLI: {cod})"
                else:
                    try:
                        doc = raspuns_json(citit)
                        erori = erori_raspuns(doc, list(harta.values()), 1)
                    except ValueError as e:
                        erori = [str(e)]
                    if erori:
                        motiv = "răspuns JSON nevalid: " + "; ".join(erori[:3])
                    else:
                        chei = {i: doc[k]["cheia_din_sursa"] for i, k in harta.items()}
                        rezultat = "chei_fixate"
                incercare = {"id": log.stem, "inceput": stare["inceput"], "sesiune": citit["sesiune"],
                             "durata": max(0, sfarsit - stare["inceput"]), "rezultat": rezultat,
                             "lucrator": agent, "efort": efort, "model": citit["model"] or model or MODEL_IMPLICIT,
                             "configuratie": eticheta_configuratie(agent, efort, model),
                             **{k: citit[k] for k in ("tokeni", *CAMPI_CONSUM, "apeluri", "ocoliri_rtk")}}
                if motiv:
                    incercare["motiv"] = motiv
                stare["incercari"].append(incercare)
                proprii.append(incercare)
                stare.pop("faza", None)
                if self.baza_atelier:
                    self.salveaza_incercarea(s, stare, incercare, reluare=reluare, model_limita=model_limita,
                                             sterge_limita=chei is not None, agent=agent)
                else:
                    self.salveaza(nr, stare)
                    self.inregistreaza_consum(s, [incercare])
                # O singură retrimitere: la JSON nevalid, doar erorile (pe aceeași sesiune, dacă există); după o
                # citire eșuată, de la capăt. Fără rezultat terminal, configurația rămâne nevalidă.
                if chei is not None or rezultat == "limita" or apel == 2 or erori == []:
                    break
                corectie = {"sesiune": citit["sesiune"], "erori": erori[:40]} if erori else None
        if chei is not None and not self.baza_atelier:
            self.sterge_limita(agent, proprii[-1]["model"])

        def suma(camp):
            valori = [x.get(camp) for x in proprii if type(x.get(camp)) is int]
            return sum(valori) if valori else None
        rand = {"stare": "făcută" if chei is not None else "sărită" if rezultat == "limita" else "nevalidă",
                "durata": sum(x["durata"] for x in proprii), "apeluri_cli": len(proprii),
                "model_raportat": proprii[-1]["model"], **{k: suma(k) for k in ("tokeni", *CAMPI_CONSUM, "apeluri")}}
        if chei is not None:
            rand["chei"] = chei
        else:
            rand["motiv"] = motiv
        return rand

    def text_comparatie(self, s, stare):
        cmp = stare["comparatie"]
        ref, rezultate = cmp["referinta"], cmp["rezultate"]
        total = len(ref)
        facute = {e: r for e, r in rezultate.items() if r.get("chei") is not None}
        n = lambda v: "—" if v is None else f"{v:,}".replace(",", ".")

        def numarate(camp):
            return ", ".join(f"{k or 'necunoscut'} ({v})" for k, v in Counter(x.get(camp) for x in ref.values())
                             .most_common())
        randuri = [f"# Comparația verificatorilor — {s.profil}", "",
                   f"{total} {'grilă verificată' if total == 1 else 'grile verificate'} din bază; cheia lor verificată e "
                   "referința. Fiecare configurație a făcut doar etapa oarbă („cheile din sursă”), pe același pachet: "
                   f"`{cmp['pachet']}`. Nimic nu s-a promovat și nu s-a scris în date.", "",
                   "Referința a fost verificată de " + numarate("verificat_de") + "; grilele au fost produse de "
                   + numarate("generat_de") + ". O configurație de la același furnizor ca verificatorul referinței "
                   "sau ca producătorul poate fi avantajată.", "",
                   "| Configurație | Chei care coincid | Intrare nouă | Cache | Ieșire | Raționament | Total tokeni "
                   "| Apeluri la model | Durata | Stare |",
                   "|---|---|---|---|---|---|---|---|---|---|"]
        for eticheta, r in rezultate.items():
            coincid = (f"{sum(r['chei'][i] == ref[i]['cheie'] for i in ref)}/{total}"
                       if eticheta in facute else "—")
            stare_r = r["stare"] + (f": {r['motiv']}" if r.get("motiv") else "")
            randuri.append(f"| {eticheta} | {coincid} | {n(r.get('intrare_fara_cache'))} | {n(r.get('cache'))} | "
                           f"{n(r.get('iesire'))} | {n(r.get('rationament'))} | {n(r.get('tokeni'))} | "
                           f"{n(r.get('apeluri'))} | {durata_scurta(r['durata']) if r.get('apeluri_cli') else '—'} | {stare_r.replace('|', '/')} |")
        diferite = [i for i in ref if len({ref[i]["cheie"], *(r["chei"][i] for r in facute.values())}) > 1]
        randuri += ["", f"## Grilele la care configurațiile diferă ({len(diferite)})", ""]
        if diferite:
            randuri += ["| Grila | Pagina | Cheia verificată | " + " | ".join(facute) + " |",
                        "|---" * (3 + len(facute)) + "|"]
            for i in diferite:
                randuri.append(f"| `{i}` | {'; '.join(ref[i]['pagini']) or '—'} | {ref[i]['cheie'] or '—'} | "
                               + " | ".join((r["chei"][i] or "—") + ("" if r["chei"][i] == ref[i]["cheie"] else " ✗")
                                            for r in facute.values()) + " |")
        else:
            randuri.append("- niciuna" if facute else "- nicio configurație n-a dat chei")
        randuri += ["", "Tokenii sunt cei raportați de CLI (intrare nouă, cache, ieșire fără raționament, raționament); "
                    "„—” înseamnă că agentul nu i-a raportat. Cheile fiecărei configurații: "
                    f"`{COMPARATII}/{s.fisier.stem}.json`."]
        return "\n".join(randuri)

    # --- Producția unui capitol în apeluri fără unelte ------------------------------------------
    def pachet_productie(self, s):
        """Rulează pregateste.py; refolosește pachetul existent doar dacă nu are încă un capitol.json."""
        r = comanda(sys.executable, str(s.dosar / "Sistem/pregateste.py"), "--dosar", str(s.dosar),
                    "--sursa", s.sursa, "--capitol", s.pagini, cwd=s.dosar, timeout=600, env=self.mediu_echipa())
        existent = re.search(r"Pachetul există deja în (.+?)\.?$", r.stderr.strip())
        if r.returncode and not existent:
            raise RuntimeError(r.stderr.strip() or r.stdout.strip() or "Pregătirea pachetului a eșuat.")
        cale = Path(existent[1]) if existent else s.dosar / r.stdout.partition(" · ")[0].strip()
        pachet = cale if cale.is_absolute() else s.dosar / cale
        if (pachet.resolve().parent != (s.dosar / "Lucru").resolve()
                or not all((pachet / f).is_file() for f in ("pachet.md", "instructiune.md"))):
            raise RuntimeError(f"Pregătirea nu a întors un pachet valid: {cale}")
        if existent and (pachet / CAPITOL).exists():
            raise RuntimeError(f"{pachet} are deja {CAPITOL}; mută-l sau dă alt interval.")
        return pachet

    def note_sarcina(self, s):
        text = s.fisier.read_text(encoding="utf-8")
        corp = re.split(r"^#", text, maxsplit=1, flags=re.M)
        return ("#" + corp[1]).strip() if len(corp) == 2 else ""

    def pregateste_productie(self, s, stare):
        """Dosarul de lucru, comanda CLI și stdin pentru următorul apel al producției."""
        if "pachet" not in stare:
            stare["pachet"] = str(self.pachet_productie(s))
            self.salveaza(s.nr, stare)
        pachet = Path(stare["pachet"])
        imagini = scanuri_pachet(pachet)
        schema = self.marcaj(s.nr).parent / "schema-productie.json"
        corectie = stare.get("corectie")
        gata = stare.setdefault("parti_gata", [])
        if corectie:
            parte = corectie["parte"]
        else:
            parte = next(p for p in IMPARTIRI[s.impartire] if p not in gata)
        stare["parte"] = parte
        format_parte = schema_productie(parte)
        if s.lucrator == "codex":
            format_parte = schema_codex(format_parte)
        scrie(schema, json.dumps(format_parte, ensure_ascii=False, indent=2) + "\n")
        lista = "\n".join(f"- {e}" for e in corectie["erori"]) if corectie else ""
        sablon = PROMPT_CORECTIE_PROBA if corectie and corectie.get("fel") == "proba" else PROMPT_CORECTIE
        if corectie and corectie.get("sesiune"):
            # Retrimiterea continuă conversația: doar lista erorilor.
            return (pachet, *s.cli_verificare(pachet, sablon.format(erori=lista), imagini, schema,
                                              corectie["sesiune"]))
        parti = [PROMPT_PRODUCTIE.format(producator=PRODUCATORI[s.lucrator], profil=s.profil),
                 "## Instrucțiunea pachetului\n\n" + (pachet / "instructiune.md").read_text(encoding="utf-8"),
                 "## Pachetul\n\n" + (pachet / "pachet.md").read_text(encoding="utf-8")]
        if imagini:
            sablon_imagini = IMAGINI_AGY if s.lucrator == "agy" else IMAGINI_ATASATE
            parti.append(sablon_imagini.format(nume=", ".join(str(x) for x in imagini)))
        if note := self.note_sarcina(s):
            parti.append("## Notele sarcinii\n\n" + note + "\n")
        if s.date == "sqlite":
            parti.append("Date: sqlite. Folosește doar termenii existenți. Lasă listele lot.elemente și date.itemi "
                         "goale și nu trimite alte schimbări în lotul Apis sau în banca de date.")
        if parte == "corectie":
            # Fără sesiune (pierdută): capitolul trimis vine în prompt, cu erorile.
            parti.append(f"## Capitolul trimis\n\n" + (pachet / CAPITOL).read_text(encoding="utf-8"))
        else:
            parti.append(PROMPT_PARTE[parte])
            fixat = self.capitol_din_parti(s, pachet, gata)
            if fixat:
                parti.append("## Partea fixată a capitolului\n\n" + json.dumps(
                    fixat, ensure_ascii=False, separators=(",", ":")) + "\n")
        if corectie:
            parti.append(sablon.format(erori=lista))
        return pachet, *s.cli_verificare(pachet, "\n".join(parti), imagini, schema, stare.get("sesiune_reincercare"))

    def capitol_din_parti(self, s, pachet, parti):
        doc = {}
        for parte in parti:
            doc.update(json.loads((pachet / f"parte-{parte}.json").read_text(encoding="utf-8")))
        return doc

    def completeaza_capitol(self, s, doc):
        """Câmpurile dirijorului: producătorul grilelor și profilul pe secțiunile de vârf."""
        for g in doc.get("grile", []):
            if isinstance(g, dict):
                g["generat_de"] = PRODUCATORI[s.lucrator]
                g.pop("stare", None)
        sectiuni = [x for x in doc.get("sectiuni", []) if isinstance(x, dict)]
        ids = {x.get("id") for x in sectiuni}
        varf = [x for x in sectiuni if x.get("parinte") not in ids]
        titlu = "; ".join(str(x.get("titlu", x.get("id"))) for x in varf) or s.profil
        doc["profil"] = {"id": s.profil, "nume": titlu,
                         "continut": [{"sursa": x.get("sursa", s.sursa), "sectiune": x.get("id")} for x in varf]}
        return doc

    def capitol_sqlite(self, s, pachet, capitol):
        diag = pachet / "capitol-sqlite.json"
        cale_baza = (s.dosar / "Sistem/cognito.db").resolve()
        with closing(sqlite3.connect(cale_baza.as_uri() + "?mode=ro", uri=True)) as db:
            existente = {id_ for id_, in db.execute("SELECT id FROM sectiuni WHERE sursa = ?", (s.sursa,))}
        doc = {k: capitol[k] for k in ("surse", "cerinte", "texte") if k in capitol}
        doc.update(sectiuni=[x for x in capitol["sectiuni"] if x["id"] not in existente],
                   itemi=[{**g, "tip": "grila"} for g in capitol["grile"]], profiluri=[capitol["profil"]])
        scrie(diag, json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
        return diag

    def proba_capitol(self, s, pachet, aplica=False):
        """(cod, erori, avertismente, ieșirea) pentru importa.py --proba (sau aplicarea)."""
        try:
            if s.date == "sqlite":
                capitol = json.loads((pachet / CAPITOL).read_text(encoding="utf-8"))
                if capitol["lot"].get("elemente") or any(capitol["date"].values()):
                    raise ValueError("Date: sqlite cere lotul Apis și banca de date fără intrări noi.")
            if s.date == "sqlite" and aplica:
                cale = self.capitol_sqlite(s, pachet, capitol)
                r = comanda(sys.executable, str(s.dosar / "Sistem/registru.py"), "--dosar", str(s.dosar),
                            "importa", str(cale), cwd=s.dosar, timeout=1800)
            else:
                r = comanda(sys.executable, str(s.dosar / "Sistem/importa.py"), "--dosar", str(s.dosar),
                            *([] if aplica else ["--proba"]), str(pachet / CAPITOL), cwd=s.dosar, timeout=1800)
            cod, iesire, eroare = r.returncode, r.stdout, r.stderr
            if s.date == "sqlite" and aplica and cod == 0:
                iesire = f"Import aplicat. Grile {len(capitol['grile'])}.\n{iesire}"
        except (sqlite3.Error, ValueError, KeyError) as e:
            cod, iesire, eroare = 1, "", f"EROARE: {e}"
        except (OSError, subprocess.SubprocessError) as e:
            cod, iesire, eroare = None, "", str(e)
        # Validatorii Apis scriu „EROARE: …” pe stdout; pe stderr vine eroarea finală (sau doar rezumatul).
        erori = [re.sub(r"^EROARE: ", "", x) for x in iesire.splitlines() if x.startswith("EROARE")]
        erori += [re.sub(r"^EROARE: ", "", x) for x in eroare.strip().splitlines() if x.strip()]
        avert = [x for x in iesire.splitlines() if x.startswith("Avertisment")]
        if cod and not erori:
            erori = [f"importa.py a ieșit cu codul {cod} fără mesaj"]
        return cod, erori, avert, (iesire + eroare).strip()

    def rezultat_productie(self, s, stare, citit, cod, motiv):
        corectie = stare.pop("corectie", None)
        parte = stare.get("parte")
        pachet = Path(stare["pachet"])
        retrimise = stare.setdefault("retrimiteri", [])

        def reia(motiv, erori, fel=parte):
            # O retrimitere pe parte pentru forma răspunsului; proba are bugetul ei.
            if fel in retrimise:
                return "neconfirmat", motiv
            retrimise.append(fel)
            stare["corectie"] = {"parte": parte, "fel": "forma", "sesiune": citit["sesiune"], "erori": erori}
            return "reluare_productie", motiv

        if citit["citire_esuata"]:
            if corectie:
                stare["corectie"] = corectie
            if "citire" in retrimise:
                return "neconfirmat", "Producătorul a raportat din nou o citire eșuată."
            retrimise.append("citire")
            return "reluare_productie", "Producătorul a raportat o citire eșuată."
        if citit["limita"]:
            if corectie:
                stare["corectie"] = corectie
            return "limita", ""
        if not (citit.get("succes") or citit["rezultat"] is not None or citit["structurat"] is not None
                or cod == 0):
            return "neconfirmat", motiv
        try:
            doc = raspuns_json(citit)
            if s.lucrator == "codex":
                doc = raspuns_productie_codex(doc, schema_productie(parte))
            erori = erori_parte(doc, parte)
        except ValueError as e:
            erori = [str(e)]
        if erori:
            return reia(f"Răspuns JSON nevalid ({parte}): " + "; ".join(erori[:5]), erori[:40])
        if parte == "corectie":
            capitol = aplica_corectie(json.loads((pachet / CAPITOL).read_text(encoding="utf-8")), doc)
        else:
            scrie(pachet / f"parte-{parte}.json", json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
            stare["parti_gata"].append(parte)
            if any(p not in stare["parti_gata"] for p in IMPARTIRI[s.impartire]):
                return "parte_gata", ""
            capitol = self.capitol_din_parti(s, pachet, stare["parti_gata"])
        scrie(pachet / CAPITOL, json.dumps(self.completeaza_capitol(s, capitol), ensure_ascii=False, indent=1) + "\n")
        cod_proba, erori, avert, iesire = self.proba_capitol(s, pachet)
        stare.setdefault("probe", []).append({"cod": cod_proba, "erori": erori[:20], "avertismente": len(avert)})
        if cod_proba != 0:
            if stare.get("corecturi", 0) >= CORECTURI_PROBA:
                return "neconfirmat", (f"Proba importului a refuzat capitolul și după {CORECTURI_PROBA} corecturi: "
                                       + "; ".join(erori[:3]))
            stare["corecturi"] = stare.get("corecturi", 0) + 1
            stare["corectie"] = {"parte": "corectie", "fel": "proba", "sesiune": citit["sesiune"],
                                 "erori": (erori + avert)[:60]}
            return "reluare_productie", "Proba importului: " + "; ".join(erori[:3])
        stare["proba"] = {"iesire": iesire, "avertismente": avert}
        citit["rezultat"] = "productie"            # rezultat.md îl compune publica(), după aplicare
        return "produs", ""

    def aplica_productia(self, s, stare):
        pachet = Path(stare["pachet"])
        cod, erori, avert, iesire = self.proba_capitol(s, pachet, aplica=True)
        return {"cod": cod, "iesire": iesire}

    def text_productie(self, s, stare):
        pachet = Path(stare["pachet"])
        incercari = stare["incercari"]
        def suma(camp):
            valori = [x.get(camp) for x in incercari if type(x.get(camp)) is int]
            return sum(valori) if valori else "?"
        proba, aplicare = stare.get("proba", {}), stare["aplicare"]
        avert = [a for a in proba.get("avertismente", []) if a.startswith("Avertisment de redactare")]
        randuri = [f"# Producție {s.sursa}, pp. {s.pagini} — {PRODUCATORI[stare['lucrator']]} ({stare['lucrator']}, "
                   f"{stare['efort']})", "",
                   f"Capitolul: `{pachet / CAPITOL}`. Părți: {', '.join(stare['parti_gata'])}; "
                   f"corecturi după probă: {stare.get('corecturi', 0)}.", "",
                   f"Apeluri CLI {len(incercari)}, apeluri la model {suma('apeluri')}; tokeni {suma('tokeni')}: "
                   f"intrare nouă {suma('intrare_fara_cache')}, cache {suma('cache')}, ieșire {suma('iesire')}, "
                   f"raționament {suma('rationament')}.", ""]
        if aplicare.get("neconfirmata"):
            randuri += [f"**Atenție:** {aplicare['neconfirmata']}", ""]
        else:
            randuri += ["## Aplicarea", "", "```", aplicare["iesire"] or "(fără ieșire)", "```", ""]
        randuri += [f"## Avertismente de redactare ({len(avert)})", "",
                    *([f"- {a.partition(': ')[2]}" for a in avert] or ["- niciunul"])]
        return "\n".join(randuri)

    def marcaj(self, nr):
        return self.stari / nr / "stare.json"

    def citeste_stare(self, nr):
        if self.baza_atelier:
            return self.baza_atelier.stari(nr).get(nr, {})
        f = self.marcaj(nr)
        try:
            stare = json.loads(f.read_text(encoding="utf-8"))
            if not isinstance(stare, dict):
                raise ValueError("ar trebui să conțină un obiect")
            if "incercari" in stare and (not isinstance(stare["incercari"], list)
                    or any(not isinstance(i, dict) for i in stare["incercari"])):
                raise ValueError("lista de încercări nu este validă")
            for camp in ("eroare", "oprita_de_andrei", "commit", "construire", "prag_pilot", "atribuire",
                         "inlocuit", "copie", "copie_baza"):
                if camp in stare and not isinstance(stare[camp], dict):
                    raise ValueError(f"{camp} nu este un obiect")
            for camp in ("inceput", "reluare", "terminat"):
                valoare = stare.get(camp, 0)
                if valoare is None and camp != "reluare":
                    continue
                if type(valoare) not in (int, float) or estimari.numar(valoare) is None:
                    raise ValueError(f"{camp} nu este un moment valid")
            for incercare in stare.get("incercari", ()):
                for camp in ("inceput", "durata"):
                    valoare = incercare.get(camp, 0)
                    if type(valoare) not in (int, float) or estimari.numar(valoare) is None:
                        raise ValueError(f"{camp} nu este valid în lista de încercări")
            return stare
        except FileNotFoundError:
            return {}
        except (OSError, ValueError, RecursionError) as e:
            return {"faza": "neconfirmat", "stare_stricata": f"stare.json nu se poate citi ({e})."}

    def salveaza(self, nr, stare):
        if stare.get("stare_stricata"):
            raise ValueError(stare["stare_stricata"])
        self.marcaj(nr).parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.baza_atelier:
            self.baza_atelier.salveaza(nr, stare)
            return
        scrie(self.marcaj(nr), json.dumps(stare, ensure_ascii=False, indent=2) + "\n")

    def verifica_pauza(self):
        if (self.echipa / "PAUZA").is_file():
            raise Pauza("Producția Cognito este în pauză. Vezi Echipa/PAUZA.")

    def adauga(self, numere, porneste=True):
        self.verifica_pauza()
        if self.baza_atelier:
            return self.planifica_sqlite(automat=False, numere=numere, porneste=porneste)
        plan = {}
        stari = self.stari_sarcini()
        respinse = {}

        def include(nr, cale):
            if not NUMAR.fullmatch(nr):
                raise ValueError(f"Număr de sarcină nevalid: {nr}")
            if nr in cale:
                raise ValueError("Dependență circulară: " + " → ".join([*cale, nr]))
            if nr in plan or self.citeste_stare(nr).get("faza") == "publicat":
                return True
            s = self.sarcina(nr)
            self.verifica_atribuirea(s)
            try:
                self.verifica_antet(s)
            except ValueError as e:
                respinse[nr] = str(e)
                return False
            if motiv := self.asteapta_productia(s, stari):
                self.noteaza_asteptarea(nr, motiv)
                print(f"{s.fisier.stem}: {motiv}.")
                return False
            if not all(include(dep, [*cale, nr]) for dep in s.depinde):
                return False
            plan[nr] = s
            return True

        self.stari.mkdir(mode=0o700, parents=True, exist_ok=True)
        with lacat(self.stari / "coada.lock"):
            self.verifica_pauza()
            for nr in numere:
                include(nr, [])
            if respinse:
                motiv = " / ".join(f"Sarcina {nr}: {text}" for nr, text in respinse.items())
                if not plan:
                    raise AntetGresit(motiv)
                print(motiv, flush=True)
            if not plan:
                if all(self.citeste_stare(nr).get("faza") == "publicat" for nr in numere):
                    print("Sarcinile au deja rezultat publicat.")
                return []
            scriu = [nr for nr, s in plan.items() if s.date != "sqlite" and self.scrie_in_date(s)]
            if scriu and (tyto := tyto_deschis()) is not False:
                motiv = "Închide Tyto, Tyto nou și Cognito" if tyto else motiv_tyto(tyto)
                raise RuntimeError(motiv + ": sarcinile " + ", ".join(scriu) + " scriu în Sistem/.")
            status = self.porneste_daemon()
            self.pregateste_grupuri(status)
            active = {j["label"]: str(j["id"]) for j in status["tasks"].values()
                      if j.get("label") and "Done" not in j["status"]}
            # „Prioritate: sistem” trece înainte în banda ei, împreună cu sarcinile de care depinde.
            prioritare = set()

            def marcheaza(nr):
                if nr in plan and nr not in prioritare:
                    prioritare.add(nr)
                    for dep in plan[nr].depinde:
                        marcheaza(dep)
            for nr, s in plan.items():
                if s.prioritate:
                    marcheaza(nr)
            ids = {}

            def job(s, eticheta, grup, banda, dupa):
                if eticheta in active:
                    return active[eticheta]
                opt = (["--after", *dupa] if dupa else []) + (["--priority", "1"] if s.nr in prioritare else [])
                comanda_job = shlex.join(["exec", *self.cli, "_ruleaza", s.nr, "--banda", banda])
                id_ = self.pueue("add", "--print-task-id", "--group", grup, "--label", eticheta,
                                 "--working-directory", str(self.radacina), *opt, "--", comanda_job).strip()
                if not id_.isdigit():
                    raise RuntimeError(f"Pueue nu a întors un ID pentru {eticheta}: {id_}")
                print(f"{eticheta} → Pueue #{id_} ({NUME_BANDA[banda]})")
                if eticheta == s.fisier.stem:
                    self.noteaza_asteptarea(s.nr, self.motiv_la_rand(s, grup, status.get("tasks") or {}))
                return id_

            for nr, s in plan.items():
                dupa = [ids[dep] for dep in s.depinde if dep in ids]
                if s.pas_de_scriere:
                    # Lucrul în grupul agentului; promovarea sau aplicarea, după el, în banda de date.
                    if self.citeste_stare(nr).get("faza") != "produs":
                        dupa = [job(s, s.fisier.stem, self.grup_lucru(s), "lucru", dupa)]
                    ids[nr] = job(s, s.fisier.stem + SUFIX_SCRIERE, BANDA_DATE, "date", dupa)
                elif self.scrie_in_date(s):
                    ids[nr] = job(s, s.fisier.stem, BANDA_DATE, "date", dupa)
                else:
                    ids[nr] = job(s, s.fisier.stem, self.grup_lucru(s), "lucru", dupa)
            if porneste:
                self.pueue("start", "--all")         # toate benzile (și grupul vechi, „default”)
            self.stare()
        return list(plan)

    def motiv_la_rand(self, s, grup, tasks):
        """De ce stă jobul lucrării `s` în grupul Pueue `grup` (sarcina 159): dependențele, apoi cine ține banda."""
        nepublicate = [dep for dep in s.depinde if self.citeste_stare(dep).get("faza") != "publicat"]
        if nepublicate:
            return "dependențe: " + ", ".join(nepublicate)
        ruleaza = [j.get("label") or f"#{j.get('id')}" for j in tasks.values()
                   if j.get("group") == grup and "Running" in (j.get("status") or {})]
        if grup == BANDA_DATE:
            ocupant = self.ocupant_date() or {}
            cine = ocupant.get("sarcina") or ocupant.get("pas") or (ruleaza[0] if ruleaza else None)
            return f"banda de date, ținută de {cine}" if cine else "la rând în banda de date"
        agent = next((a for a, g in GRUPURI_LUCRU.items() if g == grup), None)
        if ruleaza:
            return (f"agentul {agent} lucrează la {ruleaza[0]}" if agent else f"banda {grup}, ocupată de {ruleaza[0]}")
        return f"la rând în banda lui {agent}" if agent else f"la rând în banda {grup}"

    # --- Limitele agenților -------------------------------------------------------------------
    def limite(self):
        if self.baza_atelier:
            return self.baza_atelier.limite()
        return obiect((self.stari / "limite.json").read_text(encoding="utf-8")) \
            if (self.stari / "limite.json").is_file() else {}

    def limite_modele(self, agent, limite, acum, cote=None):
        """Cele două surse pot anunța ferestre diferite pentru același model."""
        modele = {model: st["reluare"] for model, st in limite.get(agent, {}).get("modele", {}).items()
                  if st["reluare"] > acum}
        if cote is None:
            try:
                date = self.citeste_coordonare("agenti")
            except (OSError, UnicodeError):
                date = {}
            cote = date.get("cote", {}).get(agent) or {}
        citita = estimari.moment(cote.get("citita")) or acum
        if citita <= acum:
            for model, ferestre in cote.get("modele", {}).items():
                for f in ferestre:
                    reset = estimari.reset_citire(f, citita)
                    if f.get("ramas") == 0 and reset and reset > acum:
                        modele[model] = max(reset, modele.get(model, 0))
        return modele

    def detaliu_limita(self, agent, model=None):
        """Perechea (modelul limitat sau None, ora reluării), dacă această alegere trebuie să aștepte."""
        acum = time.time()
        limite = self.limite()
        comuna = limite.get(agent, {}).get("reluare", 0)
        cheie = cheie_model_limita(agent, model)
        separata = self.limite_modele(agent, limite, acum).get(cheie, 0) if cheie else 0
        if separata > max(acum, comuna):
            return cheie, separata
        if comuna > acum:
            return None, comuna
        return None, 0

    def la_limita(self, agent, model=None):
        return self.detaliu_limita(agent, model)[1] or None

    def schimba_limite(self, functie):
        if self.baza_atelier:
            return self.baza_atelier.schimba_limite(functie)
        self.stari.mkdir(mode=0o700, parents=True, exist_ok=True)
        with lacat(self.stari / "limite.lock"):
            limite = self.limite()
            functie(limite)
            scrie(self.stari / "limite.json", json.dumps(limite, ensure_ascii=False, indent=2) + "\n")

    @staticmethod
    def pune_limita(limite, agent, reluare, nr, model):
        st = limite.setdefault(agent, {})
        date = {"reluare": reluare, "sarcina": nr}
        if model:
            st.setdefault("modele", {})[model] = date
        else:
            st.update(date)

    @staticmethod
    def scoate_limita(limite, agent, model):
        st = limite.get(agent, {})
        st.pop("reluare", None)
        st.pop("sarcina", None)
        if "modele" in st:
            st["modele"].pop(cheie_model_limita(agent, model), None)
            if not st["modele"]:
                st.pop("modele")
        if not st:
            limite.pop(agent, None)

    def noteaza_limita(self, agent, reluare, nr, model=None):
        self.schimba_limite(lambda limite: self.pune_limita(limite, agent, reluare, nr, model))

    def sterge_limita(self, agent, model=None):
        if agent in self.limite():
            self.schimba_limite(lambda limite: self.scoate_limita(limite, agent, model))

    def salveaza_incercarea(self, s, stare, incercare, *, reluare=None, model_limita=None,
                             sterge_limita=False, agent=None):
        agent = agent or s.lucrator
        operatie = None
        if reluare is not None:
            operatie = lambda limite: self.pune_limita(limite, agent, reluare, s.nr, model_limita)
        elif sterge_limita:
            operatie = lambda limite: self.scoate_limita(limite, agent, incercare["model"])
        self.baza_atelier.salveaza(s.nr, stare, self.date_consum(self.randuri_consum(s, [incercare])),
                                  self.rezultate_estimari([incercare]), limite=operatie)

    @staticmethod
    def model_pentru_limita(s, st):
        # O reluare păstrează alegerea din tabel de la prima încercare.
        model = s.model
        if st.get("incercari") and st.get("model_din") == s.model_din == "tabel":
            model = st.get("model") or model
        return model if cheie_model_limita(s.lucrator, model) else st.get("model_limita")

    def limita_sarcinii(self, s, st):
        agent = st.get("lucrator") if st.get("inlocuit") else s.lucrator
        cerut = self.model_pentru_limita(s, st)
        model, termen = self.detaliu_limita(agent, cerut)
        reluare = st.get("reluare", 0)
        anterior = st.get("model_limita")
        if reluare > max(termen, time.time()):
            return anterior, reluare
        return model, termen

    def producator(self, s):
        if s.producator:
            return s.producator
        candidati = []
        for dep in (s.verifica,) if s.verifica else s.depinde:
            try:
                d = self.sarcina(dep)
            except ValueError:
                continue
            agent = self.citeste_stare(dep).get("lucrator") or d.lucrator
            if d.tip == "productie":
                return agent or None
            if d.tip != "verificare":
                candidati.append(agent)
        return next(iter(candidati), None)

    def verificator_liber(self, s):
        """Alt verificator, de la alt furnizor decât producătorul și decât cel numit; None dacă nu există."""
        if s.optiuni_agent:
            return None
        producator = self.producator(s)
        if not producator:
            return None
        for agent in VERIFICATORI:
            if (agent != s.lucrator and FURNIZORI[agent] != FURNIZORI[producator]
                    and not self.la_limita(agent, s.model) and shutil.which(agent)):
                return agent
        return None

    # --- Paza datelor --------------------------------------------------------------------------
    def verifica_datele(self, dosar=None):
        """(trecut, mesaj) după `registru.py verifica`; (None, motiv) dacă scriptul lipsește."""
        dosar = dosar or self.radacina
        script = dosar / "Sistem/registru.py"
        if not script.is_file():
            return None, "Sistem/registru.py lipsește"
        for incercare in range(3):
            try:
                r = comanda(sys.executable, str(script), "--dosar", str(dosar), "verifica", timeout=300)
            except (OSError, subprocess.SubprocessError) as e:
                return False, str(e)
            mesaj = (r.stdout + r.stderr).strip()
            if r.returncode == 0 or "ocupată" not in mesaj or incercare == 2:
                break
            time.sleep(10)
        return r.returncode == 0, mesaj

    def pazeste_datele(self, s, inainte, necunoscut):
        """False dacă datele au picat verificarea (coada e oprită); altfel True."""
        # Sarcina 160: un SIGTERM venit acum (oprirea lucrării) nu întrerupe paza; se ține minte și atât.
        self._fara_intrerupere += 1
        try:
            dupa = instantaneu_date(s.dosar)
            if not necunoscut and dupa == inainte:
                return True
            # Sub lacătul benzii de date: verificarea nu vede o scriere pe jumătate a altei sarcini. Cu benzile în
            # paralel, schimbarea poate veni și de la o scriere din banda de date; verificarea o acoperă oricum.
            with self.banda_date(s.fisier.stem, "verificarea datelor"):
                return self._pazeste_datele(s, inainte, instantaneu_date(s.dosar))
        finally:
            self._fara_intrerupere -= 1

    def _pazeste_datele(self, s, inainte, dupa):
        trecut, mesaj = self.verifica_datele(s.dosar)
        if trecut is None:
            return True
        if trecut:
            self.salveaza_coordonare("date_ok", {"ora": time.time(), "sarcina": s.fisier.stem})
            return True
        noi = [c for c in dupa["copii"] if c not in inainte["copii"]]
        ok = self.citeste_coordonare("date_ok")
        if noi and len(noi) < COPII_PASTRATE:
            buna = (f"`Sistem/.copii/{noi[0]}`, făcută înainte de prima scriere a sarcinii {s.fisier.stem}"
                    + (f" (baza trecuse verificarea la {ora_scurta(ok['ora'])}, după {ok['sarcina']})"
                       if ok.get("ora") else ""))
        elif dupa["copii"]:
            buna = (f"nicio copie sigură a stării dinaintea sarcinii; cea mai nouă este "
                    f"`Sistem/.copii/{dupa['copii'][-1]}` și trebuie verificată înainte de folosire")
        else:
            buna = "nicio copie în `Sistem/.copii/`"
        erori = "\n".join(mesaj.splitlines()[:8])
        text = (f"Oprită de dirijor la {ora_locala():%d.%m.%Y %H:%M}: după sarcina {s.fisier.stem}, "
                f"`python3 Sistem/registru.py verifica` a picat.\n\nUltima copie bună: {buna}.\n\n"
                f"Eroarea:\n```\n{erori}\n```\n\nDirijorul nu restaurează singur. După decizie, șterge acest "
                "fișier și rulează `COGNITO_ROOT=$HOME/Desktop/Medicina/Cognito python3 $HOME/Desktop/Medicina/Atelier/Echipa/dirijor.py porneste`.\n")
        pauza = self.echipa / "PAUZA"
        if pauza.is_file():
            text += "\n---\n" + pauza.read_text(encoding="utf-8")
        scrie(pauza, text)
        try:
            self.pueue("pause", "--all")        # toate benzile
        except (RuntimeError, OSError, subprocess.SubprocessError):
            pass
        print(f"Datele au picat verificarea. Coada oprită; vezi {pauza}.", flush=True)
        try:
            self.stare()
        except (OSError, ValueError):
            pass
        return False

    # --- Pornire, reluare, închidere ----------------------------------------------------------
    def numere_coada(self):
        if self.baza_atelier:
            return sorted(self.baza_atelier.numere(), key=cheie_nr)
        numere = [m[1] for f in self.coada.glob("*.md")
                  if (m := re.fullmatch(r"([0-9]+[a-z]?)-.+\.md", f.name))]
        return sorted(numere, key=cheie_nr)

    def executii_pueue(self, tasks):
        """Leagă execuția de comanda trimisă, inclusiv după o cădere înainte de înregistrarea ID-ului."""
        joburi = {}
        for j in tasks.values():
            if j.get("label") == "veghe":
                continue
            m = re.search(r" --executie ([0-9a-f]{32})(?: |$)", j.get("command") or "")
            if m:
                joburi[m[1]] = j
            elif "Done" not in j["status"]:
                raise RuntimeError("Pueue are încă lucrări din coada anterioară. Oprește și golește executorul înainte de trecere.")
        for nr, r in self.baza_atelier.executii().items():
            j = joburi.get(r["token"])
            if j and "Done" not in j["status"]:
                self.baza_atelier.trimisa(nr, r["token"], str(j["id"]))
                continue
            if j is None and r["pueue_id"] is None and time.time() - r["rezervat"] < 35:
                continue                               # add poate încă să se încheie în daemon
            try:
                with self.fara_rulare(nr):
                    # După SIGKILL un proces orfan poate încă scrie. O revendicare fără finalizare ajunge
                    # la „De decis” indiferent de codul de ieșire înregistrat de executor.
                    intrerupta = ("Execuția a dispărut sau a fost întreruptă. Verifică jurnalul și datele."
                                   if r["pornita"] is not None and r["incheiata"] is None else None)
                    self.baza_atelier.termina(nr, r["token"], intrerupta)
            except RuntimeError as e:
                if not str(e).endswith("rulează acum."):
                    raise

    def cereri_sqlite(self, numere):
        """Înregistrează o pornire manuală și lanțul ei. Promovarea și dependenții trec prin callback."""
        cerute = set()

        def include(nr, cale):
            if nr in cale:
                raise ValueError("Dependență circulară: " + " → ".join([*cale, nr]))
            if nr in cerute or self.citeste_stare(nr).get("faza") == "publicat":
                return
            s = self.sarcina(nr)
            self.verifica_atribuirea(s)
            self.verifica_antet(s)
            for dep in s.depinde:
                include(dep, (*cale, nr))
            cerute.add(nr)

        for nr in numere:
            include(nr, ())
        self.baza_atelier.cere_pornire(cerute)

    def urgente_sqlite(self):
        definitii = self.baza_atelier.definitii()
        urgente = set()

        def include(nr):
            if nr in urgente or nr not in definitii:
                return
            urgente.add(nr)
            for dep in atelier_db.obiect(definitii[nr]["depinde_de"], []):
                include(dep)

        for nr, d in definitii.items():
            if atelier_db.obiect(d["antet"], {}).get(CAMP_PRIORITATE, "").casefold() == "sistem":
                include(nr)
        return urgente

    def planifica_sqlite(self, automat, numere=None, porneste=True):
        if (self.echipa / "PAUZA").is_file():
            return []
        coada_automata = (self.stari / "automat").exists()
        if automat and not coada_automata and not (self.baza_atelier.cerute() or self.baza_atelier.executii()):
            return []
        self.sincronizeaza_coada()
        if coada_automata or numere is None and not automat:
            try:
                self.atribuie_automat()
            except (OSError, ValueError, KeyError, Pauza) as e:
                print(f"Dirijor: alegerea automată a agentului nu s-a făcut: {e}", file=sys.stderr, flush=True)
        with lacat(self.stari / "coada.lock"):
            if (self.echipa / "PAUZA").is_file():
                return []
            coada_automata = (self.stari / "automat").exists()
            if numere is not None:
                self.cereri_sqlite(numere)
            cerute = self.baza_atelier.cerute()
            status = self.porneste_daemon()
            tasks = status.get("tasks") or {}
            self.executii_pueue(tasks)
            if automat and not coada_automata and not cerute:
                return []
            self.pregateste_grupuri(status)
            if not automat and porneste:
                self.pueue("start", "--all")
            motive = {}
            plan, gata = self.gata_de_pornire(motive)
            if numere is not None or automat and not coada_automata:
                plan = [nr for nr in plan if nr in cerute]
            urgente = self.urgente_sqlite()
            plan.sort(key=lambda nr: (nr not in urgente, cheie_nr(nr)))
            trimise = []
            executii = list(self.baza_atelier.executii().values())
            import_pendinte = self.import_pendinte()
            for nr in plan:
                s = self.sarcina(nr)
                stare = self.citeste_stare(nr)
                produs = stare.get("faza") == "produs"
                banda = "date" if self.scrie_in_date(s) or s.pas_de_scriere and produs else "lucru"
                grup = BANDA_DATE if banda == "date" else self.grup_lucru(s)
                agent = None if produs or s.tip == "comparatie" else stare["lucrator"] if stare.get("inlocuit") else s.lucrator
                if import_pendinte and banda == "date":
                    motive[nr] = ASTEAPTA_IMPORT
                elif (self.scrie_acum(nr) or produs and s.construieste) and (tyto := tyto_deschis()) is not False:
                    motive[nr] = motiv_tyto(tyto)
                elif agent and (self.agent_ocupat(agent) or any(r["agent"] == agent and r["grup"] != grup
                                                              for r in executii)):
                    ocupant = self.ocupantul_agentului(agent) or next(
                        (self.eticheta(r["nr"]) for r in executii if r["agent"] == agent), None)
                    motive[nr] = (f"agentul {agent} lucrează la {ocupant}" if ocupant else f"agentul {agent} e ocupat")
                if nr in motive:
                    continue
                motiv = self.motiv_la_rand(s, grup, tasks)
                if ocupanta := next((r for r in executii if r["grup"] == grup), None):
                    eticheta = self.eticheta(ocupanta["nr"])
                    motiv = (f"banda de date, ținută de {eticheta}" if banda == "date" else
                             f"agentul {agent} lucrează la {eticheta}" if agent else f"banda {grup}, ocupată de {eticheta}")
                    motive[nr] = motiv
                    continue
                curent = self.citeste_asteptarea(nr).get("curent")
                # Lucrarea deblocată își păstrează motivul măsurat până intră efectiv la agent.
                if not curent or not curent[0].startswith("dependențe:"):
                    self.noteaza_asteptarea(nr, motiv)
                token = self.baza_atelier.rezerva(nr, grup, banda, agent)
                if not token:
                    continue
                eticheta = s.fisier.stem + (SUFIX_SCRIERE if produs and s.pas_de_scriere else "")
                cmd = shlex.join(["exec", "env", f"{VAR_ATELIER_DB}=1", *self.cli, "_ruleaza", nr,
                                  "--banda", banda, "--executie", token])
                id_ = self.pueue("add", "--print-task-id", "--group", grup, "--label", eticheta,
                                 "--working-directory", str(self.radacina), "--", cmd).strip()
                if not id_.isdigit():
                    raise RuntimeError(f"Pueue nu a întors un ID pentru {eticheta}: {id_}")
                self.baza_atelier.trimisa(nr, token, id_)
                executii.append({"nr": nr, "agent": agent, "grup": grup})
                trimise.append(nr)
                print(f"{eticheta} → Pueue #{id_} ({NUME_BANDA[banda]})")
            self.noteaza_asteptarile_planului(gata, (), motive)
        if numere is not None:
            self.stare()
        return trimise

    @contextmanager
    def executie_sqlite(self, nr, token):
        if not self.baza_atelier:
            if token:
                raise RuntimeError("Execuția cere modul SQLite al atelierului.")
            yield True
            return
        if not token:
            raise RuntimeError("Execuția în atelier.db cere o rezervare a dirijorului.")
        revendicata = self.baza_atelier.revendica(nr, token, self.banda_curenta)
        try:
            yield revendicata
        except (Pauza, OpritaDeAndrei):
            if revendicata:
                self.baza_atelier.incheie_executia(nr, token)
            raise
        else:
            if revendicata:
                self.baza_atelier.incheie_executia(nr, token)

    def planifica(self, automat=True):
        """Pune în coadă sarcinile fără rezultat publicat care pot porni acum. Întoarce numerele puse."""
        if self.baza_atelier:
            return self.planifica_sqlite(automat)
        if (self.echipa / "PAUZA").is_file() or (automat and not (self.stari / "automat").exists()):
            return []
        try:
            self.atribuie_automat()
        except (OSError, ValueError, KeyError, Pauza) as e:     # fără alegere, lucrarea așteaptă confirmarea
            print(f"Dirijor: alegerea automată a agentului nu s-a făcut: {e}", file=sys.stderr, flush=True)
        # Sarcina 131: întâi joburile rămase în Pueue care ar porni doar ca să se amâne (după o amânare veche,
        # o reordonare); scoase, sarcinile lor se pun din nou mai jos, după joburile de acum ale dependențelor.
        self.scoate_joburi_moarte()
        motive = {}
        plan, gata = self.gata_de_pornire(motive)
        # Doar scrierile în Sistem/ așteaptă Tyto închis: sarcinile care și le declară și pasul de scriere
        # al verificărilor și producțiilor gata de promovat sau de aplicat. Restul pornesc.
        if self.import_pendinte():
            motive.update(dict.fromkeys((nr for nr in plan if self.scrie_in_date(self.sarcina(nr)) or (
                self.sarcina(nr).pas_de_scriere and self.citeste_stare(nr).get("faza") == "produs")),
                ASTEAPTA_IMPORT))
        scriu = [nr for nr in plan if nr not in motive and self.scrie_acum(nr)]
        # Instalarea aplicațiilor (după lucrul unei sarcini cu „Construiește:”) așteaptă și ea Tyto închis.
        instalari = [nr for nr in plan if nr not in motive and self.sarcina(nr).construieste
                     and self.citeste_stare(nr).get("faza") == "produs"]
        if (scriu or instalari) and (tyto := tyto_deschis()) is not False:
            motive.update(dict.fromkeys(scriu + instalari, motiv_tyto(tyto)))
            if not automat:
                print(motiv_tyto(tyto) + ". Așteaptă: " + ", ".join(scriu + instalari) + ".")
        # O sarcină din banda de date al cărei agent lucrează la alta așteaptă, ca să nu țină banda degeaba.
        ocupati = []
        for nr in plan:
            s = self.sarcina(nr)
            if nr not in motive and self.scrie_in_date(s) and self.agent_ocupat(s.lucrator):
                ocupati.append(nr)
                ocupant = self.ocupantul_agentului(s.lucrator)
                motive[nr] = (f"agentul {s.lucrator} lucrează la {ocupant}" if ocupant
                              else f"agentul {s.lucrator} e ocupat")
        if ocupati and not automat:
            print("Așteaptă agentul liber (banda de date): " + ", ".join(ocupati) + ".")

        def atinge(nr):
            # Și sarcinile care depind de una oprită așteaptă: altfel adauga le-ar trage după ele.
            return nr in motive or any(gata.get(dep) is True and atinge(dep) for dep in self.sarcina(nr).depinde)
        tinute = [nr for nr in plan if atinge(nr)]
        plan = [nr for nr in plan if nr not in tinute]
        try:
            self.noteaza_asteptarile_planului(gata, tinute, motive)
        except (OSError, ValueError) as e:             # evidența așteptării nu oprește planificarea
            print(f"Așteptările nu s-au notat: {e}", flush=True)
        if plan:
            try:
                adaugate = self.adauga(plan, porneste=not automat)
                if isinstance(adaugate, list):
                    return [nr for nr in plan if nr in adaugate]
            except AntetGresit as e:
                print(e, flush=True)
                return []
        return plan

    def noteaza_asteptarile_planului(self, gata, tinute, motive):
        """Sarcina 159: de ce nu pornesc acum lucrările din coadă (fără cele oprite la „De decis” și fără cele
        care rulează): dependențele, limita agentului, Tyto deschis, agentul ocupat (banda de date)."""
        acum = time.time()
        for nr in self.numere_coada():
            st = self.citeste_stare(nr)
            if st.get("faza") in ("publicat", "neconfirmat", "in_lucru") or gata.get(nr) == "publicat":
                continue
            try:
                s = self.sarcina(nr)
            except ValueError:
                continue
            motiv = None
            nepublicate = [dep for dep in s.depinde if self.citeste_stare(dep).get("faza") != "publicat"]
            agent = st.get("lucrator") if st.get("inlocuit") else s.lucrator
            limita = self.limita_sarcinii(s, st) if st.get("faza") != "produs" else (None, 0)
            if nr in motive:
                motiv = motive[nr]
            elif nepublicate:
                motiv = "dependențe: " + ", ".join(nepublicate)
            elif limita[1]:
                motiv = (text_limita(agent, *limita, acum) if limita[0]
                         else f"limita lui {agent} (până la {ora_scurta(limita[1], acum)})")
            elif nr in tinute:
                motiv = "o lucrare de care depinde e ținută"
            if motiv:
                self.noteaza_asteptarea(nr, motiv, acum)

    def scrie_acum(self, nr):
        """Pasul gata de pornire cere Tyto închis."""
        s = self.sarcina(nr)
        if s.date == "sqlite":
            return False
        if self.scrie_in_date(s):
            return True
        stare = self.citeste_stare(nr)
        if not s.pas_de_scriere or stare.get("faza") != "produs":
            return False
        if not s.baza_separata:
            return True
        copie = stare.get("copie_baza", {})
        if not copie.get("fisiere"):
            return False
        diferenta = self.marcaj(nr).with_name(f"{copie['id']}.json")
        try:
            return bool(obiect(diferenta.read_text(encoding="utf-8")).get("fisiere"))
        except (OSError, UnicodeError):
            return False                  # pasul de import va pregăti sau va diagnostica predarea

    def gata_de_pornire(self, motive=None):
        """(plan, gata): sarcinile din Coada/ fără rezultat publicat care pot porni acum, cele cu prioritate
        întâi, și harta {nr: True/False/"publicat"} a celor cercetate (pentru dependențe)."""
        stari = self.stari_sarcini()
        gata = {nr: "publicat" for nr, st in stari.items() if st.get("faza") == "publicat"} if self.baza_atelier else {}
        executii = self.baza_atelier.executii() if self.baza_atelier else {}

        def poate(nr, cale=()):
            if nr in gata:
                return gata[nr]
            gata[nr] = False
            st = self.citeste_stare(nr)
            if st.get("faza") == "publicat":
                gata[nr] = "publicat"
                return gata[nr]
            try:
                s = self.sarcina(nr)
                self.verifica_antet(s, verifica_git=s.dosar.resolve() != self.radacina.resolve())
            except ValueError:
                return False
            if motiv := self.asteapta_productia(s, stari):
                if motive is not None:
                    motive[nr] = motiv
                return False
            if s.asteapta_agent:
                return False
            pilot = s.fisier.stem == PILOT_EXPLICATII
            if st.get("stare_stricata") or nr in cale or (st.get("faza") in FAZE_OPRITE and (not pilot or "prag_pilot" in st)
                              and not st.get("aprobare_in_asteptare")):
                return False
            if self.baza_atelier and (nr in executii or st.get("faza") == "in_lucru"):
                return False
            if pilot:
                gata[nr] = (self.baza_atelier.dependente_publicate(nr) if self.baza_atelier
                            else all(poate(dep, (*cale, nr)) for dep in s.depinde))
                return gata[nr]
            # Pasul de scriere nu cheamă un model. Comparația verifică separat fiecare configurație.
            if st.get("faza") != "produs" and s.tip != "comparatie":
                model, termen = self.limita_sarcinii(s, st)
                if termen and not (not model and s.tip == "verificare" and not st.get("incercari")
                                   and st.get("reluare", 0) <= time.time() and "pachet" not in st
                                   and self.verificator_liber(s)):
                    return False
            gata[nr] = (self.baza_atelier.dependente_publicate(nr) if self.baza_atelier
                        else all(poate(dep, (*cale, nr)) for dep in s.depinde))
            return gata[nr]

        plan = [nr for nr in self.numere_coada() if poate(nr) is True]
        plan.sort(key=lambda nr: not self.sarcina(nr).prioritate)      # stabil: apoi după număr
        return plan, gata

    def porneste(self, fara_planificare=False):
        if fara_planificare:
            self.stari.mkdir(mode=0o700, parents=True, exist_ok=True)
            # launchd ține veghea în prim-plan, în afara arborelui daemonului pe care îl supraveghează.
            with lacat_liber(self.stari / "veghe-serviciu.lock") as liber:
                if liber:
                    self.veghe(serviciu=True)
            return
        self.verifica_pauza()
        trecut, mesaj = self.verifica_datele()
        if trecut is False:
            raise RuntimeError(f"Datele nu trec verificarea; nu pornesc nimic.\n{mesaj}")
        self.stari.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Sarcina 68 (defectul 4): după `opreste` (pause --all), benzile și veghea pornesc din nou și când nu e
        # nicio sarcină gata; altfel ce intra mai târziu (ciorne, callbackul) stătea în grupuri pe pauză.
        # Veghea, înaintea planificării: „De decis” (scris la adăugare) n-o mai vede lipsă degeaba.
        with lacat(self.stari / "coada.lock"):
            self.pregateste_grupuri(self.porneste_daemon())
            self.pueue("start", "--all")
            (self.stari / "automat").touch()
            (self.stari / "panou-oprit").unlink(missing_ok=True)
        self.asigura_veghe()
        plan = self.planifica(automat=False)
        print("Puse în coadă: " + (", ".join(plan) if plan else "nimic nou") + ".")
        if self.asigura_panou():
            print(f"Panoul de control: {ADRESA_PANOU}")
        self.curata_copii_sigur()
        self.stare()

    def porneste_veghe(self, status=None):
        status = status or self.porneste_daemon()
        if "veghe" not in status["groups"]:
            self.pueue("group", "add", "veghe")
        if not any(j.get("label") == "veghe" and "Done" not in j["status"] for j in status["tasks"].values()):
            mediu = ["env", f"{VAR_ATELIER_DB}=1"] if self.baza_atelier else []
            job = shlex.join(["exec", *mediu, *self.cli, "_veghe"])
            self.pueue("add", "--group", "veghe", "--label", "veghe",
                       "--working-directory", str(self.radacina), "--", job)
        self.pueue("start", "--group", "veghe")

    def veghe_la_zi(self, job):
        """O veghe e pe codul de pe disc dacă a pornit după ultima schimbare a lui dirijor.py sau dacă s-a
        repornit singură pe codul nou (veghe.json, scris de veghe la pornire). Una care așteaptă la rând
        va porni oricum pe codul nou."""
        status = job["status"]
        rulare = status.get("Running") if isinstance(status, dict) else None
        if not rulare:
            return True
        try:
            # Pueue dă ora cu nanosecunde; fromisoformat (Python 3.9) primește cel mult microsecunde.
            pornita = datetime.fromisoformat(re.sub(r"(\.\d{6})\d+", r"\1", rulare["start"])).timestamp()
        except (KeyError, TypeError, ValueError):
            pornita = 0
        cod = SCRIPT.stat().st_mtime_ns
        if pornita * 1e9 >= cod:
            return True
        info = obiect((self.stari / "veghe.json").read_text(encoding="utf-8")) \
            if (self.stari / "veghe.json").is_file() else {}
        return info.get("cod") == cod and isinstance(info.get("pid"), int) and proces_viu(info["pid"])

    def asigura_veghe(self):
        """Cât e pornit modul automat: exact o veghe, pe codul de pe disc. O veghe pornită înaintea ultimei
        schimbări a lui dirijor.py (și care nu s-a repornit singură) e oprită și înlocuită. Rulează la
        `porneste` și la sfârșitul fiecărei sarcini (callbackul Pueue, `_stare`)."""
        if (not (self.stari / "automat").exists() or (self.echipa / "PAUZA").is_file()
                or self.veghe_serviciu_activa()):
            return
        with lacat(self.stari / "veghe_pornire.lock"):
            status = self.porneste_daemon()
            vii = [j for j in status["tasks"].values() if j.get("label") == "veghe" and "Done" not in j["status"]]
            vechi = [j for j in vii if not self.veghe_la_zi(j)]
            if vechi:
                ids = [str(j["id"]) for j in vechi]
                print("Veghea rulează cod vechi; o înlocuiesc (Pueue #" + ", #".join(ids) + ").", flush=True)
                self.pueue("kill", *ids)
                for _ in range(50):
                    status = json.loads(self.pueue("status", "--json"))
                    if all("Done" in status["tasks"].get(i, {"status": {"Done": {}}})["status"] for i in ids):
                        break
                    time.sleep(0.2)
                else:
                    raise RuntimeError("Veghea veche nu s-a oprit după kill; încerc la sfârșitul sarcinii următoare.")
            if vechi or not vii:
                self.porneste_veghe(status)
            elif (status["groups"].get("veghe", {}).get("status") == "Paused"
                  or any("Paused" in j["status"] for j in vii)):
                # Sarcina 68 (defectul 4): o veghe pe pauză (după `opreste`) nu e „la zi”: pornește din nou.
                self.pueue("start", "--group", "veghe")

    def cod_nou_pe_disc(self, cod):
        """Semnătura nouă a lui dirijor.py, dacă s-a schimbat față de `cod`, nu mai e scris de cel puțin 2 s și
        se compilează; altfel None (veghea rămâne pe codul ei până la o versiune bună)."""
        try:
            st = SCRIPT.stat()
            if st.st_mtime_ns == cod or time.time() - st.st_mtime < 2:
                return None
            compile(SCRIPT.read_bytes(), str(SCRIPT), "exec")
        except (OSError, SyntaxError, ValueError) as e:
            if not isinstance(e, OSError):
                print(f"Veghe: dirijor.py nou nu se compilează ({e}); rămân pe codul vechi.", flush=True)
            return None
        eroare = eroare_la_incarcare(SCRIPT)
        if eroare:
            print(f"Veghe: dirijor.py nou nu se încarcă ({eroare}); rămân pe codul vechi.", flush=True)
            return None
        return st.st_mtime_ns

    def improspateaza_tabloul(self, acum=None):
        """Sarcina 257: alegerea automată a agentului cere tabloul de cel mult 30 de minute. Cu panoul închis,
        nimeni nu-l rescria, deci veghea îl rescrie (prin `stare`) înainte să planifice. True dacă l-a rescris."""
        acum = time.time() if acum is None else acum
        try:
            actualizat = estimari.moment(self.tablou_salvat().get("actualizat"))
        except OSError:
            actualizat = None
        if actualizat is not None and 0 <= acum - actualizat <= impartire.VECHIME_MAXIMA:
            return False
        self.stare()
        return True

    def veghe_serviciu_activa(self):
        cale = self.stari / "veghe-serviciu.lock"
        return cale.is_file() and not lacat_liber_acum(cale)

    def asigura_daemon_veghe(self, prima=False):
        """Verifică daemonul și benzile, pe rând cu pornirea și oprirea din panou."""
        with lacat(self.stari / "coada.lock"):
            if (self.stari / "servicii-oprite").exists():
                return None
            intrerupt = False
            if prima and not self.config.is_file():
                stare = self.porneste_daemon()
            else:
                try:
                    stare = self.stare_daemon()
                except (RuntimeError, subprocess.TimeoutExpired) as e:
                    if acces_pueue_refuzat(e):
                        raise
                    stare = self.porneste_daemon()
                    intrerupt = True
            oprita = self.panou_oprit() or (self.echipa / "PAUZA").is_file()
            if not oprita:
                if prima or intrerupt:
                    self.pregateste_grupuri(stare)
                for nume, grup in stare["groups"].items():
                    if grup.get("status") == "Paused":
                        self.pueue("start", "--group", nume)
            if intrerupt:
                scrie(self.stari / "coada-repornita.txt", ora_locala().strftime("%d.%m.%Y %H:%M:%S %z") + "\n")
        if intrerupt and not prima:
            self.stare()
        return stare

    def veghe(self, serviciu=False):
        """Verificarea periodică: ia sarcinile noi și pe cele ieșite din limită, cât e pornit modul automat.
        Când dirijor.py se schimbă pe disc, veghea se repornește pe loc pe codul nou (exec, același job Pueue).
        Sarcina 68 (defectul 7): nicio eroare a unei treceri și niciun dirijor.py lipsă o clipă (checkout, rebase)
        nu o mai opresc; dacă moare totuși, lipsa ei apare la „De decis” și în panou."""
        try:
            cod = SCRIPT.stat().st_mtime_ns
        except OSError:
            cod = None
        if self.stari.is_dir():
            scrie(self.stari / "veghe.json", json.dumps({"pid": os.getpid(), "cod": cod, "pornita": time.time()})
                  + "\n")
        respins = None
        prima = serviciu
        while serviciu or ((self.stari / "automat").exists() and not self.veghe_serviciu_activa()):
            try:
                if not (self.stari / "servicii-oprite").exists():
                    verifica_daemon = serviciu or self.config.is_file()
                    date_pueue = None
                    try:
                        if verifica_daemon:
                            date_pueue = self.asigura_daemon_veghe(prima)
                    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
                        if prima:
                            raise
                        print(f"Veghe (Pueue): {e}", flush=True)
                    with lacat(self.stari / "veghe.lock"):
                        try:
                            curatat = self.curata_stari()
                        except OSError as e:
                            curatat = False
                            print(f"Veghe (curățenie): {e}", flush=True)
                        if prima or curatat:
                            self.stare()
                        if not prima and not self.panou_oprit() and (self.stari / "automat").exists():
                            self.trecere_automata(verifica_daemon, date_pueue is not None)
                    if not prima and (self.stari / "automat").exists():
                        self.urmareste_agentii_liberi()
                    self.asigura_panou()
                    prima = False
            except Exception as e:                  # veghea trăiește; eroarea rămâne în jurnalul jobului
                if prima:
                    raise
                print(f"Veghe: {type(e).__name__}: {e}", flush=True)
            termen = time.time() + VEGHE
            while (ramas := termen - time.time()) > 0:
                time.sleep(min(PAS_VEGHE, ramas))
                if not serviciu and self.veghe_serviciu_activa():
                    return
                try:
                    st = SCRIPT.stat()
                except OSError:
                    continue                         # lipsește o clipă: rămân pe codul meu
                if st.st_mtime_ns in (cod, respins):
                    if not prima and (self.stari / "automat").exists() and self.import_pendinte():
                        break
                    continue
                nou = self.cod_nou_pe_disc(cod)
                if nou is None:
                    if time.time() - st.st_mtime >= 2:
                        respins = st.st_mtime_ns     # nu se compilează sau nu se încarcă: nu reîncerc aceeași
                    continue
                print("Veghe: dirijor.py s-a schimbat; repornesc pe codul nou.", flush=True)
                args = ["porneste", "--fara-planificare"] if serviciu else ["_veghe"]
                os.execv(sys.executable, [sys.executable, str(SCRIPT), "--dosar", str(self.radacina), *args])

    def trecere_automata(self, verifica_daemon, daemon_viu):
        try:
            gata = self.recupereaza_importul_intrerupt()
        except Exception as e:
            gata = False
            print(f"Veghe (recuperare import): {type(e).__name__}: {e}", flush=True)
        if not (self.stari / "automat").exists():
            return
        if gata:
            # Veghea pune înapoi scrierile din jurnale vechi și salvează rotirile rămase.
            try:
                self.roteste_la_veghe()
            except Exception as e:
                print(f"Veghe (jurnal): {type(e).__name__}: {e}", flush=True)
        try:
            self.improspateaza_tabloul()
        except Exception as e:                       # planificarea merge mai departe, pe tabloul care este
            print(f"Veghe (tablou): {type(e).__name__}: {e}", flush=True)
        if verifica_daemon and not daemon_viu:
            return
        self.planifica()
        if daemon_viu:
            self.urmareste_repausul(self.stare_daemon())

    # --- Rotirea jurnalului (sarcina 154) -------------------------------------------------------
    def stare_jurnal(self):
        """Ce știe dirijorul despre rotire (Coada/stare/jurnal.json): {zi, ultima, commit_restant, esuat}."""
        cale = self.stari / "jurnal.json"
        try:
            return obiect(cale.read_text(encoding="utf-8")) if cale.is_file() else {}
        except OSError:
            return {}

    def salveaza_stare_jurnal(self, st, harta=None):
        """Sarcina 336: contorul identificatorilor nu scade (rotirea salvează o stare citită poate înaintea unei
        scrieri), iar harta intrărilor fără identificator (`fara_id`) o schimbă doar numerotarea."""
        self.stari.mkdir(mode=0o700, parents=True, exist_ok=True)
        with lacat(self.stari / "jurnal-stare.lock"):
            pe_disc = self.stare_jurnal()
            contor = max(self.contor_salvat(pe_disc) or 0, self.contor_salvat(st) or 0)
            harta = pe_disc.get("fara_id") if harta is None else harta
            st = {k: v for k, v in st.items() if k not in ("contor", "fara_id")}
            st.update({**({"contor": contor} if contor else {}), **({"fara_id": harta} if harta else {})})
            scrie(self.stari / "jurnal.json", json.dumps(st, ensure_ascii=False, indent=1) + "\n")

    @staticmethod
    def contor_salvat(st):
        c = st.get("contor")
        return c if isinstance(c, int) and not isinstance(c, bool) and c >= 0 else None

    def contor_jurnal(self):
        """Cel mai mare identificator dat vreodată: din jurnal.json; dacă lipsește, din arhive (None: niciunul)."""
        c = self.contor_salvat(self.stare_jurnal())
        if c is not None:
            return c
        dosar = self.echipa / JURNAL_ARHIVA
        gasite = []
        if dosar.is_dir():
            for cale in dosar.iterdir():
                if ARHIVA_LUNA.fullmatch(cale.name) and cale.is_file():
                    try:
                        gasite += [i for x in citeste_arhiva(cale.read_bytes())[1] if (i := id_intrare(x))]
                    except (OSError, ArhivaStricata):
                        pass
        return max(gasite, default=None)

    def harta_fara_id(self):
        h = self.stare_jurnal().get("fara_id")
        if not isinstance(h, dict):
            return {}
        return {k: v for k, v in h.items() if isinstance(v, list)
                and all(isinstance(n, int) and not isinstance(n, bool) for n in v)}

    def _numeroteaza_jurnalul(self):
        """Sarcina 336, cu lacătul jurnalului ținut: intrările fără identificator își primesc numărul, o singură
        dată, în harta din Coada/stare/jurnal.json; Jurnal.md rămâne octet cu octet (rotirea mută intrările exact
        și recunoaște dublurile după text). Întoarce ([(id, intrare)], contorul)."""
        try:
            text = (self.echipa / "Jurnal.md").read_bytes().decode("utf-8", errors="surrogateescape")
        except FileNotFoundError:
            text = ""
        contor, harta = self.contor_jurnal(), self.harta_fara_id()
        intrari, ids, contor_nou, harta_noua = numeroteaza(text, contor, harta)
        if harta_noua != harta or contor_nou > (self.contor_salvat(self.stare_jurnal()) or 0):
            self.salveaza_stare_jurnal({**self.stare_jurnal(), "contor": contor_nou}, harta=harta_noua)
        return list(zip(ids, intrari)), contor_nou

    def intrari_numerotate(self):
        """[(id, intrare)] din Jurnal.md, cu identificatorul stabil (sarcina 336). Citirea nu scrie nimic (și
        legătura doar pentru citire o folosește): o intrare încă nenumerotată primește aici, în memorie, exact
        numărul pe care i-l salvează prima scriere sub lacăt sau prima rotire (amândouă numerotează întâi)."""
        text = (self.echipa / "Jurnal.md").read_bytes().decode("utf-8", errors="surrogateescape")
        intrari, ids, _, _ = numeroteaza(text, self.contor_jurnal(), self.harta_fara_id())
        return list(zip(ids, intrari))

    def ocupat_pentru_jurnal(self):
        """De ce nu se rotește jurnalul acum (o sarcină rulează sau e gata să pornească), sau None.
        Așteptarea păstrează compatibilitatea cu sesiunile deja pornite, care pot edita direct."""
        for agent, _ in AGENTI:
            if self.agent_ocupat(agent):
                return f"{agent} lucrează la o sarcină"
        if self.ocupant_date():
            return "banda de date e ocupată"
        if self.coada.is_dir():
            for nr in self.numere_coada():
                if self.lucru_tinut(nr):
                    return f"sarcina {nr} rulează"
        if self.config.is_file():
            try:
                date = self.stare_daemon()
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
                return f"starea cozii nu se poate citi ({' '.join(str(e).split())[:160]})"
            grupuri = date.get("groups") or {}
            for j in (date.get("tasks") or {}).values():
                fel = j.get("status") or {}
                if j.get("label") == "veghe":
                    continue
                if "Running" in fel or "Locked" in fel:
                    return f"rulează jobul „{j.get('label')}”"
                if ("Queued" in fel and grupuri.get(j.get("group", "default"), {}).get("status") != "Paused"
                        and not self.job_fara_rost(j.get("label"))):
                    return f"jobul „{j.get('label')}” e gata să pornească"
        return None

    def scrie_arhiva(self, cale, continut):
        """Scrierea atomică a unei arhive lunare (separată, ca probele să poată strica scrierea)."""
        scrie_binar(cale, continut)

    def roteste_jurnalul(self, acum=None, proba=False):
        """Arhivează intrările eligibile, sub același lacăt folosit de scriitori.
        Proba citește fișierele existente. Arhivele sunt validate înaintea schimbului atomic al jurnalului."""
        acum = acum or ora_locala_fara_fus()
        if proba:
            return self._roteste_jurnalul(acum, True, [])
        self.stari.mkdir(mode=0o700, parents=True, exist_ok=True)
        with lacat_liber(self.stari / "jurnal.lock") as liber:
            if not liber:
                return {"rezultat": "renuntat", "motiv": "jurnalul este folosit de alt proces"}
            motiv = self.ocupat_pentru_jurnal() or self.jurnal_schimbat_de_curand()
            if motiv:
                return {"rezultat": "renuntat", "motiv": motiv}
            recuperate = []
            self._reia_adaugarea_in_jurnal()
            problema = self._recupereaza_jurnalele_vechi(recuperate)
            try:
                self._numeroteaza_jurnalul()         # sarcina 336: identificatorii, înainte să plece ceva în arhivă
            except OSError as e:
                r = {"rezultat": "esuat", "motiv": f"intrările jurnalului nu s-au putut numerota ({e})"}
            else:
                r = self._roteste_jurnalul(acum, False, recuperate)
            r["recuperate"] = recuperate
            if r["rezultat"] == "rotit":
                self._noteaza_jurnalul()
            if problema and r["rezultat"] != "esuat":
                r["problema"] = problema
        st = self.stare_jurnal()
        la = acum.isoformat(timespec="seconds")
        if r["rezultat"] == "esuat" or r.get("problema"):
            st["esuat"] = {"motiv": r["motiv"] if r["rezultat"] == "esuat" else r["problema"], "la": la}
        if r["rezultat"] in ("esuat", "renuntat"):
            if r["rezultat"] == "esuat" or r.get("problema"):
                self.salveaza_stare_jurnal(st)
            return r
        if not r.get("problema"):
            st.pop("esuat", None)
        st["zi"] = acum.date().isoformat()
        if r["rezultat"] == "rotit":
            st["ultima_rotire"] = {"la": la, "mutate": r["mutate"], "dubluri": r["dubluri"], "luni": r["luni"],
                                   "recuperate": len(r["recuperate"])}
            st["commit_restant"] = r["mutate"]
        self.salveaza_stare_jurnal(st)
        if r["rezultat"] == "rotit":
            r["commit"] = self.comite_jurnalul()
        return r

    # Jurnalele vechi (sarcina 157). Fiecare rotire lasă în Coada/stare/jurnal-vechi/ două fișiere: <id>.md, chiar
    # fișierul scos de la cale (același inode, deci și scrierile întârziate ale celor care îl țineau deschis), și
    # <id>.json: amprenta capului, amprentele intrărilor cunoscute, amprenta textului văzut ultima dată.
    def _intrari_de_acum(self):
        """Numără rapoartele din fiecare loc. O rotire întreruptă poate lăsa aceeași intrare în ambele."""
        jurnal = self.echipa / "Jurnal.md"
        active, arhivate = Counter(), Counter()
        try:
            active.update(cheie_intrare(x) for x in bucati_jurnal(
                jurnal.read_bytes().decode("utf-8", errors="surrogateescape"))[1])
        except OSError:
            pass
        dosar = self.echipa / JURNAL_ARHIVA
        if dosar.is_dir():
            for cale in dosar.iterdir():
                if ARHIVA_LUNA.fullmatch(cale.name) and cale.is_file():
                    try:
                        arhivate.update(cheie_intrare(x) for x in citeste_arhiva(cale.read_bytes())[1])
                    except (OSError, ArhivaStricata):
                        pass
        return active | arhivate

    def _reia_adaugarea_in_jurnal(self):
        """Termină o adăugare întreruptă, sub lacăt. Intenția se salvează înaintea primului octet scris."""
        intentie = self.stari / JURNAL_ADAUGARE
        try:
            date = obiect(intentie.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return
        jurnal = self.echipa / "Jurnal.md"
        text = jurnal.read_bytes() if jurnal.exists() else b""
        pozitie = date["pozitie"]
        adaugat = text[pozitie:]
        continut = base64.b64decode(date["text"], validate=True)
        if len(text) < pozitie or amprenta_text(text[:pozitie]) != date["prefix"]:
            raise ValueError(f"{jurnal.name} s-a schimbat înaintea unei adăugări întrerupte. Raportul e în {intentie}.")
        if not (adaugat.startswith(continut) or continut.startswith(adaugat)):
            raise ValueError(f"Scriere concurentă în {jurnal.name}. Raportul e păstrat în {intentie}.")
        fd = os.open(jurnal, os.O_APPEND | os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o644)
        with os.fdopen(fd, "ab") as f:
            f.write(continut[len(adaugat):])
            f.flush()
            os.fsync(f.fileno())
        fsync_dosar(self.echipa)
        if "recuperare" in date:
            nume, meta = date["recuperare"]
            dosar_vechi = self.stari / JURNAL_VECHI
            if Path(nume).name != nume or not nume.endswith(".json"):
                raise ValueError(f"Nume greșit pentru recuperarea jurnalului: {nume!r}")
            scrie(dosar_vechi / nume, json.dumps(meta, ensure_ascii=False) + "\n")
            fsync_dosar(dosar_vechi)
        intentie.unlink()
        fsync_dosar(self.stari)

    def _adauga_in_jurnal(self, intrari, recuperare=None):
        """Adaugă intrările sub lacăt, cu un rând gol înaintea fiecăreia și cu reluare după întrerupere."""
        self._reia_adaugarea_in_jurnal()
        jurnal = self.echipa / "Jurnal.md"
        text = jurnal.read_bytes() if jurnal.exists() else b""
        bucati, final = [], text[-2:]
        for x in intrari:
            b = x.encode("utf-8", errors="surrogateescape")
            if final:
                bucati.append(b"" if final.endswith(b"\n\n") else b"\n" if final.endswith(b"\n") else b"\n\n")
            bucati.append(b)
            final = b[-2:]
        intentie = {"pozitie": len(text), "prefix": amprenta_text(text),
                    "text": base64.b64encode(b"".join(bucati)).decode("ascii")}
        if recuperare is not None:
            intentie["recuperare"] = recuperare
        scrie(self.stari / JURNAL_ADAUGARE, json.dumps(intentie) + "\n")
        fsync_dosar(self.stari)
        self._reia_adaugarea_in_jurnal()
        self._noteaza_jurnalul(intrari)

    # Sarcina 318: ce s-a scris sub lacăt. Amprentele intrărilor arată la publicare ce a scris o lucrare direct în
    # jurnal (fără lacăt); starea fișierului după ultima scriere sub lacăt face rotirea sigură fără liniștea de 2 minute.
    def scrieri_sub_lacat(self):
        try:
            return obiect((self.stari / JURNAL_SCRIERI).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def _noteaza_jurnalul(self, intrari=()):
        """Se cheamă cu lacătul jurnalului ținut, după o scriere în Jurnal.md."""
        date = self.scrieri_sub_lacat()
        amprente = (date.get("amprente") or []) + [amprenta_mesaj(x) for x in intrari]
        try:
            st = (self.echipa / "Jurnal.md").stat()
            date["stat"] = [st.st_mtime_ns, st.st_size, st.st_ino]
        except OSError:
            date.pop("stat", None)
        date["amprente"] = amprente[-5000:]
        scrie(self.stari / JURNAL_SCRIERI, json.dumps(date) + "\n")

    def adauga_mesaj(self, text):
        """`adauga-mesaj` (vechiul `adauga-raport`): o intrare completă, cu titlu datat și cu expeditor și
        destinatar, adăugată sub lacătul jurnalului."""
        cap, intrari = bucati_jurnal(text)
        if len(intrari) != 1 or cap.strip() or moment_titlu(intrari[0].split("\n", 1)[0]) is None:
            raise ValueError("Trimite un singur raport complet, cu titlul «## AAAA-LL-ZZ HH:MM — De → Către» pe primul rând.")
        return self._adauga_cu_id(intrari[0])

    adauga_raport = adauga_mesaj                  # numele vechi, pentru sesiunile deja pornite

    def _adauga_cu_id(self, intrare):
        """Sub lacăt: numerotează ce nu are identificator, apoi adaugă intrarea cu următorul (sarcina 336).
        Contorul se salvează înaintea scrierii: un număr nu se dă de două ori nici după o întrerupere."""
        self.stari.mkdir(mode=0o700, parents=True, exist_ok=True)
        with lacat(self.stari / "jurnal.lock"):
            self._reia_adaugarea_in_jurnal()
            _, contor = self._numeroteaza_jurnalul()
            numar = contor + 1
            self.salveaza_stare_jurnal({**self.stare_jurnal(), "contor": numar})
            self._adauga_in_jurnal([cu_id(intrare, numar)])
        return numar

    def scrie_mesaj(self, de, catre, subiect, text, acum=None):
        """Unealta `jurnal_scrie`: titlul îl pune ea (ora Bucureștiului, identitatea canonică); sub lacăt.
        Întoarce titlul și identificatorul intrării (ca în unealta `jurnal`)."""
        intrare = text_mesaj(de, catre, subiect, text, acum)
        if de == "octopus" and destinatari_mesaj(catre) == "andrei":
            marca = SUBIECT_PENTRU_ANDREI.fullmatch(subiect.strip())
            if marca:
                rand = text.strip()
                if len(rand.splitlines()) != 1:
                    raise ValueError("Scrie pentru Andrei o singură instrucțiune, pe un rând.")
                with lacat(self.stari / "decizii-panou.lock"):
                    puncte = self.citeste_coordonare("decizii_panou")
                    punct = next((p for p in puncte.values() if p["id"] == marca[1]), None)
                    if punct is None:
                        raise ValueError("Punctul nu mai apare la Detalii. Actualizează panoul și verifică din nou.")
                    numar = self._adauga_cu_id(intrare)
                    punct["mesaj"] = rand
                    self.salveaza_coordonare("decizii_panou", puncte)
                return {"titlu": intrare.split("\n", 1)[0][3:], "intrare": numar}
        return {"titlu": intrare.split("\n", 1)[0][3:], "intrare": self._adauga_cu_id(intrare)}

    def jurnal_pentru(self, pentru, de_la=None, limita=20):
        """„readit”: intrările noi pentru `pentru` (și pentru toți), întregi, după identificatorul stabil."""
        if pentru not in DESTINATARI:
            raise ValueError(f"pentru: unul dintre {', '.join(DESTINATARI)}.")
        if not (de_la is None or de_la == "mea" or (isinstance(de_la, int) and not isinstance(de_la, bool)
                                                       and de_la >= 0)):
            raise ValueError("de_la: identificatorul ultimei intrări citite (0 sau mai mare) sau „mea”.")
        numerotate = self.intrari_numerotate()
        inceput, gasite, mai_sunt = intrari_pentru(numerotate, pentru, de_la, limita)
        ultimul = max((n for n, _ in numerotate), default=0)
        return {"pentru": pentru, "de_la": inceput, "din": len(numerotate),
                "intrari": [{"intrare": n, "text": text_afisat(t)} for n, t in gasite], "mai_sunt": mai_sunt,
                "urmatorul_de_la": gasite[-1][0] if mai_sunt else max(ultimul, inceput)}

    def pune_capul_jurnalului(self):
        """O singură dată: rândurile despre rapoarte și „readit” din capul jurnalului (sarcina 318), sub lacăt.
        Întoarce True dacă a schimbat ceva."""
        jurnal = self.echipa / "Jurnal.md"
        self.stari.mkdir(mode=0o700, parents=True, exist_ok=True)
        with lacat(self.stari / "jurnal.lock"):
            self._reia_adaugarea_in_jurnal()
            text = jurnal.read_text(encoding="utf-8")
            nou = cap_jurnal_nou(text)
            if nou == text:
                return False
            scrie(jurnal, nou)
            self._noteaza_jurnalul()
        return True

    def _curata_rezerva_jurnal(self, rezerva, jurnal):
        """Scoate legătura suplimentară numai dacă același fișier are încă un nume gestionat."""
        if not rezerva.exists():
            rezerva.with_suffix(".json").unlink(missing_ok=True)
            return True
        echivalent = rezerva.with_name(rezerva.name.replace("-citit.md", ".md"))
        for candidat in (jurnal, echivalent):
            try:
                identic = os.path.samestat(rezerva.stat(), candidat.stat())
            except FileNotFoundError:
                continue
            if identic:
                rezerva.unlink()
                rezerva.with_suffix(".json").unlink(missing_ok=True)
                return True
        return False

    def _recupereaza_jurnalele_vechi(self, recuperate):
        """Trecerea prin Coada/stare/jurnal-vechi/: intrările noi (necunoscute la rotire) scrise între timp într-un
        jurnal vechi și care nu sunt nici în Jurnal.md, nici în arhive, se adaugă la sfârșitul Jurnal.md. Ce s-a
        recuperat intră în `recuperate` (titlurile). Întoarce o problemă de arătat la „De decis” sau None.
        Se cheamă doar cu lacătul jurnalului ținut."""
        dosar = self.stari / JURNAL_VECHI
        if not dosar.is_dir():
            return None
        probleme = []
        for meta_cale in sorted(dosar.glob("*.json")):
            md = meta_cale.with_suffix(".md")
            try:
                meta = obiect(meta_cale.read_text(encoding="utf-8"))
            except (OSError, ValueError) as e:
                probleme.append(f"{meta_cale.name} nu se poate citi ({e}); jurnalul vechi de lângă el e păstrat")
                continue
            if meta.get("rezerva") and self._curata_rezerva_jurnal(md, self.echipa / "Jurnal.md"):
                continue
            if not md.is_file():
                meta_cale.unlink(missing_ok=True)       # rotirea s-a oprit înainte să scrie jurnalul nou
                continue
            brut = md.read_bytes()
            a = amprenta_text(brut)
            s = md.stat()
            nou = [s.st_dev, s.st_ino] == meta["id_nou"] if "id_nou" in meta else a == meta.get("nou")
            if not meta.get("schimbat") and not meta.get("rezerva") and nou:
                # Rotirea s-a oprit înainte de schimbul numelor: e doar jurnalul nou, nefolosit.
                md.unlink()
                meta_cale.unlink(missing_ok=True)
                continue
            if a == meta.get("amprenta"):
                continue
            rel = self.cale_echipa(md)
            text = brut.decode("utf-8", errors="surrogateescape")
            cap, intrari = bucati_jurnal(text)
            if amprenta_text(cap.encode("utf-8", errors="surrogateescape")) != meta.get("cap") and not meta.get(
                    "cap_semnalat"):
                probleme.append(f"cineva a schimbat capul jurnalului în fișierul vechi (`{rel}`, păstrat); "
                                "schimbarea nu e în Jurnal.md")
                meta["cap_semnalat"] = meta["pastreaza"] = True
            cunoscute = meta.get("cunoscute") or {}
            # Metadatele de dinainte de 208 conțin o listă de amprente.
            cunoscute = Counter(cunoscute)
            aparitii = Counter()
            de_pus = []
            de_acum = None
            for x in intrari:
                cheie = cheie_intrare(x)
                h = amprenta_text(cheie.encode("utf-8", errors="surrogateescape"))
                aparitii[h] += 1
                if aparitii[h] <= cunoscute[h]:
                    continue
                if de_acum is None:
                    de_acum = self._intrari_de_acum()
                if aparitii[h] > de_acum[cheie]:
                    de_pus.append(x)
                    de_acum[cheie] += 1
            meta.update(cunoscute=dict(cunoscute | aparitii), amprenta=a)
            if de_pus:
                self._adauga_in_jurnal(de_pus, recuperare=(meta_cale.name, meta))
                recuperate.extend(x.split("\n", 1)[0] for x in de_pus)
                print(f"Jurnal: {scrise_puse(len(de_pus))} în jurnalul vechi (`{rel}`) după înlocuire, "
                      "acum în Jurnal.md.", flush=True)
            else:
                scrie(meta_cale, json.dumps(meta, ensure_ascii=False) + "\n")
        return "; ".join(probleme) or None

    def jurnal_schimbat_de_curand(self):
        """Sarcina 160: motivul refuzului dacă Jurnal.md s-a schimbat în ultimele JURNAL_LINISTE secunde (un agent
        poate fi chiar în mijlocul raportului), altfel None."""
        try:
            st = (self.echipa / "Jurnal.md").stat()
        except OSError:
            return None
        vechime = time.time() - st.st_mtime
        if vechime >= JURNAL_LINISTE:
            return None
        if self.scrieri_sub_lacat().get("stat") == [st.st_mtime_ns, st.st_size, st.st_ino]:
            return None                              # sarcina 318: ultima schimbare a fost sub lacăt, deci încheiată
        return (f"Jurnal.md s-a schimbat acum {max(0, round(vechime))} s; un agent poate scrie încă în el. "
                f"Încearcă după {round(JURNAL_LINISTE / 60) or 1} minute de liniște")

    def jurnale_vechi_neprivite(self, dupa=900):
        """Jurnalele vechi schimbate de cel puțin `dupa` secunde, pe care încă nu le-a recuperat nimeni (veghea
        oprită): pentru „De decis”."""
        dosar = self.stari / JURNAL_VECHI
        gasite = []
        if not dosar.is_dir():
            return gasite
        for meta_cale in dosar.glob("*.json"):
            md = meta_cale.with_suffix(".md")
            try:
                meta = obiect(meta_cale.read_text(encoding="utf-8"))
                s = md.stat()
                if ((meta.get("schimbat") or meta.get("rezerva")) and time.time() - s.st_mtime >= dupa
                        and amprenta_text(md.read_bytes()) != meta.get("amprenta")):
                    gasite.append(self.cale_echipa(md))
            except (OSError, ValueError):
                continue
        return sorted(gasite)

    def _roteste_jurnalul(self, acum, proba, recuperate):
        jurnal = self.echipa / "Jurnal.md"
        dosar_arhiva = self.echipa / JURNAL_ARHIVA
        prag = acum - timedelta(days=JURNAL_ZILE)

        def renuntat(motiv):
            return {"rezultat": "renuntat", "motiv": motiv}

        def esuat(motiv):
            return {"rezultat": "esuat", "motiv": motiv}

        if not proba:
            # Fișierele temporare ale unei arhive scrise de o rotire oprită (le scrie numai rotirea, sub lacăt).
            if dosar_arhiva.is_dir():
                for p in dosar_arhiva.glob(".*.tmp"):
                    p.unlink(missing_ok=True)
        vechi_dosar = self.stari / JURNAL_VECHI
        ident = f"{acum:%Y%m%d-%H%M%S}-{uuid4().hex[:8]}"
        rezerva = None
        fd = None
        try:
            sursa = jurnal
            if not proba and jurnal.is_file():
                vechi_dosar.mkdir(mode=0o700, parents=True, exist_ok=True)
                for p in vechi_dosar.glob(".*.tmp"):
                    p.unlink(missing_ok=True)
                rezerva = vechi_dosar / f"{ident}-citit.md"
                scrie(rezerva.with_suffix(".json"), json.dumps({"rezerva": True}) + "\n")
                # Leagă fișierul înainte de citire. Un agent îl poate înlocui înainte de schimbul atomic, iar alt
                # agent poate continua să scrie pe descriptorul inițial după ieșirea dirijorului.
                os.link(jurnal, rezerva, follow_symlinks=False)
                fsync_dosar(vechi_dosar)
                fsync_dosar(self.stari)
                sursa = rezerva
            fd = os.open(sursa, os.O_RDONLY | os.O_NOFOLLOW)
            citit = os.fstat(fd)
            brut = continut_fd(fd)

            def neschimbat():
                """Jurnalul de la cale e tot cel citit: același fișier, aceeași mărime și oră, același conținut."""
                try:
                    s = os.stat(jurnal)
                    if (s.st_ino, s.st_dev, s.st_size, s.st_mtime_ns) != (
                            citit.st_ino, citit.st_dev, citit.st_size, citit.st_mtime_ns):
                        return False
                    return jurnal.read_bytes() == brut
                except OSError:
                    return False

            try:
                text = brut.decode("utf-8")
            except UnicodeDecodeError as e:
                return esuat(f"Jurnal.md nu e UTF-8 valid ({e}); nu l-am atins.")
            cap, intrari = bucati_jurnal(text)
            meta = {"cap": amprenta_text(cap), "amprenta": amprenta_text(brut),
                    "cunoscute": dict(Counter(amprenta_text(cheie_intrare(x)) for x in intrari))}
            if rezerva:
                scrie(rezerva.with_suffix(".json"), json.dumps({**meta, "rezerva": True}) + "\n")
                fsync_dosar(vechi_dosar)
            mutate = {}
            for i, x in enumerate(intrari):
                moment = mutabila(x, prag)
                if moment is not None:
                    mutate[i] = moment
            nimic = {"rezultat": "nimic", "mutate": 0, "dubluri": 0, "luni": []}
            if not mutate:
                return nimic

            # Arhivele de acum, verificate întregi (și păstrate, ca să se poată pune înapoi exact).
            arhive = {}
            if dosar_arhiva.is_dir():
                for cale in sorted(dosar_arhiva.iterdir()):
                    if not ARHIVA_LUNA.fullmatch(cale.name) or not cale.is_file():
                        continue
                    vechi = cale.read_bytes()
                    try:
                        cap_a, intrari_a = citeste_arhiva(vechi)
                    except ArhivaStricata as e:
                        return esuat(f"arhiva {cale.name} e stricată: {e}; n-am atins nimic.")
                    arhive[cale.stem] = {"cale": cale, "vechi": vechi, "cap": cap_a, "intrari": intrari_a,
                                         "ramase": Counter(cheie_arhivare(x) for x in intrari_a)}

            inainte = Counter(intrari)
            for a in arhive.values():
                inainte += Counter(a["intrari"])
            total_inainte = len(intrari) + sum(len(a["intrari"]) for a in arhive.values())

            # Planul: fiecare intrare mutată merge în arhiva lunii ei, dacă nu e deja acolo, exact (rotire oprită).
            dubluri, noi = Counter(), {}
            for i, moment in mutate.items():
                luna = f"{moment:%Y-%m}"
                a = arhive.setdefault(luna, {"cale": dosar_arhiva / f"{luna}.md", "vechi": None,
                                             "cap": cap_arhiva(luna), "intrari": [], "ramase": Counter()})
                ramase = a["ramase"]
                cheie = cheie_arhivare(intrari[i])
                if ramase[cheie] > 0:
                    ramase[cheie] -= 1
                    dubluri[intrari[i]] += 1
                else:
                    noi.setdefault(luna, []).append((moment, intrari[i]))
            for luna, adaugate in noi.items():
                a = arhive[luna]
                ordonate = [(moment_titlu(x.split("\n", 1)[0]) or datetime.min, j, x)
                            for j, x in enumerate(a["intrari"])]
                ordonate += [(moment, len(ordonate) + j, x) for j, (moment, x) in enumerate(adaugate)]
                ordonate.sort(key=lambda t: (t[0], t[1]))
                a["lista"] = [x for _, _, x in ordonate]
                a["nou"] = text_arhiva(a["cap"], a["lista"]).encode("utf-8")
            ramase_jurnal = [x for i, x in enumerate(intrari) if i not in mutate]
            jurnal_nou = (cap + "".join(ramase_jurnal)).encode("utf-8")
            luni = sorted(noi)
            rezumat = {"mutate": len(mutate), "dubluri": sum(dubluri.values()), "luni": luni}

            # Numărătoarea, întâi pe plan: fiecare text nou se recitește exact în intrările plănuite, iar jurnalul
            # nou plus arhivele au exact intrările de dinainte, fără copiile care erau și în jurnal, și în arhivă.
            asteptat = inainte - dubluri
            if bucati_jurnal(jurnal_nou.decode("utf-8")) != (cap, ramase_jurnal):
                return esuat("jurnalul nou nu se recitește în aceleași intrări; n-am scris nimic.")
            dupa = Counter(ramase_jurnal)
            for luna, a in arhive.items():
                if "nou" in a:
                    try:
                        recitit = citeste_arhiva(a["nou"])
                    except ArhivaStricata as e:
                        recitit = e
                    if recitit != (a["cap"], a["lista"]):
                        return esuat(f"arhiva {luna}, plănuită, nu se recitește în aceleași intrări; n-am scris "
                                     "nimic.")
                    dupa += Counter(a["lista"])
                else:
                    dupa += Counter(a["intrari"])
            if dupa != asteptat:
                return esuat(f"numărătoarea planului nu iese (înainte {total_inainte} intrări, {rezumat['dubluri']} "
                             f"dubluri, după ar fi {sum(dupa.values())}); n-am scris nimic.")
            if proba:
                return {"rezultat": "proba", **rezumat, "titluri": [intrari[i].split("\n", 1)[0] for i in mutate]}
            if not neschimbat():
                return renuntat("jurnalul s-a schimbat cât îl citeam")

            # 1. Arhivele: scrise atomic și recitite. La orice problemă, puse înapoi cum erau.
            scrise = []
            dosar_nou = not dosar_arhiva.exists()

            def inapoi_arhivele():
                bune = True
                for cale, vechi, nou in reversed(scrise):
                    try:
                        if cale.read_bytes() != nou:
                            bune = False
                            continue
                        if vechi is None:
                            cale.unlink()
                        else:
                            scrie_binar(cale, vechi)
                    except OSError:
                        bune = False
                scrise.clear()
                if dosar_nou:
                    try:
                        dosar_arhiva.rmdir()
                    except OSError:
                        pass
                fsync_dosar(self.echipa)
                return bune

            def de_pe_disc():
                """Intrările din arhivele de pe disc, fiecare arhivă verificată întreagă."""
                c = Counter()
                for p in sorted(dosar_arhiva.iterdir()):
                    if ARHIVA_LUNA.fullmatch(p.name) and p.is_file():
                        try:
                            c += Counter(citeste_arhiva(p.read_bytes())[1])
                        except ArhivaStricata as e:
                            raise RuntimeError(f"arhiva {p.name}, recitită: {e}") from None
                return c

            try:
                dosar_arhiva.mkdir(exist_ok=True)
                for luna in luni:
                    a = arhive[luna]
                    self.scrie_arhiva(a["cale"], a["nou"])
                    # Ce e acum pe disc e al rotirii (arhiva n-o scrie nimeni altcineva): se pune înapoi și dacă
                    # scrierea a ieșit altfel decât planul.
                    scrise.append((a["cale"], a["vechi"], a["cale"].read_bytes()))
                fsync_dosar(dosar_arhiva)
                fsync_dosar(self.echipa)
                for luna, (cale, _, pe_disc) in zip(luni, scrise):
                    if pe_disc != arhive[luna]["nou"]:
                        raise RuntimeError(f"arhiva {cale.name}, recitită, nu e cea scrisă")
                if Counter(ramase_jurnal) + de_pe_disc() != asteptat:
                    raise RuntimeError(f"numărătoarea pe disc nu iese (înainte {total_inainte} intrări)")
            except (OSError, RuntimeError) as e:
                pus = inapoi_arhivele()
                return esuat(f"{e}; arhivele " + ("sunt puse înapoi cum erau" if pus else
                                                  "n-au putut fi puse toate înapoi") + ", jurnalul e neatins.")

            # 2. Jurnalul nou se scrie în Coada/stare/jurnal-vechi/<id>.md, apoi își schimbă numele, atomic, cu
            # Schimbul păstrează și fișierul care s-ar așeza la cale chiar înainte de apel.
            md, meta_cale = vechi_dosar / f"{ident}.md", vechi_dosar / f"{ident}.json"
            meta["nou"] = amprenta_text(jurnal_nou)

            def fara_urma(rezultat):
                md.unlink(missing_ok=True)
                meta_cale.unlink(missing_ok=True)
                inapoi_arhivele()
                return rezultat

            motiv = self.ocupat_pentru_jurnal()
            if motiv or not neschimbat():
                inapoi_arhivele()
                return renuntat(motiv or "jurnalul s-a schimbat cât lucram")
            try:
                scrie(meta_cale, json.dumps(meta, ensure_ascii=False) + "\n")
                scrie_binar(md, jurnal_nou)
                os.chmod(md, stat.S_IMODE(citit.st_mode))
                nou = md.stat()
                meta["id_nou"] = [nou.st_dev, nou.st_ino]
                scrie(meta_cale, json.dumps(meta, ensure_ascii=False) + "\n")
                fsync_dosar(vechi_dosar)
            except OSError as e:
                return fara_urma(esuat(f"jurnalul nou nu s-a putut scrie ({e}); arhivele sunt puse înapoi."))
            if not neschimbat():
                return fara_urma(renuntat("jurnalul s-a schimbat cât lucram"))
            try:
                schimba_nume(md, jurnal)
            except OSError as e:
                if e.errno == errno.ENOENT:
                    return fara_urma(renuntat("Jurnal.md a lipsit o clipă la înlocuire"))
                return fara_urma(esuat(f"jurnalul nu s-a putut înlocui atomic ({e}); arhivele sunt puse înapoi, "
                                       "jurnalul e neatins."))
            fsync_dosar(self.echipa)
            fsync_dosar(vechi_dosar)
            try:
                meta["schimbat"] = True
                scrie(meta_cale, json.dumps(meta, ensure_ascii=False) + "\n")
            except OSError:
                pass                                 # amprenta „nou” diferă oricum: recuperarea îl tratează la fel

            # Veghea poate citi aceleași fișiere și dacă procesul moare imediat după schimb.
            if JURNAL_URMARIRE > 0:
                time.sleep(JURNAL_URMARIRE)
            problema = self._recupereaza_jurnalele_vechi(recuperate)

            # 4. Verificarea finală, pe disc: fiecare intrare de dinainte e în jurnal sau într-o arhivă (ce au adăugat
            # între timp agenții sau recuperarea e în plus și nu încurcă). Câteva încercări: un agent poate rescrie
            # jurnalul chiar acum.
            asteptat_chei = Counter()
            for x, n in asteptat.items():
                asteptat_chei[cheie_intrare(x)] += n
            for incercare in range(3):
                try:
                    c = Counter(cheie_intrare(x) for x in bucati_jurnal(jurnal.read_bytes().decode("utf-8"))[1])
                    for x, n in de_pe_disc().items():
                        c[cheie_intrare(x)] += n
                    lipsa = asteptat_chei - c
                except (OSError, UnicodeDecodeError, RuntimeError) as e:
                    lipsa = e
                if not lipsa:
                    break
                time.sleep(0.2)
            if lipsa:
                try:
                    meta = {**obiect(meta_cale.read_text(encoding="utf-8")), "pastreaza": True}
                    scrie(meta_cale, json.dumps(meta, ensure_ascii=False) + "\n")
                except (OSError, ValueError):
                    pass
                cate = (cate_intrari(sum(lipsa.values())) if isinstance(lipsa, Counter) else f"? ({lipsa})")
                return esuat(f"după rotire lipsesc din jurnal și din arhive: {cate}; jurnalul de dinainte e păstrat "
                             f"în `{self.cale_echipa(md)}`. Nu am pus nimic înapoi de la mine.")
            r = {"rezultat": "rotit", **rezumat}
            if problema:
                r["problema"] = problema
            return r
        except FileNotFoundError as e:
            if fd is None and not jurnal.exists():
                return {"rezultat": "nimic", "motiv": "jurnalul nu există", "mutate": 0, "dubluri": 0, "luni": []}
            return esuat(f"fișier lipsă în timpul rotirii: {e}")
        except OSError as e:
            return esuat(f"eroare la citirea ori păstrarea jurnalului: {e}")
        finally:
            if fd is not None:
                os.close(fd)
            if rezerva is not None:
                self._curata_rezerva_jurnal(rezerva, jurnal)

    def comite_jurnalul(self):
        """Commitul rotirii (Jurnal.md și Jurnal_arhiva/), dacă depozitul nu e în mijlocul altei operații; altfel
        rămâne pentru trecerea următoare a veghei. Nu trimite nimic la „De decis”. Întoarce ce s-a întâmplat."""
        st = self.stare_jurnal()
        if not st.get("commit_restant"):
            return "nimic de comis"
        mutate = st["commit_restant"]

        def gata(text):
            st.pop("commit_restant", None)
            self.salveaza_stare_jurnal(st)
            return text
        r = comanda("git", "-C", str(self.echipa), "rev-parse", "--show-toplevel", timeout=60)
        if r.returncode:
            return gata("dosarul nu e în Git")
        top = r.stdout.strip()
        try:
            operatie = operatie_git(top)
            if operatie:
                return f"amânat: depozitul e în mijlocul unei alte operații ({operatie})"
            top_real, echipa = Path(top).resolve(), self.echipa.resolve()
            cai = [(echipa / "Jurnal.md").relative_to(top_real).as_posix()]
            if (echipa / JURNAL_ARHIVA).is_dir():
                cai.append((echipa / JURNAL_ARHIVA).relative_to(top_real).as_posix())
            git_depozit(top, "add", "-A", "--", *cai)
            if not git_depozit(top, "diff", "--cached", "--name-only", "--", *cai).strip():
                return gata("nimic de comis")
            mesaj = (f"Rotirea jurnalului: {cate_intrari(mutate) if isinstance(mutate, int) else '? intrări'} "
                     f"mai vechi de {JURNAL_ZILE} zile, mutate în Echipa/{JURNAL_ARHIVA}/")
            git_depozit(top, "commit", "-q", "--only", "-m", mesaj, "--", *cai)
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as e:
            return f"amânat: git a refuzat ({' '.join(str(e).split())[:300]})"
        return gata("făcut")

    def roteste_la_veghe(self, acum=None):
        """Reia adăugările întrerupte și recuperează scrierile din jurnalele vechi.
        Rotirea automată pornește numai cu COGNITO_JURNAL_AUTOMAT=1, cel mult o dată cu succes pe zi."""
        adaugare = (self.stari / JURNAL_ADAUGARE).is_file()
        if not adaugare and not (self.echipa / "Jurnal.md").is_file():
            return None
        acum = acum or ora_locala_fara_fus()
        if adaugare or (self.stari / JURNAL_VECHI).is_dir():
            with lacat_liber(self.stari / "jurnal.lock") as liber:
                problema = None
                if liber:
                    try:
                        self._reia_adaugarea_in_jurnal()
                        problema = self._recupereaza_jurnalele_vechi([])
                    except (OSError, ValueError) as e:
                        problema = str(e)
            if problema:
                st = self.stare_jurnal()
                st["esuat"] = {"motiv": problema, "la": acum.isoformat(timespec="seconds")}
                self.salveaza_stare_jurnal(st)
        st = self.stare_jurnal()
        if st.get("esuat"):
            return None
        if st.get("commit_restant"):
            print(f"Jurnal: commitul rotirii: {self.comite_jurnalul()}.", flush=True)
        if os.environ.get("COGNITO_JURNAL_AUTOMAT") == "1" and st.get("zi") != acum.date().isoformat():
            rezultat = self.roteste_jurnalul(acum)
            if rezultat["rezultat"] in ("rotit", "esuat"):
                print(f"Jurnal: {self.text_rotire(rezultat)}", flush=True)
        return None

    @staticmethod
    def text_rotire(r):
        if r["rezultat"] == "rotit":
            return (f"rotit: {cate_intrari(r['mutate'])} scoase din jurnal, în arhivă "
                    f"({', '.join(r['luni']) or 'erau deja acolo'}"
                    + (f"; {r['dubluri']} erau deja în arhivă și n-au fost dublate" if r["dubluri"] else "")
                    + (f"; {scrise_puse(len(r['recuperate']))} între timp în jurnalul vechi, acum în Jurnal.md"
                       if r.get("recuperate") else "")
                    + f"). Commit: {r.get('commit', '?')}."
                    + (f" De controlat: {r['problema']}." if r.get("problema") else ""))
        if r["rezultat"] == "proba":
            return (f"proba: s-ar muta {cate_intrari(r['mutate'])} ({r['dubluri']} deja în arhivă), în "
                    + (", ".join(r["luni"]) or "nicio arhivă nouă") + ":\n" + "\n".join(r["titluri"]))
        if r["rezultat"] == "nimic":
            return "nimic de mutat." + (f" ({scrise_puse(len(r['recuperate']))} în jurnalul vechi, acum în "
                                        "Jurnal.md.)" if r.get("recuperate") else "")
        if r["rezultat"] == "renuntat":
            return f"nu s-a rotit acum: {r['motiv']}. Se poate încerca din nou mai târziu."
        return f"oprit, fără commit: {r['motiv']}"

    def arhiva_jurnalului(self):
        """Pentru unealta MCP `jurnal`: (câte intrări sunt în arhive, în câte fișiere lunare)."""
        dosar = self.echipa / JURNAL_ARHIVA
        n, fisiere = 0, 0
        if dosar.is_dir():
            for cale in dosar.iterdir():
                if ARHIVA_LUNA.fullmatch(cale.name) and cale.is_file():
                    fisiere += 1
                    brut = cale.read_bytes()
                    try:
                        n += len(citeste_arhiva(brut)[1])
                    except ArhivaStricata:
                        n += len(bucati_jurnal(brut.decode("utf-8", errors="replace"))[1])
        return n, fisiere

    # --- Copiile de lucru (sarcina 46) ---------------------------------------------------------
    def git(self, *args, cwd=None):
        return comanda("git", "-C", str(cwd or self.radacina), *args, timeout=120)

    def copii_de_lucru(self):
        """Worktree-urile sarcinilor ({nr, cale, ramura, head, blocat}) și ramura țintă: `main` (sarcina 68,
        defectul 8: nu ramura pe care stă acum folderul principal), None dacă nu există. (None, None) dacă
        lista nu se poate citi."""
        try:
            r = self.git("worktree", "list", "--porcelain")
        except (OSError, subprocess.SubprocessError):
            return None, None
        if r.returncode:
            return None, None
        intrari, curenta = [], None
        for linie in r.stdout.splitlines():
            if linie.startswith("worktree "):
                curenta = {"cale": Path(linie[9:])}
                intrari.append(curenta)
            elif curenta is None:
                continue
            elif linie.startswith("branch refs/heads/"):
                curenta["ramura"] = linie[len("branch refs/heads/"):]
            elif linie.startswith("HEAD "):
                curenta["head"] = linie[5:]
            elif linie == "locked" or linie.startswith("locked "):
                curenta["blocat"] = linie[7:].strip() or "fără motiv"
        if not intrari:
            return [], None
        copii = []
        for w in intrari[1:]:
            m = COPIE_SARCINA.fullmatch(w["cale"].name) or COPIE_SARCINA.fullmatch(w.get("ramura") or "")
            if m:
                copii.append({**w, "nr": m[1]})
        try:
            r = self.git("rev-parse", "--verify", "--quiet", f"refs/heads/{RAMURA_PRINCIPALA}")
        except (OSError, subprocess.SubprocessError):
            return copii, None
        return copii, RAMURA_PRINCIPALA if r.returncode == 0 else None

    def motiv_copie(self, w, tinta):
        """"" dacă copia se poate șterge; None dacă e încă folosită sau dacă procesul nu are voie să scrie în
        .git (sandboxul unui agent: s-ar șterge pe jumătate); altfel motivul pentru care rămâne."""
        cale, ramura = w["cale"], w.get("ramura")
        if w.get("blocat"):
            m = re.search(r"\bpid (\d+)", w["blocat"])
            if not m:
                return f"e blocată („{w['blocat']}”)"
            if proces_viu(int(m[1])):
                return None                          # sesiunea care a făcut-o încă rulează
        motiv = self.motiv_ramura(ramura or w.get("head", ""), tinta)
        if motiv:
            return motiv
        if not cale.exists():
            return ""
        r = self.git("rev-parse", "--absolute-git-dir", cwd=cale)
        if r.returncode:
            return f"copia nu se poate citi ({r.stderr.strip()[:120]})"
        proba = Path(r.stdout.strip()) / f".dirijor-{uuid4().hex}"
        try:
            proba.touch()
            proba.unlink()
        except OSError:
            return None
        r = self.git("status", "--porcelain", "-z", "--untracked-files=all", "--ignored", cwd=cale)
        if r.returncode:
            return f"starea copiei nu se poate citi ({r.stderr.strip()[:120]})"
        # Fișierele șterse se recuperează din Git; cele ignorate sunt regenerabile, în afară de Lucru/; .claude/
        # ține doar urmele sesiunii care a lucrat în copie. Sarcina 131: nici evidența RTK din copie (Lucru/rtk/)
        # nu e lucru; totalul RTK se citește doar din folderul principal.
        neduse = [x[3:] for x in filter(None, r.stdout.split("\0"))
                  if not (x[:2] in (" D", "D ") or x[3:].startswith(".claude/")
                          or (x[:2] == "!!" and (not x[3:].startswith("Lucru/")
                                                 or x[3:].startswith(RTK_BAZA.rsplit("/", 1)[0] + "/"))))]
        if neduse:
            return (f"are {len(neduse)} {'fișier' if len(neduse) == 1 else 'fișiere'} neaduse pe `{tinta}` "
                    f"(de exemplu `{neduse[0]}`)")
        return ""

    def motiv_ramura(self, ref, tinta):
        """"" dacă munca ramurii (sau a commitului) `ref` e în ramura principală, altfel motivul."""
        if not tinta:
            return "ramura principală nu se poate afla"
        r = self.git("merge-base", "--is-ancestor", ref, tinta)
        if r.returncode == 1:
            return self.continut_neadus(ref, tinta)
        if r.returncode:
            return f"git nu poate compara ramura cu `{tinta}` ({(r.stderr or r.stdout).strip()[:120]})"
        return ""

    def ramuri_ramase(self, copii):
        """Sarcina 131: ramurile sarcinilor (`worktree-sarcina-N…`, `sarcina-N…`) fără copie de lucru: rămân după o
        copie ștearsă de mână sau de altă unealtă. [{nr, ramura}]; [] dacă lista nu se poate citi."""
        r = self.git("for-each-ref", "--format=%(refname:short)", "refs/heads/")
        if r.returncode:
            return []
        luate = {w.get("ramura") for w in copii}
        return [{"nr": m[1], "ramura": ramura} for ramura in r.stdout.split()
                if ramura not in luate and (m := COPIE_SARCINA.fullmatch(ramura))]

    def continut_neadus(self, ref, tinta):
        """Pentru o ramură care nu e în ținta principală: "" dacă munca ei e totuși acolo (adusă prin
        cherry-pick sau prin copiere), altfel motivul pentru care copia rămâne."""
        eticheta = f"ramura `{ref if not re.fullmatch(r'[0-9a-f]{40}', ref) else ref[:10]}`"
        r = self.git("cherry", tinta, ref)
        if not r.returncode and not any(x.startswith("+") for x in r.stdout.splitlines()):
            return ""                                # fiecare commit are un echivalent în țintă
        r = self.git("merge-base", tinta, ref)
        baza = r.stdout.strip()
        if r.returncode or not baza:
            return f"{eticheta} are lucru care nu e în `{tinta}` (baza comună nu se poate afla)"
        r = self.git("diff", "--no-renames", "--name-only", "-z", baza, ref)
        if r.returncode:
            return f"git nu poate compara ramura cu `{tinta}` ({(r.stderr or r.stdout).strip()[:120]})"
        schimbate = [x for x in r.stdout.split("\0") if x]
        if not schimbate:
            return ""
        r = self.git("--literal-pathspecs", "diff", "--no-renames", "--name-only", "-z", tinta, ref, "--",
                     *schimbate)
        if r.returncode:
            return f"git nu poate compara ramura cu `{tinta}` ({(r.stderr or r.stdout).strip()[:120]})"
        diferite = [x for x in r.stdout.split("\0") if x]
        if not diferite:
            return ""                                # fiecare fișier schimbat e identic în țintă
        return (f"{eticheta} are lucru care nu e în `{tinta}`: {len(diferite)} "
                f"{'fișier diferă' if len(diferite) == 1 else 'fișiere diferă'} (de exemplu `{diferite[0]}`)")

    def curata_copii(self):
        """După o sarcină de cod publicată: șterge copia ei de lucru și ramura, dacă munca ramurii e deja în
        ramura principală (ramura e în ea, fiecare commit are un echivalent acolo sau fiecare fișier schimbat e
        identic acolo) și copia nu are lucru neadus. Altfel nu șterge nimic și scrie motivul în copii.json,
        care ajunge la „De decis”."""
        copii, tinta = self.copii_de_lucru()
        lista = self.stari / "copii.json"
        if copii is None:
            # Sarcina 68 (defectul 8): fără lista Git, nu se rescrie nimic (avertismentele vechi rămân).
            print("Dirijor: lista copiilor de lucru nu se poate citi din Git; nu schimb nimic.", flush=True)
            return self.citeste_coordonare("copii")
        vechi = self.citeste_coordonare("copii")
        ramase = {}
        for w in copii:
            nr, cale, ramura = w["nr"], w["cale"], w.get("ramura")
            if cale.resolve() == self.radacina.resolve() or self.citeste_stare(nr).get("faza") != "publicat":
                continue
            motiv = self.motiv_copie(w, tinta)
            if motiv is None:
                if nr in vechi:
                    ramase[nr] = vechi[nr]               # sărită acum (încă folosită, .git nescriibil): rămâne
                continue
            if not motiv:
                if cale.exists():
                    r = self.git("worktree", "remove", "--force", *(["--force"] if w.get("blocat") else []),
                                 str(cale))
                else:
                    r = self.git("worktree", "prune")
                if r.returncode:
                    motiv = f"git n-a putut-o șterge ({(r.stderr or r.stdout).strip()[:160]})"
                elif ramura:
                    # -D: motiv_copie a verificat că munca ramurii e în țintă, chiar adusă prin cherry-pick
                    # sau copiere, când `branch -d` ar refuza-o.
                    r = self.git("branch", "-D", ramura)
                    if r.returncode:
                        motiv = f"copia e ștearsă, dar ramura `{ramura}` nu ({r.stderr.strip()[:160]})"
            if motiv:
                ramase[nr] = {"cale": str(cale), "ramura": ramura, "motiv": motiv}
            else:
                print(f"Copia de lucru a sarcinii {nr} ștearsă: {cale}" + (f", ramura {ramura}." if ramura else "."),
                      flush=True)
        # Sarcina 131: și ramurile rămase fără copie, ale sarcinilor publicate, dacă munca lor e în ramura principală.
        # Lista Git întreagă (cu folderul principal), ca să nu se atingă ramura pe care stă vreo copie.
        r = self.git("worktree", "list", "--porcelain")
        luate = [{"ramura": x[len("branch refs/heads/"):]} for x in r.stdout.splitlines()
                 if x.startswith("branch refs/heads/")] if not r.returncode else None
        for b in self.ramuri_ramase(luate) if luate is not None else ():
            nr, ramura = b["nr"], b["ramura"]
            if self.citeste_stare(nr).get("faza") != "publicat":
                continue
            motiv = self.motiv_ramura(ramura, tinta)
            if not motiv:
                r = self.git("branch", "-D", ramura)
                if r.returncode:
                    motiv = f"ramura `{ramura}` nu s-a putut șterge ({r.stderr.strip()[:160]})"
            if motiv:
                ramase.setdefault(nr, {"cale": "", "ramura": ramura, "motiv": motiv})
            else:
                print(f"Ramura rămasă a sarcinii {nr} ștearsă: {ramura}.", flush=True)
        if self.baza_atelier:
            self.salveaza_coordonare("copii", ramase)
        elif self.stari.is_dir() and (ramase or lista.is_file()):
            scrie(lista, json.dumps(ramase, ensure_ascii=False, indent=2) + "\n")
        return ramase

    def curata_copii_sigur(self):
        try:
            self.curata_copii()
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
            print(f"Dirijor: curățarea copiilor de lucru a eșuat: {e}", file=sys.stderr, flush=True)

    @contextmanager
    def fara_rulare(self, nr):
        dosar = self.marcaj(nr).parent
        dosar.mkdir(mode=0o700, parents=True, exist_ok=True)
        with (dosar / "lucru.lock").open("a") as f:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise RuntimeError(f"Sarcina {nr} rulează acum.") from None
            yield

    @staticmethod
    def setari_tip(s):
        """Setările din antet de care depinde pachetul sarcinii: (verificare, apis_local, productie)."""
        return ([s.profil, s.numar, str(s.dosar)] if s.tip == "verificare" else None,
                [s.text_ocr, s.pagini, str(s.dosar)] if s.tip == "apis-local" else None,
                [s.sursa, s.pagini, s.profil, s.impartire, str(s.dosar)] if s.tip == "productie" else None)

    def pachet_valabil(self, nr, stare):
        """Sarcina 70: pachetul, șablonul și cheile fixate se păstrează la reluare doar dacă antetul are încă
        aceleași setări și același lucrător ca la pregătirea lor (altfel noul verificator ar primi cheile oarbe
        ale celui vechi, fără controlul furnizorului)."""
        try:
            s = self.sarcina(nr)
        except (OSError, ValueError):
            return False
        salvate = (stare.get("verificare"), stare.get("apis_local"), stare.get("productie"))
        # Cu un înlocuitor, `lucrator` e cel care a lucrat; la reluare pornește iar cel numit în antet.
        return salvate == self.setari_tip(s) and stare.get("lucrator") == s.lucrator

    def fara_scrieri_prin_tip(self, nr):
        """Sarcina 146: o sarcină apis-local nu poate scrie, oricum ar fi fost salvată starea (134)."""
        try:
            return self.sarcina(nr).tip == "apis-local"
        except (OSError, ValueError):
            return False

    def aproba(self, nr, motiv):
        """Consemnează decizia asupra pragului afișat. Veghea o aplică la următoarea trecere."""
        if not NUMAR.fullmatch(nr) or not motiv.strip() or len(motiv) > LIMITA_MOTIV:
            raise ValueError(f"aprobă cere un număr de sarcină și un motiv de cel mult {LIMITA_MOTIV} de caractere.")
        with self.fara_rulare(nr):
            stare = self.citeste_stare(nr)
            prag = stare.get("prag_pilot", {})
            if self.fel_oprita(stare) != "aproba" or self.sarcina(nr).fisier.stem != PILOT_EXPLICATII:
                raise ValueError(f"Sarcina {nr} nu așteaptă aprobarea unui prag.")
            stare.setdefault("aprobari", {})[prag["fel"]] = {
                "probe": prag["probe"], "motiv": motiv.strip(), "ora": time.time(),
            }
            stare["aprobare_in_asteptare"] = True
            self.salveaza(nr, stare)
        print(f"Aprobarea pentru sarcina {nr} a fost salvată. Veghea o aplică automat când coada merge.")

    def prag_pilot(self, s, stare):
        """Pragul din sarcina 82, evaluat local din verdict, consum și aprobările consemnate."""
        randuri = []
        for capitol in (3, 9):
            cale = self.radacina / f"Lucru/explicatii-verificare/pascanu2005-c{capitol}.json"
            lot = json.loads(cale.read_text(encoding="utf-8"))
            if not isinstance(lot, list) or not lot or any(
                not isinstance(r, dict) or type(r.get("trece")) is not bool or not isinstance(r.get("pica"), list)
                or any(type(i) is not int or not 1 <= i <= 6 for i in r["pica"]) for r in lot
            ):
                raise ValueError(f"Verdicte incomplete sau nevalide în {cale.name}.")
            randuri.extend(lot)
        trec = sum(r["trece"] for r in randuri)
        greseli = sum(1 in r["pica"] or 5 in r["pica"] for r in randuri)
        probe = [trec, len(randuri), greseli]
        aprobari = stare.setdefault("aprobari", {})
        if (probe == [54, 72, 0] and self.citeste_stare("83").get("faza") == "publicat"
                and not self.citeste_stare("83").get("inchisa")
                and APROBARE_PILOT_0426 in s.fisier.read_text(encoding="utf-8")):
            aprobari.setdefault("calitate", {"probe": probe, "motiv": APROBARE_PILOT_0426})
        text = f"Au trecut {trec} din {len(randuri)} explicații. Greșeli de fapt: {greseli}."

        def asteapta(fel, dovezi, motiv, permite_aprobare=True):
            for camp in ("aprobare_in_asteptare", "eroare", "reluare"):
                stare.pop(camp, None)
            stare.update(faza="neconfirmat", motiv=motiv, fara_scrieri=True,
                         prag_pilot={"fel": fel, "probe": dovezi, "aproba": permite_aprobare})
            self.salveaza(s.nr, stare)
            print(motiv, flush=True)
            return 1

        if (trec * 5 < len(randuri) * 4 or greseli > 2) and aprobari.get("calitate", {}).get("probe") != probe:
            return asteapta("calitate", probe, f"Pilotul este sub prag. {text}")

        pilot = Counter()
        cale = self.sursa_consum()
        if cale.is_file():
            with cale.open(encoding="utf-8") as f:
                for r in csv.DictReader(f, delimiter="\t"):
                    nr = (r.get("sarcina") or "").partition("-")[0]
                    if nr in ("80", "81", "83") and (r.get("tokeni") or "").isdigit():
                        pilot[nr] += int(r["tokeni"])
        if not (pilot["80"] and pilot["81"]):
            return asteapta("consum", probe, "Lipsește consumul pilotului din Consum.tsv.", permite_aprobare=False)
        estimat = 10 * sum(pilot.values())
        date = self.date_agenti()
        saptamana = date.get("cote", {}).get("claude", {}).get("saptamana") or {}
        procent = saptamana.get("ramas")
        if saptamana.get("reset") and saptamana["reset"] <= time.time():
            procent = 100
        tokeni = date.get("tokeni", {}).get("claude")
        if tokeni is not None:
            saptamana_consum = tokeni[1]
        else:
            coada = self.consum_coada()
            saptamana_consum = coada[("claude", True)] + coada[("claude", False)]
        if type(procent) not in (int, float) or not 0 <= procent <= 100 or saptamana_consum <= 0:
            return asteapta("cota", probe, "Verifică sursa cotei săptămânale Claude și reia pragul.",
                            permite_aprobare=False)
        ramas = round(saptamana_consum * procent / 100)
        text += (f" Consum estimat {tokeni_scurt(estimat)} de tokeni, cotă rămasă "
                 f"{tokeni_scurt(ramas)} ({procent:g}%).")
        dovezi = [*probe, estimat]
        if estimat > ramas and aprobari.get("consum", {}).get("probe") != dovezi:
            return asteapta("consum", dovezi, text + " Estimarea depășește cota rămasă.")

        acum = time.time()
        explicatie = " Capitolele pot porni."
        rezultat = self.marcaj(s.nr).parent / "rezultat.md"
        scrie(rezultat, f"{text}{explicatie}\n")
        for camp in ("aprobare_in_asteptare", "prag_pilot", "motiv", "eroare", "reluare", "sesiune", "amanare"):
            stare.pop(camp, None)
        stare.update(faza="publicat", publicat_la=acum, terminat=acum, fara_scrieri=True,
                     pentru_andrei=f"{text}{explicatie}")
        self.salveaza(s.nr, stare)
        print(text + explicatie, flush=True)
        return 0

    def reia(self, nr, forteaza=False, fara_commit=False):
        self.verifica_pauza()
        if not NUMAR.fullmatch(nr):
            raise ValueError(f"Număr de sarcină nevalid: {nr}")
        with self.fara_rulare(nr):
            stare = self.citeste_stare(nr)
            if stare.get("stare_stricata"):
                raise ValueError(stare["stare_stricata"])
            faza = stare.get("faza")
            imposibila = self.publicare_imposibila(stare) if faza == "neconfirmat" else None
            if fara_commit and not (faza == "neconfirmat" and "rezultat" in stare
                                    and (imposibila or stare.get("commit", {}).get("esuat"))):
                raise ValueError(f"Sarcina {nr} nu așteaptă o decizie despre commit.")
            if imposibila and not fara_commit:
                raise ValueError(f"Sarcina {nr}: publicarea copiei este imposibilă. {imposibila} "
                                 "Alege „Fără commit” sau „Închide…”.")
            if faza == "publicat":
                rezultat = self.marcaj(nr).parent / "rezultat.md"
                text = rezultat.read_text(encoding="utf-8") if rezultat.is_file() else ""
                s = self.sarcina(nr)
                if not (forteaza and s.text_liber and not stare.get("inchisa") and not verdict_lucrator(text)[0]):
                    raise ValueError(f"Sarcina {nr} are deja rezultat publicat.")
                # Publicată înainte de regula „REZULTAT:” (11.12, sarcina 39): rezultatul vechi rămâne alături.
                rezultat.rename(rezultat.with_name(f"rezultat-{stare.get('log', 'vechi').removesuffix('.log')}.md"))
                stare.update(faza="neconfirmat", fara_scrieri=True,
                             motiv="Publicată fără „REZULTAT: făcut”; redeschisă cu reia --forteaza.")
                stare.pop("terminat", None)
                faza = "neconfirmat"
            if imposibila and fara_commit:
                commit = stare.setdefault("commit", {})
                commit.pop("esuat", None)
                commit.update(sarit=True, doar_raport=True)
                for camp in ("publicare_git", "motiv", "fara_scrieri", "amanare", "eroare"):
                    stare.pop(camp, None)
                stare["faza"] = faza = "produs"
                self.salveaza(nr, stare)
                print(f"Sarcina {nr}: raportul se publică fără commitul copiei.")
            if faza == "neconfirmat" and stare.get("commit", {}).get("esuat") and "rezultat" in stare:
                # Lucrul și construirea sunt gata: se reia doar commitul (sarcina 58). --forteaza: cu fișierele
                # deja modificate înainte (sau pe altă ramură); --fara-commit: publicată fără commit.
                commit = stare["commit"]
                commit.pop("esuat")
                if forteaza:
                    commit["cu_tot"] = True
                if fara_commit:
                    commit["sarit"] = True
                for camp in ("motiv", "fara_scrieri", "amanare", "eroare"):
                    stare.pop(camp, None)
                stare["faza"] = "produs"
                self.salveaza(nr, stare)
                print(f"Sarcina {nr}: " + ("merge mai departe fără commit." if fara_commit else
                                           "reiau commitul" + (", cu tot." if forteaza else ".")))
                faza = "produs"
            if faza == "neconfirmat" and stare.get("publicare_git") and "rezultat" in stare:
                for camp in ("motiv", "fara_scrieri", "amanare", "eroare"):
                    stare.pop(camp, None)
                stare["faza"] = faza = "produs"
                self.salveaza(nr, stare)
            if faza == "neconfirmat" and stare.get("construire", {}).get("esuata") and "rezultat" in stare:
                # Lucrul agentului e gata: se reia doar construirea (aplicațiile deja instalate nu se refac).
                stare["construire"].pop("esuata")
                for camp in ("motiv", "fara_scrieri", "amanare", "eroare"):
                    stare.pop(camp, None)
                stare["faza"] = "produs"
                self.salveaza(nr, stare)
                print(f"Sarcina {nr}: reiau construirea.")
                faza = "produs"
            if faza == "neconfirmat" and stare.get("pornire_esuata") and "rezultat" in stare:
                # Sarcina 69: lucrul, construirea și commitul sunt gata. `reia`: doar proba de pornire, din nou;
                # `reia --forteaza`: Andrei a văzut și publică totuși.
                stare.pop("pornire_esuata")
                if forteaza:
                    stare["pornire_acceptata"] = True
                else:
                    stare.pop("capturi", None)
                for camp in ("motiv", "fara_scrieri", "amanare", "eroare"):
                    stare.pop(camp, None)
                stare["faza"] = "produs"
                self.salveaza(nr, stare)
                print(f"Sarcina {nr}: " + ("se publică fără o probă de pornire reușită." if forteaza else
                                           "reiau proba de pornire a aplicației."))
                faza = "produs"
            if faza == "neconfirmat" and forteaza and stare.get("doar_citire_picata") and "rezultat" in stare:
                # Sarcina 159: Andrei a văzut ce a schimbat lucrarea „doar citire” și o publică totuși, fără un nou
                # apel al agentului (commitul lui Codex își face mai departe controlul lui).
                stare["doar_citire_acceptata"] = stare.pop("doar_citire_picata")
                for camp in ("motiv", "fara_scrieri", "amanare", "eroare"):
                    stare.pop(camp, None)
                stare["faza"] = "produs"
                self.salveaza(nr, stare)
                print(f"Sarcina {nr}: se publică, cu schimbările văzute de Andrei.")
                faza = "produs"
            if faza == "neconfirmat" and forteaza and stare.get("jurnal_direct") and "rezultat" in stare:
                # Sarcina 318: Andrei a văzut scrierea directă în jurnal și publică totuși lucrarea.
                stare["jurnal_direct_acceptat"] = True
                for camp in ("motiv", "fara_scrieri", "amanare", "eroare"):
                    stare.pop(camp, None)
                stare["faza"] = "produs"
                self.salveaza(nr, stare)
                print(f"Sarcina {nr}: se publică, cu scrierea directă în jurnal văzută de Andrei.")
                faza = "produs"
            if faza == "neconfirmat" and forteaza and ("promovare" in stare or "aplicare" in stare
                                                      or stare.get("paza_picata")):
                # Sarcina 67: pasul de scriere s-a oprit nepublicat (întrerupt, neîncheiat sau cu datele picate).
                # După controlul lui Andrei, se publică fără o nouă promovare sau aplicare. Sarcina 120: la fel
                # o sarcină cu text liber oprită de paza datelor, fără un nou apel al agentului.
                for camp in ("motiv", "fara_scrieri", "amanare", "eroare", "paza_picata"):
                    stare.pop(camp, None)
                stare["faza"] = "produs"
                self.salveaza(nr, stare)
                print(f"Sarcina {nr}: se publică fără o nouă scriere în date.")
                faza = "produs"
            if faza == "neconfirmat" and forteaza:
                rezultat = stare.get("rezultat")
                verdict = linie_verdict_lucrator(rezultat) if isinstance(rezultat, str) else None
                are_raport = verdict and (self.cale_raport(nr).is_file() or stare.get("raport_din_jurnalul_copiei")
                                          or stare.get("copie") and self.raport_in_copie(nr, stare["copie"]).is_file())
                if are_raport and verdict[1].casefold() == "nefăcut":
                    _, motiv = verdict_lucrator(rezultat)
                    stare["motiv"] = motiv
                    self.salveaza(nr, stare)
                    raise ValueError(motiv)
                if are_raport or "produs" in (stare.get("eroare", {}).get("faza"),
                                             stare.get("oprita_de_andrei", {}).get("faza")):
                    # Se reia doar publicarea, inclusiv după o oprire în timpul ei (68, 160).
                    for camp in ("motiv", "fara_scrieri", "amanare", "eroare", "oprita_de_andrei"):
                        stare.pop(camp, None)
                    stare["faza"] = faza = "produs"
                    self.salveaza(nr, stare)
                    print(f"Sarcina {nr}: reiau publicarea.")
            if faza == "neconfirmat":
                fara_scrieri = stare.get("fara_scrieri") or self.fara_scrieri_prin_tip(nr)
                if not fara_scrieri and not forteaza:
                    raise RuntimeError(
                        f"Sarcina {nr} poate avea scrieri: {stare.get('motiv', '')}\nControlează jurnalul și "
                        f"datele, apoi `dirijor.py reia {nr} --forteaza` (continuă sesiunea) sau "
                        f"`dirijor.py inchide {nr} --motiv \"…\"`.")
                for camp in ("faza", "motiv", "retrimiteri", "corectie", "fara_scrieri", "amanare", "reluare",
                             "eroare", "oprita_de_andrei", "moarta", "depasiri_timp", "caderi_trecatoare",
                             "sesiune_reincercare", "motiv_reincercare", "scrieri_posibile_timeout"):
                    stare.pop(camp, None)
                if fara_scrieri and "comparatie" in stare and (
                        stare["comparatie"].get("setari") != setari_comparatie(self.sarcina(nr))):
                    # Sarcina 120: comparația schimbată după pornire începe din nou (rezultatele vechi sunt ale
                    # altor setări).
                    stare.pop("comparatie")
                if fara_scrieri and "pachet" in stare and not self.pachet_valabil(nr, stare):
                    # Sarcina 70: setările sau lucrătorul s-au schimbat, deci pachetul se pregătește din nou.
                    for camp in ("pachet", "sablon_verdicte", "chei_fixate"):
                        stare.pop(camp, None)
                if fara_scrieri:
                    # Producția pornește din nou de la prima parte; pachetul rămâne (dacă e tot al ei).
                    for camp in ("productie", "parti_gata", "parte", "corecturi", "probe", "proba"):
                        stare.pop(camp, None)
                if fara_scrieri:
                    # Nimic de păstrat: pornește din nou, eventual cu alt lucrător sau efort din fișier.
                    stare.pop("copie_baza", None)
                    # Sarcina 184: lucrarea pornește într-o copie nouă (dosarele noi din Lucru/ trec întâi în cel real).
                    self.inchide_copia(nr, stare)
                    stare.pop("copie", None)
                    stare["incercari_anterioare"] = stare.get("incercari_anterioare", []) + stare.pop("incercari", [])
                    for camp in ("sesiune", "lucrator", "efort", "verificare", "apis_local", "inlocuit", "log",
                                 "depozite_inainte", "cognito_inainte", "doar_citire", "doar_citire_rulare",
                                 "atelier_inainte", "raport_comis", "raport_necomis"):
                        stare.pop(camp, None)
                if "pachet" in stare and not Path(stare["pachet"]).is_dir():
                    for camp in ("pachet", "sablon_verdicte", "chei_fixate"):
                        stare.pop(camp, None)
                self.salveaza(nr, stare)
                self.renunta_la_asteptare(nr)        # sarcina 159: ceasul așteptării pornește de la reluare
                print(f"Sarcina {nr} pregătită pentru reluare.")
        self.sincronizeaza_coada()
        self.sarcina(nr)
        self.adauga([nr])

    def inchide(self, nr, motiv):
        if not NUMAR.fullmatch(nr) or not motiv.strip():
            raise ValueError("inchide cere un număr de sarcină și --motiv.")
        with self.fara_rulare(nr):
            stare = self.citeste_stare(nr)
            if stare.get("stare_stricata"):
                raise ValueError(stare["stare_stricata"])
            if stare.get("faza") == "publicat":
                print(f"Sarcina {nr} are deja rezultat publicat.")
                return
            stare.update(faza="publicat", inchisa=motiv.strip(), inchisa_la=time.time(), publicat_la=time.time())
            titlu = self.titlu(nr)
            if titlu != nr:
                stare["titlu"] = titlu               # sarcina 132: numele rămâne și după ce fișierul ei pleacă
            for camp in ("motiv", "amanare", "reluare", "rezultat"):
                stare.pop(camp, None)
            rezultat = self.marcaj(nr).parent / "rezultat.md"
            if not rezultat.exists():
                scrie(rezultat, f"Închisă fără rezultat din coadă: {motiv.strip()}\n")
            self.salveaza(nr, stare)
            self.renunta_la_asteptare(nr)
        print(f"Sarcina {nr} închisă.")
        self.curata_copii_sigur()
        self.stare()

    def ciorne(self):
        """Ciornele din Coada/ciorne/: [{sarcina, nume, titlu}], în ordinea numerelor."""
        rezultat = []
        for f in (self.coada / "ciorne").glob("*.md"):
            m = re.fullmatch(r"([0-9]+[a-z]?)-.+\.md", f.name)
            if not m:
                continue
            try:
                titlu = next((x[2:].strip() for x in f.read_text(encoding="utf-8").splitlines()
                              if x.startswith("# ")), f.stem)
            except OSError:
                titlu = f.stem
            ciorna = {"sarcina": m[1], "nume": f.stem, "titlu": re.sub(r"^Sarcina [0-9]+[a-z]?: ", "", titlu)}
            try:
                if "Eligibili" in self.antet_sarcina(f):
                    ciorna["alegere_agent"] = self.sarcina_din_fisier(m[1], f).asteapta_agent
            except (OSError, ValueError):
                pass
            rezultat.append(ciorna)
        return sorted(rezultat, key=lambda x: cheie_nr(x["sarcina"]))

    def ciorna(self, nr):
        """Trece ciorna `nr` din Coada/ciorne/ în Coada/ (sarcina 47); cu pornirea automată, intră și la rând."""
        if not NUMAR.fullmatch(nr):
            raise ValueError(f"Număr de sarcină nevalid: {nr}")
        gasite = list((self.coada / "ciorne").glob(f"{nr}-*.md"))
        if len(gasite) != 1:
            raise ValueError(f"Nu găsesc ciorna {nr} în Coada/ciorne/.")
        if list(self.coada.glob(f"{nr}-*.md")):
            raise ValueError(f"Sarcina {nr} există deja în coadă; ciorna rămâne pe loc.")
        try:
            s = self.sarcina_din_fisier(nr, gasite[0])
        except ValueError as e:
            raise ValueError(f"Ciorna {nr} nu se poate citi ca sarcină ({e}); a rămas în ciorne.") from None
        self.verifica_atribuirea(s)
        gasite[0].rename(self.coada / gasite[0].name)
        self.sincronizeaza_coada()
        print(f"Ciorna {nr} a intrat în coadă.")
        self.dupa_intrarea_in_coada()

    def sarcini_de_atribuit(self):
        dosare = (self.coada, self.coada / "ciorne")
        fisiere = {}
        for dosar in dosare:
            for f in dosar.glob("*.md"):
                nr = impartire.numar_sarcina(f.stem)
                if nr:
                    fisiere.setdefault(nr, []).append(f)
        rezultat = []
        for nr, gasite in sorted(fisiere.items(), key=lambda x: cheie_nr(x[0])):
            if len(gasite) != 1:
                continue
            f = gasite[0]
            try:
                antet = self.antet_sarcina(f)
                if "Eligibili" not in antet or self.citeste_stare(nr).get("faza"):
                    continue
                s = self.sarcina_din_fisier(nr, f, antet)
                if s.asteapta_agent:
                    rezultat.append(s)
            except (OSError, ValueError):
                continue                        # anteturile greșite din coadă au propriul punct la „De decis”
        return sorted(rezultat, key=lambda s: not s.prioritate)

    def autorii_verificati(self, nr, autori):
        if not nr:
            return ()
        st = self.citeste_stare(nr)
        if st.get("inchisa"):
            return ()
        furnizori = set(autori.get(nr, ()))
        if st.get("faza") == "publicat" and st.get("lucrator"):
            furnizor, _ = impartire.furnizor_si_grup(st["lucrator"], model_folosit(st))
            furnizori.add(furnizor)
        return tuple(sorted(furnizori, key=lambda f: f or ""))

    def profil_atribuire(self, s):
        if s.lucrator == "agy" and s.tip in ("verificare", "productie"):
            return self.profil_estimare(s, {"model": f"gemini-4-neon-{s.efort}"})
        return self.profil_estimare(s)

    def piedica_agent(self, agent, model, acum, limite, cote=None):
        """Sarcina 257: de ce agentul nu poate primi acum lucrarea (limita consemnată în `limite.json` sau
        fereastra modelului cerut la 0%, din cotele tabloului ori din `agenti.json`), sau None."""
        comuna = estimari.numar((limite.get(agent) or {}).get("reluare")) or 0
        if comuna > acum:
            return f"limită consemnată până la {ora_scurta(comuna, acum)}"
        cheie = cheie_model_limita(agent, model)
        if not cheie:
            return None
        termen = max(self.limite_modele(agent, limite, acum, cote).get(cheie, 0),
                     self.limite_modele(agent, limite, acum).get(cheie, 0) if cote is not None else 0)
        return text_limita(agent, cheie, termen, acum) if termen > acum else None

    def lucrare_de_atribuit(self, s, rulari, autori, acum, cote=None):
        optiuni = []
        limite = self.limite()
        for optiune in s.optiuni_agent:
            profil = self.profil_atribuire(optiune)
            furnizor, grup = impartire.furnizor_si_grup(profil.lucrator, profil.model)
            piedica = self.piedica_agent(profil.lucrator, profil.model, acum, limite,
                                         (cote or {}).get(profil.lucrator))
            optiuni.append(impartire.Optiune(profil.lucrator, furnizor,
                                            estimari.estimeaza(rulari, profil, acum), grup, profil.model,
                                            piedica))
        tinte = s.verifica or (estimari.tinte_verificare(s.fisier.stem) if s.fel == "cod" else "")
        tinte = tuple(filter(None, tinte.split(",")))
        confirmati = {nr: self.autorii_verificati(nr, autori) for nr in tinte}
        furnizori = set().union(*(f or (None,) for f in confirmati.values()))
        return impartire.Lucrare(s.fisier.stem, tuple(optiuni), verificare=bool(tinte),
                                 furnizori_verificati=tuple(sorted(furnizori, key=lambda f: f or "")),
                                 cere_confirmare=True, tinte=tuple(nr for nr in tinte if not confirmati[nr]))

    def verifica_atribuirea(self, s, reverifica=False):
        if s.asteapta_agent:
            raise ValueError(f"Sarcina {s.nr} așteaptă confirmarea agentului la «De decis».")
        if reverifica and s.verifica:
            acum = time.time()
            rulari, _ = self.date_estimari(acum)
            autori = self.autorii_verificati(s.verifica, impartire.furnizori_lucrari(rulari, acum))
            furnizor, _ = impartire.furnizor_si_grup(s.lucrator, self.profil_atribuire(s).model)
            if not autori or None in autori or not furnizor or furnizor in autori:
                raise ValueError(f"Agentul ales pentru sarcina {s.nr} nu este confirmat ca independent de "
                                 f"furnizorii sarcinii {s.verifica}.")

    def atribuie_automat(self, acum=None):
        """Sarcina 253: lucrarea din coadă cu `Eligibili:` pornește la agentul ales de `impartire` (cota care
        expiră prima, apoi bugetul orar al ferestrei celei mai strânse), fără confirmarea lui Octopus, când
        estimarea există și încape în cotă. Altfel rămâne la „De decis”, ca propunere. Cere tabloul verificat
        de cel mult 30 de minute (cotele și lucrările care rulează). Întoarce numerele atribuite."""
        if not any(s.fisier.parent == self.coada for s in self.sarcini_de_atribuit()):
            return []
        acum = time.time() if acum is None else acum
        alese = []
        with lacat(self.stari / "coada.lock"):
            self.verifica_pauza()
            candidati = self.sarcini_de_atribuit()
            try:
                date = self.tablou_salvat()
            except FileNotFoundError:
                return []
            actualizat = estimari.moment(date.get("actualizat"))
            if (actualizat is None or not 0 <= acum - actualizat <= impartire.VECHIME_MAXIMA
                    or not (date.get("coada") or {}).get("verificata")):
                return []
            fise = self.sfat_panou(date, acum, candidati)["atribuiri"]
            rulari = None
            for s in candidati:
                fisa = fise.get(s.fisier.stem)
                if (s.fisier.parent != self.coada or not fisa or fisa.get("stare") != "atribuita"
                        or fisa.get("propus") not in fisa.get("eligibili", ())):
                    continue
                st = self.citeste_stare(s.nr)
                if st.get("faza") or st.get("incercari") or st.get("atribuire") or st.get("stare_stricata"):
                    continue
                agent = fisa["propus"]
                tinte = s.verifica or (estimari.tinte_verificare(s.fisier.stem) if s.fel == "cod" else "")
                if tinte:
                    # Verificarea merge doar la alt furnizor decât autorii cunoscuți ai lucrării verificate.
                    if rulari is None:
                        rulari, _ = self.date_estimari(acum)
                    autori = set()
                    for tinta in filter(None, tinte.split(",")):
                        autori.update(self.autorii_verificati(tinta, impartire.furnizori_lucrari(rulari, acum))
                                      or (None,))
                    optiune = next(o for o in s.optiuni_agent if o.lucrator == agent)
                    furnizor, _ = impartire.furnizor_si_grup(agent, self.profil_atribuire(optiune).model)
                    if not autori or None in autori or not furnizor or furnizor in autori:
                        continue
                motiv = fisa["motiv"].replace("Propun ", "Am ales ", 1)
                st["atribuire"] = {
                    "agent": agent, "motiv": motiv, "la": acum, "fisier": s.fisier.name, "verifica": s.verifica,
                    "propus": agent, "motiv_propunere": fisa["motiv"], "intervale": fisa["intervale"],
                    "automat": True,
                }
                self.salveaza(s.nr, st)
                alese.append(s.nr)
                print(f"Sarcina {s.nr}: {motiv}", flush=True)
        return alese

    def confirma_agent(self, nr, agent, motiv=""):
        self.verifica_pauza()
        if not NUMAR.fullmatch(nr) or agent not in FURNIZORI:
            raise ValueError("Confirmarea cere un număr de sarcină și un agent cunoscut.")
        self.stari.mkdir(mode=0o700, parents=True, exist_ok=True)
        with lacat(self.stari / "coada.lock"):
            self.verifica_pauza()
            candidati = self.sarcini_de_atribuit()
            s = next((s for s in candidati if s.nr == nr), None)
            st = self.citeste_stare(nr)
            if s is None or st.get("faza") or st.get("incercari"):
                raise ValueError(f"Sarcina {nr} nu așteaptă confirmarea agentului înainte de prima pornire.")
            date = self.tablou_salvat()
            fisa = self.sfaturi_atribuire(date, candidati)[s.fisier.stem]
            if agent not in fisa["eligibili"]:
                raise ValueError(f"{impartire.nume(agent)} nu este eligibil pentru sarcina {nr}. {fisa['motiv']}")
            propus = fisa["propus"]
            explicatie = " ".join(motiv.split())
            if not explicatie:
                explicatie = (f"A fost confirmată propunerea pentru {impartire.nume(agent)}." if agent == propus else
                              f"A fost ales {impartire.nume(agent)} dintre agenții eligibili.")
            st["atribuire"] = {
                "agent": agent, "motiv": explicatie, "la": time.time(),
                "fisier": s.fisier.name, "verifica": s.verifica, "propus": propus,
                "motiv_propunere": fisa["motiv"], "intervale": fisa["intervale"],
            }
            self.salveaza(nr, st)
            if s.fisier.parent != self.coada:
                s.fisier.rename(self.coada / s.fisier.name)
        self.sincronizeaza_coada()
        print(f"Sarcina {nr}: agent confirmat, {impartire.nume(agent)}.")
        self.dupa_intrarea_in_coada()

    def dupa_intrarea_in_coada(self):
        plan = self.planifica()
        if plan:
            print("Puse în coadă: " + ", ".join(plan) + ".")
        elif not (self.stari / "automat").exists():
            print("Coada e oprită: sarcina pornește când pornești coada.")
        self.stare()

    # --- Panoul de control (sarcina 47) --------------------------------------------------------
    def panou_oprit(self):
        return any((self.stari / nume).exists() for nume in ("panou-oprit", "servicii-oprite"))

    def asigura_panou(self):
        """Pornește panoul (`_panou`, proces separat) dacă nu rulează deja. Rulează la `porneste`, `panou`,
        la sfârșitul fiecărei sarcini și din veghe. Panoul ține lacătul panou.lock cât trăiește."""
        if os.environ.get("COGNITO_FARA_PANOU") or not self.stari.is_dir() or self.panou_oprit():
            return False
        with lacat_liber(self.stari / "panou.lock") as liber:
            if not liber:
                return False
        with (self.stari / "panou.log").open("a") as log:
            subprocess.Popen([*self.cli, "_panou"], cwd=self.radacina, stdin=subprocess.DEVNULL, stdout=log,
                             stderr=subprocess.STDOUT, start_new_session=True)
        return True

    def asteapta_oprirea_panoului(self):
        info = self.stari / "panou.json"
        termen = time.monotonic() + 15
        while True:
            with lacat_liber(self.stari / "panou.lock") as liber:
                if liber:
                    info.unlink(missing_ok=True)
                    return
                try:
                    # Apelul din panou trebuie să-i răspundă înainte ca panoul să se închidă.
                    if json.loads(info.read_text())["pid"] == os.getppid():
                        return
                except (FileNotFoundError, ValueError, KeyError, TypeError):
                    pass
            if time.monotonic() >= termen:
                raise RuntimeError(f"Panoul nu s-a oprit în 15 s. Vezi {self.stari / 'panou.log'}.")
            time.sleep(0.1)

    def porneste_punte(self, panou):
        """Puntea MCP pentru Claude Desktop (sarcina 60): copia din ~/.cognito/ și socketul ei, servit de panou cu
        codul din mcp_cognito.py. Doar pentru Cognito-ul adevărat sau când COGNITO_PUNTE o cere (probele cu
        --dosar nu ating ~/.cognito/). Întoarce funcția de oprire sau None; un eșec nu oprește panoul."""
        if self.radacina != COGNITO and not os.environ.get("COGNITO_PUNTE"):
            return None
        try:
            sys.modules.setdefault("dirijor", sys.modules[__name__])   # mcp_cognito folosește acest modul
            sys.path.insert(0, str(SCRIPT.parent))
            import mcp_cognito
            # Sarcina 118: panoul ține panou.lock, deci un socket găsit la mcp.sock e străin și se înlocuiește.
            opreste = mcp_cognito.porneste_punte(panou, inlocuieste=True)
        except (OSError, ImportError, SyntaxError, ValueError) as e:      # ValueError: UTF-8 stricat în ~/.cognito/
            print(f"Panou: puntea MCP pentru Claude Desktop nu pornește: {e}", flush=True)
            return None
        print(f"Panou: puntea MCP ascultă în {mcp_cognito.dosar_punte_implicit()}", flush=True)
        return opreste

    @staticmethod
    def fisiere_panou():
        if os.environ.get(VAR_ATELIER_DB) == "1":
            return (*FISIERE_PANOU, SCRIPT.with_name("atelier_db.py"))
        return FISIERE_PANOU

    @staticmethod
    def semnatura_panou():
        def mtime(f):
            try:
                return f.stat().st_mtime_ns
            except OSError:                          # lipsă (sau dispărut între verificare și citire)
                return None
        return tuple(mtime(f) for f in Dirijor.fisiere_panou())

    @staticmethod
    def cod_panou_bun():
        """True dacă fișierele panoului se compilează, False dacă unul nu se compilează, None dacă unul e încă în
        scriere (sub 2 s) sau lipsește dirijor.py."""
        try:
            fisiere = [f for f in Dirijor.fisiere_panou() if f.exists()]
            if SCRIPT not in fisiere or time.time() - max(f.stat().st_mtime for f in fisiere) < 2:
                return None
            for f in fisiere:
                compile(f.read_bytes(), str(f), "exec")
        except OSError:
            return None
        except (SyntaxError, ValueError) as e:
            print(f"Panou: codul nou nu se compilează ({e}); rămân pe codul vechi.", flush=True)
            return False
        eroare = eroare_la_incarcare(SCRIPT)
        if eroare:
            print(f"Panou: dirijor.py nou nu se încarcă ({eroare}); rămân pe codul vechi.", flush=True)
            return False
        return True

    def panou(self):
        """Serverul panoului: pagina și acțiunile, doar pe 127.0.0.1, plus puntea MCP pentru Claude Desktop.
        La schimbarea codului se repornește cu același cod de acces."""
        if not self.stari.is_dir():
            return 0
        with lacat_liber(self.stari / "panou.lock") as liber, ExitStack() as semnale:
            if not liber:
                print("Panoul rulează deja.", flush=True)
                return 0
            oprit = False

            def la_semnal(_semnal, _cadru):
                nonlocal oprit
                oprit = True

            for semnal in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
                semnale.callback(signal.signal, semnal, signal.signal(semnal, la_semnal))
            info = self.stari / "panou.json"
            info.unlink(missing_ok=True)   # nimeni nu mai ține lacătul panoului anterior
            if oprit or self.panou_oprit():
                return 0
            cod = os.environ.pop("COGNITO_PANOU_COD", "") or secrets.token_urlsafe(24)
            panou = Panou(self, cod, PORT_PANOU)
            with ExitStack() as inchidere:
                inchidere.callback(info.unlink, missing_ok=True)
                try:
                    server = ServerPanou((GAZDA_PANOU, PORT_PANOU), panou)
                except OSError as e:
                    print(f"Panoul nu poate asculta pe {GAZDA_PANOU}:{PORT_PANOU}: {e}", flush=True)
                    return 1
                inchidere.callback(server.server_close)
                semnatura = self.semnatura_panou()
                opreste_punte = self.porneste_punte(panou)
                if opreste_punte:
                    inchidere.callback(opreste_punte)
                threading.Thread(target=server.serve_forever, daemon=True).start()
                inchidere.callback(server.shutdown)
                scrie(info, json.dumps({"pid": os.getpid(), "adresa": ADRESA_PANOU, "pornit": time.time()}) + "\n")
                print(f"Panoul ascultă la {ADRESA_PANOU}", flush=True)
                esecuri, verificat, respins = 0, 0.0, None
                while True:
                    termen = time.monotonic() + PAS_VEGHE
                    while True:
                        if oprit or (self.panou_oprit() and not panou.actiune.locked()):
                            return 0
                        ramas = termen - time.monotonic()
                        if ramas <= 0:
                            break
                        time.sleep(min(0.2, ramas))
                    pe_disc = self.semnatura_panou()
                    bun = self.cod_panou_bun() if pe_disc not in (semnatura, respins) else None
                    if bun is False:
                        respins = pe_disc                # nu se compilează: rămân pe codul meu
                    elif bun:
                        print("Panou: dirijor.py s-a schimbat; repornesc pe codul nou.", flush=True)
                        break
                    if time.time() - verificat >= 60:
                        verificat = time.time()
                        try:
                            self.pueue("status", "--json", timeout=5)
                            esecuri = 0
                        except (OSError, RuntimeError, subprocess.SubprocessError) as e:
                            esecuri = 0 if acces_pueue_refuzat(e) or self.pid_pueue_viu() else esecuri + 1
                        if esecuri >= PANOU_FARA_COADA:
                            print("Panou: daemonul Pueue nu mai răspunde; mă opresc.", flush=True)
                            return 0
            if not oprit and not self.panou_oprit():
                os.execve(sys.executable, [*self.cli, "_panou"], {**os.environ, "COGNITO_PANOU_COD": cod})
            return 0

    def randuri_consum(self, s, incercari):
        randuri = []
        for incercare in incercari:
            if "id" not in incercare:
                continue
            data = ora_locala(incercare["inceput"]).strftime("%Y-%m-%d %H:%M")
            tokeni, apeluri = incercare["tokeni"], incercare.get("apeluri")
            pe_apel = round(tokeni / apeluri) if type(tokeni) is int and type(apeluri) is int and apeluri else None
            valori = (data, s.fisier.stem, incercare.get("lucrator", s.lucrator), incercare.get("efort", s.efort),
                      tokeni,
                      round(incercare["durata"] / 60, 3),
                      *(incercare.get(camp) for camp in CAMPI_CONSUM),
                      incercare["rezultat"], incercare["id"], apeluri, pe_apel, incercare.get("model"),
                      incercare.get("ocoliri_rtk"),
                      # Sarcina 159: așteptarea dinaintea rulării, în minute, și motivul ei.
                      None if incercare.get("asteptare") is None else round(incercare["asteptare"] / 60, 3),
                      None if "asteptare" not in incercare else " ".join(
                          str(incercare.get("motiv_asteptare") or "").split()))
            randuri.append("\t".join("?" if v is None else str(v) for v in valori))
        return randuri

    @staticmethod
    def date_consum(randuri):
        return [dict(zip(COLOANE.split("\t"), rand.split("\t"))) for rand in randuri]

    def rezultate_estimari(self, incercari):
        return [estimari.eveniment_rezultat(i["id"], i["inceput"] + i["durata"], i["rezultat"],
                                             self.valori_incercare(i)) for i in incercari if "id" in i]

    def inregistreaza_consum(self, s, incercari, consum_vechi=None):
        randuri = self.randuri_consum(s, incercari)
        if consum_vechi:
            randuri.append(consum_vechi)
        if self.baza_atelier:
            if randuri:
                self.baza_atelier.inregistreaza_consum(self.date_consum(randuri), self.rezultate_estimari(incercari))
            return
        if not randuri:
            return
        with lacat(self.stari / "consum.lock"):
            tsv = self.echipa / "Consum.tsv"
            continut = tsv.read_text(encoding="utf-8") if tsv.exists() else ""
            antet, *existente = continut.splitlines() or [COLOANE]
            if antet not in (COLOANE, COLOANE_V5, COLOANE_V4, COLOANE_V3, COLOANE_V2, COLOANE_VECHI):
                raise ValueError(f"Antet necunoscut în {tsv}.")
            latime = len(COLOANE.split("\t"))
            existente = [r + "\t" * (latime - len(r.split("\t"))) for r in existente if r]
            id_uri = {r.split("\t")[COL_INCERCARE] for r in existente}
            for rand in randuri:
                campuri = rand.split("\t")
                if len(campuri) == latime:
                    if campuri[COL_INCERCARE] in id_uri:
                        continue
                    id_uri.add(campuri[COL_INCERCARE])
                else:
                    rand += "\t" * (latime - len(campuri))
                    if rand in existente:
                        continue
                existente.append(rand)
            actualizat = "\n".join([COLOANE, *existente]) + "\n"
            if actualizat != continut:
                scrie(tsv, actualizat)
        self.noteaza_rezultate_estimari(self.rezultate_estimari(incercari))

    # --- Construirea aplicațiilor (sarcina 46) --------------------------------------------------
    def script_construire(self, aplicatie):
        _, relativ, variabila = APLICATII[aplicatie]
        return Path(os.environ.get(variabila) or (self.radacina / relativ)).resolve()

    def incheie_rezolvarile(self, nr, stare):
        """Cu banda de date ținută, termină și o arhivare întreruptă după instalare."""
        construire = stare["construire"]
        cereri = {}
        for autor, iduri in construire["rezolvari"].items():
            for id_ in iduri:
                cereri.setdefault(id_, int(autor) if autor.isdecimal() else autor)
        if "semnalari_rezolvate" not in construire:
            inainte = stare.get("cognito_inainte")
            top = Path(inainte["top"]) if inainte else None
            cai = ("Sistem/" + nume for nume in (*JURNALE_SEMNALARI, ISTORIC_SEMNALARI))
            if top == self.radacina.resolve() and "fisiere_inainte_de_arhivare" not in construire:
                # La commitul Codex, scuzăm doar fișierele pe care nu le schimbase agentul înainte de arhivare.
                modificate = stare_depozit(top)["fisiere"]
                construire["fisiere_inainte_de_arhivare"] = [
                    cale for cale in cai if modificate.get(cale) == inainte["fisiere"].get(cale)]
                self.salveaza(nr, stare)
            instalare = int(nr) if nr.isdecimal() else nr
            construire["semnalari_rezolvate"] = arhiveaza_semnalari(self.radacina, instalare, cereri)
            if curate := construire.pop("fisiere_inainte_de_arhivare", []):
                construire["amprente_arhivare"] = {cale: amprenta_fisier(top / cale) for cale in curate}
        # Bonul rămâne la instalare. Lucrarea publicată își mai poate salva starea când strânge copia.
        construire["rezolvari_incheiate"] = construire.pop("rezolvari")
        self.salveaza(nr, stare)

    def rezolvari_pentru_instalare(self, s):
        stari = self.stari_sarcini()
        incheiate = {}
        for st in stari.values():
            for nr, iduri in st.get("construire", {}).get("rezolvari_incheiate", {}).items():
                incheiate.setdefault(nr, set()).update(iduri)
        cereri = {s.nr: list(s.rezolva.values())} if s.rezolva else {}
        for nr, st in sorted(stari.items(), key=lambda x: cheie_nr(x[0])):
            if st.get("faza") == "publicat":
                iduri = [id_ for id_ in st.get("rezolva_amanat", []) if id_ not in incheiate.get(nr, ())]
                if iduri:
                    cereri[nr] = iduri
        return cereri

    def construieste(self, s, stare):
        """Construiește și instalează aplicațiile din „Construiește:”, după „REZULTAT: făcut”, cu Tyto,
        Tyto nou și Cognito închise și, la înlocuirea din /Applications, cu banda de date ținută (sarcina 46b).
        None când toate sunt gata; altfel codul de ieșire al jobului (75: așteaptă Tyto
        închis, iar veghea o reia; 1: scriptul a picat, sarcina merge la „De decis”)."""
        dosar = self.marcaj(s.nr).parent
        construire = stare.setdefault("construire", {})
        gata = construire.setdefault("gata", [])

        def asteapta(nume, tyto):
            if not construire.get("asteapta"):
                construire["asteapta"] = time.time()
                self.salveaza(s.nr, stare)
            print(f"{motiv_tyto(tyto)}. Instalarea lui {nume} așteaptă.", flush=True)
            return 75

        def picata(nume, cod, log):
            coada = log.read_text(encoding="utf-8", errors="replace").splitlines()[-RANDURI_EROARE:]
            construire["esuata"] = aplicatie
            stare.update(faza="neconfirmat", fara_scrieri=True, motiv=(
                f"Construirea lui {nume} a picat (cod {cod}); lucrul agentului e gata și nu se repetă. "
                f"Ultimele rânduri: " + " | ".join(x.strip() for x in coada if x.strip())))
            self.salveaza(s.nr, stare)
            print(stare["motiv"] + f" Vezi {log}", flush=True)
            return 1

        if "rezolvari" in construire:
            nume = APLICATII[gata[-1]][0]
            with self.banda_date(s.fisier.stem, f"semnalări după instalarea {nume}"):
                if (tyto := tyto_deschis()) is not False:
                    return asteapta(nume, tyto)
                construire.pop("asteapta", None)
                self.incheie_rezolvarile(s.nr, stare)

        for aplicatie in s.construieste:
            if aplicatie in gata:
                continue
            nume = APLICATII[aplicatie][0]
            if (tyto := tyto_deschis()) is not False:
                return asteapta(nume, tyto)
            if construire.pop("asteapta", None) is not None:
                # Sarcina 69 (defectul 12): salvat acum, nu abia după instalare, ca panoul să nu mai ceară
                # „Închide Tyto” cât se construiește.
                self.salveaza(s.nr, stare)
            script = self.script_construire(aplicatie)
            log = dosar / f"construire-{aplicatie}.log"
            # 1. Construirea, cu --fara-instalare: durează minute și nu atinge datele, deci nu ține banda de date.
            print(f"Construiesc {nume}: {script}", flush=True)
            with lacat(self.stari / "construire.lock"), log.open("w") as iesire:
                try:
                    r = subprocess.run([str(script), "--fara-instalare"], cwd=script.parent, stdout=iesire,
                                       stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=mediu_lucrator(),
                                       timeout=TIMP_CONSTRUIRE)
                    cod = r.returncode
                except (OSError, subprocess.SubprocessError) as e:
                    print(f"Scriptul nu a pornit sau nu s-a terminat: {e}", file=iesire, flush=True)
                    cod = None
            construit = CONSTRUIT.findall(log.read_text(encoding="utf-8", errors="replace"))
            if cod == 0 and not (construit and Path(construit[-1]).is_dir()):
                with log.open("a") as iesire:
                    print("Scriptul nu a spus ce a construit (rândul „construit: …app”).", file=iesire)
                cod = "fără aplicație"
            if cod != 0:
                return picata(nume, cod, log)
            # 2. Înlocuirea din /Applications așteaptă scrierile în date (Gemini, 11.12) și Tyto închis.
            aplicatie_noua = Path(construit[-1])
            tinta = Path(os.environ.get(VAR_APLICATII) or "/Applications") / aplicatie_noua.name
            with self.banda_date(s.fisier.stem, f"instalare {nume}"):
                if (tyto := tyto_deschis()) is not False:
                    return asteapta(nume, tyto)
                print(f"Instalez {nume}: {tinta}", flush=True)
                with log.open("a") as iesire:
                    try:
                        # Ca în script: rm -rf, apoi ditto (păstrează semnătura și atributele pachetului).
                        if tinta.is_symlink() or tinta.is_file():
                            tinta.unlink()
                        elif tinta.exists():
                            shutil.rmtree(tinta)
                        r = subprocess.run(["ditto", str(aplicatie_noua), str(tinta)], stdout=iesire,
                                           stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=600)
                        cod = r.returncode
                    except (OSError, subprocess.SubprocessError) as e:
                        print(f"Instalarea nu a reușit: {e}", file=iesire, flush=True)
                        cod = None
                    if cod == 0:
                        print(f"instalat: {tinta}", file=iesire, flush=True)
                if cod != 0:
                    return picata(nume, cod, log)
                gata.append(aplicatie)
                construire["la"] = time.time()
                if len(gata) == len(s.construieste) and (rezolvari := self.rezolvari_pentru_instalare(s)):
                    construire["rezolvari"] = rezolvari
                self.salveaza(s.nr, stare)
                if "rezolvari" in construire:
                    if (tyto := tyto_deschis()) is not False:
                        return asteapta(nume, tyto)
                    self.incheie_rezolvarile(s.nr, stare)
            print(f"Instalat: {nume}.", flush=True)
        return None

    # --- Commitul și capturile aplicației (sarcina 58) -------------------------------------------
    def depozite_aplicatii(self, s):
        """Depozitele Git ale aplicațiilor din „Construiește:” (al folderului scriptului), fără dubluri."""
        depozite = []
        for aplicatie in s.construieste:
            try:
                r = comanda("git", "-C", str(self.script_construire(aplicatie).parent), "rev-parse",
                            "--show-toplevel", timeout=60)
            except (OSError, subprocess.SubprocessError):
                continue
            top = r.stdout.strip()
            if r.returncode == 0 and top and top not in depozite:
                depozite.append(top)
        return depozite

    def instantaneu_depozite(self, s):
        """Starea depozitelor aplicațiilor înainte de agent: ce era deja modificat rămâne în afara commitului."""
        inainte = {}
        for top in self.depozite_aplicatii(s):
            try:
                inainte[top] = stare_depozit(top)
            except (OSError, RuntimeError, subprocess.SubprocessError) as e:
                print(f"Starea depozitului {top} nu s-a putut citi: {e}", flush=True)
        return inainte

    def comite(self, s, stare):
        """Commitul schimbărilor sarcinii în depozitele aplicațiilor, după construirea reușită. None: gata
        (sau nimic de făcut); 1: nu se poate fără Andrei, sarcina merge la „De decis” (fel „commit”)."""
        c = stare.setdefault("commit", {})
        if c.get("sarit"):
            return None
        gata = c.setdefault("gata", {})
        inainte_toate = stare.get("depozite_inainte")
        cu_tot = c.get("cu_tot", False)
        mesaj = f"{self.titlu(s.nr)} (sarcina {s.nr})"

        def esuat(top, motiv, fisiere=()):
            c["esuat"] = {"depozit": top, "motiv": motiv, "fisiere": list(fisiere)}
            stare.update(faza="neconfirmat", fara_scrieri=True, motiv=(
                f"Lucrul e gata și aplicația e construită, dar commitul în {top} nu s-a făcut: {motiv}"
                + (" Fișiere în joc: " + ", ".join(fisiere) + "." if fisiere else "")))
            self.salveaza(s.nr, stare)
            print(stare["motiv"], flush=True)
            return 1

        for top in self.depozite_aplicatii(s):
            if top in gata:
                continue
            try:
                with lacat_publicare_git(top):
                    operatie = operatie_git(top)
                    if operatie:
                        return esuat(top, f"depozitul e în mijlocul unei alte operații ({operatie}).")
                    acum = stare_depozit(top)
                    inainte = (inainte_toate or {}).get(top)
                    if inainte is None:
                        schimbate = sorted(acum["fisiere"])
                        if schimbate and not cu_tot:
                            return esuat(top, "starea dinainte de sarcină nu e cunoscută, deci nu se știe care "
                                              "fișiere sunt ale ei.", schimbate)
                    else:
                        schimbate = sorted(f for f, h in acum["fisiere"].items() if inainte["fisiere"].get(f) != h)
                        atinse = [f for f in schimbate if f in inainte["fisiere"]]
                        if atinse and not cu_tot:
                            return esuat(top, "unele fișiere schimbate de sarcină erau deja modificate înainte "
                                              "de ea.", atinse)
                        if acum["ramura"] != inainte["ramura"] and schimbate and not cu_tot:
                            return esuat(top, f"depozitul e pe {acum['ramura']}, nu pe {inainte['ramura']}, "
                                              "ca la pornirea sarcinii.")
                    if not schimbate:
                        print(f"Commit: nimic schimbat de sarcină în {top}.", flush=True)
                        gata[top] = None
                        self.salveaza(s.nr, stare)
                        continue
                    git_depozit(top, "add", "-A", "--", *schimbate)
                    oid = comite_fisiere_adaugate(top, mesaj, schimbate)
                    gata[top] = {"commit": oid, "fisiere": len(schimbate), "ramura": acum["ramura"]}
                    if oid is None:
                        c["nimic_de_comis"] = True
            except (OSError, RuntimeError, subprocess.SubprocessError) as e:
                return esuat(top, f"git a refuzat ({' '.join(str(e).split())}).")
            self.salveaza(s.nr, stare)
            if oid:
                print(f"Commit în {top} ({acum['ramura']}): {len(schimbate)} fișiere, „{mesaj}”.", flush=True)
        c.pop("esuat", None)
        self.salveaza(s.nr, stare)
        return None

    def permise_codex(self, s, top):
        """Căile (față de rădăcina depozitului) pe care sarcina codex le poate schimba; cele cu „/” sunt dosare."""
        try:
            baza = Path(os.path.relpath(s.dosar.resolve(), Path(top).resolve())).as_posix()
        except ValueError:
            baza = "."
        baza = "" if baza == "." else baza + "/"
        # Sarcina 179: cu atelierul separat, jurnalul e în atelier; Echipa/Jurnal.md din alt depozit (Cognito, cu
        # Echipa veche) nu mai e al sarcinii.
        jurnal = PERMISE_CODEX if (not self.atelier or (s.dosar / PERMISE_CODEX[0]).resolve()
                                   == (self.echipa / "Jurnal.md").resolve()) else ()
        return tuple(baza + x for x in jurnal + s.fisiere)

    def jurnal_in_depozit(self, top):
        """Calea jurnalului echipei față de rădăcina depozitului `top`, sau None dacă jurnalul nu e în el."""
        try:
            return (self.echipa / "Jurnal.md").resolve().relative_to(Path(top).resolve()).as_posix()
        except ValueError:
            return None

    # --- Copia de lucru a unei lucrări Codex și jurnalul (sarcina 184) ---------------------------------------
    def lucreaza_in_copie(self, s, stare):
        """O lucrare Codex cu text liber rulează în copia ei de Git. Rămân în
        dosarul comun: lucrările cu date separate (au copia lor), cele care scriu în Sistem/ sau construiesc
        aplicațiile (scrierile lor nu se pot aduce dintr-o copie) și cele pornite înainte în dosarul comun."""
        if "copie" in stare:
            return True
        return (s.lucrator == "codex" and s.text_liber and not s.baza_separata and not s.scrie_sistem
                and not s.construieste and not stare.get("incercari") and "cognito_inainte" not in stare)

    @staticmethod
    def dosar_in_copie(c):
        """Dosarul sarcinii, în copie (copia e a întregului depozit; dosarul poate fi un subdosar)."""
        return Path(c["cale"]) if c["rel"] == "." else Path(c["cale"]) / c["rel"]

    @staticmethod
    def cai_claude(c):
        return (".claude",) if c["rel"] == "." else (".claude", c["rel"] + "/.claude")

    def ignorate_claude(self, cale, c):
        return [f for f in git_depozit(cale, "ls-files", "-z", "--others", "--ignored", "--exclude-standard",
                                       "--", *self.cai_claude(c)).split("\0") if f and not cale_copie_lucrare(f)]

    def legaturi_ignorate(self, top, cale):
        """În copie, fișierele și dosarele ignorate de Git din rădăcină și din Lucru/ (clonele, probele, Aplicatia/)
        devin legături spre cele reale, ca toate căile din sarcini să meargă. Întoarce căile legate."""
        legate = []
        for sub in ("", "Lucru"):
            real = top / sub
            if not real.is_dir() or real.is_symlink() or (cale / sub).is_symlink():
                continue
            for x in sorted(real.iterdir()):
                rel = (Path(sub) / x.name).as_posix()
                tinta = cale / rel
                if x.name in (".git", ".claude") or tinta.exists() or tinta.is_symlink():
                    continue
                r = comanda("git", "-C", str(top), "check-ignore", "-q", "--", rel + ("/" if x.is_dir() else ""),
                            timeout=60)
                if r.returncode != 0:
                    continue
                tinta.parent.mkdir(parents=True, exist_ok=True)
                tinta.symlink_to(x)
                legate.append(rel)
        return legate

    def scrieri_in_copie(self, c):
        """Dosarele reale în care Codex mai scrie, pe lângă copie: cele din Lucru/ legate (ignorate de Git)."""
        top = Path(c["top"])
        return [str((top / x).resolve()) for x in c.get("legate", ())
                if x.startswith("Lucru/") and (top / x).is_dir() and not (top / x).is_symlink()]

    def pregateste_copia_lucrarii(self, s, stare):
        """Copia de Git a lucrării, făcută o singură dată (la reluare, aceeași): un worktree al depozitului dosarului
        la HEAD, cu fișierele modificate sau noi din dosarul comun puse peste (copia pornește din aceeași stare),
        cu legăturile spre ce e ignorat, cu jurnalul echipei de acum în `Echipa/Jurnal.md` și cu o copie a bazei.
        Întoarce dosarul în care rulează agentul."""
        c = stare.get("copie")
        if c is None:
            top = Path(git_depozit(s.dosar, "rev-parse", "--show-toplevel").strip())
            rel = Path(os.path.relpath(s.dosar.resolve(), top.resolve())).as_posix()
            cale = self.marcaj(s.nr).parent / COPIE_LUCRARE
            if cale.exists() or cale.is_symlink():
                self.sterge_copia({"cale": str(cale), "top": str(top), "legate": []})
            baza = git_depozit(top, "rev-parse", "--verify", "HEAD").strip()
            git_depozit(top, "worktree", "add", "--detach", "--quiet", str(cale), baza)
            for f in stare_depozit(top)["fisiere"]:
                sursa, tinta = top / f, cale / f
                if sursa.is_symlink():
                    tinta.parent.mkdir(parents=True, exist_ok=True)
                    tinta.unlink(missing_ok=True)
                    tinta.symlink_to(os.readlink(sursa))
                elif sursa.is_file():
                    tinta.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(sursa, tinta)
                elif not sursa.exists() and (tinta.is_file() or tinta.is_symlink()):
                    tinta.unlink()
            legate = self.legaturi_ignorate(top, cale)
            c = {"cale": str(cale), "top": str(top), "rel": rel, "baza": baza, "legate": legate}
            self.verifica_folderele_claude(cale, c)
            permise = self.permise_codex(s, top)
            for f in self.ignorate_claude(top, c):
                if not any(f == p or (p.endswith("/") and f.startswith(p)) for p in permise):
                    continue
                sursa, tinta = top / f, cale / f
                parinte = Path(f).parent
                if tinta.parent.resolve() != cale.resolve() / parinte or sursa.parent.resolve() != top.resolve() / parinte:
                    raise RuntimeError(f"O cale a fișierului {f} trece printr-o legătură.")
                tinta.parent.mkdir(parents=True, exist_ok=True)
                if sursa.is_symlink():
                    tinta.symlink_to(os.readlink(sursa))
                elif sursa.is_file():
                    shutil.copy2(sursa, tinta)
            jurnal = self.echipa / "Jurnal.md"
            text = jurnal.read_bytes() if jurnal.is_file() else b""
            scrie_binar(self.marcaj(s.nr).parent / JURNAL_COPIE, text)
            tinta = self.dosar_in_copie(c) / "Echipa/Jurnal.md"
            tinta.parent.mkdir(parents=True, exist_ok=True)
            if tinta.is_symlink():
                tinta.unlink()
            scrie_binar(tinta, text)
            baza_date = top / "Sistem/cognito.db"
            if baza_date.is_file() and (cale / "Sistem").is_dir():
                if (self.radacina / "Sistem/import_copie.py").is_file():
                    self.comanda_copie("copiaza", baza_date, cale / "Sistem/cognito.db")
                else:
                    shutil.copy2(baza_date, cale / "Sistem/cognito.db")
            c["inainte"] = stare_depozit(cale)
            c["inainte"]["fisiere"].update(
                (f, amprenta_fisier(cale / f)) for f in self.ignorate_claude(cale, c))
            c["date"] = {f: amprenta_fisier(cale / f) for f in FISIERE_DATE}
            stare["copie"] = c
            self.salveaza(s.nr, stare)
            print(f"Lucrarea rulează în copia ei de Git: {cale}", flush=True)
        if not Path(c["cale"]).is_dir():
            raise RuntimeError(f"Copia lucrării lipsește: {c['cale']}. Închide lucrarea sau reia-o de la capăt.")
        return self.dosar_in_copie(c)

    def nota_copie(self, s, c, raport=None):
        permise = ", ".join(f"`{x}`" for x in s.fisiere) or "niciun alt fișier"
        jurnal = ("Raportul îl adaugi la sfârșitul `Echipa/Jurnal.md` din copie, iar dirijorul îl trece în jurnalul "
                  "echipei." if raport is None else
                  f"Raportul îl scrii în `{raport}` (variabila `{VAR_RAPORT}`), iar dirijorul îl publică. În "
                  "`Echipa/Jurnal.md` din copie nu scrii: o intrare nouă acolo oprește lucrarea la „De decis”.")
        atelier = (f" Echipa/ adevărată (coada, imaginile) e în atelier, la `{self.echipa}`: o citești, nu scrii în ea."
                   if self.atelier else "")
        return (f"\n\n---\n\nDirijorul: lucrezi în copia ta de Git a dosarului, `{self.dosar_in_copie(c)}`, nu în "
                f"`{s.dosar}`. Ce schimbi în copie e al tău: la sfârșit dirijorul aduce în dosar doar fișierele din "
                f"„Schimbă:” ({permise}) și raportul; orice altă schimbare din copie (și orice scriere în Sistem/, "
                "Harta/, Materii/) oprește lucrarea la „De decis”. " + jurnal + atelier + " Dosarele din `Lucru/` ignorate "
                "de Git sunt cele reale (legături), deci ce scrii acolo rămâne; alte fișiere ignorate de Git rămân în "
                "copie. `Sistem/cognito.db` e o copie, doar de citit. Commitul îl face dirijorul.\n")

    def amprenta_la_pornire(self, c, f):
        """Conținutul fișierului `f` (față de rădăcina depozitului) la pornirea copiei: cel pus peste HEAD, dacă era
        modificat în dosarul comun, altfel cel din commitul de bază."""
        inainte = c["inainte"]["fisiere"]
        if f in inainte:
            return inainte[f]
        r = subprocess.run(["git", "-C", c["top"], "ls-tree", "-z", c["baza"], "--", f], capture_output=True,
                           timeout=60, env={**os.environ, "GIT_LITERAL_PATHSPECS": "1"})
        if r.returncode or not r.stdout:
            return LIPSA
        mod, _, obiect = r.stdout.split(b"\t", 1)[0].decode().split(" ")
        continut = subprocess.run(["git", "-C", c["top"], "cat-file", "blob", obiect], capture_output=True,
                                  timeout=60, check=True).stdout
        if mod == "120000":
            return "legatura:" + continut.decode("utf-8", errors="surrogateescape")
        return hashlib.sha1(continut).hexdigest()

    def verifica_folderele_claude(self, cale, c):
        for f in self.cai_claude(c):
            if (cale / f).resolve() != cale.resolve() / f:
                raise RuntimeError(f"{f} trece printr-o legătură și scrierile nu pot fi atribuite copiei.")

    def schimbarile_copiei(self, c):
        """Ce a schimbat lucrarea în copia ei, față de pornirea copiei: (fișiere, date). Fișierele sunt căi față de
        rădăcina depozitului, fără jurnal (se mută separat) și fără ce scrie dirijorul.
        Un fișier modificat la pornire și adus înapoi la HEAD contează și el ca schimbat. `date`: baza copiei
        scrisă (sau un jurnal WAL cu conținut lângă ea)."""
        cale = Path(c["cale"])
        head = git_depozit(cale, "rev-parse", "HEAD").strip()
        if head != c["baza"]:
            raise RuntimeError(f"HEAD-ul copiei s-a mutat ({head[:9]}, nu {c['baza'][:9]}), deci nu se mai poate "
                               "compara cu pornirea")
        self.verifica_folderele_claude(cale, c)
        acum = stare_depozit(cale)["fisiere"]
        acum.update((f, amprenta_fisier(cale / f)) for f in self.ignorate_claude(cale, c))
        inainte = c["inainte"]["fisiere"]
        prefix = "" if c["rel"] == "." else c["rel"] + "/"
        jurnal = prefix + "Echipa/Jurnal.md"
        afara = tuple(prefix + x for x in FARA_AMPRENTA) + (prefix + "Echipa/Coada/stare/",)   # raport.md (318)
        fisiere = sorted(f for f in set(acum) | set(inainte)
                         if acum.get(f) != inainte.get(f) and f != jurnal and not f.startswith(afara)
                         and not cale_copie_lucrare(f))
        date = []
        if amprenta_fisier(cale / "Sistem/cognito.db") != (c.get("date") or {}).get("Sistem/cognito.db", LIPSA):
            date.append("Sistem/cognito.db (copia bazei, scrisă)")
        wal = cale / "Sistem/cognito.db-wal"
        if wal.is_file() and wal.stat().st_size > 0:
            date.append("Sistem/cognito.db-wal (copia bazei, scrisă)")
        return fisiere, date

    def schimbari_in_atelier(self, s, stare):
        """Sarcina 184 (verificarea 182): o lucrare cu dosarul în afara atelierului nu scrie în atelier decât
        raportul. Fișierele schimbate în atelier de la pornirea ei, în afara celor scrise de Octopus și de dirijor
        (ATELIER_AL_ALTORA, FARA_AMPRENTA), o opresc, ca o scriere în Harta/. Ce au comis alții între timp nu mai
        apare ca schimbat. Lista goală dacă nu e atelier sau dacă starea de la pornire lipsește."""
        inainte = stare.get("atelier_inainte")
        if not inainte:
            return []
        try:
            acum = stare_depozit(inainte["top"])["fisiere"]
        except (OSError, RuntimeError, subprocess.SubprocessError, KeyError) as e:
            return [f"atelier: starea Git nu s-a putut citi ({' '.join(str(e).split())[:160]})"]
        prefix = os.path.relpath(self.echipa.parent.resolve(), Path(inainte["top"]).resolve())
        prefix = "" if prefix == "." else Path(prefix).as_posix() + "/"
        ale_altora = tuple(prefix + x for x in FARA_AMPRENTA + ATELIER_AL_ALTORA)
        return [f"atelier: {f}" for f, h in sorted(acum.items())
                if inainte["fisiere"].get(f) != h and not f.startswith(ale_altora)]

    def comite_copia(self, s, stare):
        """Sarcina 184: aduce din copia lucrării, în dosarul comun, fișierele din „Schimbă:” și le comite (doar pe
        ele). Lucrarea se oprește la „De decis” (fel „commit”) dacă a schimbat în copie altceva (cu Sistem/, Harta/,
        Materii/ și baza), dacă a scris în atelier sau dacă un fișier de adus a fost schimbat între timp și în dosarul
        comun (nu se suprascrie munca altcuiva). Pe ramura țintă se comit direct fișierele din copia fără commit;
        dacă dosarul comun stă pe altă ramură, pregătim commitul în copie pentru integrarea pe ramura țintă.
        `reia --forteaza` aduce tot ce s-a schimbat în copie, fără datele copiei; `reia --fara-commit`, nimic."""
        c, commit = stare["copie"], stare.setdefault("commit", {})
        if commit.get("sarit"):
            return None
        gata = commit.setdefault("gata", {})
        top = c["top"]
        if top in gata:
            return None
        cu_tot = commit.get("cu_tot", False)
        mesaj = f"{self.titlu(s.nr)} (sarcina {s.nr})"

        def esuat(motiv, fisiere=(), imposibil=False):
            commit["esuat"] = {"depozit": top, "motiv": motiv, "fisiere": list(fisiere), "codex": True}
            if imposibil:
                commit["esuat"]["imposibil"] = True
            stare.update(faza="neconfirmat", fara_scrieri=True, motiv=(
                f"Lucrul e gata, dar n-am adus din copie ({c['cale']}) în {top}: {motiv}"
                + (" Fișiere în joc: " + ", ".join(fisiere[:8]) + ("…" if len(fisiere) > 8 else "") + "."
                   if fisiere else "")))
            self.salveaza(s.nr, stare)
            print(stare["motiv"], flush=True)
            return 1

        try:
            fisiere, date = self.schimbarile_copiei(c)
        except (OSError, RuntimeError, subprocess.SubprocessError, KeyError, TypeError, ValueError) as e:
            return esuat(f"Copia nu se poate compara cu starea de la pornire: {' '.join(str(e).split())}",
                         imposibil=True)

        try:
            permise = self.permise_codex(s, top)

            def permis(f):
                return any(f == p or (p.endswith("/") and f.startswith(p)) for p in permise)

            straine = [f for f in fisiere if not permis(f)] + date + self.schimbari_in_atelier(s, stare)
            if straine and not cu_tot:
                return esuat("lucrarea a schimbat și fișiere pe care nu le avea în „Schimbă:” (permise: "
                             + (", ".join(permise) or "doar raportul") + ").", straine)
            de_adus = fisiere if cu_tot else [f for f in fisiere if permis(f)]
            with lacat_publicare_git(top):
                operatie = operatie_git(top)
                if operatie:
                    return esuat(f"depozitul e în mijlocul unei alte operații ({operatie}).")
                tinta = ramura_dosarului(top)
                pe_tinta = git_depozit(top, "rev-parse", "--abbrev-ref", "HEAD").strip() == tinta
                de_verificat = de_adus
                if not pe_tinta:
                    murdare = set(stare_depozit(top)["fisiere"]) | set(self.ignorate_claude(top, c))
                    de_verificat = [f for f in de_adus if f in murdare]
                luate, deja_sterse = [], set()
                for f in de_verificat:
                    comun, sursa = Path(top) / f, Path(c["cale"]) / f
                    amprenta = amprenta_fisier(comun)
                    if amprenta == self.amprenta_la_pornire(c, f):
                        continue
                    if pe_tinta and amprenta != "dosar" and amprenta == amprenta_fisier(sursa):
                        acelasi_mod = amprenta == LIPSA or not (
                            (comun.lstat().st_mode ^ sursa.lstat().st_mode) & stat.S_IXUSR)
                        if acelasi_mod and not git_depozit(
                                top, "status", "--porcelain", "--untracked-files=all", "--ignored", "--", f):
                            if amprenta == LIPSA:
                                deja_sterse.add(f)     # calea nu mai există nici în index
                            continue
                    luate.append(f)
                if luate and not cu_tot:
                    return esuat("fișiere de adus au fost schimbate între timp și în dosarul comun; nu suprascriu munca "
                                 "altcuiva.", luate)
                if not de_adus:
                    print(f"Commit: nimic de adus din copie în {top}.", flush=True)
                    gata[top] = None
                    self.salveaza(s.nr, stare)
                    return None
                if not pe_tinta:
                    cale = c["cale"]
                    baza = git_depozit(cale, "merge-base", c["baza"], f"refs/heads/{tinta}").strip()
                    with tempfile.TemporaryDirectory(prefix="cognito-index-") as tmp:
                        index = {"GIT_INDEX_FILE": str(Path(tmp) / "index")}
                        git_cu_intrare(cale, "", "read-tree", baza, env=index)
                        git_cu_intrare(cale, "", "add", "-A", "-f", "--", *de_adus, env=index)
                        arbore = git_cu_intrare(cale, "", "write-tree", env=index).strip()
                    vechi = git_depozit(cale, "rev-parse", f"{baza}^{{tree}}").strip()
                    oid = git_cu_intrare(cale, mesaj, "commit-tree", arbore, "-p", baza, "-F", "-").strip() \
                        if arbore != vechi else None
                    if oid:
                        git_depozit(cale, "update-ref", "refs/worktree/cognito-publicare", oid)
                    else:
                        commit["nimic_de_comis"] = True
                    gata[top] = {"commit": oid, "fisiere": len(de_adus), "din_copie": True}
                    commit.pop("esuat", None)
                    self.salveaza(s.nr, stare)
                    return None
                in_claude = [f for f in de_adus if ".claude" in Path(f).parts]
                for f in in_claude:
                    tinta = Path(top) / f
                    if tinta.parent.resolve() != Path(top).resolve() / Path(f).parent:
                        return esuat("calea din dosarul comun trece printr-o legătură.", [f])
                for f in de_adus:
                    sursa, tinta = Path(c["cale"]) / f, Path(top) / f
                    if tinta.is_symlink() or tinta.is_file():
                        if not (sursa.is_symlink() or sursa.is_file()):
                            tinta.unlink()
                    if sursa.is_symlink():
                        tinta.parent.mkdir(parents=True, exist_ok=True)
                        tinta.unlink(missing_ok=True)
                        tinta.symlink_to(os.readlink(sursa))
                    elif sursa.is_file():
                        tinta.parent.mkdir(parents=True, exist_ok=True)
                        temporar = tinta.with_name(f".{tinta.name}.{uuid4().hex}.tmp")
                        shutil.copy2(sursa, temporar)
                        temporar.replace(tinta)
                obisnuite = [f for f in de_adus if f not in in_claude and f not in deja_sterse]
                in_claude = [f for f in in_claude if os.path.lexists(Path(top) / f)
                             or git_depozit(top, "ls-files", "--", f)]
                de_comis = obisnuite + in_claude
                oid = None
                for incercare in range(50):
                    try:
                        if obisnuite:
                            git_depozit(top, "add", "-A", "--", *obisnuite)
                        if in_claude:
                            git_depozit(top, "add", "-f", "-A", "--", *in_claude)
                        if de_comis:
                            oid = comite_fisiere_adaugate(top, mesaj, de_comis)
                        break
                    except RuntimeError as e:
                        # Un commit al altcuiva chiar acum (index.lock): se așteaptă, nu e o oprire.
                        if "index.lock" not in str(e) or incercare == 49:
                            raise
                        time.sleep(0.2)
                gata[top] = {"commit": oid, "fisiere": len(de_adus), "din_copie": True}
                if oid is None and (de_comis or deja_sterse):
                    commit["nimic_de_comis"] = True
        except (OSError, RuntimeError, subprocess.SubprocessError, KeyError, TypeError, ValueError) as e:
            return esuat(f"git sau copia au refuzat ({' '.join(str(e).split())}).")
        commit.pop("esuat", None)
        self.salveaza(s.nr, stare)
        if oid:
            print(f"Adus din copie și comis în {top}: {len(de_adus)} fișiere, „{mesaj}”.", flush=True)
        return None

    def muta_jurnalul_copiei(self, s, stare):
        """Sarcina 184: intrările noi din jurnalul copiei (raportul lucrării) trec la sfârșitul jurnalului echipei,
        sub lacătul jurnalului: după fiecare încercare încheiată (și la una oprită la „De decis”, ca Octopus să-i
        citească raportul) și la publicare. Fiecare intrare trece o singură dată; ce era în jurnal la pornirea copiei
        nu se mută (e deja în jurnal)."""
        c = stare["copie"]
        dosar = self.marcaj(s.nr).parent
        inainte = (dosar / JURNAL_COPIE).read_bytes().decode("utf-8", errors="surrogateescape") \
            if (dosar / JURNAL_COPIE).is_file() else ""
        cale = self.dosar_in_copie(c) / "Echipa/Jurnal.md"
        text = cale.read_bytes().decode("utf-8", errors="surrogateescape") \
            if cale.is_file() and not cale.is_symlink() else inainte
        if text.startswith(inainte):
            # Cazul obișnuit: lucrarea a adăugat la sfârșit. Un început fără titlu de intrare primește unul, ca
            # raportul să rămână o intrare a lui (altfel s-ar lipi de intrarea de deasupra).
            cap, gasite = bucati_jurnal(text[len(inainte):].lstrip("\n"))
            gasite = ([cap] if cap.strip() else []) + gasite
        else:
            vechi = Counter(cheie_intrare(x) for x in bucati_jurnal(inainte)[1])
            gasite = []
            for x in bucati_jurnal(text)[1]:
                if vechi[cheie_intrare(x)] > 0:
                    vechi[cheie_intrare(x)] -= 1
                else:
                    gasite.append(x)
        if stare.get("raport_nou"):
            # Sarcina 318: raportul e în raport.md, iar jurnalul echipei nu se mai atinge. Ce a scris lucrarea în
            # jurnalul copiei (doar acolo; sandboxul nu-i lasă jurnalul real) devine raportul, dacă raport.md lipsește.
            self.muta_raportul_copiei(s, stare)
            scrise = [x for x in gasite if x.strip()]
            tinta = self.cale_raport(s.nr)
            if scrise and not tinta.is_file():
                scrie(tinta, "".join(scrise).strip("\n") + "\n")
                stare["raport_din_jurnalul_copiei"] = True
                self.salveaza(s.nr, stare)
                print(f"Raportul scris în jurnalul copiei a trecut în {self.cale_echipa(tinta)}.", flush=True)
            return
        mutate = c.setdefault("jurnal_brut", [])
        noi = []
        for x in gasite:
            if cheie_intrare(x) in mutate:
                continue
            mutate.append(cheie_intrare(x))
            noi.append(x if bucati_jurnal(x)[1] and not bucati_jurnal(x)[0].strip() else
                       f"## {ora_locala():%Y-%m-%d %H:%M} — {s.lucrator.capitalize()} → Claude (Octopus): "
                       f"sarcina {s.nr} (titlul l-a pus dirijorul)\n\n" + x)
        self.stari.mkdir(mode=0o700, parents=True, exist_ok=True)
        with lacat(self.stari / "jurnal.lock"):
            self._reia_adaugarea_in_jurnal()
            if noi:
                self._adauga_in_jurnal(noi)
            c["jurnal_mutat"] = c.get("jurnal_mutat", []) + [cheie_intrare(x) for x in noi]
            self.salveaza(s.nr, stare)
        if noi:
            print(f"Raportul din copie a trecut în jurnal ({cate_intrari(len(noi))}).", flush=True)

    # --- Un singur Octopus (sarcina 318) ---------------------------------------------------------------
    def ultima_activitate_octopus(self):
        """Ultima sesiune Octopus, inclusiv după expirarea lacătului."""
        try:
            date = obiect((self.stari / OCTOPUS_LOCK).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if not isinstance(date, dict) or not isinstance(date.get("ultima"), (int, float)) \
                or not isinstance(date.get("de_la"), (int, float)):
            return None
        return date

    def octopus_activ(self, acum=None):
        """Lacătul lui Octopus, dacă n-a expirat."""
        date = self.ultima_activitate_octopus()
        acum = time.time() if acum is None else acum
        return date if date and acum - date["ultima"] < OCTOPUS_EXPIRA else None

    def ia_octopus(self, sesiune, client=None, preia=False, acum=None, doar_daca_e_al_ei=False):
        """(True, lacătul) dacă sesiunea ține acum lacătul (luat, păstrat sau, cu `preia`, mutat la ea); altfel
        (False, lacătul celeilalte sesiuni). Cu `doar_daca_e_al_ei`, doar îl ține viu, fără să-l ia."""
        self.stari.mkdir(mode=0o700, parents=True, exist_ok=True)
        with lacat(self.stari / "octopus-scriere.lock"):
            acum = time.time() if acum is None else acum
            activ = self.octopus_activ(acum)
            al_ei = bool(activ) and activ.get("sesiune") == sesiune
            if activ and not al_ei and not preia:
                return False, activ
            if doar_daca_e_al_ei and not al_ei:
                return False, activ
            date = dict(activ) if al_ei else {"sesiune": sesiune, "client": client, "de_la": acum}
            if activ and not al_ei:
                date["preluat_de_la"] = {"sesiune": activ.get("sesiune"), "client": activ.get("client")}
            date["ultima"] = acum
            scrie(self.stari / OCTOPUS_LOCK, json.dumps(date, ensure_ascii=False) + "\n")
            return True, date

    # --- Rapoartele lucrărilor (sarcina 318) -----------------------------------------------------------
    def cale_raport(self, nr):
        return self.marcaj(nr).parent / RAPORT

    def raport_in_copie(self, nr, c):
        return self.dosar_in_copie(c) / "Echipa/Coada/stare" / nr / RAPORT

    def tinta_raport(self, s, stare):
        """Unde scrie agentul raportul (`COGNITO_RAPORT`): în copia lui, dacă are una, altfel direct în stare/N/."""
        c = stare.get("copie")
        return self.raport_in_copie(s.nr, c) if c else self.cale_raport(s.nr)

    def muta_raportul_copiei(self, s, stare):
        c = stare.get("copie")
        if not c or not stare.get("raport_nou"):
            return
        sursa = self.raport_in_copie(s.nr, c)
        if sursa.is_file() and not sursa.is_symlink():
            continut = sursa.read_bytes()
            tinta = self.cale_raport(s.nr)
            if not tinta.is_file() or tinta.read_bytes() != continut:
                scrie_binar(tinta, continut)
                print(f"Raportul din copie a trecut în {self.cale_echipa(tinta)}.", flush=True)

    def amprente_intrarilor(self, nr):
        """Amprentele intrărilor din jurnal care numesc lucrarea în titlu (la pornirea ei)."""
        try:
            text = (self.echipa / "Jurnal.md").read_bytes().decode("utf-8", errors="surrogateescape")
        except OSError:
            return []
        return sorted({amprenta_mesaj(x) for x in bucati_jurnal(text)[1] if nr in sarcinile_intrarii(x)})

    def scrieri_directe_in_jurnal(self, s, stare):
        """Titlurile intrărilor scrise de lucrare direct în jurnalul echipei (nu prin lacăt): intrările noi care o
        numesc în titlu și pe care nu le-a scris lacătul. Jurnalul copiei nu contează (nu ajunge în cel real)."""
        try:
            text = (self.echipa / "Jurnal.md").read_bytes().decode("utf-8", errors="surrogateescape")
        except OSError:
            return []
        stiute = set(stare.get("jurnal_la_pornire") or ()) | set(self.scrieri_sub_lacat().get("amprente") or ())
        return [x.split("\n", 1)[0][:200] for x in bucati_jurnal(text)[1] if s.nr in sarcinile_intrarii(x)
                and amprenta_mesaj(x) not in stiute]

    def rapoarte(self):
        """Rândurile rapoartelor, în ordine; în fișierul vechi rândurile stricate se sar."""
        if self.baza_atelier:
            return self.baza_atelier.rapoarte()
        try:
            text = (self.echipa / RAPOARTE).read_text(encoding="utf-8", errors="replace")
        except OSError:
            return []
        randuri = []
        for linie in text.splitlines():
            try:
                x = json.loads(linie)
            except ValueError:
                continue
            if isinstance(x, dict) and isinstance(x.get("sarcina"), str):
                randuri.append(x)
        return randuri

    def adauga_in_rapoarte(self, randuri):
        """Adaugă rândurile o singură dată, după id."""
        if self.baza_atelier:
            texte = {}
            for r in randuri:
                if r.get("fel") == "capitol":
                    continue
                cale = self.echipa.parent / r["cale"]
                try:
                    texte[r["sarcina"]] = cale.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
            return self.baza_atelier.adauga_rapoarte(randuri, texte)
        self.stari.mkdir(mode=0o700, parents=True, exist_ok=True)
        with lacat(self.stari / "rapoarte.lock"):
            existente = {x.get("id") for x in self.rapoarte()}
            noi = [r for r in randuri if r.get("id") not in existente]
            if not noi:
                return []
            cale = self.echipa / RAPOARTE
            fd = os.open(cale, os.O_APPEND | os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o644)
            with os.fdopen(fd, "ab") as f:
                if f.tell() and not cale.read_bytes().endswith(b"\n"):
                    f.write(b"\n")
                f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in noi).encode("utf-8"))
                f.flush()
                os.fsync(f.fileno())
            return noi

    def este_import(self, s):
        return s.fel == "import" or s.fisier.stem.endswith("-import")

    def inregistreaza_raportul(self, s, stare):
        """La publicare: rândul lucrării în Rapoarte.jsonl și, la importul unui capitol, rândul capitolului."""
        raport = self.cale_raport(s.nr)
        cale = raport if raport.is_file() else self.marcaj(s.nr).parent / "rezultat.md"
        if "raport_id" not in stare:
            stare["raport_id"] = uuid4().hex
            self.salveaza(s.nr, stare)
        titlu = self.titlu(s.nr)
        rand = {"sarcina": s.nr, "agent": stare.get("lucrator") or s.lucrator, "model": model_folosit(stare),
                "ora": f"{ora_locala():%Y-%m-%d %H:%M}", "titlu": titlu, "pentru_andrei": stare["pentru_andrei"],
                "cale": self.cale_echipa(cale), "id": stare["raport_id"], "la": round(time.time(), 3)}
        if NIMIC_NOU.fullmatch(str(stare["pentru_andrei"]).strip().strip("*_` ")):
            rand["nimic_nou"] = True
        cap = capitol_din(s.fisier.stem, titlu)
        if cap:
            rand["capitol"] = cap["cheie"]
        randuri = [rand]
        if cap and self.este_import(s):
            capitol = self.rand_capitol(s, cap, rand)
            if capitol:
                randuri.append(capitol)
        self.adauga_in_rapoarte(randuri)

    def rand_capitol(self, s, cap, rand_import):
        """Lucrările „nimic nou” ale capitolului, adunate într-un rând, scris la importul lui."""
        tacute = [r for r in self.rapoarte() + [rand_import] if r.get("capitol") == cap["cheie"]
                  and r.get("fel") != "capitol" and r.get("nimic_nou")]
        if not tacute:
            return None
        text = str(rand_import.get("pentru_andrei") or "")
        try:
            text += "\n" + (self.echipa.parent / rand_import["cale"]).read_text(encoding="utf-8", errors="replace")
        except OSError:
            pass
        m = re.search(r"\b(\d+)\s+(?:de\s+)?grile\b", text)
        explicatii = "explicat" in s.fisier.stem
        if m:
            ce = cu_de(int(m[1]), "o grilă", "grile") + (" cu explicații" if explicatii else "") + ", în aplicație"
        else:
            ce = ("explicațiile sunt" if explicatii else "importul e") + " în aplicație"
        return {"sarcina": s.nr, "fel": "capitol", "capitol": cap["cheie"], "agent": "dirijor", "model": None,
                "ora": rand_import["ora"], "la": rand_import["la"], "titlu": f"{cap['carte']}, capitolul {cap['numar']}",
                "pentru_andrei": f"{cap['carte']}, capitolul {cap['numar']}: {ce}", "cale": rand_import["cale"],
                "sarcini": sorted({r["sarcina"] for r in tacute}), "id": rand_import["id"] + "-capitol"}

    def comite_raportul(self, s, stare):
        """Sarcina 184: commitul raportului lucrării în Git-ul jurnalului (atelierul sau Cognito), la publicare, sub
        lacătul jurnalului, oricare ar fi dosarul lucrării. Intră doar intrările ei (cele mutate din copie sau cele
        al căror titlu o numește) și cele rămase necomise ale lucrărilor deja publicate; rapoartele altora rămân în
        jurnal, necomise, și nu opresc nimic. Commitul nu atinge copia de lucru și nici ce au pus alții în index.
        Întoarce commitul sau None."""
        jurnal = self.echipa / "Jurnal.md"
        if not jurnal.is_file():
            return None
        r = comanda("git", "-C", str(self.echipa), "rev-parse", "--show-toplevel", timeout=60)
        if r.returncode or not r.stdout.strip():
            return None
        top = r.stdout.strip()
        rel = self.jurnal_in_depozit(top)
        if rel is None:
            return None
        proprii = set((stare.get("copie") or {}).get("jurnal_mutat") or ())
        publicate = {}

        def publicata(n):
            if n not in publicate:
                publicate[n] = bool(NUMAR.fullmatch(n)) and self.citeste_stare(n).get("faza") == "publicat"
            return publicate[n]

        def a_lucrarii(intrare):
            numere = sarcinile_intrarii(intrare)
            return cheie_intrare(intrare) in proprii or s.nr in numere or any(publicata(n) for n in numere)

        self.stari.mkdir(mode=0o700, parents=True, exist_ok=True)
        with lacat_publicare_git(top), lacat(self.stari / "jurnal.lock"):
            self._reia_adaugarea_in_jurnal()
            operatie = operatie_git(top)
            if operatie:
                raise RuntimeError(f"depozitul jurnalului e în mijlocul unei alte operații ({operatie})")
            text = jurnal.read_bytes().decode("utf-8", errors="surrogateescape")
            continuturi = {rel: lambda head: jurnal_de_comis(head, text, a_lucrarii)}
            # Sarcina 318: și Rapoarte.jsonl (toate rândurile sunt ale lucrărilor publicate) și raport.md. O lucrare
            # pornită înainte (raportul în jurnal) comite ca până acum doar jurnalul; rândurile ei intră la următoarea.
            if self.baza_atelier and stare.get("raport_nou"):
                cale_rapoarte = self.echipa / RAPOARTE
                proiectie = "".join(atelier_db.serial(r) + "\n" for r in self.rapoarte())
                scrie(cale_rapoarte, proiectie)
            for cale in (self.echipa / RAPOARTE, self.cale_raport(s.nr)) if stare.get("raport_nou") else ():
                try:
                    rel_cale = Path(os.path.relpath(cale.resolve(), Path(top).resolve())).as_posix()
                except ValueError:
                    continue
                if cale.is_file() and not rel_cale.startswith("../"):
                    continuturi[rel_cale] = (lambda c: lambda head: c)(
                        cale.read_bytes().decode("utf-8", errors="surrogateescape"))
            commit = comite_continuturi(top, continuturi,
                                        ("Raportul" if stare.get("raport_nou") else "Jurnal: raportul")
                                        + f" lucrării {s.nr} ({self.titlu(s.nr)})")
        if commit:
            print(f"Raportul lucrării {s.nr} e comis în {top} ({commit[:9]}).", flush=True)
        return commit

    def sterge_copia(self, c):
        """Șterge copia de lucru: întâi legăturile spre fișierele reale (ca nimic să nu se șteargă prin ele), apoi
        worktree-ul, din Git."""
        cale = Path(c["cale"])
        for rel in c.get("legate", ()):
            legatura = cale / rel
            if legatura.is_symlink():
                legatura.unlink()
        for legatura in (cale / "Lucru", cale):
            if legatura.is_dir() and not legatura.is_symlink():
                for x in legatura.iterdir():
                    if x.is_symlink() and Path(os.readlink(x)).is_absolute():
                        x.unlink()
        r = comanda("git", "-C", c["top"], "worktree", "remove", "--force", str(cale), timeout=120)
        if r.returncode and cale.exists():
            raise RuntimeError(f"git worktree remove: {(r.stderr or r.stdout).strip()[:200]}")
        comanda("git", "-C", c["top"], "worktree", "prune", timeout=120)

    def aduce_lucru_din_copie(self, nr, stare):
        """Păstrează fișierele ignorate din Lucru/ înainte de publicare, inclusiv fără commit."""
        c = stare.get("copie")
        if not c or c.get("stearsa"):
            return []
        cale, top = Path(c["cale"]).resolve(), Path(c["top"]).resolve()
        lucru = cale / "Lucru"
        aduse = c.get("lucru_adus", {})
        if cale == top or lucru.is_symlink() or not lucru.is_dir():
            return list(aduse.values())
        ignorate = git_depozit(cale, "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--",
                              "Lucru/").split("\0")
        with lacat(self.stari / "lucru-publicare.lock"):
            for rel in filter(None, ignorate):
                sursa, tinta = cale / rel, top / rel
                if rel in aduse or sursa.is_symlink() or sursa.parent.resolve() != sursa.parent or not sursa.is_file():
                    continue
                if tinta.parent.resolve() != tinta.parent:
                    raise OSError(f"Destinația fișierului {rel} trece printr-o legătură.")
                tinta.parent.mkdir(parents=True, exist_ok=True)
                nume = self.copiaza_fisier_lucru(sursa, tinta, nr)
                if nume is not None:
                    aduse[rel] = nume.relative_to(top).as_posix()
                    c["lucru_adus"] = aduse
                    self.salveaza(nr, stare)
        return list(aduse.values())

    @staticmethod
    def copiaza_fisier_lucru(sursa, tinta, nr):
        """Un fișier comun diferit și cel puțin la fel de nou păstrează numele inițial."""
        amprenta = amprenta_fisier(sursa)
        mtime = sursa.stat().st_mtime_ns
        destinatie = tinta
        numar = 1
        temporar = tinta.with_name(f".cognito-{uuid4().hex}.tmp")
        try:
            while True:
                try:
                    existent = destinatie.lstat()
                except FileNotFoundError:
                    existent = None
                if existent is not None and stat.S_ISREG(existent.st_mode):
                    if amprenta_fisier(destinatie) == amprenta:
                        return None if destinatie == tinta else destinatie
                    if destinatie == tinta and existent.st_mtime_ns < mtime:
                        shutil.copy2(sursa, temporar)
                        try:
                            acum = destinatie.lstat()
                        except FileNotFoundError:
                            continue
                        if acum == existent and acum.st_ctime_ns == existent.st_ctime_ns:
                            temporar.replace(destinatie)
                            return destinatie
                        continue
                if existent is None:
                    shutil.copy2(sursa, temporar)
                    try:
                        os.link(temporar, destinatie)
                        return destinatie
                    except FileExistsError:
                        continue
                prefix = tinta.name if numar == 1 else f"{tinta.name}.{numar}"
                destinatie = tinta.with_name(f"{prefix}.din-copie-{nr}")
                numar += 1
        finally:
            temporar.unlink(missing_ok=True)

    def inchide_copia(self, nr, stare):
        """Păstrează intrările noi din Lucru/ rămase în copie, inclusiv la reluarea de la capăt.
        O greșeală la curățenie lasă copia disponibilă, cu motivul în stare."""
        c = stare.get("copie")
        if not c or c.get("stearsa"):
            return
        cale, top = Path(c["cale"]), Path(c["top"])
        mutate = []
        try:
            lucru = cale / "Lucru"
            if lucru.is_dir() and not lucru.is_symlink() and (top / "Lucru").is_dir():
                for x in sorted(lucru.iterdir()):
                    rel = f"Lucru/{x.name}"
                    tinta = top / rel
                    if x.is_symlink() or tinta.exists() or tinta.is_symlink():
                        continue
                    r = comanda("git", "-C", str(cale), "check-ignore", "-q", "--",
                                rel + ("/" if x.is_dir() else ""), timeout=60)
                    if r.returncode == 0:
                        shutil.move(str(x), str(tinta))
                        mutate.append(rel)
            if cale.exists():
                self.sterge_copia(c)
            c.update(stearsa=True, lucru_mutat=mutate)
            c.pop("eroare", None)
        except (OSError, RuntimeError, subprocess.SubprocessError) as e:
            c["eroare"] = " ".join(str(e).split())[:300]
            print(f"Copia lucrării {nr} n-a putut fi ștearsă: {c['eroare']}", flush=True)
        self.salveaza(nr, stare)
        if mutate:
            print("Din copie au trecut în Lucru/: " + ", ".join(mutate) + ".", flush=True)

    def comite_codex(self, s, stare):
        """Sarcina 66: commitul unei sarcini codex cu text liber, făcut de dirijor (sandboxul lui Codex nu scrie
        în .git). Doar dacă fișierele schimbate de sarcină sunt toate permise și niciunul nu era deja modificat
        înainte; altfel sarcina merge la „De decis” (fel „commit”), ca la sarcina 58. None: gata sau nimic de făcut.
        Sarcina 184: lucrarea făcută în copia ei se aduce din copie (`comite_copia`); aici rămân doar lucrările din
        dosarul comun (cele care scriu în Sistem/ sau pornite înainte). Jurnalul nu mai intră în acest commit: intrarea
        lucrării se comite separat (`comite_raportul`), iar rapoartele altora din el nu o mai opresc."""
        if stare.get("copie"):
            return self.comite_copia(s, stare)
        if "cognito_inainte" in stare and stare["cognito_inainte"] is None:
            return None                              # dosarul nu e într-un depozit Git
        c = stare.setdefault("commit", {})
        if c.get("sarit"):
            return None
        gata = c.setdefault("gata", {})
        inainte = stare.get("cognito_inainte")
        cu_tot = c.get("cu_tot", False)
        mesaj = f"{self.titlu(s.nr)} (sarcina {s.nr})"
        top = str(s.dosar)

        def esuat(motiv, fisiere=()):
            c["esuat"] = {"depozit": top, "motiv": motiv, "fisiere": list(fisiere), "codex": True}
            stare.update(faza="neconfirmat", fara_scrieri=True, motiv=(
                f"Lucrul e gata, dar commitul în {top} nu l-am făcut: {motiv}"
                + (" Fișiere în joc: " + ", ".join(fisiere[:8]) + ("…" if len(fisiere) > 8 else "") + "."
                   if fisiere else "")))
            self.salveaza(s.nr, stare)
            print(stare["motiv"], flush=True)
            return 1

        try:
            if inainte is None:
                acum = instantaneu_dosar_git(s.dosar)
                if acum is None:
                    return None
            else:
                acum = inainte
            top = acum["top"]
            with lacat_publicare_git(top):
                acum = stare_depozit(top)
                if top in gata:
                    return None
                permise = self.permise_codex(s, top)

                def permis(f):
                    return any(f == p or (p.endswith("/") and f.startswith(p)) for p in permise)

                operatie = operatie_git(top)
                if operatie:
                    return esuat(f"depozitul e în mijlocul unei alte operații ({operatie}).")
                jurnal = self.jurnal_in_depozit(top)
                if inainte is None:
                    schimbate = sorted(f for f in acum["fisiere"] if permis(f) and f != jurnal)
                    if not cu_tot:
                        return esuat("starea dinainte de sarcină nu e cunoscută, deci nu se știe care fișiere sunt "
                                     "ale ei.", schimbate)
                else:
                    # Sarcina 159: ce s-a scris în banda de date cât lucra o lucrare „doar citire” nu e al ei.
                    scuzate = set((stare.get("doar_citire") or {}).get("scuzate") or ())
                    arhivare = stare.get("construire", {}).get("amprente_arhivare", {})
                    schimbate = sorted(f for f, h in acum["fisiere"].items()
                                       if inainte["fisiere"].get(f) != h and not f.startswith(NESOCOTITE_CODEX)
                                       and f not in scuzate and f != jurnal and arhivare.get(f) != h)
                    straine = [f for f in schimbate if not permis(f)]
                    atinse = [f for f in schimbate if f in inainte["fisiere"]]
                    if not cu_tot:
                        straine += self.schimbari_in_atelier(s, stare)
                        if straine:
                            return esuat("sarcina a schimbat și fișiere pe care nu le avea în „Schimbă:” (permise: "
                                         + ", ".join(permise) + ").", straine)
                        if atinse:
                            return esuat("unele fișiere erau deja modificate înainte de sarcină; commitul le-ar lua "
                                         "și pe ale altcuiva.", atinse)
                        if acum["ramura"] != inainte["ramura"] and schimbate:
                            return esuat(f"depozitul e pe {acum['ramura']}, nu pe {inainte['ramura']}, ca la pornire.")
                if not schimbate:
                    print(f"Commit: nimic schimbat de sarcină în {top}.", flush=True)
                    gata[top] = None
                    self.salveaza(s.nr, stare)
                    return None
                git_depozit(top, "add", "-A", "--", *schimbate)
                oid = comite_fisiere_adaugate(top, mesaj, schimbate)
                gata[top] = {"commit": oid, "fisiere": len(schimbate), "ramura": acum["ramura"]}
                if oid is None:
                    c["nimic_de_comis"] = True
        except (OSError, RuntimeError, subprocess.SubprocessError, KeyError, TypeError) as e:
            return esuat(f"git a refuzat ({' '.join(str(e).split())}).")
        c.pop("esuat", None)
        self.salveaza(s.nr, stare)
        if oid:
            print(f"Commit în {top} ({acum['ramura']}): {len(schimbate)} fișiere, „{mesaj}”.", flush=True)
        return None

    def electron(self, top):
        """Electron-ul cu care rulează proba: din variabilă, din depozit sau din folderele de construcție."""
        if os.environ.get(VAR_ELECTRON):
            return Path(os.environ[VAR_ELECTRON])
        for dosar in (Path(top), Path.home() / ".tyto-nou-build/app", Path.home() / ".tyto-build/app"):
            cale = dosar / "node_modules/.bin/electron"
            if cale.exists():
                return cale
        return None

    def capturi(self, s, stare):
        """Proba Electron a aplicației, pe o copie a datelor, cu capturile în Echipa/Imagini/sarcinaN/.
        Nu atinge datele și nici aplicația instalată; dacă pică, se notează, iar sarcina merge mai departe."""
        if "capturi" in stare:
            return
        probe = [top for top in self.depozite_aplicatii(s) if (Path(top) / PROBA_ELECTRON).is_file()]
        rezultate = []
        for top in probe:
            tinta = self.echipa / "Imagini" / f"sarcina{s.nr}"
            if len(probe) > 1:
                tinta = tinta / Path(top).name
            log = self.marcaj(s.nr).parent / f"capturi-{Path(top).name}.log"
            rezultat = {"depozit": top, "dosar": str(tinta), "log": str(log)}
            copie = Path(tempfile.mkdtemp(prefix=f"cognito-capturi-{s.nr}-"))
            try:
                electron = self.electron(top)
                if electron is None:
                    raise RuntimeError("Electron nu e instalat (nici în depozit, nici în folderul de construcție)")
                (copie / "Cognito/Sistem").mkdir(parents=True)
                for nume in DATE_PROBA:
                    if (self.radacina / "Sistem" / nume).is_file():
                        shutil.copy2(self.radacina / "Sistem" / nume, copie / "Cognito/Sistem" / nume)
                tinta.mkdir(parents=True, exist_ok=True)
                print(f"Proba Electron: {top}/{PROBA_ELECTRON} → {tinta}", flush=True)
                with log.open("w") as iesire:
                    r = subprocess.run([str(electron), PROBA_ELECTRON, str(copie / "Cognito"), str(tinta)],
                                       cwd=top, stdout=iesire, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                       env=mediu_lucrator(), timeout=TIMP_PROBA)
                imagini = sorted(p.name for p in tinta.glob("*.png"))
                rezultat.update(ok=r.returncode == 0 and bool(imagini), cod=r.returncode, imagini=len(imagini))
                if not rezultat["ok"]:
                    picate = [x.strip() for x in log.read_text(encoding="utf-8", errors="replace").splitlines()
                              if x.strip().startswith("FAIL")]
                    rezultat["motiv"] = (f"proba a ieșit cu codul {r.returncode}" if r.returncode else
                                         "proba n-a făcut nicio captură") + (": " + " | ".join(picate[:3])
                                                                              if picate else "")
            except (OSError, RuntimeError, subprocess.SubprocessError) as e:
                rezultat.update(ok=False, motiv=f"proba nu a pornit: {e}")
            finally:
                shutil.rmtree(copie, ignore_errors=True)
            print(f"Proba Electron: {'reușită' if rezultat['ok'] else rezultat['motiv']}.", flush=True)
            rezultate.append(rezultat)
        stare["capturi"] = rezultate
        self.salveaza(s.nr, stare)

    def pornirea(self, s, stare):
        """Sarcina 69: după instalare, proba Electron spune dacă aplicația pornește. Dacă a picat (sau n-a putut
        rula), sarcina se oprește la „De decis” (fel „pornire”), cu ce a văzut; nimic din date nu s-a schimbat.
        None: trecută, fără probă în depozit, sau acceptată de Andrei (`reia N --forteaza`)."""
        picate = [c for c in stare.get("capturi") or [] if not c.get("ok")]
        if not picate or stare.get("pornire_acceptata"):
            return None
        stare["pornire_esuata"] = True
        stare.update(faza="neconfirmat", fara_scrieri=True, motiv=(
            "Aplicația e construită și instalată, dar proba ei de pornire a picat: "
            + "; ".join(f"{c.get('motiv', '?')} (vezi {c.get('log', '?')})" for c in picate)))
        self.salveaza(s.nr, stare)
        print(stare["motiv"], flush=True)
        return 1

    def asteapta_construirea(self, st):
        """Sarcina e gata de lucru, dar instalarea aplicațiilor așteaptă Tyto închis."""
        return st.get("faza") == "produs" and bool(st.get("construire", {}).get("asteapta"))

    # --- Rândul pentru Andrei -----------------------------------------------------------------
    def titlu(self, nr):
        """Numele sarcinii, din primul titlu al fișierului ei, fără „Sarcina N:” și fără cod."""
        if self.baza_atelier:
            rand = self.baza_atelier.sarcina(nr)
            if not rand or rand["eroare_antet"]:
                return nr
            return self.titlu_curat(rand["titlu"] or "") or Path(rand["fisier"]).stem
        fisiere = list(self.coada.glob(f"{nr}-*.md"))
        if len(fisiere) != 1:
            return nr
        try:
            with fisiere[0].open(encoding="utf-8") as f:
                titlu = next((x[2:] for x in f if x.startswith("# ")), "")
        except OSError:
            titlu = ""
        return self.titlu_curat(titlu) or fisiere[0].stem

    @staticmethod
    def titlu_curat(titlu):
        titlu = " ".join(re.sub(r"^Sarcina\s+\S+?:\s*", "", titlu.replace("`", "")).split())
        if not titlu:
            return ""
        titlu = titlu[0].upper() + titlu[1:]
        return titlu

    def titlu_din_git(self, nr):
        """Sarcina 132: numele unei sarcini al cărei fișier a plecat din coadă, din ultima lui versiune în Git
        (None dacă nu se găsește). Ținut minte cât trăiește dirijorul."""
        cache = self.__dict__.setdefault("_titluri_git", {})
        if nr in cache:
            return cache[nr]
        titlu = None
        try:
            top = git_depozit(self.coada, "rev-parse", "--show-toplevel", timeout=10).strip()
            rel = self.coada.resolve().relative_to(Path(top).resolve()).as_posix()
            # Cu tipar (fără GIT_LITERAL_PATHSPECS din git_depozit); numărul e validat de NUMAR.
            if not NUMAR.fullmatch(nr):
                raise ValueError(nr)
            r = comanda("git", "-C", top, "log", "-1", "--diff-filter=D", "--name-only", "--format=%H", "--",
                        f":(glob){rel}/{nr}-*.md", timeout=20,
                        env={k: v for k, v in os.environ.items() if k != "GIT_LITERAL_PATHSPECS"})
            iesire = r.stdout.split() if r.returncode == 0 else []
            if len(iesire) >= 2:
                text = git_depozit(top, "show", f"{iesire[0]}^:{iesire[1]}", timeout=10)
                titlu = self.titlu_curat(next((x[2:] for x in text.splitlines() if x.startswith("# ")), "")) \
                    or Path(iesire[1]).stem
        except (RuntimeError, OSError, ValueError, subprocess.SubprocessError):
            titlu = None
        cache[nr] = titlu
        return titlu

    def rand_pentru_andrei(self, nr, st, text=None):
        """Cel mult două propoziții pentru Andrei. La verificare și producție, compuse din cifre; la sarcinile
        cu text liber, linia „PENTRU ANDREI:” din răspunsul lucrătorului."""
        if st.get("pentru_andrei"):
            return st["pentru_andrei"]
        if st.get("inchisa"):
            return "Lucrarea a fost închisă fără rezultat nou; nu ai nimic de făcut."
        if st.get("comparatie", {}).get("rezultate"):
            return self.rand_comparatie(st["comparatie"])
        if "promovare" in st:
            p = st["promovare"]
            total = len(st.get("sablon_verdicte") or {}) or len(p.get("promovate", [])) + len(p.get("arbitraj", {}))
            arbitraj = len(p.get("arbitraj", {}))
            n = len(p.get("promovate", []))
            if p.get("neconfirmata"):
                # Sarcina 67 (defectul 3): o promovare neîncheiată nu spune „niciuna n-a intrat”.
                sigur = (f"{n} {'a intrat' if n == 1 else 'au intrat'} sigur" if n else "niciuna nu a intrat sigur")
                if total == 1 and not n:
                    return ("Intrarea grilei verificate în banca ta de întrebări s-a întrerupt; nu se știe dacă a "
                            "intrat, așa că trebuie controlată.")
                return (f"Intrarea celor {total} grile verificate în banca ta de întrebări s-a întrerupt: {sigur}, "
                        "iar pentru celelalte nu se știe, așa că trebuie controlate.")
            rand = (f"Din {total} {'grilă verificată' if total == 1 else 'grile verificate'}, "
                    + (f"{n} {'a intrat singură' if n == 1 else 'au intrat singure'} în banca ta de întrebări."
                       if n else "niciuna n-a intrat singură în banca ta de întrebări."))
            return rand + ((" Una te așteaptă să o arbitrezi." if arbitraj == 1 else
                            f" {arbitraj} te așteaptă să le arbitrezi.") if arbitraj else " Nu ai nimic de arbitrat.")
        if "aplicare" in st and "pachet" in st:
            try:
                n = len(json.loads((Path(st["pachet"]) / CAPITOL).read_text(encoding="utf-8")).get("grile", []))
            except (OSError, ValueError, AttributeError):
                n = None
            if st["aplicare"].get("neconfirmata"):
                return "Capitolul nou n-a putut fi confirmat în bancă și trebuie controlat."
            if n == 1:
                return "A intrat în bancă o grilă nouă, încă neverificată; urmează verificarea ei. Nu ai nimic de făcut."
            return (f"Au intrat în bancă {n if n is not None else ''} grile noi, încă neverificate; urmează "
                    "verificarea lor. Nu ai nimic de făcut.").replace("bancă  ", "bancă ")
        if text is None:
            f = self.marcaj(nr).parent / "rezultat.md"
            text = f.read_text(encoding="utf-8", errors="replace") if f.is_file() else ""
        randuri = [m[1].strip().strip("*_ ") for x in text.splitlines()
                   if (m := LINIE_ANDREI.fullmatch(x.strip().strip("*_` ")))]
        rand = randuri[-1] if randuri else ""
        nota = self.nota_semnalari(st)
        if nota and NIMIC_NOU.fullmatch(rand):
            rand = ""
        gata = [APLICATII[a][0] for a in st.get("construire", {}).get("gata", [])]
        if gata:
            rand = (rand + " " if rand else "") + " și ".join(gata) + (" s-a" if len(gata) == 1 else " s-au") \
                + " instalat din nou."
        capturi = st.get("capturi") or []
        if capturi:
            rand = (rand + " " if rand else "") + (
                "Capturile de ecran ale aplicației sunt în Echipa/Imagini." if all(c.get("ok") for c in capturi)
                else "Proba cu capturi de ecran n-a mers de data asta, deci imaginile lipsesc; aplicația e instalată.")
        if nota:
            rand = nota + (" " + rand if rand else "")
        return rand or "(fără rând pentru Andrei)"

    @staticmethod
    def nota_semnalari(st):
        n = st.get("construire", {}).get("semnalari_rezolvate")
        if n is None:
            return ""
        if n == 1:
            return "O semnalare rezolvată a ieșit din listă la instalare."
        return f"{n} {'de ' if n >= 20 else ''}semnalări rezolvate au ieșit din listă la instalare."

    def rand_comparatie(self, cmp):
        ref, total = cmp["referinta"], len(cmp["referinta"])
        scoruri = sorted(((sum(r["chei"][i] == ref[i]["cheie"] for i in ref), -(r.get("tokeni") or 0),
                           nume_configuratie(r["agent"], r["efort"], r["model"]))
                          for r in cmp["rezultate"].values() if r.get("chei") is not None), reverse=True)
        sarite = [nume_configuratie(r["agent"], r["efort"], r["model"])
                  for r in cmp["rezultate"].values() if r.get("chei") is None]
        if not scoruri:
            rand = "Comparația verificatorilor n-a dat niciun rezultat"
        else:
            bun, _, nume = scoruri[0]
            rand = (f"Am comparat {len(scoruri)} feluri de a verifica pe aceleași {total} grile deja verificate: "
                    f"cel mai bun, {nume}, a nimerit {bun} din {total}")
        rand += (f"; {' și '.join(sarite)} n-{'a' if len(sarite) == 1 else 'au'} putut lucra acum." if sarite else ".")
        return rand + " Tabelul e în Lucru, la comparații; nu ai nimic de făcut."

    def indreapta_ora_jurnal(self, nr, stare):
        """Sarcina 132: ultima intrare a sarcinii din Echipa/Jurnal.md („## AAAA-LL-ZZ HH:MM — … sarcina N”) are
        ora din titlu între începutul și sfârșitul ultimei încercări (la minut); altfel primește ora sfârșitului.
        Întoarce nota pentru raport (sau None). Sarcina 157: sub lacătul jurnalului, ca să nu se încrucișeze
        cu rotirea (amândouă rescriu fișierul)."""
        self.stari.mkdir(mode=0o700, parents=True, exist_ok=True)
        with lacat(self.stari / "jurnal.lock"):
            self._reia_adaugarea_in_jurnal()
            nota = self._indreapta_ora_jurnal(nr, stare)
            if nota:
                self._noteaza_jurnalul()
            return nota

    def _indreapta_ora_jurnal(self, nr, stare):
        incercari = [x for x in stare.get("incercari", []) if isinstance(x.get("inceput"), (int, float))]
        jurnal = self.echipa / "Jurnal.md"
        if not incercari or not jurnal.is_file():
            return None
        ultima = incercari[-1]
        la_minut = lambda t: ora_locala(t).replace(second=0, microsecond=0)
        inceput = la_minut(ultima["inceput"])
        sfarsit = la_minut(ultima["inceput"] + max(0, ultima.get("durata") or 0))
        titlu = re.compile(r"^(## \[?)(\d{4}-\d{2}-\d{2})[ T](\d{1,2}):(\d{2})(\]?)(.*)$")
        sarcina = re.compile(rf"\bsarcin(?:a|ii|ile)?\s+{re.escape(nr)}(?![\w-])", re.IGNORECASE)
        linii = jurnal.read_text(encoding="utf-8").split("\n")
        gasit = None
        for i, linie in enumerate(linii):
            m = titlu.match(linie)
            if m and sarcina.search(m[6]):
                gasit = (i, m)
        if gasit is None:
            return None
        i, m = gasit
        try:
            ceas = datetime.strptime(f"{m[2]} {int(m[3]):02d}:{m[4]}", "%Y-%m-%d %H:%M")
            # Sarcina 236: ora din titlu e ora României; în ora care se repetă toamna are două momente posibile.
            ore = {ceas.replace(tzinfo=FUS, fold=f).timestamp() for f in (0, 1)}
            # Sarcina 246: o oră care nu există (primăvara, 03:00–03:59) nu e o oră bună, oricare ar fi fereastra.
            ore = {x for x in ore if datetime.fromtimestamp(x, FUS).replace(tzinfo=None) == ceas}
        except ValueError:
            ore = set()
        # O intrare scrisă într-o încercare anterioară (de pildă, înainte de o limită) își păstrează ora.
        ferestre = [(la_minut(x["inceput"]).timestamp(),
                     la_minut(x["inceput"] + max(0, x.get("durata") or 0)).timestamp()) for x in incercari]
        if any(a <= ora <= b for ora in ore for a, b in ferestre):
            return None
        nou = f"{sfarsit:%Y-%m-%d %H:%M}"
        linii[i] = f"{m[1]}{nou}{m[5]}{m[6]}"
        scrie(jurnal, "\n".join(linii))
        vechi = f"{m[2]} {m[3]}:{m[4]}"
        return (f"Dirijorul: ora din titlul intrării din jurnal ({vechi}) nu era în timpul încercării "
                f"({inceput:%H:%M}–{sfarsit:%H:%M}); am înlocuit-o cu {nou}.")

    def publica_commituri(self, s, stare, doar_aplicatii=False):
        """Integrează commiturile cunoscute și ramurile copiilor identificate după numărul sarcinii."""
        mesaj = f"{self.titlu(s.nr)} (sarcina {s.nr})"
        gata = stare.get("commit", {}).get("gata", {})
        depozite = {}
        top, ramura, oid = str(s.dosar), RAMURA_PRINCIPALA, None

        def a_lucrarii(nume):
            m = COPIE_SARCINA.fullmatch(nume) or COPIE_SARCINA_SCURTA.fullmatch(nume)
            return m is not None and m[1] == s.nr

        try:
            for aplicatie in s.construieste:
                for top in self.depozite_aplicatii(replace(s, construieste=(aplicatie,))):
                    ramura = RAMURA_PRINCIPALA
                    if aplicatie == "tyto-nou":
                        ref = f"refs/heads/{RAMURA_TYTO_NOU}"
                        r = comanda("git", "-C", top, "show-ref", "--verify", "--quiet", ref, timeout=60)
                        if r.returncode == 0 or Path(top).name == "Tyto-nou":
                            ramura = RAMURA_TYTO_NOU
                    depozite[top] = ramura
            if not doar_aplicatii:
                # Importul copiei are un commit propriu, chiar dacă sarcina n-a lucrat într-un worktree Git.
                top, ramura = str(self.radacina), RAMURA_PRINCIPALA
                if oid := (stare.get("import_copie") or {}).get("commit"):
                    aduce_commit_git(top, oid, ramura, mesaj)
                oid = None
                if s.text_liber:
                    top = str(s.dosar)
                    r = comanda("git", "-C", top, "rev-parse", "--show-toplevel", timeout=60)
                    if r.returncode == 0:
                        top = r.stdout.strip()
                        depozite.setdefault(top, ramura_dosarului(top))
                for top in gata:
                    depozite.setdefault(top, RAMURA_PRINCIPALA)
            comune = {}
            for top in depozite:
                comune[top] = git_depozit(top, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
            reluare = stare.get("publicare_git") or {}
            for top, ramura in depozite.items():
                oid = None
                commituri = set()
                if reluare.get("depozit") == top and reluare.get("ramura") == ramura and reluare.get("commit"):
                    commituri.add(reluare["commit"])
                if ultimul := (gata.get(top) or {}).get("commit"):
                    commituri.add(ultimul)
                copii = {}
                refs = git_depozit(top, "for-each-ref", "--format=%(objectname) %(refname:short)", "refs/heads/")
                for linie in refs.splitlines():
                    commit, nume = linie.split(" ", 1)
                    if a_lucrarii(nume):
                        copii[commit] = None
                for cale, commit, ref in worktree_git(top):
                    if a_lucrarii(cale.name) or a_lucrarii(ref.removeprefix("refs/heads/")):
                        copii[commit] = cale
                vecine = {t: r for t, r in depozite.items() if comune[t] == comune[top]}
                ramuri = set(vecine.values())
                cunoscute = {c: r for t, r in vecine.items() if (c := (gata.get(t) or {}).get("commit"))}
                for commit, cale in copii.items():
                    tinta = cunoscute.get(commit) if len(ramuri) > 1 else ramura
                    if tinta is None:
                        parinti = [t for t in vecine if cale and cale.is_relative_to(Path(t))]
                        dupa_cale = vecine[max(parinti, key=lambda t: len(Path(t).parts))] if parinti else None
                        tinta = ramura_commitului(top, commit, ramuri, dupa_cale)
                    if tinta == ramura:
                        commituri.add(commit)
                for oid in sorted(commituri):
                    aduce_commit_git(top, oid, ramura, mesaj)
        except (OSError, RuntimeError, subprocess.SubprocessError) as e:
            imposibil = isinstance(e, PublicareGitImposibila)
            motiv = (f"Lucrarea e gata, dar integrarea pe `{ramura}` în {top} a eșuat. "
                     f"{' '.join(str(e).split())}")
            stare["publicare_git"] = {"depozit": top, "ramura": ramura, "commit": oid,
                                     "imposibil": imposibil, "motiv": motiv}
            optiuni = (" Alege „Fără commit” sau „Închide…”." if imposibil
                       else f" După rezolvare: `reia {s.nr}`.")
            stare.update(faza="neconfirmat", fara_scrieri=True, motiv=motiv + optiuni)
            self.salveaza(s.nr, stare)
            print(stare["motiv"], flush=True)
            return 1
        if not doar_aplicatii and stare.pop("publicare_git", None):
            self.salveaza(s.nr, stare)
        return None

    def publica(self, s, stare):
        dosar = self.marcaj(s.nr).parent
        doar_raport = stare.get("commit", {}).get("doar_raport")
        if stare.get("copie") and s.text_liber:
            # Sarcina 184: raportul scris în jurnalul copiei trece în jurnalul echipei, înaintea orei și a commiturilor.
            self.muta_jurnalul_copiei(s, stare)
        if s.text_liber and not stare.get("raport_nou") and "ora_jurnal" not in stare \
                and isinstance(stare.get("rezultat"), str):
            # Sarcina 132: înainte de commituri, ca jurnalul îndreptat să intre în ele. Nota intră o singură dată
            # în rezultat, înaintea liniei „PENTRU ANDREI:” (sau a ultimei linii), ca „REZULTAT:” să rămână ultima.
            try:
                nota = self.indreapta_ora_jurnal(s.nr, stare)
            except (OSError, UnicodeDecodeError) as e:
                nota = None
                print(f"Ora din jurnal nu s-a putut verifica: {e}", flush=True)
            if nota:
                linii = stare["rezultat"].rstrip().split("\n")
                poz = next((k for k, x in enumerate(linii) if x.strip().strip("*`_ ").startswith("PENTRU ANDREI:")),
                           max(len(linii) - 1, 0))
                linii[poz:poz] = [nota, ""]
                stare["rezultat"] = "\n".join(linii)
                print(nota, flush=True)
            stare["ora_jurnal"] = nota or ""
            self.salveaza(s.nr, stare)
        if s.doar_citire and s.text_liber and not stare.get("doar_citire_acceptata"):
            # Sarcina 159: înaintea commitului și a publicării.
            cod = self.verifica_doar_citire(s, stare)
            if cod is not None:
                return cod
        if s.text_liber and stare.get("raport_nou") and not stare.get("jurnal_direct_acceptat"):
            # Sarcina 318: raportul merge în raport.md; jurnalul se scrie doar prin lacăt (adauga-mesaj, jurnal_scrie).
            directe = self.scrieri_directe_in_jurnal(s, stare)
            if directe:
                stare.update(faza="neconfirmat", fara_scrieri=False, jurnal_direct=directe, motiv=(
                    "Lucrarea a scris direct în Echipa/Jurnal.md (fără `adauga-mesaj` sau `jurnal_scrie`): "
                    + "; ".join(directe[:3]) + ("…" if len(directe) > 3 else "") + ". Raportul ei e în "
                    f"`{self.cale_echipa(self.cale_raport(s.nr))}`. După control: `reia {s.nr} --forteaza` "
                    f"(publică) sau `inchide {s.nr}`."))
                self.salveaza(s.nr, stare)
                print(stare["motiv"], flush=True)
                return 1
        if s.construieste and s.text_liber and not doar_raport:
            cod = self.publica_commituri(s, stare, doar_aplicatii=True)
            if cod is not None:
                return cod
            cod = self.construieste(s, stare)
            if cod is not None:
                return cod
            cod = self.comite(s, stare)
            if cod is not None:
                return cod
        if s.lucrator == "codex" and s.text_liber and not s.baza_separata:
            cod = self.comite_codex(s, stare)
            if cod is not None:
                return cod
        if not doar_raport:
            cod = self.publica_commituri(s, stare)
            if cod is not None:
                return cod
            if s.construieste and s.text_liber:
                self.capturi(s, stare)
                cod = self.pornirea(s, stare)
                if cod is not None:
                    return cod
        # Sarcina 67 (defectele 2 și 3): o promovare sau o aplicare întreruptă ori neîncheiată nu se publică.
        # Sarcina se oprește („De decis”), iar cele dependente nu pornesc; după control, `reia N --forteaza`
        # o publică fără o nouă scriere (cu avertismentul în rezultat), sau `inchide N`.
        dupa_control = f" După control: `reia {s.nr} --forteaza` (publică fără o nouă scriere) sau `inchide {s.nr}`."
        if s.tip == "verificare":
            if "promovare" not in stare:
                lot = Path(stare["pachet"]) / "promovare.json"
                if stare.get("promovare_pornita"):
                    stare["promovare"] = {"promovate": [], "arbitraj": {}, "neconfirmata": (
                        "aplicarea automată a pornit și nu s-a confirmat; controlează grilele în registru "
                        f"și `{lot}` înainte de o nouă aplicare.")}
                    return self.opreste_scrierea(s, stare, "Promovarea grilelor a fost întreruptă și nu s-a "
                                                 f"confirmat; controlează registrul și `{lot}`." + dupa_control)
                if s.date != "sqlite" and (tyto := tyto_deschis()) is not False:
                    print(f"{motiv_tyto(tyto)}. Promovarea grilelor așteaptă.", flush=True)
                    return 75
                stare["promovare_pornita"] = True
                self.salveaza(s.nr, stare)
                stare["promovare"] = self.promoveaza(s, stare)
                if stare["promovare"].get("neconfirmata"):
                    n = len(stare["promovare"]["promovate"])
                    return self.opreste_scrierea(s, stare, (
                        f"Promovarea grilelor nu s-a încheiat ({stare['promovare']['eroare']}); {n} confirmate, "
                        f"restul nesigure. Controlează registrul și `{lot}`.") + dupa_control)
                self.salveaza(s.nr, stare)
            stare["rezultat"] = self.text_verificare(s, stare)
        if s.tip == "productie":
            control = ("controlează registrul SQLite" if s.date == "sqlite" else
                       "rulează `python3 Sistem/importa.py --recupereaza` și controlează registrul")
            if "aplicare" not in stare:
                if stare.get("aplicare_pornita"):
                    stare["aplicare"] = {"neconfirmata": (
                        f"aplicarea a pornit și nu s-a confirmat; {control} înainte de a aplica din nou "
                        f"`{Path(stare['pachet']) / CAPITOL}`.")}
                    return self.opreste_scrierea(s, stare, (
                        f"Aplicarea capitolului a fost întreruptă și nu s-a confirmat; {control}.") + dupa_control)
                else:
                    if s.date != "sqlite" and (tyto := tyto_deschis()) is not False:
                        print(f"{motiv_tyto(tyto)}. Aplicarea capitolului așteaptă.", flush=True)
                        return 75
                    stare["aplicare_pornita"] = True
                    self.salveaza(s.nr, stare)
                    aplicare = self.aplica_productia(s, stare)
                    if aplicare["cod"] != 0:
                        # importa.py e atomic: la un refuz curat nu a scris nimic, iar aplicarea se poate relua.
                        curat = aplicare["cod"] is not None and "EROARE:" in aplicare["iesire"]
                        if curat:
                            stare.pop("aplicare_pornita")
                        else:
                            # Ca la o aplicare întreruptă: după control, `reia --forteaza` publică fără a reaplica.
                            stare["aplicare"] = {"neconfirmata": (
                                f"aplicarea a eșuat fără confirmare; {control} înainte de a aplica din nou "
                                f"`{Path(stare['pachet']) / CAPITOL}`.")}
                        stare.update(faza="neconfirmat", fara_scrieri=False, motiv=(
                            "Aplicarea capitolului a eșuat după proba reușită: " + aplicare["iesire"][-400:]
                            + (" Reia cu `dirijor.py reia " + s.nr + " --forteaza` (doar aplicarea)." if curat else
                               f" {control.capitalize()}." + dupa_control)))
                        self.salveaza(s.nr, stare)
                        print(stare["motiv"], flush=True)
                        return 1
                    stare["aplicare"] = aplicare
                self.salveaza(s.nr, stare)
            stare["rezultat"] = self.text_productie(s, stare)
        # Sarcina 67 (defectul 6): paza datelor, cu banda ținută, înainte de „publicat”. Sarcina 120: și la
        # sarcinile cu text liber care scriu în date (banda o ține `ruleaza` până după paza din `finally`).
        if (s.pas_de_scriere or self.scrie_in_date(s)) and not self.pazeste_scrierea(s):
            pas = {"verificare": "promovare", "productie": "aplicare"}.get(s.tip, "lucrul sarcinii")
            if not s.pas_de_scriere:
                stare["paza_picata"] = True          # `reia --forteaza` publică fără un nou apel al agentului
            return self.opreste_scrierea(s, stare, (
                f"Datele au picat verificarea după {pas} (vezi `Echipa/PAUZA`); sarcina nu s-a publicat.")
                + dupa_control)
        fisiere_lucru = self.aduce_lucru_din_copie(s.nr, stare) if s.text_liber else []
        if avertismente := stare.get("avertismente_antet"):
            stare["rezultat"] = ("## Avertismente de antet\n\n" +
                                 "\n".join(f"- {a}" for a in avertismente) + "\n\n" + stare["rezultat"])
        continut = stare["rezultat"].rstrip() + "\n"
        note_raport = []
        if stare.get("commit", {}).get("nimic_de_comis"):
            note_raport.append("nimic nou de comis: fișierele erau deja în Git")
        if nota := self.nota_semnalari(stare):
            note_raport.append(nota)
        if fisiere_lucru:
            note_raport.append("Fișiere păstrate din copie în dosarul comun: " + ", ".join(
                f"`{f}`" for f in fisiere_lucru) + ".")
        if note_raport:
            continut = "\n\n".join(note_raport) + "\n\n" + continut
        rezultate = {"rezultat.md": continut}
        if s.tip == "apis-local":
            raport = json.loads(continut)
            fara_potrivire = sum(not c["potriviri_registru"] for c in raport["candidati"])
            rezultate = {
                "candidati.json": json.dumps(raport, ensure_ascii=False, indent=2) + "\n",
                "rezultat.md": (
                    f"Apis local — {len(raport['pagini'])} pagini în {raport['secunde']} s.\n\n"
                    f"{len(raport['candidati'])} candidați distincți după validarea OCR, "
                    f"dintre care {fara_potrivire} fără potrivire exactă în registru.\n"
                    "Propunerile și respingerile sunt în [candidati.json](candidati.json).\n"
                ),
            }
        for nume, text in rezultate.items():
            cale = dosar / nume
            if not cale.exists():
                scrie(cale, text)
            elif cale.read_text(encoding="utf-8") != text:
                raise RuntimeError(f"Rezultatul existent diferă de marcaj: {cale}")
        incercari = stare["incercari"]
        if incercari and not any("id" in incercare for incercare in incercari) and "consum" not in stare:
            tokeni = tokeni_ccusage(stare["lucrator"], incercari)
            minute = int(sum(x["durata"] for x in incercari) // 60)
            data = ora_locala(stare["terminat"]).strftime("%Y-%m-%d %H:%M")
            stare["consum"] = "\t".join(map(str, (data, s.fisier.stem, stare["lucrator"],
                                                 stare["efort"], tokeni, minute)))
            self.salveaza(s.nr, stare)
        self.inregistreaza_consum(s, incercari, stare.get("consum"))
        stare["pentru_andrei"] = self.rand_pentru_andrei(s.nr, stare, rezultate["rezultat.md"]
                                                         if s.text_liber else None)
        if s.tip == "apis-local":
            stare["pentru_andrei"] = (f"Au apărut {len(raport['candidati'])} termeni noi propuși pentru Apis; "
                                      "îi vei vedea după verificare.")
        cale_raport = self.cale_raport(s.nr)
        if stare.get("raport_nou") and not cale_raport.is_file():
            # Sarcina 318: fără raport.md, raportul e răspunsul final al lucrării.
            scrie(cale_raport, "(Lucrarea n-a scris raport.md; acesta e răspunsul ei final.)\n\n"
                  + continut)
        elif note_raport and cale_raport.is_file():
            text_raport = cale_raport.read_text(encoding="utf-8")
            lipsesc = [nota for nota in note_raport if nota not in text_raport.splitlines()]
            if lipsesc:
                scrie(cale_raport, text_raport.rstrip() + "\n\n" + "\n\n".join(lipsesc) + "\n")
        if "raport_inregistrat" not in stare:
            try:
                self.inregistreaza_raportul(s, stare)
                stare["raport_inregistrat"] = True
            except (OSError, ValueError) as e:
                stare["raport_inregistrat"] = False
                print(f"Rândul din {RAPOARTE} nu s-a putut scrie: {e}", flush=True)
            self.salveaza(s.nr, stare)
        if s.text_liber and "raport_comis" not in stare:
            # Sarcina 184: raportul lucrării se comite în Git-ul jurnalului; o greșeală aici nu oprește publicarea
            # (raportul rămâne în jurnal, iar următoarea publicare îl comite, ca al unei lucrări publicate).
            try:
                stare["raport_comis"] = self.comite_raportul(s, stare)
            except (OSError, RuntimeError, subprocess.SubprocessError, UnicodeError) as e:
                stare["raport_comis"] = None
                stare["raport_necomis"] = " ".join(str(e).split())[:300]
                print(f"Raportul din jurnal n-a putut fi comis: {stare['raport_necomis']}", flush=True)
            self.salveaza(s.nr, stare)
        stare.update(faza="publicat", publicat_la=time.time())
        if s.rezolva and not s.construieste and not doar_raport:
            stare["rezolva_amanat"] = list(s.rezolva.values())
        stare.pop("rezultat")
        stare.pop("motiv", None)
        stare.pop("reluare", None)
        stare.pop("eroare", None)
        self.salveaza(s.nr, stare)
        self.renunta_la_asteptare(s.nr)
        print(f"Rezultat publicat: {dosar / 'rezultat.md'}")
        if s.text_liber:
            self.inchide_copia(s.nr, stare)
            self.curata_copii_sigur()
        try:
            self.curata_stari()
        except OSError as e:                         # curățenia nu oprește publicarea
            print(f"Stările vechi nu s-au curățat: {e}", flush=True)
        return 0

    def arhiveaza_log(self, log):
        arhiva = log.with_name(log.name + ".gz")
        coada = log.with_name(f"{log.stem}.coada.log")
        temporar = arhiva.with_name(f".{arhiva.name}.{uuid4().hex}.tmp")
        try:
            with log.open("rb") as sursa, temporar.open("xb") as tinta:
                with gzip.GzipFile(filename=log.name, fileobj=tinta, mode="wb", mtime=0) as comprimat:
                    shutil.copyfileobj(sursa, comprimat)
                tinta.flush()
                os.fsync(tinta.fileno())
            scrie_binar(coada, ultimele_randuri(log, JURNALE_RANDURI))
            temporar.replace(arhiva)
            fsync_dosar(log.parent)
            log.unlink()
        finally:
            temporar.unlink(missing_ok=True)

    def curatenie_stare(self):
        try:
            return obiect_sigur((self.stari / "curatenie.json").read_text(encoding="utf-8"))
        except OSError:
            return {}

    def curata_stari(self, acum=None):
        """Curăță stările publicate cel mult o dată pe oră, pe rând cu importurile."""
        acum = time.time() if acum is None else acum
        verificat = estimari.numar(self.curatenie_stare().get("verificat"))
        if verificat is not None and 0 <= acum - verificat < 3600:
            return False
        with lacat_liber(self.stari / "curatenie.lock") as liber:
            if not liber:
                return False
            stare = self.curatenie_stare()
            verificat = estimari.numar(stare.get("verificat"))
            if verificat is not None and 0 <= acum - verificat < 3600:
                return False
            banda = nullcontext(True) if self._date_tinut else lacat_liber(self.stari / "date.lock")
            with banda as libera:
                if not libera or self.import_pendinte() or (self.stari / "import_recuperare.json").exists():
                    return False
                loguri, baze = self.curata_fisiere_publicate(acum)
            stare["verificat"] = acum
            if loguri or baze:
                stare["ultima"] = {"la": acum, "loguri": loguri, "baze": baze}
            scrie(self.stari / "curatenie.json", json.dumps(stare) + "\n")
        return bool(loguri or baze)

    def curata_fisiere_publicate(self, acum):
        loguri = baze = 0
        for nr, st in self.stari_sarcini().items():
            publicat = estimari.numar(st.get("publicat_la"))
            if st.get("faza") != "publicat" or publicat is None or acum - publicat <= 86400:
                continue
            dosar = self.marcaj(nr).parent
            if dosar.is_symlink() or self.marcaj(nr).is_symlink():
                continue
            import_copie = st.get("import_copie")
            # Publicarea poate închide și o lucrare abandonată. Commitul predării atestă un import încheiat.
            import_publicat = isinstance(import_copie, dict) and import_copie.get("commit")
            for fisier in dosar.iterdir():
                if fisier.is_symlink() or not fisier.is_file():
                    continue
                try:
                    if (acum - publicat > JURNALE_ZILE * 86400 and fisier.suffix == ".log"
                            and not fisier.name.endswith(".coada.log")):
                        self.arhiveaza_log(fisier)
                        loguri += 1
                    elif import_publicat and fisier.suffix in (".db", ".db-wal", ".db-shm"):
                        fisier.unlink()
                        baze += 1
                except OSError as e:
                    print(f"Curățenie ({fisier}): {e}", flush=True)
        return loguri, baze

    def spatiu_stari(self):
        """Mărimea fișierelor din Coada/stare, fără a urma legăturile simbolice."""
        octeti = 0
        for director, _, fisiere in os.walk(self.stari):
            for nume in fisiere:
                try:
                    info = (Path(director) / nume).lstat()
                except FileNotFoundError:
                    continue
                if stat.S_ISREG(info.st_mode):
                    octeti += info.st_size
        ultima = self.curatenie_stare().get("ultima")
        text = f"Coada/stare ocupă {octeti / (1024 ** 2):.1f} MiB."
        if isinstance(ultima, dict) and {"la", "loguri", "baze"} <= ultima.keys():
            la = ora_locala(ultima["la"])
            text += (f" Ultima curățenie la {la:%d.%m.%Y %H:%M} — "
                     f"jurnale comprimate: {ultima['loguri']}, fișiere de bază șterse: {ultima['baze']}.")
        else:
            ultima = None
            text += " Niciun fișier curățat până acum."
        return {"octeti": octeti, "ultima": ultima, "text": text}

    def opreste_scrierea(self, s, stare, motiv):
        """Pasul de scriere se oprește nepublicat, cu posibile scrieri: ajunge la „De decis”."""
        stare.update(faza="neconfirmat", fara_scrieri=False, motiv=motiv)
        self.salveaza(s.nr, stare)
        print(motiv, flush=True)
        return 1

    def ruleaza(self, nr, amana=False):
        """amana=True (în coadă): limita și dependențele neterminate eliberează locul, nu așteaptă în el."""
        self.verifica_pauza()
        s = self.sarcina(nr)
        self.verifica_atribuirea(s)
        dosar = self.marcaj(nr).parent
        dosar.mkdir(mode=0o700, parents=True, exist_ok=True)
        # O sarcină care își declară scrierile în Sistem/ ține banda de date de la început până după paza datelor.
        banda = self.banda_date(s.fisier.stem, "sarcina") if self.scrie_in_date(s) else nullcontext()
        self._rulare_nr = nr                         # a cui e așteptarea la bandă (sarcina 159)
        with lacat(dosar / "lucru.lock"):
            # Sarcina 160: cine lucrează la sarcină (pentru `opreste-lucrarea`), din clipa în care ține lucru.lock.
            proces = dosar / "proces.json"
            try:
                if amana:
                    self._lucrare = nr
                    eu = info_proces(os.getpid())
                    scrie(proces, json.dumps({"pid": os.getpid(), "pornit": eu[1] if eu else None,
                                              "inceput": time.time()}) + "\n")
                with banda:
                    # O rulare întreruptă poate fi scris orice: verificarea datelor se face oricum.
                    # Sarcina 67 (defectul 6): pasul de scriere (promovarea, aplicarea) face paza el însuși, cu
                    # banda de date ținută și înainte de „publicat”; aici rămâne doar dacă n-a făcut-o.
                    self._paza = {"inainte": instantaneu_date(s.dosar),
                                  "necunoscut": self.citeste_stare(nr).get("faza") == "in_lucru", "facuta": s.baza_separata}
                    try:
                        # Lacătul agentului se eliberează înainte de paza datelor (care cere banda de date):
                        # ordinea e mereu banda de date → agent, deci fără blocaj între procese.
                        with ExitStack() as agent:
                            return self._ruleaza(s, dosar, amana, agent)
                    except BaseException as e:
                        # Sarcina 68 (defectul 5): în coadă, o eroare ieșea din job fără fază oprită, iar callbackul
                        # o repunea la rând la nesfârșit. Acum sarcina se oprește la „De decis”; pauza nu e o
                        # eroare. Sarcina 160: oprirea lucrării, la fel, dar ca oprită de Andrei.
                        if amana and (isinstance(e, OpritaDeAndrei)
                                      or isinstance(e, Exception) and not isinstance(e, Pauza)):
                            try:
                                if isinstance(e, OpritaDeAndrei):
                                    self.opreste_de_andrei(nr, e)
                                else:
                                    self.opreste_la_eroare(nr, e)
                            except Exception as alta:        # eroarea inițială rămâne cea raportată
                                print(f"Sarcina {nr}: oprirea la „De decis” a eșuat: {alta}", flush=True)
                        raise
                    finally:
                        # Paza, înainte ca banda de date (dacă e ținută) să fie dată altcuiva; un SIGTERM venit
                        # acum n-o mai întrerupe (sarcina 160).
                        self._fara_intrerupere += 1
                        try:
                            self._rulare_nr = None
                            paza, self._paza = self._paza, None
                            if not paza["facuta"] and not self.amana_paza(s, paza):
                                self.pazeste_datele(s, paza["inainte"], paza["necunoscut"])
                        finally:
                            self._fara_intrerupere -= 1
            except OpritaDeAndrei as e:
                # Oprită cât aștepta banda de date (înainte de orice lucru).
                if amana:
                    self.opreste_de_andrei(nr, e)
                raise
            finally:
                self._lucrare = None
                if amana:
                    proces.unlink(missing_ok=True)
                    (dosar / "oprire.json").unlink(missing_ok=True)

    def amana_paza(self, s, paza):
        """Sarcina 150: în banda de lucru, cu banda de date ținută de altă sarcină, paza nu mai ține locul
        agentului în Pueue: trece într-un job din banda de date (înaintea celorlalte), iar jobul acesta iese.
        True dacă paza a fost amânată; False dacă se face aici (nimic de păzit, banda liberă, Pueue indisponibil)."""
        if self.baza_atelier or self.banda_curenta != "lucru" or self._date_tinut:
            return False
        if not paza["necunoscut"] and instantaneu_date(s.dosar) == paza["inainte"]:
            return False
        ocupant = self.ocupant_date()
        if ocupant is None:
            return False
        cale = self.marcaj(s.nr).parent / "paza.json"
        scrie(cale, json.dumps({"inainte": paza["inainte"], "ora": time.time()}, ensure_ascii=False) + "\n")
        try:
            id_ = self.pueue("add", "--print-task-id", "--group", BANDA_DATE, "--label", s.fisier.stem + SUFIX_PAZA,
                             "--priority", "2", "--working-directory", str(self.radacina), "--",
                             shlex.join(["exec", *self.cli, "_pazeste", s.nr])).strip()
        except (RuntimeError, OSError, subprocess.SubprocessError) as e:
            cale.unlink(missing_ok=True)
            print(f"Paza datelor nu s-a putut muta în banda de date ({e}); o aștept aici.", flush=True)
            return False
        print(f"Banda de date e ținută de {ocupant.get('sarcina') or 'altă sarcină'}: paza datelor trece în ea "
              f"(Pueue #{id_}), iar banda lui {s.lucrator} se eliberează.", flush=True)
        return True

    def pazeste_amanat(self, nr):
        """Jobul `_pazeste` din banda de date: paza amânată de `amana_paza`, o singură dată."""
        s = self.sarcina(nr)
        cale = self.marcaj(nr).parent / "paza.json"
        with self.banda_date(s.fisier.stem, "verificarea datelor"):
            if not cale.is_file():
                return 0
            inainte = obiect(cale.read_text(encoding="utf-8")).get("inainte") or {"fisiere": {}, "copii": []}
            trecut = self._pazeste_datele(s, inainte, instantaneu_date(s.dosar))
            cale.unlink(missing_ok=True)
        return 0 if trecut else 1

    def opreste_la_eroare(self, nr, e):
        """Sarcina 68: oprește la „De decis” o sarcină din coadă ieșită cu eroare. Faza dinainte rămâne în
        `eroare`: dacă era „produs” (lucrul gata, a picat publicarea), `reia --forteaza` reia doar publicarea."""
        stare = self.citeste_stare(nr)
        faza = stare.get("faza")
        if faza in ("neconfirmat", "publicat"):
            return                                   # s-a oprit deja singură (sau s-a publicat)
        text = " ".join(str(e).split()) or type(e).__name__
        stare.update(faza="neconfirmat", motiv=f"Eroare în dirijor: {text}", eroare={
            "faza": faza, "text": text[:400], "ora": time.time()})
        stare["fara_scrieri"] = self.fara_scrieri_la_cadere(stare, faza)
        self.salveaza(nr, stare)
        if faza == "in_lucru" and stare.get("log"):
            self.noteaza_rezultate_estimari([estimari.eveniment_rezultat(
                Path(stare["log"]).stem, stare["eroare"]["ora"], "eroare", {})])
        print(f"Sarcina {nr} oprită: {stare['motiv']}", flush=True)

    @staticmethod
    def fara_scrieri_la_cadere(stare, faza):
        """Fără scrieri doar dacă agentul n-a apucat să lucreze și nicio scriere a dirijorului n-a pornit.
        Sarcina 120: comparația lucrează doar în dosare temporare și nu scrie în date."""
        return "comparatie" in stare or (
            not stare.get("incercari") and faza not in ("in_lucru", "produs")
            and not stare.get("promovare_pornita") and not stare.get("aplicare_pornita"))

    # --- Oprirea unei singure lucrări (sarcina 160) -----------------------------------------------
    def opreste_de_andrei(self, nr, e):
        """Lucrarea `nr`, oprită (SIGTERM) cât rula în coadă, ajunge la „De decis”, cu „poate avea scrieri” după
        aceleași reguli ca o cădere (`opreste_la_eroare`). Faza dinainte rămâne în `oprita_de_andrei`: dacă era
        „produs” (lucrul gata), `reia --forteaza` reia doar publicarea."""
        stare = self.citeste_stare(nr)
        faza = stare.get("faza")
        if faza in ("neconfirmat", "publicat"):
            return
        stare.update(faza="neconfirmat", motiv=str(e), fara_scrieri=self.fara_scrieri_la_cadere(stare, faza),
                     oprita_de_andrei={"faza": faza, "ora": time.time(), "de_andrei": bool(e.de_andrei)})
        stare.pop("amanare", None)
        self.salveaza(nr, stare)
        if faza == "in_lucru" and stare.get("log"):
            self.noteaza_rezultate_estimari([estimari.eveniment_rezultat(
                Path(stare["log"]).stem, stare["oprita_de_andrei"]["ora"], "neconfirmat", {})])
        self.renunta_la_asteptare(nr)
        print(f"Sarcina {nr} oprită: {stare['motiv']}", flush=True)

    def la_semnal(self, semnal, cadru):
        """SIGTERM în jobul `_ruleaza`: oprește procesele agentului (copiii și urmașii lor) și ridică
        OpritaDeAndrei, ca `ruleaza` să lase sarcina la „De decis” și să facă paza datelor. Doar prima dată;
        în timpul pazei datelor nu întrerupe nimic (jobul se încheie oricum imediat după ea)."""
        if self._oprire is not None:
            return
        self._oprire = time.time()
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        nr = self._lucrare
        de_andrei = False
        if nr:
            try:
                info = obiect_sigur((self.marcaj(nr).parent / "oprire.json").read_text(encoding="utf-8"))
                de_andrei = info.get("pid") == os.getpid()
            except OSError:
                pass
        in_paza = bool(self._fara_intrerupere)
        try:
            opriti = opreste_procesele(lambda: procesele_lucrarii(self._procese_observate, doar_desprinse=in_paza))
        except (OSError, subprocess.SubprocessError) as e:
            print(f"Procesele agentului n-au putut fi oprite toate: {e}", flush=True)
            opriti = 0
        if opriti:
            print(f"{opriti} procese ale agentului n-au răspuns la SIGTERM și au fost oprite cu SIGKILL.", flush=True)
        if in_paza:
            print("Oprire cerută în timpul pazei datelor: paza se termină întâi, apoi jobul se încheie.", flush=True)
            return
        ora = ora_locala().strftime("%H:%M")
        raise OpritaDeAndrei(f"Oprită de Andrei la {ora} (din panou sau din MCP), cât rula." if de_andrei else
                             f"Oprită la {ora} de un semnal de oprire (SIGTERM) venit din afara dirijorului.",
                             de_andrei)

    def pid_lucrare(self, nr):
        """Procesul jobului `_ruleaza` care lucrează acum la `nr` (din proces.json, cu lucru.lock ținut și ora
        pornirii procesului aceeași ca la scriere, ca un pid refolosit să nu fie luat drept el), sau None."""
        cale = self.marcaj(nr).parent / "proces.json"
        if not cale.is_file() or not self.lucru_tinut(nr):
            return None
        try:
            info = obiect_sigur(cale.read_text(encoding="utf-8"))
        except OSError:
            return None
        pid = info.get("pid")
        if type(pid) is not int or pid <= 1 or pid == os.getpid():
            return None
        acum = info_proces(pid)
        if acum is None or acum[1] != info.get("pornit"):
            return None
        return pid

    def opreste_lucrarea(self, nr, asteapta=None):
        """„Oprește lucrarea” (panoul, MCP `opreste_sarcina`): SIGTERM doar jobului care lucrează la `nr`; jobul
        își oprește agentul (cu urmașii lui), lasă sarcina la „De decis”, face paza datelor dacă ținea banda de
        date și eliberează agentul. Restul cozii nu se atinge. Veghea și paza amânată nu se opresc de aici."""
        if not isinstance(nr, str) or not NUMAR.fullmatch(nr):
            raise ValueError(f"Număr de sarcină nevalid: {nr}")
        asteapta = OPRIRE_ASTEPTARE if asteapta is None else asteapta
        pid = self.pid_lucrare(nr)
        if pid is None:
            raise ValueError(f"Lucrarea {nr} nu rulează acum (veghea și paza datelor nu se opresc de aici).")
        scrie(self.marcaj(nr).parent / "oprire.json",
              json.dumps({"pid": pid, "ora": time.time()}) + "\n")
        for semnal in (signal.SIGTERM, signal.SIGCONT):       # SIGCONT: jobul poate fi pe pauză (`opreste`)
            try:
                os.kill(pid, semnal)
            except ProcessLookupError:
                break
        termen = time.monotonic() + asteapta
        while proces_viu(pid) and self.lucru_tinut(nr) and time.monotonic() < termen:
            time.sleep(0.2)
        stare = self.citeste_stare(nr)
        if proces_viu(pid) and self.lucru_tinut(nr):
            print(f"Lucrarea {nr} se oprește încă (paza datelor poate dura); starea ei apare în panou când jobul "
                  "se încheie.")
            return
        if stare.get("faza") == "publicat":
            print(f"Lucrarea {nr} se terminase deja: e publicată.")
        elif stare.get("faza") == "neconfirmat":
            print(f"Lucrarea {nr} e oprită. " + (
                "Nu apucase să schimbe nimic: o poți relua („Reia”)." if stare.get("fara_scrieri") else
                "Poate avea scrieri: uită-te în jurnal, apoi „Reia după control” sau „Închide…”."))
        else:
            print(f"Jobul lucrării {nr} s-a încheiat (faza: {stare.get('faza') or 'nepornită'}).")
        try:
            self.stare()
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
            print(f"Starea nu s-a putut rescrie: {e}", file=sys.stderr)

    def pazeste_scrierea(self, s):
        """Paza datelor după pasul de scriere, cu banda de date ținută (o singură dată pe rulare).
        True dacă datele sunt bune sau neatinse; în afara lui `ruleaza`, nimic de păzit aici."""
        paza = getattr(self, "_paza", None)
        if not paza or paza["facuta"]:
            return True
        paza["facuta"] = True
        return self.pazeste_datele(s, paza["inainte"], paza["necunoscut"])

    def scrieri_interzise(self, s):
        """Sarcina 46b: o sarcină cu text liber fără „Scrie în Sistem: da” nu poate scrie în Sistem/ (al lui
        Cognito și al dosarului ei). Citirea rămâne; worktree-urile au alt Sistem/, deci codul se lucrează acolo."""
        if s.scrie_sistem or s.date == "sqlite" or not s.text_liber:
            return ()
        if s.doar_citire:
            # Sarcina 159: o lucrare „doar citire” nu scrie nici în Harta/, nici în Materii/.
            return self.dosare_protejate(s.dosar)
        sisteme = [self.radacina / "Sistem"]
        if (s.dosar / "Sistem").is_dir():
            sisteme.append(s.dosar / "Sistem")
        return tuple(dict.fromkeys(str(x.resolve()) for x in sisteme))

    def scrieri_nepazite(self, s):
        """Sarcina 67 (revizia lui Gemini, defectul 1): codex (`--sandbox workspace-write -C dosar`) și agy
        (`--sandbox`) pot scrie oriunde în dosarul sarcinii; Sistem/ nu li se poate interzice ca lui claude.
        Dacă datele reale (Sistem/ al lui Cognito) sunt în dosarul lor, sarcina e tratată ca una cu
        „Scrie în Sistem: da”: așteaptă Tyto închis și ține banda de date. Într-o copie de lucru (alt dosar)
        lucrează în paralel, ca până acum. Sarcina 159: nici o lucrare „Doar citire: da”, păzită după ea."""
        if s.scrie_sistem or not s.text_liber or s.lucrator not in ("codex", "agy") or s.doar_citire:
            return False
        sistem = (self.radacina / "Sistem").resolve()
        return sistem.is_dir() and sistem.is_relative_to(s.dosar.resolve())

    def scrie_in_date(self, s):
        """Sarcina poate scrie în date în timpul lucrului: își declară scrierile sau nu i se pot interzice."""
        return not s.baza_separata and (
            s.scrie_sistem or s.date == "sqlite" and s.text_liber or self.scrieri_nepazite(s))

    # --- Lucrările „doar citire” (sarcina 159) ----------------------------------------------------
    @staticmethod
    def nota_doar_citire(s):
        permise = ", ".join(f"`{x}`" for x in PERMISE_CODEX + s.fisiere)
        return ("\n\n---\n\nDirijorul: lucrarea are „Doar citire: da”. Ai voie să schimbi doar " + permise + ". Nu "
                "scrii în Sistem/, Harta/ sau Materii/ și nu rulezi scripturi care scriu în date; orice altă scriere "
                "oprește publicarea la „De decis”.\n")

    def date_atinse(self, s, rulare, acum=None):
        """Ce a schimbat în date o rulare „doar citire”: (atinse, scuzate), liste de texte cu fișierul și motivul.
        Nu se pun în seama ei: schimbările făcute cât altă lucrare ținea banda de date (după ora schimbării
        fișierului, cu o toleranță de TOLERANTA_BANDA), lexic.json și cognito.db cât Tyto era deschis la începutul
        sau la sfârșitul rulării, jurnalul WAL gol sau șters (îl face orice cititor al bazei)."""
        acum = acum or time.time()
        inainte = rulare.get("date") or {}
        de_la = rulare.get("ora") if isinstance(rulare.get("ora"), (int, float)) else acum
        dupa = instantaneu_date(s.dosar)
        ferestre = self.ferestre_banda(de_la, acum, fara=s.fisier.stem)
        tyto = {"rulare": rulare.get("tyto")}

        def tyto_deschis_atunci():
            if "acum" not in tyto:
                tyto["acum"] = tyto_deschis()
            return tyto["rulare"] is True or tyto["acum"] is True

        def fereastra(cale):
            try:
                st = cale.stat()
            except OSError:
                return None
            t = max(st.st_mtime, st.st_ctime)
            return next((w for w in ferestre if w[0] - TOLERANTA_BANDA <= t <= w[1] + TOLERANTA_BANDA), None), t

        atinse, scuzate = [], []

        def judeca(nume, cale, tyto_scrie=False):
            gasit = fereastra(cale)
            if gasit is None:
                (scuzate if ferestre else atinse).append(
                    f"{nume} (dispărut" + (f"; banda de date ținută de {ferestre[-1][2]})" if ferestre else ")"))
                return
            w, t = gasit
            if w:
                scuzate.append(f"{nume} (scris de {w[2]}, în banda de date)")
            elif tyto_scrie and tyto_deschis_atunci():
                scuzate.append(f"{nume} (Tyto deschis)")
            else:
                atinse.append(f"{nume} (schimbat la {ora_locala(t):%H:%M:%S})")

        vechi = (inainte.get("fisiere") or {}) if isinstance(inainte, dict) else {}
        for f in FISIERE_DATE:
            a, b = vechi.get(f), dupa["fisiere"].get(f)
            if a == b:
                continue
            if f.endswith("-wal") and (b is None or b[1] == 0):
                scuzate.append(f"{f} ({'șters' if b is None else 'gol'}: îl face orice cititor al bazei)")
                continue
            judeca(f, s.dosar / f, tyto_scrie=f in SCRIE_TYTO)
        copii_vechi = set(inainte.get("copii") or []) if isinstance(inainte, dict) else set()
        for c in sorted(set(dupa["copii"]) - copii_vechi):
            judeca(f"Sistem/.copii/{c}", s.dosar / "Sistem/.copii" / c)
        for c in sorted(copii_vechi - set(dupa["copii"])):
            (scuzate if ferestre else atinse).append(f"Sistem/.copii/{c} (ștearsă)")
        return atinse, scuzate

    def fisiere_doar_citire(self, s, stare, acum=None):
        """Fișierele din afara datelor schimbate de o lucrare „doar citire” față de starea Git de la pornire și
        nepermise ei: (nepermise, scuzate). Un fișier din Sistem/, Harta/ sau Materii/ schimbat cât altă lucrare
        ținea banda de date nu se pune în seama ei."""
        acum = acum or time.time()
        if stare.get("copie"):
            # Sarcina 184: lucrarea a rulat în copia ei; tot ce s-a schimbat acolo e al ei.
            c = stare["copie"]
            try:
                fisiere, date = self.schimbarile_copiei(c)
            except (OSError, RuntimeError, subprocess.SubprocessError, KeyError) as e:
                return [f"(copia nu s-a putut citi: {' '.join(str(e).split())[:200]})"], []
            permise = self.permise_codex(s, c["top"])
            return ([f for f in fisiere if not any(f == p or (p.endswith("/") and f.startswith(p)) for p in permise)]
                    + date + self.schimbari_in_atelier(s, stare)), []
        inainte = stare.get("cognito_inainte")
        if not inainte:
            return self.schimbari_in_atelier(s, stare), []   # dosarul nu e în Git (sau starea lipsește)
        try:
            dupa = stare_depozit(inainte["top"])
        except (OSError, RuntimeError, subprocess.SubprocessError, KeyError) as e:
            return [f"(starea Git nu s-a putut citi: {' '.join(str(e).split())[:200]})"], []
        top = Path(inainte["top"])
        permise = self.permise_codex(s, top)
        protejate = []
        for p in self.dosare_protejate(s.dosar):
            try:
                protejate.append(Path(os.path.relpath(p, top.resolve())).as_posix() + "/")
            except ValueError:
                continue
        de_la = (stare.get("doar_citire") or {}).get("de_la")
        ferestre = self.ferestre_banda(de_la, acum, fara=s.fisier.stem) if isinstance(de_la, (int, float)) else []
        nepermise, scuzate = [], []
        for f, h in sorted(dupa["fisiere"].items()):
            if (inainte.get("fisiere") or {}).get(f) == h or f.startswith(NESOCOTITE_CODEX):
                continue
            if any(f == p or (p.endswith("/") and f.startswith(p)) for p in permise):
                continue
            if ferestre and any(f.casefold().startswith(p.casefold()) for p in protejate):
                try:
                    st = (top / f).stat()
                    t = max(st.st_mtime, st.st_ctime)
                except OSError:
                    t = None
                w = next((w for w in ferestre if t is None or w[0] - TOLERANTA_BANDA <= t <= w[1] + TOLERANTA_BANDA),
                         None)
                if w:
                    scuzate.append(f)
                    continue
            nepermise.append(f)
        return nepermise + self.schimbari_in_atelier(s, stare), scuzate

    def verifica_doar_citire(self, s, stare):
        """Înaintea publicării unei lucrări „doar citire”: dacă a schimbat date sau alte fișiere decât cele permise,
        se oprește la „De decis”, cu fișierele numite (codul 1); altfel None. `reia N --forteaza` o publică totuși."""
        dc = stare.setdefault("doar_citire", {})
        nepermise, scuzate = self.fisiere_doar_citire(s, stare)
        dc["scuzate"] = scuzate
        date = dc.get("date_atinse") or []
        if not date and not nepermise:
            self.salveaza(s.nr, stare)
            return None
        stare["doar_citire_picata"] = {"date": date, "fisiere": nepermise}
        parti = []
        if date:
            parti.append("datele: " + ", ".join(date[:6]) + ("…" if len(date) > 6 else ""))
        if nepermise:
            parti.append("fișiere nepermise: " + ", ".join(nepermise[:8]) + ("…" if len(nepermise) > 8 else ""))
        stare.update(faza="neconfirmat", fara_scrieri=False, motiv=(
            "Lucrarea „doar citire” a schimbat " + "; ".join(parti) + f" (permise: "
            + ", ".join(PERMISE_CODEX + s.fisiere) + "). Nu s-a publicat. După control: "
            f"`reia {s.nr} --forteaza` (publică fără un nou apel al agentului) sau `inchide {s.nr}`."))
        self.salveaza(s.nr, stare)
        print(stare["motiv"], flush=True)
        return 1

    def agent_ocupat(self, agent):
        cale = self.stari / f"agent-{agent}.lock"
        if not cale.is_file():
            return False
        with lacat_liber(cale) as liber:
            return not liber

    def ia_agentul(self, s, stiva):
        """Cel mult o sarcină pe agent, în toate benzile. Cine ține banda de date nu așteaptă agentul:
        False dacă agentul lucrează la altă sarcină (banda de date se eliberează)."""
        cale = self.stari / f"agent-{s.lucrator}.lock"
        if self._date_tinut:
            if not stiva.enter_context(lacat_liber(cale)):
                return False
        else:
            if not lacat_liber_acum(cale):
                ocupat = self.ocupantul_agentului(s.lucrator)
                self.noteaza_asteptarea(s.nr, f"agentul {s.lucrator} lucrează la {ocupat}" if ocupat
                                        else f"agentul {s.lucrator} e ocupat")
            stiva.enter_context(lacat(cale))
        # Sarcina 159: cine ține agentul, ca așteptarea celorlalte să spună după cine stau.
        ocupant = self.stari / f"agent-{s.lucrator}.json"
        try:
            scrie(ocupant, json.dumps({"sarcina": s.fisier.stem, "inceput": time.time()}, ensure_ascii=False) + "\n")
            stiva.callback(ocupant.unlink, missing_ok=True)
        except OSError:
            pass
        return True

    def ocupantul_agentului(self, agent):
        """Lucrarea la care e agentul acum (eticheta), sau None dacă e liber ori nu se știe."""
        if not self.agent_ocupat(agent):
            return None
        cale = self.stari / f"agent-{agent}.json"
        try:
            return obiect_sigur(cale.read_text(encoding="utf-8")).get("sarcina") if cale.is_file() else None
        except OSError:
            return None

    def cale_echipa(self, cale):
        return (Path("Echipa") / cale.relative_to(self.echipa)).as_posix()

    def comanda_copie(self, *argumente):
        script = self.radacina / "Sistem/import_copie.py"
        r = comanda(sys.executable, "-B", str(script), *map(str, argumente), cwd=self.radacina, timeout=300)
        if r.returncode:
            raise RuntimeError(r.stderr.strip() or r.stdout.strip() or "Comanda copiei a eșuat.")
        return r.stdout

    def pregateste_copia_bazei(self, s, stare):
        dosar = self.marcaj(s.nr).parent
        if "copie_baza" not in stare:
            id_copie = uuid4().hex
            lucru = Path(tempfile.mkdtemp(prefix="cognito-db-", dir="/tmp")).resolve()
            sistem = lucru / "Sistem"
            sistem.mkdir(mode=0o700)
            baza = dosar / f"{id_copie}.db"
            shutil.copyfile(self.radacina / "Sistem/registru.py", sistem / "registru.py")
            if s.date_separate:
                for n in ("apis.py", "tyto.py", "importa.py", "import_copie.py", "import_json_copie.py"):
                    shutil.copyfile(self.radacina / "Sistem" / n, sistem / n)
                harti = [self.radacina / "Harta/Harta_cunoasterii.md"]
                if "date.json" in s.date_separate:
                    harti.extend(self.radacina.glob("Materii/*/Harta materiei.md"))
                for harta in harti:
                    tinta = lucru / harta.relative_to(self.radacina)
                    tinta.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(harta, tinta)
                    tinta.chmod(0o400)
                self.comanda_copie("instantaneu", self.radacina, baza.with_suffix(""), sistem, *s.date_separate)
            else:
                self.comanda_copie("copiaza", self.radacina / "Sistem/cognito.db", baza)
                self.comanda_copie("copiaza", baza, sistem / "cognito.db")
            stare["copie_baza"] = {"id": id_copie, "lucru": str(lucru), "fisiere": list(s.date_separate)}
            self.salveaza(s.nr, stare)
        copie = stare["copie_baza"]
        if tuple(copie.get("fisiere", ())) != s.date_separate:
            raise RuntimeError("Declarația de fișiere diferă de instantaneu. Deschide o lucrare nouă.")
        lucru = Path(copie["lucru"])
        for n in s.date_separate or ("cognito.db",):
            if not (lucru / "Sistem" / n).is_file():
                raise RuntimeError(f"Copia de lucru lipsește: {lucru / 'Sistem' / n}. Deschide o lucrare nouă.")
        return lucru

    def preda_copia_bazei(self, s, stare):
        copie = stare["copie_baza"]
        dosar = self.marcaj(s.nr).parent
        cale = dosar / f"{copie['id']}.json"
        if not cale.exists():
            sistem = Path(copie["lucru"]) / "Sistem"
            nume = tuple(copie.get("fisiere", ()))
            if nume:
                if sistem.resolve() != sistem:
                    raise RuntimeError("Directorul Sistem al copiei a fost înlocuit cu o legătură.")
                date = self.comanda_copie("diferente-fisiere", cale.with_suffix(""), sistem, copie["id"], *nume)
            else:
                candidat = sistem / "cognito.db"
                if not candidat.is_file() or candidat.resolve() != candidat:
                    raise RuntimeError("Copia de lucru lipsește sau a fost înlocuită cu o legătură.")
                date = self.comanda_copie("diferente", cale.with_suffix(".db"), candidat, copie["id"])
            scrie(cale, date)
        return cale

    def importuri_pendinte(self):
        return sorted(j.parent.name for j in (self.radacina / "Sistem/.copii").glob("import-*/in_curs"))

    def import_pendinte(self):
        return bool(self.importuri_pendinte())

    def recupereaza_importul_intrerupt(self):
        """Primul pas al veghei. Întoarce False cât importul încă trebuie recuperat."""
        cale = self.stari / "import_recuperare.json"
        if not self.import_pendinte():
            cale.unlink(missing_ok=True)
            return True
        try:
            with self.banda_date(pas="recuperarea importului"):
                pendinte = self.importuri_pendinte()
                if not pendinte:
                    cale.unlink(missing_ok=True)
                    return True
                tyto = tyto_deschis()
                if tyto is not False:
                    motiv = motiv_tyto(tyto)
                    actiune = ("Verifică în chat de ce veghea nu poate vedea aplicațiile." if tyto is None else
                               "Ține Tyto, Tyto nou și Cognito închise. Veghea reîncearcă recuperarea.")
                else:
                    script = self.radacina / "Sistem/importa.py"
                    try:
                        r = comanda(sys.executable, "-B", str(script), "--dosar", str(self.radacina),
                                    "--recupereaza", cwd=self.radacina, timeout=300)
                        if r.returncode:
                            raise RuntimeError(r.stderr.strip() or r.stdout.strip() or "Recuperarea importului a eșuat.")
                        print(r.stdout.strip(), flush=True)
                        if not self.import_pendinte():
                            cale.unlink(missing_ok=True)
                            return True
                        motiv = "Mai există un import de recuperat."
                    except (OSError, RuntimeError, subprocess.SubprocessError) as e:
                        motiv = str(e).removeprefix("EROARE: ").strip()
                        print(f"Veghe (recuperare import): {motiv}", flush=True)
                    actiune = ("Ține Tyto, Tyto nou și Cognito închise și cere în chat verificarea jurnalului importului. "
                               "Veghea reîncearcă după ce se rezolvă cauza.")
                    conflict = re.search(r"Conflict de recuperare: lexic[.]json\[elemente / (.+)\]", motiv)
                    if conflict:
                        motiv = f"Conflict de recuperare la termenul {conflict[1]} din lexic."
                        actiune = ("Ține Tyto, Tyto nou și Cognito închise. Cere în chat să fie verificat jurnalul și alege "
                                   "ce etichetă păstrăm: eticheta din Tyto sau eticheta din import. "
                                   "Veghea reîncearcă după rezolvarea conflictului.")
                scrie(cale, json.dumps({"importuri": self.importuri_pendinte(), "motiv": motiv, "actiune": actiune},
                                       ensure_ascii=False) + "\n")
                return False
        finally:
            self.stare()

    def importa_copia_bazei(self, s, stare):
        diferenta = self.preda_copia_bazei(s, stare)
        repo = self.radacina
        rel = Path("Sistem/importuri") / f"{s.nr}-{diferenta.name}"
        tinta = repo / rel
        continut = diferenta.read_text(encoding="utf-8")
        top = Path(git_depozit(repo, "rev-parse", "--show-toplevel").strip()).resolve()
        if top != repo.resolve() or tinta.resolve() != repo.resolve() / rel:
            raise RuntimeError(f"Predarea importului cere un depozit Cognito și o cale locală: {rel}")
        operatie = operatie_git(repo)
        if operatie:
            raise RuntimeError(f"Depozitul Cognito are o operație Git în desfășurare ({operatie}).")
        if tinta.exists() and tinta.read_text(encoding="utf-8") != continut:
            raise RuntimeError(f"Fișierul de import are alt conținut: {rel}")
        with self.banda_date(s.fisier.stem, "importul copiei"):
            self.verifica_pauza()
            if self.import_pendinte():
                return self.amana(s.nr, stare, ASTEAPTA_IMPORT)
            cu_json = obiect(continut).get("fisiere")
            tyto = tyto_deschis() if cu_json else False
            if tyto is False:
                try:
                    print(self.comanda_copie("importa", repo, diferenta).strip(), flush=True)
                except RuntimeError as e:
                    # Un import lansat din afara dirijorului poate crea marcajul înainte să intre scriptul.
                    if "Există un import întrerupt" not in str(e):
                        raise
                    return self.amana(s.nr, stare, ASTEAPTA_IMPORT)
        if tyto is not False:
            return self.amana(s.nr, stare, motiv_tyto(tyto))
        # Bonul din aceeași tranzacție SQLite permite reluarea dacă procesul cade înainte de commitul Git.
        with lacat(self.stari / "import-git.lock"):
            tinta.parent.mkdir(exist_ok=True)
            if not tinta.exists():
                scrie(tinta, continut)
            ultima = git_depozit(repo, "log", "-1", "--format=%H", "--", str(rel)).strip()
            if not ultima:
                git_depozit(repo, "add", "--", str(rel))
                git_depozit(repo, "commit", "-q", "--only", "-m", f"{self.titlu(s.nr)} (sarcina {s.nr})",
                            "--", str(rel))
                ultima = git_depozit(repo, "rev-parse", "HEAD").strip()
            elif git_depozit(repo, "show", f"HEAD:{rel}") != continut:
                raise RuntimeError(f"Predarea din Git are alt conținut: {rel}")
        stare["import_copie"] = {"fisier": str(rel), "commit": ultima}
        self.salveaza(s.nr, stare)
        return self.publica(s, stare)

    def pas_de_scriere(self, s, stare):
        """Publicarea. Promovarea și aplicarea (scrieri în Sistem/) trec prin banda de date: jobul din banda de
        lucru lasă sarcina „produs”, iar jobul ei de scriere (din banda de date, după el) o publică."""
        if not s.pas_de_scriere:
            return self.publica(s, stare)
        if self.banda_curenta == "lucru":
            pas = "importul copiei" if s.baza_separata else "promovarea sau aplicarea"
            print(f"Lucrul s-a terminat; {pas} trece prin banda de date.", flush=True)
            return 0
        if s.baza_separata:
            return self.importa_copia_bazei(s, stare)
        with self.banda_date(s.fisier.stem, "promovare" if s.tip == "verificare" else "aplicare"):
            if self.import_pendinte():
                return self.amana(s.nr, stare, ASTEAPTA_IMPORT)
            try:
                return self.publica(s, stare)
            finally:
                # Și când pasul se oprește înainte de publicare (sau aruncă): paza, înainte de eliberarea benzii.
                self.pazeste_scrierea(s)

    def amana(self, nr, stare, motiv):
        stare["amanare"] = motiv
        if self.baza_atelier:
            text = " ".join(str(motiv).split())[:LIMITA_MOTIV_ASTEPTARE]
            self.baza_atelier.salveaza(nr, stare, asteptare=(text, time.time()))
        else:
            self.salveaza(nr, stare)
            self.noteaza_asteptarea(nr, motiv)

        print(f"Amânată: {motiv}", flush=True)
        # Sarcina 131: jobul acesta iese cu succes, deci joburile puse în Pueue după el ar porni doar ca să se
        # amâne și ele (iar `adauga` nu le-ar mai înlocui, fiindcă eticheta le e „activă”). Le scot; `planifica`
        # le pune din nou, cu dependențele de acum, când pot porni.
        if not self.baza_atelier:
            self.scoate_joburi_moarte(amanata=nr)
        return 0

    def job_fara_rost(self, eticheta):
        """Un job neînceput cu această etichetă, ale cărui dependențe din Pueue s-au terminat, ar porni doar ca să
        se amâne (sarcina are dependențe nepublicate) sau ca să nu scrie nimic (pasul de scriere al unei sarcini
        al cărei lucru nu s-a terminat)."""
        m = re.match(r"([0-9]+[a-z]?)-", eticheta or "")
        if not m:
            return False
        try:
            s = self.sarcina(m[1])
        except (ValueError, OSError):
            return False
        if eticheta not in (s.fisier.stem, s.fisier.stem + SUFIX_SCRIERE):
            return False
        if any(self.citeste_stare(dep).get("faza") != "publicat" for dep in s.depinde):
            return True
        return eticheta.endswith(SUFIX_SCRIERE) and self.citeste_stare(s.nr).get("faza") not in ("produs", "publicat")

    def joburi_moarte(self, tasks, amanata=None):
        """Id-urile joburilor Pueue neîncepute care ar porni doar ca să se amâne (sarcina 131): cele puse după
        jobul care tocmai amână sarcina `amanata` și cele ale căror dependențe din Pueue s-au terminat, dar care
        n-au încă rost (`job_fara_rost`). Cu tot cu joburile care depind de ele, fiindcă Pueue nu scoate un job
        fără dependenții lui; un grup în care ar intra și un job pornit sau terminat rămâne neatins."""
        def fel(j):
            st = j.get("status")
            return next(iter(st), "") if isinstance(st, dict) else str(st or "")
        tasks = {str(i): j for i, j in tasks.items()}
        neincepute = {i for i, j in tasks.items() if fel(j) in JOBURI_NEINCEPUTE}
        dependenti = {}
        for i, j in tasks.items():
            for dep in j.get("dependencies") or ():
                dependenti.setdefault(str(dep), set()).add(i)
        seminte = set()
        if amanata:
            s = self.sarcina(amanata)
            etichete = (s.fisier.stem, s.fisier.stem + SUFIX_SCRIERE)
            for i, j in tasks.items():
                if j.get("label") in etichete and fel(j) == "Running":
                    seminte |= dependenti.get(i, set())
        for i in neincepute:
            deps = [str(d) for d in tasks[i].get("dependencies") or ()]
            eticheta = tasks[i].get("label") or ""
            nr = eticheta.partition("-")[0]
            if deps and self.este_lot_apis(nr) and any(
                self.este_lot_apis((tasks[d].get("label") or "").partition("-")[0])
                for d in deps if d in tasks
            ):
                seminte.add(i)
            elif all(fel(tasks[d]) == "Done" for d in deps if d in tasks) and self.job_fara_rost(eticheta):
                seminte.add(i)
        moarte = set()
        for i in seminte:
            grup, stiva = set(), [i]
            while stiva:
                x = stiva.pop()
                if x in grup:
                    continue
                if x not in neincepute:
                    break
                grup.add(x)
                stiva.extend(dependenti.get(x, ()))
            else:
                moarte |= grup
        return sorted(moarte, key=int)

    def scoate_joburi_moarte(self, amanata=None):
        """Scoate din Pueue joburile `joburi_moarte`; întoarce id-urile scoase. O eroare nu oprește nimic: jobul
        rămas doar se amână când îi vine rândul, ca înainte."""
        if not self.config.is_file():
            return []                                # fără daemonul cozii (probe, coadă nepornită): nimic de scos
        try:
            with lacat(self.stari / "coada.lock"):
                tasks = json.loads(self.pueue("status", "--json")).get("tasks") or {}
                ids = self.joburi_moarte(tasks, amanata)
                if ids:
                    self.pueue("remove", *ids)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
            print(f"Dirijor: joburile fără rost din Pueue n-au putut fi scoase ({e}).", flush=True)
            return []
        if ids:
            etichete = [tasks[i].get("label") or f"#{i}" for i in ids]
            print(f"Scoase din Pueue {len(ids)} joburi care ar fi pornit doar ca să se amâne (#" + ", #".join(ids)
                  + "): " + ", ".join(etichete) + ". Revin în coadă când pot porni.", flush=True)
        return ids

    def _ruleaza(self, s, dosar, amana, agent):
        nr = s.nr
        stare = self.citeste_stare(nr)
        if stare.get("stare_stricata"):
            print(f"Sarcina {nr}: {stare['stare_stricata']}", flush=True)
            return 1
        self.inregistreaza_consum(s, stare.get("incercari", ()))
        faza = stare.get("faza")
        if faza == "publicat":
            return 0
        if s.rezolva and stare.get("rezolva") != s.rezolva:
            stare["rezolva"] = s.rezolva
            self.salveaza(nr, stare)
        try:
            avertismente = self.verifica_antet(s)
        except ValueError as e:
            stare.update(faza="neconfirmat", motiv=str(e), fara_scrieri=self.fara_scrieri_la_cadere(stare, faza))
            self.salveaza(nr, stare)
            print(stare["motiv"], flush=True)
            return 1
        if avertismente:
            stare["avertismente_antet"] = avertismente
        else:
            stare.pop("avertismente_antet", None)
        if faza != "neconfirmat" and (motiv := self.asteapta_productia(s)):
            if amana:
                return self.amana(nr, stare, motiv)
            self.noteaza_asteptarea(nr, motiv)
            print(motiv, flush=True)
            return 75
        if self.scrie_in_date(s) and self.import_pendinte():
            return self.amana(nr, stare, ASTEAPTA_IMPORT)
        if faza == "produs":
            return self.pas_de_scriere(s, stare)
        if self.banda_curenta == "date" and s.pas_de_scriere:
            # Jobul de scriere a pornit fără ca lucrul să se fi terminat (limită, amânare): nimic de scris.
            print(f"Nimic de scris: lucrul sarcinii nu s-a terminat (faza {faza or 'nepornită'}).", flush=True)
            return 0
        pilot = s.fisier.stem == PILOT_EXPLICATII
        if faza == "neconfirmat" and (not pilot or ("prag_pilot" in stare
                                                   and not stare.get("aprobare_in_asteptare"))):
            print("Încercarea anterioară " + ("a eșuat fără scrieri: `dirijor.py reia " + nr + "`."
                  if stare.get("fara_scrieri") or s.tip == "apis-local" else
                  "poate avea scrieri. Verifică jurnalul, apoi `dirijor.py reia " + nr + " --forteaza`."))
            return 1
        nepublicate = [dep for dep in s.depinde if self.citeste_stare(dep).get("faza") != "publicat"]
        if nepublicate:
            if amana:
                return self.amana(nr, stare, "așteaptă sarcina " + ", ".join(nepublicate))
            print("Dependență fără rezultat publicat.")
            return 1
        if pilot:
            try:
                return self.prag_pilot(s, stare)
            except (OSError, ValueError, KeyError, TypeError) as e:
                stare.pop("aprobare_in_asteptare", None)
                stare.update(faza="neconfirmat", motiv=f"Pragul pilotului nu s-a putut calcula: {e}",
                             fara_scrieri=True, prag_pilot={"fel": "date", "aproba": False})
                self.salveaza(nr, stare)
                print(stare["motiv"], flush=True)
                return 1
        if s.tip == "comparatie":
            return self.ruleaza_comparatia(s, stare, amana)
        if stare.get("inlocuit") and not s.optiuni_agent:
            s.lucrator = stare["lucrator"]
        elif (s.tip == "verificare" and not stare.get("incercari") and "pachet" not in stare
              and self.la_limita(s.lucrator)):
            alt = self.verificator_liber(s)
            if alt:
                stare["inlocuit"] = {"numit": s.lucrator, "cu": alt, "motiv": (
                    f"{s.lucrator} la limită până la {ora_scurta(self.la_limita(s.lucrator))}")}
                print(f"Verificatorul {s.lucrator} e la limită; preia {alt}.", flush=True)
                s.lucrator = alt
        if s.tip == "verificare" and stare.get("inlocuit"):
            model = self.alegere_tabel(s.lucrator, s.fel, s.fisier.name).get("model")
            s.model_din = "tabel" if model else "implicit"
            s.model = model if model not in (None, MODEL_IMPLICIT) else ""
        if stare.get("incercari"):
            # Sarcina 153: alegerea din tabel rămâne cea de la pornire, chiar dacă modele.json s-a schimbat între timp.
            if stare.get("efort_din") == "tabel" and s.efort_din == "tabel" and stare.get("efort"):
                s.efort = stare["efort"]
            if stare.get("model_din") == "tabel" and s.model_din == "tabel" and stare.get("model"):
                s.model = "" if stare["model"] == MODEL_IMPLICIT else stare["model"]
        if stare.get("incercari") and (stare["lucrator"], stare["efort"]) != (s.lucrator, s.efort):
            raise ValueError("Lucrătorul și efortul s-au schimbat după începerea sarcinii.")
        if s.verifica:
            self.verifica_atribuirea(s, reverifica=True)
        verificare, apis_local, productie = self.setari_tip(s)
        if s.text_liber:
            r = comanda("git", "-C", str(s.dosar), "rev-parse", "--show-toplevel", timeout=60)
            if r.returncode or not r.stdout.strip():
                motiv = (f"Lucrarea cu text liber cere un dosar într-un depozit Git: {s.dosar}. "
                         "Corectează «Dosar:» înainte de a relua.")
                stare.update(faza="neconfirmat", motiv=motiv, fara_scrieri=True)
                self.salveaza(nr, stare)
                print(motiv, flush=True)
                return 1
        in_copie = self.lucreaza_in_copie(s, stare)            # sarcina 184
        if (stare.get("incercari") or faza == "in_lucru") and stare.get("verificare") != verificare:
            raise ValueError("Tipul sau setările verificării s-au schimbat după pornire.")
        if (stare.get("incercari") or faza == "in_lucru") and stare.get("apis_local") != apis_local:
            raise ValueError("Textul sau paginile Apis local s-au schimbat după pornire.")
        if (stare.get("incercari") or faza == "in_lucru") and stare.get("productie") != productie:
            raise ValueError("Sursa, paginile, profilul sau părțile producției s-au schimbat după pornire.")
        stare.setdefault("incercari", [])
        stare.update(lucrator=s.lucrator, efort=s.efort, model=s.model or MODEL_IMPLICIT)
        stare.update({k: v for k, v in (("fel", s.fel), ("model_din", s.model_din), ("efort_din", s.efort_din)) if v})
        if verificare:
            stare["verificare"] = verificare
        elif apis_local:
            stare["apis_local"] = apis_local
            prompt = ""
        elif productie:
            stare["productie"] = productie
            if stare.get("proba"):
                # Proba a trecut; a rămas doar aplicarea (de pildă după `reia --forteaza`).
                stare.update(faza="produs", rezultat="productie")
                self.salveaza(nr, stare)
                return self.pas_de_scriere(s, stare)
        else:
            if RAPOARTE_SEPARATE and not s.baza_separata and "raport_nou" not in stare \
                    and not stare.get("incercari") and faza != "in_lucru":
                # Sarcina 318: lucrările pornite de acum își scriu raportul în raport.md (COGNITO_RAPORT).
                stare["raport_nou"] = True
                stare["jurnal_la_pornire"] = self.amprente_intrarilor(nr)
            prompt = (self.coada / "_comun.md").read_text(encoding="utf-8") + "\n\n"
            prompt += s.fisier.read_text(encoding="utf-8")
            if s.doar_citire:
                prompt += self.nota_doar_citire(s)
            if not s.baza_separata and not in_copie:
                prompt += self.nota_atelier(self.cale_raport(nr) if stare.get("raport_nou") else None)
            if s.baza_separata:
                python_cli = shlex.quote(sys.executable)
                nume = ", ".join(s.date_separate or ("cognito.db",))
                prompt += (f"\n\nDirijorul: directorul de lucru este copia privată a datelor ({nume}). "
                           f"Rulează scripturile din Sistem/ cu `{python_cli} -B` și `--dosar .`. "
                           "Lucrează doar pe fișierele declarate. Din lexic se pot preda doar etichetele termenilor. "
                           "Pune raportul în răspunsul final. Dirijorul generează diferența și o importă.")
        if not self.ia_agentul(s, agent):
            motiv = f"{s.lucrator} lucrează la altă sarcină"
            if amana:
                return self.amana(nr, stare, motiv)
            print(f"{motiv}; reia mai târziu.", flush=True)
            return 75
        while True:
            cod = urma = None
            rulat = inlocuit = depasit = False
            if stare.get("faza") != "in_lucru":
                if not shutil.which(s.lucrator):
                    # Sarcina 68 (defectul 5): oprită la „De decis”, nu repusă la rând la nesfârșit.
                    stare.update(faza="neconfirmat", fara_scrieri=not stare.get("incercari"),
                                 motiv=f"CLI lipsă: {s.lucrator}", eroare={
                                     "faza": stare.get("faza"), "ora": time.time(), "text": (
                                         f"Programul agentului {s.lucrator} ({dict(AGENTI)[s.lucrator]}) nu se "
                                         "găsește pe acest Mac")})
                    self.salveaza(nr, stare)
                    print(stare["motiv"])
                    return 127
                while (limita := self.limita_sarcinii(s, stare))[1]:
                    self.verifica_pauza()
                    if amana:
                        if stare.get("faza") in (None, "limita"):
                            stare.update(faza="limita", reluare=limita[1], model_limita=limita[0])
                        motiv = (text_supraincarcare(s.lucrator, limita[1])
                                 if stare.get("supraincarcare") and limita[1] == stare.get("reluare")
                                 else stare.get("motiv_reincercare") or text_limita(s.lucrator, *limita))
                        return self.amana(nr, stare, motiv)
                    time.sleep(max(0, min(60, limita[1] - time.time())))
                self.verifica_pauza()
                if s.date != "sqlite" and self.scrie_in_date(s) and (tyto := tyto_deschis()) is not False:
                    stare.update(faza="tyto_deschis" if tyto else "tyto_neverificat", motiv=motiv_tyto(tyto))
                    self.salveaza(nr, stare)
                    self.noteaza_asteptarea(nr, "Tyto deschis (scrie în date)" if tyto else motiv_tyto(tyto))
                    print(stare["motiv"])
                    return 75
                if not s.dosar.is_dir():
                    raise ValueError(f"Dosarul sarcinii lipsește: {s.dosar}")
                dosar_cli, intrare = s.dosar, None
                if productie:
                    try:
                        dosar_cli, argv, intrare = self.pregateste_productie(s, stare)
                    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as e:
                        stare.update(faza="neconfirmat", motiv=f"Pregătirea producției a eșuat: {e}",
                                     fara_scrieri=True)
                        self.salveaza(nr, stare)
                        print(stare["motiv"])
                        return 1
                elif verificare:
                    try:
                        dosar_cli, argv, intrare = self.pregateste_etapa(s, stare)
                    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as e:
                        stare.update(faza="neconfirmat", motiv=f"Pregătirea verificării a eșuat: {e}",
                                     fara_scrieri=True)
                        self.salveaza(nr, stare)
                        print(stare["motiv"])
                        return 1
                elif s.baza_separata:
                    dosar_cli = self.pregateste_copia_bazei(s, stare)
                    argv = replace(s, dosar=dosar_cli).cli(
                        prompt, stare.get("sesiune"), (str(self.radacina), str(self.echipa)))
                elif in_copie:
                    # Sarcina 184: în copia ei de Git; ce scriu alții între timp în dosarul comun nu e în copie.
                    try:
                        dosar_cli = self.pregateste_copia_lucrarii(s, stare)
                    except (OSError, RuntimeError, subprocess.SubprocessError) as e:
                        stare.update(faza="neconfirmat", fara_scrieri=True,
                                     motiv=f"Copia de lucru a lucrării nu s-a putut pregăti: {e}")
                        self.salveaza(nr, stare)
                        print(stare["motiv"], flush=True)
                        return 1
                    if stare.get("raport_nou"):
                        self.raport_in_copie(nr, stare["copie"]).parent.mkdir(parents=True, exist_ok=True)
                    argv = replace(s, dosar=dosar_cli).cli(
                        prompt + self.nota_copie(s, stare["copie"], self.raport_in_copie(nr, stare["copie"])
                                                 if stare.get("raport_nou") else None), stare.get("sesiune"),
                        in_copie=self.scrieri_in_copie(stare["copie"]))
                else:
                    argv = s.cli(prompt, stare.get("sesiune"), self.scrieri_interzise(s),
                                 rtk=(self.radacina / RTK_BAZA).resolve() if s.lucrator == "claude" else None,
                                 reluare_apis=dosar / "pagini-apis" if apis_local else None,
                                 atelier=self.atelier, blocate=self.echipa_veche())
                stare.pop("amanare", None)
                # Apis local scrie doar rezultatele paginilor în dosarul sarcinii.
                urma = None if verificare or productie or apis_local or s.baza_separata else amprenta(dosar_cli)
                if s.construieste and "depozite_inainte" not in stare:
                    # Ce era deja modificat în depozitele aplicațiilor nu intră în commitul sarcinii (sarcina 58).
                    stare["depozite_inainte"] = self.instantaneu_depozite(s)
                if (s.lucrator in ("codex", "agy") and s.text_liber or s.doar_citire) and not s.baza_separata \
                        and self.atelier and "atelier_inainte" not in stare \
                        and not s.dosar.resolve().is_relative_to(self.atelier):
                    # Sarcina 184: ce era deja schimbat în atelier nu se pune în seama lucrării; ce schimbă ea, da.
                    try:
                        stare["atelier_inainte"] = instantaneu_dosar_git(self.atelier)
                    except (OSError, RuntimeError, subprocess.SubprocessError) as e:
                        print(f"Starea Git a atelierului nu s-a putut citi ({e}).", flush=True)
                if (s.lucrator == "codex" and s.text_liber or s.doar_citire) and not s.baza_separata \
                        and not in_copie and "cognito_inainte" not in stare:
                    # Ce era deja modificat în dosar nu intră în commitul făcut de dirijor (sarcina 66) și nu se pune
                    # în seama unei lucrări „doar citire” (sarcina 159).
                    try:
                        stare["cognito_inainte"] = instantaneu_dosar_git(s.dosar)
                    except (OSError, RuntimeError, subprocess.SubprocessError) as e:
                        print(f"Starea Git dinainte nu s-a putut citi ({e}); commitul va cere decizia.", flush=True)
                # Împărțit: apelurile agenților merg în paralel (fiecare ține lacătul lui, mai sus), dar nu
                # odată cu o rulare a predărilor, care ia modele.lock exclusiv (predare.py).
                if not lacat_impartit_liber(self.echipa / "modele.lock"):
                    self.noteaza_asteptarea(nr, "o rulare a predărilor (modele.lock)")
                with lacat(self.echipa / "modele.lock", impartit=True):
                    self.verifica_pauza()
                    inceput = time.time()
                    # Sarcina 159: așteptarea de până acum trece în încercare; de aici începe lucrul.
                    if not self.baza_atelier:
                        asteptat, motiv_asteptat = self.incheie_asteptarea(nr, inceput)
                        stare["asteptare_rulare"] = [round(asteptat, 1), motiv_asteptat]
                    self._rulare_nr = None
                    stare.update(faza="in_lucru", inceput=inceput, log=f"{uuid4().hex}.log",
                                 banda="date" if self._date_tinut else "lucru")
                    if s.doar_citire:
                        stare.setdefault("doar_citire", {}).setdefault("de_la", inceput)
                        stare["doar_citire_rulare"] = {"date": instantaneu_date(s.dosar), "ora": inceput,
                                                       "tyto": tyto_deschis()}
                    profil = self.profil_estimare(s, stare)
                    rulari = self.istoric_durate()
                    stare["timp_maxim"] = self.timp_maxim(s, profil, rulari, inceput)
                    durata = estimari.estimeaza(rulari, profil, inceput)["minute"]
                    stare["estimare_minute"] = estimari.durata_estimarii(durata)
                    stare.pop("reluare", None)
                    stare.pop("motiv_reincercare", None)
                    if self.baza_atelier:
                        stare = self.baza_atelier.salveaza(nr, stare, pornire=(inceput, self.text_motive))
                    else:
                        self.salveaza(nr, stare)
                    self.noteaza_estimare(s, stare)
                    with (dosar / stare["log"]).open("x+") as log:
                        try:
                            flux = {"stdin": subprocess.DEVNULL} if intrare is None else {"input": intrare}
                            flux["env"] = self.mediu_echipa(mediu_rtk(self.radacina) if s.lucrator == "claude"
                                                            else mediu_lucrator())
                            flux["env"][VAR_MCP_DOAR_CITIRE] = "1"
                            if s.baza_separata:
                                flux["env"].pop(VAR_COGNITO, None)
                                flux["env"].pop(VAR_ECHIPA, None)
                            if stare.get("raport_nou") and not s.baza_separata:
                                flux["env"][VAR_RAPORT] = str(self.tinta_raport(s, stare))
                            marcaj = flux["env"].setdefault(VAR_LUCRARE_PROCES, stare["log"])
                            with urmareste_arbore_cli() as observate:
                                r = subprocess.run(argv, cwd=dosar_cli, stdout=log, stderr=subprocess.STDOUT,
                                                   text=True, timeout=stare["timp_maxim"] * 60, **flux)
                            cod = r.returncode
                        except subprocess.TimeoutExpired:
                            depasit = True
                            def gaseste():
                                vii = {pid for pid, pornit in observate.items()
                                       if (info := info_proces(pid)) is not None and info[1] == pornit}
                                atasati = {copil for pid in vii for copil in descendenti(pid)}
                                return vii | atasati | procesele_lucrarii(
                                    self._procese_observate, doar_desprinse=True, marcaj=marcaj)

                            opreste_procesele(gaseste)
                        except OSError as e:
                            cod = None
                            print(f"Pornirea CLI a eșuat: {e}", file=log, flush=True)
                        os.fsync(log.fileno())
                        inlocuit = recupereaza_jurnalul(log, dosar / stare["log"])
                    rulat = True
            log = dosar / stare["log"]
            citit = citeste_log(log, s.lucrator)
            # Sarcina 146: ora de sfârșit e a ceasului când procesul s-a încheiat sub ochii noștri; mtime-ul
            # jurnalului (ora creării, dacă jurnalul e gol) rămâne doar pentru o rulare preluată după întrerupere.
            sfarsit = time.time() if rulat or not log.exists() else log.stat().st_mtime
            motiv = citit.get("diagnostic") or f"Fără rezultat terminal (cod CLI: {cod})."
            gol = log.is_file() and citit["jurnal_gol"]
            if rulat and gol:
                motiv += " Procesul s-a încheiat, dar jurnalul încercării e gol."
            if inlocuit:
                print("Jurnalul încercării a fost înlocuit în timpul rulării; ieșirea a fost recuperată din "
                      "fișierul deschis.", flush=True)
            sesiune = citit["sesiune"] or stare.get("sesiune_reincercare") or (
                None if verificare or productie else stare.get("sesiune"))
            corectie = stare.get("corectie")
            if depasit:
                rezultat, motiv = "timp_depasit", f"a depășit {stare['timp_maxim']:g} minute"
            elif (citit.get("eroare_permanenta") and citit.get("are_verdict")
                  and (verificare or productie)):
                rezultat, motiv = "neconfirmat", "Lucrătorul raportează: nefăcut."
            elif verificare:
                rezultat, motiv = self.rezultat_etapa(stare, citit, cod, motiv)
            elif productie:
                rezultat, motiv = self.rezultat_productie(s, stare, citit, cod, motiv)
            else:
                rezultat = "produs" if citit["rezultat"] else "limita" if citit["limita"] else "neconfirmat"
                if rezultat == "produs" and s.text_liber:
                    facut, motiv = verdict_lucrator(citit["rezultat"])
                    if not facut:
                        # Răspunsul rămâne lângă log; sarcina nu se publică și cele dependente nu pornesc.
                        scrie(dosar / f"raspuns-{log.stem}.md", citit["rezultat"].rstrip() + "\n")
                        rezultat = "neconfirmat"
            supraincarcat = rezultat == "limita" and citit["supraincarcare"]
            trecatoare = (
                not citit.get("eroare_permanenta") and not citit.get("are_verdict")
                and (gol or cod not in (0, None) or citit.get("eroare_trecatoare")
                     or motiv.startswith("Răspuns JSON nevalid")))
            if amana and trecatoare and rezultat in ("reluare_verificare", "reluare_productie"):
                # Pentru conținut JSON valid păstrăm corecția de schemă; o ieșire tăiată folosește politica de reluare.
                try:
                    raspuns_json(citit)
                except ValueError:
                    if not citit["citire_esuata"]:
                        rezultat = "neconfirmat"
            if amana and supraincarcat:
                rezultat, motiv = "neconfirmat", citit["limita"]
            if rezultat == "neconfirmat" and trecatoare and citit.get("eroare_trecatoare"):
                motiv = citit["eroare_trecatoare"]
            incercare = {"id": log.stem, "inceput": stare["inceput"], "sesiune": sesiune,
                         "durata": max(0, sfarsit - stare["inceput"]), "rezultat": rezultat,
                         "model": citit["model"] or s.model or MODEL_IMPLICIT,
                         **{k: citit[k] for k in ("tokeni", *CAMPI_CONSUM, "apeluri", "ocoliri_rtk")}}
            asteptare = stare.pop("asteptare_rulare", None)
            if isinstance(asteptare, list) and len(asteptare) == 2:
                incercare.update(asteptare=asteptare[0], motiv_asteptare=asteptare[1])
            atinse = []
            if "doar_citire_rulare" in stare:
                # Sarcina 159: ce a schimbat rularea „doar citire” în date, fără ce se explică prin altcineva.
                rulare = stare.pop("doar_citire_rulare")
                atinse, scuzate = self.date_atinse(s, rulare)
                dc = stare.setdefault("doar_citire", {})
                dc["date_atinse"] = list(dict.fromkeys(dc.get("date_atinse", []) + atinse))
                dc["date_scuzate"] = list(dict.fromkeys(dc.get("date_scuzate", []) + scuzate))
            if rezultat in ("reluare_verificare", "reluare_productie", "neconfirmat", "timp_depasit"):
                incercare["motiv"] = motiv
            if productie:
                incercare["parte"] = stare.get("parte")
            if inlocuit:
                incercare["jurnal_inlocuit"] = True
            if supraincarcat:
                incercare["supraincarcare"] = True
            stare["incercari"].append(incercare)
            stare.update(faza=rezultat)
            stare.pop("supraincarcare", None)
            reluare_automata = None
            if rezultat in ("produs", "chei_fixate", "parte_gata"):
                for camp in ("caderi_trecatoare", "sesiune_reincercare", "fara_scrieri", "motiv"):
                    stare.pop(camp, None)
            if rezultat == "produs":
                stare.update(rezultat=citit["rezultat"], terminat=sfarsit)
            elif rezultat == "limita" and supraincarcat:
                # Sarcina 255: reluare după câteva minute, în aceeași sesiune; agentul nu trece la limită.
                reluare, model_limita = sfarsit + pauza_supraincarcare(stare["incercari"]), None
                stare.update(reluare=reluare, sesiune=sesiune, model_limita=None,
                             supraincarcare=citit["limita"][:300])
            elif rezultat == "limita":
                reluare = termen_limita(citit, sfarsit)
                model_limita = model_limita_cli(s.lucrator, citit, s.model)
                stare.update(reluare=reluare, sesiune=sesiune, model_limita=model_limita)
            elif rezultat in ("reluare_verificare", "reluare_productie"):
                stare["motiv"] = motiv
            elif rezultat in ("neconfirmat", "timp_depasit"):
                schimbate = []
                stare["motiv"] = motiv
                if productie or apis_local:
                    # Producătorul nu are unelte de scriere; Apis local păstrează doar rezultate în dosarul sarcinii.
                    stare["fara_scrieri"] = True
                elif verificare:
                    # Verificatorul nu are unelte de scriere; dirijorul scrie în date doar la promovare.
                    stare["fara_scrieri"] = not stare.get("promovare_pornita")
                elif s.baza_separata:
                    stare["fara_scrieri"] = True
                else:
                    dupa = amprenta(dosar_cli) if urma is not None else {}
                    schimbate = sorted(k for k in dupa.keys() | urma.keys()
                                       if dupa.get(k) != urma.get(k)) if urma is not None else []
                    scurt = incercare["durata"] <= PRAG_FARA_SCRIERI
                    stare["fara_scrieri"] = urma is not None and scurt and not schimbate
                    if urma is None:
                        stare["motiv"] += " Rularea a fost întreruptă; scrierile nu se pot exclude."
                    elif schimbate:
                        stare["motiv"] += " Fișiere schimbate: " + ", ".join(
                            Path(k).name for k in schimbate[:4]) + ("…" if len(schimbate) > 4 else "") + "."
                    elif not scurt:
                        stare["motiv"] += f" A rulat {round(incercare['durata'] / 60)} min."
                if depasit:
                    stare["depasiri_timp"] = stare.get("depasiri_timp", 0) + 1
                    stare["scrieri_posibile_timeout"] = (stare.get("scrieri_posibile_timeout", False)
                                                         or not stare["fara_scrieri"])
                    if stare["depasiri_timp"] == 1:
                        reluare_automata = sfarsit
                    else:
                        stare.update(faza="neconfirmat", motiv=motiv + " de două ori",
                                     fara_scrieri=not stare["scrieri_posibile_timeout"])
                        rezultat = "neconfirmat"
                elif amana and rulat and trecatoare and (
                        stare["fara_scrieri"] or s.doar_citire and not atinse and urma is not None and not schimbate):
                    caderi = stare.setdefault("caderi_trecatoare", [])
                    caderi.append(motiv.strip()[:400])
                    if len(caderi) <= len(PAUZE_REINCERCARE):
                        reluare_automata = sfarsit + PAUZE_REINCERCARE[len(caderi) - 1]
                    else:
                        stare.update(moarta=True, motiv="oprită după trei încercări: " + " / ".join(caderi))
                if reluare_automata is not None:
                    if corectie:
                        stare.setdefault("corectie", corectie)
                    if sesiune:
                        stare["sesiune_reincercare"] = sesiune
                    stare.update(faza="limita", reluare=reluare_automata, model_limita=None,
                                 sesiune=sesiune, motiv_reincercare=(
                                     f"{stare['motiv'].rstrip('.')}. Reia la {ora_scurta(reluare_automata)}."))
                    if supraincarcat:
                        stare["supraincarcare"] = citit["limita"][:300]
            if rezultat == "produs":
                if s.baza_separata:
                    try:
                        self.preda_copia_bazei(s, stare)
                    except (OSError, RuntimeError, subprocess.SubprocessError) as e:
                        stare.update(faza="neconfirmat", motiv=str(e), fara_scrieri=True)
                        stare.pop("rezultat", None)
                        stare["incercari"][-1].update(rezultat="neconfirmat", motiv=str(e))
                        self.salveaza(nr, stare)
                        print(stare["motiv"], flush=True)
                        return 1
                if not self.baza_atelier:
                    self.sterge_limita(s.lucrator, incercare["model"])
            elif rezultat == "limita" and not supraincarcat and not self.baza_atelier:
                self.noteaza_limita(s.lucrator, reluare, nr, model_limita)
            if self.baza_atelier:
                termen = reluare if rezultat == "limita" and not supraincarcat else None
                self.salveaza_incercarea(s, stare, incercare, reluare=termen,
                                         model_limita=stare.get("model_limita"), sterge_limita=rezultat == "produs")
            else:
                self.salveaza(nr, stare)
                self.inregistreaza_consum(s, [incercare])
            if reluare_automata is not None:
                if amana:
                    return self.amana(nr, stare, stare["motiv_reincercare"])
                continue
            if stare.get("copie") and rezultat in ("produs", "neconfirmat"):
                # Sarcina 184: raportul din copie ajunge în jurnal și când lucrarea se oprește înainte de publicare.
                try:
                    self.muta_jurnalul_copiei(s, stare)
                except (OSError, RuntimeError, UnicodeError) as e:
                    print(f"Raportul din copie n-a putut trece în jurnal: {e}", flush=True)
            if rezultat == "produs":
                return self.pas_de_scriere(s, stare)
            if rezultat == "limita":
                print(f"Supraîncărcare la {s.fisier.stem}. {text_supraincarcare(s.lucrator, reluare)}."
                      if supraincarcat else
                      f"Limită la {s.fisier.stem}. {text_limita(s.lucrator, model_limita, reluare)}.", flush=True)
                self.stare()
                if amana:
                    return 0
            elif rezultat == "reluare_verificare":
                print(f"{motiv} Reiau o singură dată. Vezi {log}", flush=True)
            elif rezultat == "reluare_productie":
                print(f"{motiv} Retrimit. Vezi {log}", flush=True)
            elif rezultat == "parte_gata":
                print(f"Partea {incercare['parte']} primită.", flush=True)
            elif rezultat == "neconfirmat":
                print(f"{stare['motiv']} Vezi {log}")
                return 1

    def rezultat_etapa(self, stare, citit, cod, motiv):
        sablon = stare.get("sablon_verdicte")
        if not sablon:
            return "neconfirmat", "Verificarea a pornit înainte de introducerea celor două etape."
        corectie = stare.pop("corectie", None)
        fixe = stare.get("chei_fixate")
        etapa = 1 if fixe is None else 2
        retrimise = stare.setdefault("retrimiteri", [])

        def reia(motiv, erori=None):
            # O singură retrimitere pe etapă; la JSON nevalid, doar cu lista erorilor.
            if etapa in retrimise:
                return "neconfirmat", motiv
            retrimise.append(etapa)
            if erori:
                stare["corectie"] = {"sesiune": citit["sesiune"], "erori": erori}
            return "reluare_verificare", motiv

        if citit["citire_esuata"]:
            return reia("Verificatorul a raportat o citire eșuată.")
        if citit["limita"]:
            if corectie:
                stare["corectie"] = corectie
            return "limita", ""
        if not (citit.get("succes") or citit["rezultat"] is not None or citit["structurat"] is not None
                or cod == 0):
            return "neconfirmat", motiv
        harta = chei_schema(list(sablon))
        try:
            doc = raspuns_json(citit)
            erori = erori_raspuns(doc, list(harta.values()), etapa)
        except ValueError as e:
            erori = [str(e)]
        if erori:
            return reia(f"Răspuns JSON nevalid în etapa {etapa}: " + "; ".join(erori[:5]), erori[:40])
        doc = {i: doc[k] for i, k in harta.items()}       # înapoi la ID-urile grilelor
        pachet = Path(stare["pachet"])
        if etapa == 1:
            if (pachet / "propunere.json").exists():
                return "neconfirmat", "Propunerea a devenit vizibilă în etapa de rezolvare din sursă."
            verdicte = {i: {**v, "cheia_din_sursa": doc[i]["cheia_din_sursa"]} for i, v in sablon.items()}
        else:
            verdicte = {}
            for i, v in sablon.items():
                r = doc[i]
                verdicte[i] = {**v, "cheia_din_sursa": fixe[i], "verdict": r["verdict"],
                               "motiv": r["motiv"].strip(), "pagina": r["pagina"]}
                if r["verdict"] == "corectura":
                    verdicte[i]["variante_corectate"] = r["variante_corectate"]
        scrie(pachet / VERDICTE, json.dumps(verdicte, ensure_ascii=False, indent=2) + "\n")
        try:
            verdicte = citeste_verdicte(pachet, sablon, fixe)
        except (OSError, ValueError, KeyError) as e:
            return "neconfirmat", f"Verdictele nu pot fi confirmate: {e}"
        if etapa == 1:
            stare["chei_fixate"] = {i: v["cheia_din_sursa"] for i, v in verdicte.items()}
            return "chei_fixate", ""
        citit["rezultat"] = "verificare"          # rezultat.md îl compune publica(), după promovare
        return "produs", ""

    def promoveaza(self, s, stare):
        """Aplică automat doar grilele sigure; restul rămân nesigure, pentru arbitraj."""
        pachet = Path(stare["pachet"])
        verdicte = json.loads((pachet / VERDICTE).read_text(encoding="utf-8"))
        propuse = json.loads((pachet / "propunere.json").read_text(encoding="utf-8"))["grile"]
        fixe = stare["chei_fixate"]
        sigure, arbitraj = {}, {}
        for i, v in verdicte.items():
            motive = []
            cheie = propuse[i].get("cheie")
            if fixe[i] != cheie:
                motive.append(f"cheia oarbă {fixe[i] or '—'} ≠ cheia propunerii {cheie or '—'}")
            if v["verdict"] != "ok":
                motive.append(f"verdict {v['verdict']}: {v['motiv']}")
            semnale = propuse[i].get("semnale")
            if not isinstance(semnale, list):
                motive.append("propunerea nu are semnalele grilei")
            elif blocante := [x for x in semnale if (x.split(" · ") + [""])[1] not in SEMNALE_INDICII]:
                motive.append("semnale: " + "; ".join(blocante))
            if motive:
                arbitraj[i] = motive
            else:
                sigure[i] = v
        promovate, neconfirmate, eroare = [], [], ""
        if sigure:
            lot = pachet / "promovare.json"
            scrie(lot, json.dumps(sigure, ensure_ascii=False, indent=2) + "\n")
            try:
                # Sarcina 120: `-u`, ca rândurile „OK” deja scrise să ajungă în `e.stdout` și la un timeout.
                r = subprocess.run([sys.executable, "-u", str(s.dosar / "Sistem/pachet_verificare.py"), "aplica",
                                    "--dosar", str(s.dosar), str(lot), f"--de={VERIFICATORI[stare['lucrator']]}"],
                                   cwd=s.dosar, text=True, capture_output=True, timeout=1800)
                iesire, eroare = r.stdout, r.stderr.strip()
            except (OSError, subprocess.SubprocessError) as e:
                # Sarcina 67 (defectul 3): ce a apucat să confirme înainte de timeout rămâne promovat.
                iesire = getattr(e, "stdout", None) or ""
                eroare = (f"a depășit {e.timeout:g} s" if isinstance(e, subprocess.TimeoutExpired) else str(e))
                if isinstance(iesire, bytes):
                    iesire = iesire.decode("utf-8", "replace")
            for i in sigure:
                ok = re.search(rf"^OK {re.escape(i)}: ", iesire, re.M)
                refuz = re.search(rf"^REFUZAT {re.escape(i)}: (.*)$", iesire, re.M)
                if ok:
                    promovate.append(i)
                else:
                    arbitraj[i] = [f"aplicarea a refuzat: {refuz[1]}" if refuz else
                                   f"aplicarea nu a confirmat grila ({eroare or 'fără mesaj'})"]
                    if not refuz:
                        neconfirmate.append(i)
        de_sondat = [i for i in promovate
                     if any((x.split(" · ") + [""])[1] == "OCR" for x in propuse[i].get("semnale") or ())]
        rezultat = {"promovate": promovate, "arbitraj": arbitraj, "de_sondat": de_sondat}
        if self.baza_atelier:
            rezultat["observatii_verificator"] = sum(
                fixe[i] != propuse[i].get("cheie") or v["verdict"] != "ok" for i, v in verdicte.items())
        if neconfirmate:
            # Aplicarea s-a oprit (timeout, eroare) înainte să spună ce a făcut cu aceste grile: pot fi scrise.
            rezultat["eroare"] = " ".join((eroare or "fără mesaj").split())[-300:]
            rezultat["neconfirmata"] = (
                f"aplicarea automată nu s-a încheiat ({rezultat['eroare']}); grilele "
                + ", ".join(f"`{i}`" for i in neconfirmate) + " pot fi intrate în bancă sau nu. Controlează-le "
                f"în registru și `{pachet / 'promovare.json'}` înainte de o nouă aplicare.")
        return rezultat

    def text_verificare(self, s, stare):
        pachet = Path(stare["pachet"])
        p = stare["promovare"]
        total = len(stare["sablon_verdicte"])
        randuri = [f"# Verificare {s.profil} — {VERIFICATORI[stare['lucrator']]}", "",
                   f"{total} grile: {len(p['promovate'])} promovate automat, {len(p['arbitraj'])} de arbitrat.", ""]
        if p.get("neconfirmata"):
            randuri += [f"**Atenție:** {p['neconfirmata']}", ""]
        randuri += ["## Promovate automat", "", *([f"- `{i}`" for i in p["promovate"]] or ["- niciuna"])]
        if p.get("de_sondat"):
            randuri += ["", "## De sondat pe scan (promovate cu semnal OCR)", "", *[f"- `{i}`" for i in p["de_sondat"]]]
        randuri += ["", "## De arbitrat", "",
                    *([f"- `{i}` — " + "; ".join(m) for i, m in p["arbitraj"].items()] or ["- niciuna"])]
        randuri += ["", f"Verdictele: `{pachet / VERDICTE}`. Propunerea: `{pachet / 'propunere.json'}`."]
        return "\n".join(randuri)

    def stare(self):
        """Rescrie Stare.md și, din aceleași date, Coada/stare/tablou.json (pentru panoul de control)."""
        with lacat(self.stari / "stare.lock"):
            self._tablou = {"actualizat": ora_locala().isoformat(timespec="seconds")}
            cale = self.echipa / "Stare.md"
            tablou = self.stari / "tablou.json"
            pueue = self.citeste_pueue()
            self.nota_stare = None
            self.pueue_refuzat = acces_pueue_refuzat(pueue[3])
            varsta = self.vechime_tablou() if self.pueue_refuzat else None
            if varsta is not None:
                varsta = max(0, round(varsta))
                self.nota_stare = f"Acces refuzat la socketul Pueue. Tablou salvat acum {varsta} s."
            scrie(cale, self.rezumat(pueue))
            if self.baza_atelier:
                self.baza_atelier.tablou(self._tablou)
            if not self.nota_stare or self.baza_atelier:
                scrie(tablou, json.dumps(self._tablou, ensure_ascii=False, indent=2) + "\n")
        return cale

    def tablou(self, cheie, valoare):
        """O parte din tablou.json, cât se rescrie Stare.md (în afara lui `stare()`, nu se păstrează)."""
        if isinstance(getattr(self, "_tablou", None), dict):
            self._tablou[cheie] = valoare

    def rezumat_predari(self):
        etichete = {"blocat": "blocată", "revizie_contestata": "contestată",
                    "gata_de_decizie": "gata pentru decizia lui Andrei", "in_lucru": "în lucru",
                    "asteapta_verificari": "așteaptă verdicte", "asteapta": "în așteptare",
                    "la_andrei": "ajunsă la Andrei",
                    "depasita": "depășită"}
        try:
            rezultat = comanda(sys.executable, "-B", str(SCRIPT.with_name("predare.py")),
                               "--dosar", str(self.radacina), "lista", check=True)
            predari = json.loads(rezultat.stdout)
            ordine = sorted(predari, key=lambda x: list(etichete).index(x["stare"]))
            randuri = []
            for fisa in ordine[:3]:
                stare = etichete[fisa["stare"]]
                subiect = " ".join(fisa["subiect"].split())
                la = f" · la {fisa['la']}" if fisa["la"] and fisa["la"] != "andrei" and fisa["stare"] != "depasita" else ""
                legatura = fisa.get("legatura")
                sarcina = (f" · sarcina {legatura['sarcina']}, revizia {legatura['revizie_material']}"
                           if legatura else "")
                progres = (f" · {fisa['verificari_primite']}/{fisa['verificari_necesare']}"
                           if "verificari_primite" in fisa else "")
                randuri.append(f"  - `{fisa['id']}` {subiect}{sarcina}{progres} · {stare}{la}.")
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
            return [f"- Predări ({ora_sursa()}) — situație indisponibilă."], []
        if not ordine:
            return [f"- Predări ({ora_sursa()}) — nicio fișă."], []
        if len(ordine) > 3:
            randuri.append(f"  - Alte fișe — {len(ordine) - 3}.")
        numar = len(ordine)
        substantiv = "fișă" if numar == 1 else "fișe"
        return [f"- Predări ({ora_sursa()}) — {numar} {substantiv}.", *randuri], ordine

    def stari_sarcini(self):
        if self.baza_atelier:
            return self.baza_atelier.stari()
        rezultat = {}
        if self.stari.is_dir():
            for d in self.stari.iterdir():
                if (d / "stare.json").is_file() and NUMAR.fullmatch(d.name):
                    rezultat[d.name] = self.citeste_stare(d.name)
        return rezultat

    def eticheta(self, nr):
        if self.baza_atelier:
            rand = self.baza_atelier.sarcina(nr)
            return Path(rand["fisier"]).stem if rand and not rand["eroare_antet"] else nr
        fisiere = list(self.coada.glob(f"{nr}-*.md"))
        return fisiere[0].stem if len(fisiere) == 1 else nr

    def coada_blocata(self, date):
        """Sarcina 68 (defectele 4 și 7): de ce stă pe loc o coadă pornită ([] dacă merge), din starea Pueue."""
        grupuri = date.get("groups") or {}
        motive = []
        benzi = [g for g in (BANDA_DATE, *GRUPURI_BANDA_LUCRU) if g in grupuri]
        pe_pauza = [g for g in benzi if grupuri[g].get("status") == "Paused"]
        if pe_pauza:
            motive.append("toate benzile sunt pe pauză" if len(pe_pauza) == len(benzi) else
                          "benzile " + ", ".join(pe_pauza) + " sunt pe pauză")
        veghe_pornita = grupuri.get("veghe", {}).get("status") != "Paused"
        vie = any("Running" in j["status"] or ("Queued" in j["status"] and veghe_pornita)
                  for j in (date.get("tasks") or {}).values() if j.get("label") == "veghe")
        if not vie and not self.veghe_serviciu_activa():
            motive.append("veghea, care ia sarcinile noi și pe cele ieșite din limită, nu rulează")
        return motive

    def motiv_repaus(self, date):
        """(motiv, acțiune, buton), numai dacă nicio sarcină nu rulează și niciuna nu poate porni."""
        if intepenite := self.lucrari_intepenite(date):
            nr, motiv = intepenite[0]
            return f"`{self.eticheta(nr)}` {motiv}", "Vezi detaliile din panou.", None
        if (self.echipa / "PAUZA").is_file() or not (self.stari / "automat").is_file():
            return None
        jobs = (date.get("tasks") or {}).values()
        grupuri = date.get("groups") or {}
        if any("Running" in j["status"] and j.get("label") != "veghe" for j in jobs):
            return None
        numere = self.numere_coada()
        if any(self.lucru_tinut(nr) for nr in numere):
            return None
        if any("Queued" in j["status"] and j.get("label") != "veghe"
               and grupuri.get(j.get("group", "default"), {}).get("status") != "Paused"
               and (self.baza_atelier or not self.job_fara_rost(j.get("label"))) for j in jobs):
            return None
        blocaje = self.coada_blocata(date)
        if blocaje:
            return " / ".join(blocaje), "Repornirea cozii poate debloca lucrul.", "porneste"
        stari = self.stari_sarcini()
        plan, gata = self.gata_de_pornire()
        candidate = [nr for nr in plan if all(gata.get(dep) == "publicat" for dep in self.sarcina(nr).depinde)]
        if candidate:
            pazite = [nr for nr in candidate if self.scrie_acum(nr) or (
                self.sarcina(nr).construieste and stari.get(nr, {}).get("faza") == "produs")]
            if len(pazite) == len(candidate):
                tyto = tyto_deschis()
                if tyto is None:
                    return motiv_tyto(tyto), "Verifică accesul veghei la lista de procese.", None
                if tyto:
                    return "Scrierile sau instalările așteaptă", "Închide Tyto, Tyto nou și Cognito.", None
            etichete = {self.eticheta(nr) for nr in candidate}
            tinute = {(j.get("label") or "").removesuffix(SUFIX_SCRIERE) for j in jobs
                       if any(fel in j["status"] for fel in ("Stashed", "Paused", "Locked"))}
            if etichete <= tinute:
                return ("Sarcinile gata de lucru sunt puse deoparte sau ținute în coadă",
                        "Verifică sarcinile în așteptare din panou.", None)
            return None
        probleme = self.probleme_coada(stari)
        if probleme:
            return f"Fișierul sarcinii {probleme[0][0]} împiedică pornirea", "Vezi detaliile din panou.", None
        for nr in numere:
            st = stari.get(nr, {})
            fel = self.fel_oprita(st)
            if fel:
                return f"Sarcina {nr} așteaptă o decizie", "Vezi «Deciziile cozii» în panou.", None
        ramase = [nr for nr in numere if stari.get(nr, {}).get("faza") != "publicat"]
        agenti = {stari.get(nr, {}).get("lucrator") or self.sarcina(nr).lucrator for nr in ramase}
        limite = [(agent, pana) for agent, pana in sorted(self.limite().items())
                  if agent in agenti and isinstance(pana, dict) and pana.get("reluare", 0) > time.time()]
        if limite:
            agent, pana = limite[0]
            return f"{agent} își reface cota la {ora_scurta(pana['reluare'])}", (
                "Poți porni între timp o lucrare independentă din ciorne."), None
        if ramase:
            return "Sarcinile rămase își așteaptă dependențele", "Vezi blocajele din panou.", None
        return "Nu mai sunt sarcini de pornit", "Poți porni o ciornă sau adăuga o sarcină.", None

    def urmareste_repausul(self, date, acum=None):
        """Păstrează momentul și motivul între trecerile veghei și actualizările panoului."""
        acum = time.time() if acum is None else acum
        with lacat(self.stari / "repaus.lock"):
            motiv = self.motiv_repaus(date)
            vechi = self.citeste_coordonare("repaus")
            if motiv is None:
                if vechi:
                    self.salveaza_coordonare("repaus", {})
                return None
            inceput = vechi.get("inceput", acum)
            repro = {"inceput": inceput, "motiv": list(motiv)}
            mesaj, actiune, buton = motiv
            anunt = {"motiv": mesaj, "actiune": actiune, "buton": buton} if acum - inceput >= REPAUS_COADA else None
            if repro != vechi:
                self.salveaza_coordonare("repaus", repro)
            return anunt

    def agent_liber(self, agent, stari):
        """Agentul nu lucrează (nicio sarcină în lucru, lacătul lui liber) și nu e la limită."""
        if any(st.get("lucrator") == agent and st.get("faza") == "in_lucru" for st in stari.values()):
            return False
        return not self.agent_ocupat(agent) and not self.la_limita(agent)

    @staticmethod
    def cota_peste_prag(c, praguri, acum):
        """Textul cotei („5 h: 80% · săpt.: 60%”) dacă ferestrele cunoscute sunt toate peste prag; altfel None.
        Agentul fără fereastră de 5 ore se judecă după cea săptămânală; fără nicio fereastră, None."""
        if not isinstance(c, dict) or c.get("lipsa"):
            return None
        parti = []
        for cheie, nume in FERESTRE:
            f = c.get(cheie)
            if not isinstance(f, dict) or not isinstance(f.get("ramas"), (int, float)):
                continue
            ramas = 100.0 if f.get("reset") and f["reset"] <= acum else f["ramas"]
            if ramas < praguri[cheie]:
                return None
            parti.append(f"{nume}: {ramas:.0f}%")
        return " · ".join(parti) or None

    def urmareste_agentii_liberi(self, acum=None):
        """Sarcina 153: agenții liberi de cel puțin `minute` minute, cu cota peste prag în ambele ferestre.
        Perioada se termină când agentul primește de lucru. Modelul local nu apare în listă.
        [{agent, nume, de_la, cota}]."""
        if not self.stari.is_dir():
            return []
        acum = time.time() if acum is None else acum
        praguri = self.praguri_liber()
        rezultat = []
        with lacat(self.stari / "liberi.lock"):
            vechi = self.citeste_coordonare("liberi")
            stari = self.stari_sarcini()
            nou, cote = {}, None
            for agent, nume in AGENTI:
                if agent == "ollama" or not self.agent_liber(agent, stari):
                    continue
                v = vechi.get(agent) if isinstance(vechi.get(agent), dict) else {}
                de_la = v.get("de_la") if isinstance(v.get("de_la"), (int, float)) else acum
                nou[agent] = {"de_la": de_la}
                if acum - de_la < praguri["minute"] * 60:
                    continue
                if cote is None:
                    cote = self.date_agenti().get("cote") or {}
                text = self.cota_peste_prag(cote.get(agent), praguri, acum)
                if not text:
                    continue
                rezultat.append({"agent": agent, "nume": nume, "de_la": de_la, "cota": text})
            if nou != vechi:
                self.salveaza_coordonare("liberi", nou)
        return rezultat

    def verifica_antet(self, s, *, verifica_git=True):
        """Validări înainte de coadă. Întoarce avertismentele care permit pornirea."""
        antet = None
        if verifica_git:
            definitie = self.baza_atelier.sarcina(s.nr) if self.baza_atelier and s.fisier.parent == self.coada else None
            antet = atelier_db.obiect(definitie["antet"], {}) if definitie else self.antet_sarcina(s.fisier)
        if antet and "Dosar" in antet:
            if not s.dosar.is_dir():
                raise ValueError(f"Dosarul sarcinii lipsește: {s.dosar}")
            r = comanda("git", "-C", str(s.dosar), "rev-parse", "--show-toplevel", timeout=10)
            if r.returncode or not r.stdout.strip():
                raise ValueError(f"Lucrarea cere un dosar într-un depozit Git: {s.dosar}")
        if s.tip != "productie":
            return []
        inceput, sfarsit = map(int, s.pagini.split("-"))
        if inceput > sfarsit:
            raise ValueError(f"paginile {s.pagini} nu cad într-un capitol al sursei {s.sursa}")
        baza = s.dosar / "Sistem/cognito.db"
        if not baza.is_file():
            return []
        try:
            with closing(sqlite3.connect(baza.resolve().as_uri() + "?mode=ro", uri=True)) as db:
                capitole = db.execute(
                    "SELECT id, titlu FROM sectiuni WHERE sursa = ? AND parinte IS NULL "
                    "AND pagina_de <= ? AND pagina_la >= ?", (s.sursa, inceput, sfarsit)).fetchall()
                if not capitole:
                    raise ValueError(f"paginile {s.pagini} nu cad într-un capitol al sursei {s.sursa}")
                profil = db.execute(
                    "WITH RECURSIVE ascendent(id, parinte, titlu) AS ("
                    "SELECT s.id, s.parinte, s.titlu FROM profiluri p JOIN profil_continut pc ON pc.profil = p.id "
                    "JOIN sectiuni s ON s.id = pc.sectiune WHERE p.id = ? UNION "
                    "SELECT s.id, s.parinte, s.titlu FROM sectiuni s JOIN ascendent a ON s.id = a.parinte) "
                    "SELECT id, titlu FROM ascendent WHERE parinte IS NULL ORDER BY id", (s.profil,)).fetchall()
                if gresite := [titlu for id_, titlu in profil if id_ not in dict(capitole)]:
                    raise ValueError("profilul e al capitolului " + ", ".join(gresite))
                forme_cerute = self.forme_id_grile(self.note_sarcina(s), r"NN|[0-9]+")
                if not forme_cerute:
                    return []
                ids = db.execute(
                    "SELECT i.id FROM itemi i JOIN cerinte c ON i.familie = c.id "
                    "JOIN sectiuni s ON c.sectiune = s.id WHERE s.sursa = ? AND i.tip = 'grila'", (s.sursa,))
                existente = set().union(*(self.forme_id_grile(id_, r"[0-9]+") for id_, in ids))
        except sqlite3.Error as e:
            raise ValueError(f"Registrul nu a putut fi citit pentru verificarea antetului: {e}") from e
        if existente and forme_cerute - existente:
            return [f"Forma ID cerută ({', '.join(sorted(forme_cerute))}) diferă de forma grilelor existente "
                    f"la sursa {s.sursa} ({', '.join(sorted(existente))})."]
        return []

    @staticmethod
    def forme_id_grile(text, numar):
        return {forma.lower() + "NN" for forma in re.findall(
            rf"(-g|-grila-)(?:{numar})(?![a-z0-9])", text, re.I)}

    def asteapta_productia(self, s, stari=None):
        """Lotul Apis își numerotează intrările pe copie după publicarea producției aceleiași materii."""
        if "registru_apis.json" not in s.date_separate:
            return None
        antet = self.antet_sarcina(s.fisier)
        text = self.note_sarcina(s)
        materie = re.search(r'apis\.py lot ["„]([^"”]+)["”]', text)
        materie = materie[1] if materie else ""
        referinta = f"{s.fisier.stem} {text}"

        def compact(text):
            return "".join(c for c in unicodedata.normalize("NFKD", text.casefold()) if c.isalnum())

        dependente, de_parcurs = set(), list(s.depinde)
        while de_parcurs:
            nr = de_parcurs.pop()
            if nr in dependente:
                continue
            dependente.add(nr)
            try:
                de_parcurs.extend(self.sarcina(nr).depinde)
            except ValueError:
                pass
        for nr, st in (self.stari_sarcini() if stari is None else stari).items():
            if nr in dependente or st.get("faza") not in ("in_lucru", "produs"):
                continue
            try:
                productie = self.sarcina(nr)
            except ValueError:
                continue
            if productie.tip != "productie" or productie.dosar.resolve() != s.dosar.resolve():
                continue
            pachet = st.get("pachet")
            materie_produsa = ""
            for nume in (CAPITOL, "parte-structura.json"):
                try:
                    if pachet:
                        materie_produsa = obiect((Path(pachet) / nume).read_text(encoding="utf-8")).get("materie") or ""
                except (OSError, UnicodeError):
                    continue
                if materie_produsa:
                    break
            sursa = antet.get("Sursa")
            aceeasi_sursa = sursa == productie.sursa if sursa else compact(productie.sursa) in compact(referinta)
            if (aceeasi_sursa or materie and compact(materie) == compact(materie_produsa)
                    or materie and compact(materie) in compact(self.note_sarcina(productie))):
                return f"lotul Apis așteaptă producția {nr} pe aceeași materie, până la publicare"
        return None

    def lucrari_intepenite(self, date, stari=None):
        if date is None:
            return []
        stari = self.stari_sarcini() if stari is None else stari
        acum = time.time()
        rezultat = {}
        for j in (date.get("tasks") or {}).values():
            if "Running" not in j["status"]:
                continue
            eticheta = j.get("label") or ""
            nr = eticheta.partition("-")[0]
            st = stari.get(nr, {})
            if st.get("faza") != "in_lucru" or not st.get("inceput"):
                continue
            minute = (acum - st["inceput"]) / 60
            estimat, maxim = st.get("estimare_minute"), st.get("timp_maxim")
            if maxim is None:
                try:
                    sarcina = self.sarcina(nr)
                except ValueError:
                    continue
                profil = self.profil_estimare(sarcina, st)
                rulari = self.istoric_durate()
                maxim = self.timp_maxim(sarcina, profil, rulari, st["inceput"])
                durata = estimari.estimeaza(rulari, profil, st["inceput"])["minute"]
                estimat = estimari.durata_estimarii(durata)
            if minute > maxim or estimat is not None and minute > 2 * estimat:
                durata = f"estimat {estimat:g} min" if estimat is not None else f"limită {maxim:g} min"
                rezultat[nr] = f"lucrează de {int(minute)} min, {durata}; oprește-o sau așteaptă"
        return list(rezultat.items())

    def probleme_coada(self, stari):
        """Sarcina 68 (defectul 9): fișierele din Coada/ care nu pornesc niciodată, fără ca cineva să afle:
        antet greșit, dependență care nu există sau dependență circulară. [(nr, text)]."""
        numere = list(dict.fromkeys(self.numere_coada()))
        publicate = {nr for nr, st in stari.items() if st.get("faza") == "publicat"}
        sarcini, probleme = {}, []
        for nr in numere:
            if nr in publicate:
                continue
            try:
                s = self.sarcina(nr)
                self.verifica_antet(s)
                sarcini[nr] = s
            except ValueError as e:
                probleme.append((nr, f"fișierul ei din `Echipa/Coada/` nu se poate citi: {str(e).rstrip('.')}"))

        def ajunge(nr, tinta, vazute):
            """Din `nr`, pe „Depinde de”, se ajunge la `tinta`."""
            for dep in sarcini[nr].depinde if nr in sarcini else ():
                if dep == tinta:
                    return True
                if dep not in vazute:
                    vazute.add(dep)
                    if ajunge(dep, tinta, vazute):
                        return True
            return False
        for nr, s in sarcini.items():
            lipsa = [d for d in s.depinde if d not in numere and d not in publicate]
            if lipsa:
                probleme.append((nr, f"depinde de sarcina {', '.join(lipsa)}, care nu există în `Echipa/Coada/`"))
            elif ajunge(nr, nr, set()):
                probleme.append((nr, "are o dependență circulară („Depinde de” se întoarce la ea)"))
        return sorted(probleme, key=lambda x: cheie_nr(x[0]))

    def de_decis(self, pueue=None, predari=()):
        """Punctele de control ale cozii și instrucțiunile trimise lui Andrei."""
        decizii = []                          # pentru tablou.json: {fel, sarcina, text}

        def punct(fel, nr, text, **extra):
            decizii.append({"fel": fel, "sarcina": nr, "titlu": self.titlu(nr) if nr else None,
                            "text": text.removeprefix("- "), **extra})
        for fisa in predari:
            if fisa["la"] == "andrei" and fisa["stare"] != "depasita":
                subiect = " ".join(fisa["subiect"].split())
                nr = (fisa.get("legatura") or {}).get("sarcina")
                punct("predare", nr, f"„{subiect}” · fișa `{fisa['id']}`. {fisa['urmatorul_pas']}",
                      predare=fisa["id"], subiect=subiect)
        importuri = self.importuri_pendinte()
        if importuri:
            cale = self.stari / "import_recuperare.json"
            try:
                detalii = obiect_sigur(cale.read_text(encoding="utf-8"))
            except OSError:
                detalii = {}
            motiv, actiune = detalii.get("motiv"), detalii.get("actiune")
            if detalii.get("importuri") == importuri and isinstance(motiv, str) and isinstance(actiune, str):
                punct("import_pendinte", None, f"- **{motiv.rstrip('.')}.** {actiune} "
                      "Lucrările care scriu în date așteaptă. Jurnalul importului: `Sistem/.copii/` "
                      f"({', '.join(importuri)}).", aplicatii_deschise=motiv == motiv_tyto(True))
            else:
                punct("import_pendinte", None, "- **Import de date în curs sau întrerupt.** "
                      "Ține Tyto, Tyto nou și Cognito închise până când dispare acest mesaj. Veghea recuperează importul.")
        pauza = self.echipa / "PAUZA"
        if pauza.is_file():
            text = pauza.read_text(encoding="utf-8", errors="replace")
            if text.startswith("Oprită de dirijor"):
                copie = re.search(r"Ultima copie bună: (.*?)\.\n", text)
                punct("date", None, "- **Datele au picat verificarea; coada e oprită.** "
                      + (f"Ultima copie bună: {copie[1]}. " if copie else "")
                      + "Restaurarea o decizi tu; detalii în `Echipa/PAUZA`.")
        jurnal = self.stare_jurnal().get("esuat") if self.stari.is_dir() else None
        if isinstance(jurnal, dict):
            punct("jurnal", None, f"- **Rotirea jurnalului s-a oprit, fără commit** ({jurnal.get('la', '?')}): "
                  f"{jurnal.get('motiv', '?')} După control, „Arhivează jurnalul acum” "
                  "din panou sau `COGNITO_ROOT=$HOME/Desktop/Medicina/Cognito python3 $HOME/Desktop/Medicina/Atelier/Echipa/dirijor.py roteste-jurnalul` o reia (`--proba` arată doar ce ar "
                  "muta).")
        vechi = self.jurnale_vechi_neprivite() if self.stari.is_dir() else []
        if vechi:
            punct("jurnal_vechi", None, "- **Cineva a scris într-un jurnal vechi, scos la rotire** ("
                  + ", ".join(f"`{x}`" for x in vechi) + "), iar veghea nu l-a pus încă înapoi. "
                  "`COGNITO_ROOT=$HOME/Desktop/Medicina/Cognito python3 $HOME/Desktop/Medicina/Atelier/Echipa/dirijor.py roteste-jurnalul` îl pune înapoi în Jurnal.md.")
        pornita = (self.stari / "automat").exists() and not pauza.is_file()
        motive = self.coada_blocata(pueue) if pornita and pueue is not None else []
        repaus = self.urmareste_repausul(pueue) if pueue is not None and self.stari.is_dir() else None
        if repaus:
            punct("repaus", None, f"- **Coada așteaptă:** {repaus['motiv']}. {repaus['actiune']}", **repaus)
        elif motive:
            punct("coada_blocata", None, "- **Coada e pornită, dar stă pe loc:** " + "; ".join(motive)
                  + ". Din panou: „Repornește coada” (`COGNITO_ROOT=$HOME/Desktop/Medicina/Cognito python3 $HOME/Desktop/Medicina/Atelier/Echipa/dirijor.py porneste`).")
        if not getattr(self, "pueue_refuzat", False):
            for liber in self.urmareste_agentii_liberi():
                punct("agent_liber", None, f"- **{liber['nume']} e liber de la {ora_scurta(liber['de_la'])}, cu cotă "
                      f"multă** ({liber['cota']}). Octopus alege dacă îi dă ceva din `Echipa/De_facut.md`. "
                      "(regula „Agentul liber”)", **liber)
        acum = time.time()
        limite = self.limite()
        for agent, _ in AGENTI:
            for model, pana in sorted(self.limite_modele(agent, limite, acum).items()):
                punct("limita_model", None, f"- {text_limita(agent, model, pana, acum)}.",
                      agent=agent, model=model, pana_la=pana)
        stari = self.stari_sarcini()
        for nr, st in stari.items():
            if st.get("stare_stricata"):
                punct("stare_stricata", nr, f"- `{self.eticheta(nr)}` așteaptă verificarea stării salvate. "
                      f"{st['stare_stricata']} Refă starea înainte de reluare.")
        for nr, motiv in self.lucrari_intepenite(pueue, stari):
            punct("intepenita", nr, f"- `{self.eticheta(nr)}` {motiv}.")
        for nr, problema in self.probleme_coada(stari):
            if self.fel_oprita(stari.get(nr, {})):
                continue
            punct("antet", nr, f"- `{self.eticheta(nr)}` nu pornește: {problema}. Până o corectezi (sau o "
                  f"închizi cu `inchide {nr} --motiv \"…\"`), nu pornesc nici sarcinile care depind de ea.")
        candidati = self.sarcini_de_atribuit()
        if candidati:
            try:
                sfaturi = self.sfaturi_atribuire(getattr(self, "_tablou", {}), candidati)
            except (OSError, ValueError) as e:
                sfaturi = {}
                print(f"Dirijor: propunerea de agent este indisponibilă: {e}", file=sys.stderr)
            for s in candidati:
                fisa = sfaturi.get(s.fisier.stem) or {
                    "propus": None, "eligibili": [], "intervale": {}, "motiv": "Propunerea este indisponibilă."}
                marimi = ("minute", "sesiune", "saptamana")
                intervale = []
                for agent, valori in fisa["intervale"].items():
                    valori_text = []
                    for cheie in marimi:
                        masura, unitate = estimari.MARIMI[cheie]
                        limite = valori.get(cheie)
                        text = f"{limite[0]:g}–{limite[1]:g} {unitate}" if limite else "estimare indisponibilă"
                        valori_text.append(f"{masura} {text}")
                    intervale.append(f"{impartire.nume(agent)}: " + ", ".join(valori_text) + ".")
                titlu = self.titlu_curat(impartire.antet(s.fisier).get("titlu", "").removeprefix("# "))
                punct("atribuire", s.nr, f"- `{s.fisier.stem}` așteaptă alegerea agentului. "
                      + " ".join([fisa["motiv"], *intervale]), titlu=titlu or s.fisier.stem,
                      eticheta=s.fisier.stem, **fisa)
        scriu, instalari = [], []
        if pornita:
            # Sarcina 68 (defectul 9): scrierile în Sistem/ gata de pornire, ținute de Tyto deschis (ca în
            # `planifica`). Doar cele cu dependențele publicate: pe celelalte le țin întâi dependențele.
            # Instalarea aplicațiilor are punctul ei, mai jos.
            plan, gata = self.gata_de_pornire()
            scriu = [nr for nr in plan if not importuri and self.scrie_acum(nr)
                     and not self.asteapta_construirea(stari.get(nr, {}))
                     and all(gata.get(dep) == "publicat" for dep in self.sarcina(nr).depinde)]
            # Sarcina 120: și instalarea reluată (fază „produs”, fără `asteapta`), ținută de `planifica`.
            instalari = [nr for nr in plan if nr not in scriu and self.sarcina(nr).construieste
                         and stari.get(nr, {}).get("faza") == "produs"
                         and not self.asteapta_construirea(stari.get(nr, {}))]
        constructii = [nr for nr, st in stari.items() if self.asteapta_construirea(st)]
        tyto = tyto_deschis() if scriu or instalari or constructii else False
        if tyto is None:
            punct("tyto_neverificat", None, f"- **{motiv_tyto(tyto)}.** Scrierile și instalările așteaptă.",
                  motiv=motiv_tyto(tyto))
        if tyto:
            for nr in scriu:
                punct("tyto_scrie", nr, f"- **Închide Tyto, Tyto nou și Cognito:** „{self.titlu(nr)}” scrie în date "
                      "și așteaptă să le închizi; după ea pornesc și sarcinile care depind de ea.")
            for nr in instalari:
                punct("inchide_tyto", nr, f"- **Închide Tyto, Tyto nou și Cognito:** după „{self.titlu(nr)}” se "
                      "instalează aplicația din nou. Restul cozii merge mai departe.")
        for nr, st in sorted(stari.items(), key=lambda x: cheie_nr(x[0])):
            if tyto and self.asteapta_construirea(st):
                aplicatii = " și ".join(APLICATII[a][0] for a in CONSTRUIRI.get(
                    self.campuri_construire(nr), ()) if a not in st["construire"].get("gata", []))
                punct("inchide_tyto", nr, f"- **Închide Tyto, Tyto nou și Cognito** (de la {ora_scurta(st['construire']['asteapta'])}"
                      f"): după „{self.titlu(nr)}” se instalează {aplicatii or 'aplicația'} din nou. "
                      "Restul cozii merge mai departe.")
        for nr, c in self.citeste_coordonare("copii").items():
            cale = c.get("cale", "")
            try:
                cale = str(Path(cale).resolve().relative_to(self.radacina.resolve()))
            except ValueError:
                pass
            ce = (f"Copia de lucru a lui `{self.eticheta(nr)}` (`{cale}`)" if c.get("cale") else
                  f"Ramura `{c.get('ramura', '?')}` a lui `{self.eticheta(nr)}` (fără copie de lucru)")
            punct("copie_de_lucru", nr, f"- {ce} n-a fost ștearsă: "
                  f"{c.get('motiv', '?')}. O aduci pe `main` sau o arunci; până atunci rămâne.")
        for nr, st in sorted(stari.items(), key=lambda x: cheie_nr(x[0])):
            fel = self.fel_oprita(st)
            if fel is None:
                continue
            motiv = " ".join(str(st.get("motiv", "")).split()).rstrip(".")
            motiv = motiv if len(motiv) <= 160 else motiv[:160].rsplit(" ", 1)[0] + "…"
            if fel == "aproba":
                punct(fel, nr, f"- `{self.eticheta(nr)}` așteaptă aprobarea: {st['motiv']}", motiv=st["motiv"],
                      fel_aprobare=st["prag_pilot"].get("fel"))
            elif fel == "publicare_imposibila":
                motiv = self.publicare_imposibila(st)
                punct(fel, nr, f"- `{self.eticheta(nr)}`: publicarea copiei este imposibilă. {motiv} "
                      f"Din panou: „Fără commit” (`reia {nr} --fara-commit`) sau „Închide…”.",
                      motiv=motiv, fel_salvare="copie")
            elif fel == "publicare_git":
                punct(fel, nr, f"- `{self.eticheta(nr)}`: {st['motiv']}")
            elif fel == "commit":
                e = st["commit"]["esuat"]
                fisiere = e.get("fisiere") or []
                jurnal = self.jurnal_in_depozit(e["depozit"])
                fel_salvare = ("raport" if jurnal and fisiere == [jurnal] else
                               "copie" if st.get("copie") else "dosar" if e.get("codex") else "aplicatie")
                punct("commit", nr, f"- `{self.eticheta(nr)}` e gata, dar commitul în `{e['depozit']}` "
                      f"nu s-a făcut: {e['motiv']}"
                      + (" Fișiere în joc: " + ", ".join(f"`{f}`" for f in fisiere[:8])
                         + ("…" if len(fisiere) > 8 else "") + "." if fisiere else "")
                      + f" Din panou: „Reia commitul” (după ce ai rezolvat; `reia {nr}`), „Commit cu tot” "
                      f"(`reia {nr} --forteaza`) sau „Fără commit” (`reia {nr} --fara-commit`).",
                      fel_salvare=fel_salvare, fisiere=fisiere, motiv=e["motiv"])
            elif fel == "construire":
                # Motivul are ultimele rânduri ale scriptului: nu se scurtează la 160 de caractere.
                motiv = " ".join(str(st.get("motiv", "")).split()).rstrip(".")[:900]
                punct("construire", nr, f"- `{self.eticheta(nr)}`: {motiv}. Se reia doar construirea cu "
                      f"`COGNITO_ROOT=$HOME/Desktop/Medicina/Cognito python3 $HOME/Desktop/Medicina/Atelier/Echipa/dirijor.py reia {nr}`.")
            elif fel == "pornire":
                # Sarcina 69: aplicația e instalată, dar proba ei de pornire a picat; ce a văzut, întreg.
                vazut = "; ".join(f"{c.get('motiv', '?')} (jurnalul probei: `{c.get('log', '?')}`)"
                                  for c in st.get("capturi") or [] if not c.get("ok"))
                punct("pornire", nr, f"- `{self.eticheta(nr)}` e gata și instalată, dar proba de pornire a "
                      f"aplicației a picat: {vazut[:900]}. Din panou: „Reia proba” (`reia {nr}`), „Publică "
                      f"totuși” (`reia {nr} --forteaza`) sau „Închide…”.")
            elif fel == "eroare":
                # Sarcina 68 (defectul 5): o eroare de configurare sau a dirijorului, nu a agentului.
                eroare = " ".join(str(st["eroare"].get("text") or motiv).split()).rstrip(".")
                punct("eroare", nr, fara_scrieri=bool(st.get("fara_scrieri")), text=
                      f"- `{self.eticheta(nr)}` s-a oprit dintr-o problemă de configurare, nu din "
                      f"lucrul agentului: {eroare}. "
                      + ("Nu a apucat să schimbe nimic. " if st.get("fara_scrieri") else
                         "Poate avea scrieri: uită-te întâi în jurnal. ")
                      + f"După ce rezolvi: din panou „Reia” (`reia {nr} --forteaza`) sau „Închide…”.")
            elif st.get("moarta"):
                punct(fel, nr, f"- `{self.eticheta(nr)}` {motiv}. După control: `reia {nr}`.",
                      moarta=True, motiv=st["motiv"])
            elif fel == "reia" and (st.get("oprita_de_andrei") or {}).get("de_andrei"):
                punct("reia", nr, f"- `{self.eticheta(nr)}` a fost oprită de Andrei înainte să apuce să lucreze. "
                      f"Se reia cu `COGNITO_ROOT=$HOME/Desktop/Medicina/Cognito python3 $HOME/Desktop/Medicina/Atelier/Echipa/dirijor.py reia {nr}`.", de_andrei=True)
            elif fel == "reia":
                punct("reia", nr, f"- `{self.eticheta(nr)}` a eșuat fără scrieri ({motiv}). "
                      f"Se reia cu `COGNITO_ROOT=$HOME/Desktop/Medicina/Cognito python3 $HOME/Desktop/Medicina/Atelier/Echipa/dirijor.py reia {nr}`.")
            elif isinstance(st.get("doar_citire_picata"), dict):
                # Sarcina 159: fișierele numite întregi (motivul obișnuit se scurtează la 160 de caractere).
                p = st["doar_citire_picata"]
                ce = [x for x in ((("datele: " + ", ".join(f"`{f}`" for f in p.get("date", [])[:8])) if p.get("date")
                                   else ""), (("alte fișiere: " + ", ".join(f"`{f}`" for f in p.get("fisiere", [])[:8]))
                                              if p.get("fisiere") else "")) if x]
                punct("oprita", nr, f"- `{self.eticheta(nr)}` e o lucrare „doar citire”, dar a schimbat "
                      + "; ".join(ce) + ". Nu s-a publicat. După control: `reia " + nr + " --forteaza` (publică fără "
                      f"un nou apel al agentului) sau `inchide {nr} --motiv \"…\"`.")
            elif (st.get("oprita_de_andrei") or {}).get("de_andrei"):
                # Sarcina 160: Andrei a oprit-o din panou sau din MCP cât lucra.
                punct("oprita", nr, f"- `{self.eticheta(nr)}` a fost oprită de Andrei cât lucra și poate avea "
                      f"scrieri. După control: `reia {nr} --forteaza` (continuă de unde a rămas) sau "
                      f"`inchide {nr} --motiv \"…\"`.", de_andrei=True)
            else:
                punct("oprita", nr, f"- `{self.eticheta(nr)}` e oprită și poate avea scrieri: {motiv}"
                      f"{'' if motiv.endswith('…') else '.'} "
                      f"După control: `reia {nr} --forteaza` sau `inchide {nr} --motiv \"…\"`.")
        for d in decizii:
            d["pentru_andrei"] = self.instructiune_andrei(d)
        if not getattr(self, "pueue_refuzat", False):
            self.repartizeaza_deciziile(decizii, acum)
        self.tablou("de_decis", decizii)
        andrei = [d for d in decizii if d.get("pentru_andrei")]
        instructiuni = list(dict.fromkeys(d["pentru_andrei"] for d in andrei))
        self.tablou("de_facut_andrei", instructiuni)
        if not getattr(self, "pueue_refuzat", False):
            self.anunta_decizii(andrei)
        octopus = [f"- {d['text']}" + (f" · Cod pentru trimitere: `{d['id_decizie']}`." if d.get("id_decizie") else "")
                   for d in decizii if d.get("id_decizie") or not d.get("pentru_andrei")]

        def sectiune(titlu, randuri):
            return [f"**{titlu}**", "", *randuri] if randuri else [f"**{titlu}** — Nimic."]

        return [*sectiune("De făcut de Andrei", [f"- {r}" for r in instructiuni]), "",
                *sectiune("De decis de Octopus", octopus)]

    @staticmethod
    def instructiune_andrei(d):
        fel = d["fel"]
        if fel == "inchide_tyto":
            return "Închide Tyto, Tyto nou și Cognito ca să se poată instala aplicația."
        if fel == "tyto_scrie":
            return "Închide Tyto, Tyto nou și Cognito ca să putem actualiza datele."
        if fel == "import_pendinte" and d.get("aplicatii_deschise"):
            return "Ține Tyto, Tyto nou și Cognito închise până terminăm actualizarea datelor."
        if fel == "aproba" and d.get("fel_aprobare") == "calitate":
            return ("Spune în chat dacă vrei să continuăm cu celelalte capitole, deși prea puține explicații "
                    "au trecut verificarea.")
        if fel == "predare":
            return f"Spune în chat ce decizi despre „{d['subiect']}”."
        if fel == "date":
            return "Datele au picat verificarea. Spune în chat dacă vrei să le refacem din ultima salvare."
        return None

    def repartizeaza_deciziile(self, decizii, acum):
        """Ține evidența punctelor cât sunt deschise și folosește ultima activitate a lui Octopus la escaladare."""
        if not self.stari.is_dir():
            return
        with lacat(self.stari / "decizii-panou.lock"):
            vechi = self.citeste_coordonare("decizii_panou")
            ultima = (self.ultima_activitate_octopus() or {}).get("ultima", 0)
            curente = {}
            for d in decizii:
                # O limită de cont se rezolvă la ora deja afișată, fără o decizie.
                if d.get("pentru_andrei") or d["fel"] == "limita_model":
                    continue
                cheie = f"{d['fel']}:{d['sarcina'] or d.get('agent') or ''}"
                punct = vechi.get(cheie) or {"id": secrets.token_hex(6), "de_la": acum}
                curente[cheie] = punct
                d["id_decizie"] = punct["id"]
                if punct.get("mesaj"):
                    d["pentru_andrei"] = punct["mesaj"]
                elif acum - max(punct["de_la"], ultima) >= OCTOPUS_ASTEPTARE:
                    if d["fel"] == "agent_liber":
                        d["pentru_andrei"] = f"Întreabă în chat ce poate face {d['nume']} în continuare."
                    elif d["fel"] != "repaus" or d.get("buton"):
                        despre = (f"lucrarea „{d['titlu']}”" if d["titlu"] and d["titlu"] != d["sarcina"]
                                  else "lucrările în așteptare")
                        d["pentru_andrei"] = f"Cere în chat ajutor cu {despre}."
            if curente != vechi:
                self.salveaza_coordonare("decizii_panou", curente)

    @staticmethod
    def publicare_imposibila(st):
        git = st.get("publicare_git") or {}
        commit = st.get("commit", {}).get("esuat") or {}
        motiv = git.get("motiv") or st.get("motiv", "")
        # Stările scrise înainte de sarcina 362 păstrează doar textul erorii.
        if git and (git.get("imposibil") or "Git nu poate compara " in motiv
                    or "Nu se poate stabili ramura commitului " in motiv):
            return motiv.partition(" După rezolvare:")[0]
        motiv = commit.get("motiv", "")
        if commit.get("imposibil") or "deci nu se mai poate compara cu pornirea" in motiv:
            return motiv
        return None

    @staticmethod
    def fel_oprita(st):
        """Felul deciziei pentru o sarcină oprită („neconfirmat”), sau None dacă nu e oprită. Același pentru
        „De decis” și pentru panou (sarcina 69: panoul judecă pe starea de acum, nu pe tablou.json)."""
        if st.get("faza") != "neconfirmat" or st.get("aprobare_in_asteptare") or st.get("stare_stricata"):
            return None
        if Dirijor.publicare_imposibila(st):
            return "publicare_imposibila"
        if st.get("publicare_git"):
            return "publicare_git"
        if st.get("prag_pilot", {}).get("aproba"):
            return "aproba"
        if st.get("commit", {}).get("esuat"):
            return "commit"
        if st.get("construire", {}).get("esuata"):
            return "construire"
        if st.get("pornire_esuata"):
            return "pornire"
        if st.get("eroare"):
            return "eroare"
        return "reia" if st.get("fara_scrieri") else "oprita"

    def feluri_de_decis(self, nr):
        """Felurile de decizie pe care le așteaptă acum sarcina `nr`, citite din starea ei (pentru panou)."""
        stari = self.stari_sarcini()
        feluri = {self.fel_oprita(stari.get(nr, {}))} - {None}
        if self.asteapta_construirea(stari.get(nr, {})):
            feluri.add("inchide_tyto")
        if nr in self.numere_coada() and any(n == nr for n, _ in self.probleme_coada(stari)):
            feluri.add("antet")
        return feluri

    def anunta_decizii(self, decizii):
        """Notificarea macOS pentru fiecare lucru nou de la „De făcut de tine”, o singură dată (sarcina 47).
        Cheia unui lucru e felul și sarcina; un lucru ieșit din listă și apărut din nou se anunță din nou."""
        if not self.stari.is_dir():
            return
        try:
            vechi = set(self.citeste_coordonare("anuntate", []))
        except (OSError, ValueError, TypeError):
            vechi = set()
        curente = {d.get("id_decizie") or f"{d['fel']}:{d.get('predare') or d['sarcina'] or ''}": d for d in decizii}
        pastrate = set(curente) & vechi
        for cheie, d in curente.items():
            if cheie not in vechi and anunta("Cognito: de făcut de tine", text_simplu(d["pentru_andrei"])):
                pastrate.add(cheie)
        if pastrate != vechi:
            self.salveaza_coordonare("anuntate", sorted(pastrate))

    def campuri_construire(self, nr):
        try:
            s = self.sarcina(nr)
        except ValueError:
            return ""
        return next((k for k, v in CONSTRUIRI.items() if v == s.construieste), "")

    def date_agenti(self):
        """Tokenii (ccusage) și cotele (CodexBar, apoi agy usage și jurnalele Codex), păstrate 10 minute."""
        cale = self.stari / "agenti.json"
        try:
            vechi = json.loads(cale.read_text(encoding="utf-8"))
            # Cotele vechi (text, dinainte de sarcina 47) se citesc din nou.
            if time.time() - vechi["ora"] < 600 and all(isinstance(c, dict) for c in vechi["cote"].values()):
                return vechi
        except (OSError, ValueError, KeyError, TypeError):
            pass
        date = {"ora": time.time(), "tokeni": {}, "cote": {}}
        azi = datetime.now().date()
        prag = (azi - timedelta(days=6)).strftime("%Y%m%d")
        for agent, surse in (("claude", ("claude",)), ("codex", ("codex",)), ("agy", ("antigravity", "gemini"))):
            zile = Counter()
            for sursa in surse:
                try:
                    r = comanda("ccusage", sursa, "daily", "--json", "--offline", "--since", prag, timeout=60)
                except (OSError, subprocess.SubprocessError):
                    continue
                if r.returncode == 0:
                    for rand in obiect(r.stdout).get("daily", []):
                        if isinstance(rand, dict) and isinstance(rand.get("totalTokens"), int):
                            zile[str(rand.get("date"))] += rand["totalTokens"]
            if zile:
                date["tokeni"][agent] = [zile.get(azi.isoformat(), 0), sum(zile.values())]
        date["cote"] = cote_agenti(self.stari)
        if self.stari.is_dir():
            self.salveaza_coordonare("agenti", date)
            try:
                self.noteaza_cotele(date["cote"], date["ora"])
            except OSError as e:
                print(f"Dirijor: istoricul cotelor nu s-a scris: {e}", file=sys.stderr)
            if self.baza_atelier or (self.stari / ESTIMARI_ISTORIC).is_file():
                try:
                    acum = time.time()
                    rulari, _ = self.date_estimari(acum)
                    self.completeaza_estimari(rulari, acum)
                except (OSError, ValueError) as e:
                    print(f"Dirijor: rezultatele estimărilor nu s-au completat: {e}", file=sys.stderr)
        return date

    # --- Consumul pe model (sarcina 153) -----------------------------------------------------------
    def noteaza_cotele(self, cote, ora):
        """Adaugă citirile cotei în Coada/stare/cote.jsonl (o linie pe citire nouă a unui agent); păstrează 14 zile."""
        if self.baza_atelier:
            randuri = []
            for agent, c in (cote or {}).items():
                if not isinstance(c, dict) or c.get("lipsa") or agent == "ollama":
                    continue
                ferestre = {cheie: c[cheie] for cheie, _ in FERESTRE if isinstance(c.get(cheie), dict)}
                if ferestre:
                    randuri.append({"agent": agent, "citita": c.get("citita") or ora,
                                    "sursa": c.get("sursa"), **ferestre})
            self.baza_atelier.noteaza_cote(randuri)
            return
        cale = self.stari / COTE_ISTORIC
        with lacat(self.stari / "cote.lock"):
            linii = cale.read_text(encoding="utf-8").splitlines() if cale.is_file() else []
            vechi = [obiect(x) for x in linii]
            ultima = {}
            for x in vechi:
                if x.get("agent"):
                    ultima[x["agent"]] = x
            noi = []
            for agent, c in (cote or {}).items():
                if not isinstance(c, dict) or c.get("lipsa") or agent == "ollama":
                    continue
                ferestre = {cheie: c[cheie] for cheie, _ in FERESTRE if isinstance(c.get(cheie), dict)}
                citita = c.get("citita") or ora
                rand = {"agent": agent, "citita": citita, "sursa": c.get("sursa"), **ferestre}
                if ferestre and rand != ultima.get(agent):
                    noi.append(rand)
            if not noi:
                return
            prag = ora - COTE_ISTORIC_ZILE * 86400
            pastrate = [x for x in vechi if isinstance(x.get("citita"), (int, float)) and x["citita"] >= prag]
            if len(pastrate) == len(vechi):
                with cale.open("a", encoding="utf-8") as f:
                    f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in noi)
            else:
                scrie(cale, "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in pastrate + noi))

    def citiri_cote(self):
        """{agent: [citiri, în ordinea timpului]} din cote.jsonl."""
        cale = self.sursa_istoric(COTE_ISTORIC)
        citiri = {}
        if cale.is_file():
            for linie in cale.read_text(encoding="utf-8").splitlines():
                x = obiect(linie)
                if x.get("agent") and isinstance(x.get("citita"), (int, float)):
                    citiri.setdefault(x["agent"], []).append(x)
        for lista in citiri.values():
            lista.sort(key=lambda x: x["citita"])
        return citiri

    @staticmethod
    def scaderea_cotei(rulare, citiri, alte_rulari):
        """{fereastră: puncte procentuale scăzute} pentru o rulare (inceput, sfarsit), din ultima citire dinainte și
        prima de după, fiecare la cel mult 30 de minute de rulare. None („nu se știe”) dacă lipsește vreuna sau dacă
        între ele a mai rulat același agent; fereastra resetată între citiri lipsește din rezultat."""
        inceput, sfarsit = rulare
        inainte = [x for x in citiri if x["citita"] <= inceput]
        dupa = [x for x in citiri if x["citita"] >= sfarsit]
        if not inainte or not dupa:
            return None
        a, b = inainte[-1], dupa[0]
        if inceput - a["citita"] > COTE_DISTANTA or b["citita"] - sfarsit > COTE_DISTANTA:
            return None
        if any(i < b["citita"] and s > a["citita"] for i, s in alte_rulari):
            return None
        scaderi = {}
        for cheie, _ in FERESTRE:
            fa, fb = a.get(cheie), b.get(cheie)
            if not (isinstance(fa, dict) and isinstance(fb, dict)):
                continue
            reset = estimari.reset_citire(fa, a["citita"], estimari.ORIZONT_TEXT.get(cheie))
            if reset is not None and reset <= b["citita"]:
                continue                                  # fereastra s-a golit între citiri: nu se poate compara
            scadere = fa["ramas"] - fb["ramas"]
            if scadere >= -0.5:                           # o creștere înseamnă o fereastră care a alunecat
                scaderi[cheie] = max(0.0, scadere)
        return scaderi or None

    @staticmethod
    def profil_estimare(s, stare=None):
        stare = stare or {}
        return estimari.Profil.din_rand({
            "sarcina": s.fisier.stem, "lucrator": stare.get("lucrator") or s.lucrator,
            "model": stare.get("model") or s.model or MODEL_IMPLICIT, "efort": stare.get("efort") or s.efort,
            "fel": "verificare-grile" if s.tip in ("verificare", "comparatie") else s.fel,
        })

    def istoric_durate(self):
        try:
            return estimari.citeste_rulari(self.sursa_consum(), self.sursa_istoric(ESTIMARI_ISTORIC))
        except (OSError, ValueError) as e:
            print(f"Istoricul duratelor nu s-a putut citi: {e}", file=sys.stderr)
            return []

    def timp_maxim(self, s, profil, rulari, acum):
        p95 = estimari.p95_durata(rulari, profil, acum) if s.timp_maxim is None else None
        fel = "verificare" if s.tip == "verificare" else profil.fel
        minute = s.timp_maxim or (2 * p95 if p95 is not None else TIMP_IMPLICIT.get(fel, 90))
        return min(240 if fel == "apis-local" else 180, max(20, minute))

    @staticmethod
    def valori_incercare(i):
        return {"minute": i["durata"] / 60, "tokeni": i.get("tokeni"),
                "tokeni_fara_cache": estimari.tokeni_fara_cache(i.get("tokeni"), i.get("cache"))}

    def date_estimari(self, acum):
        rulari = estimari.citeste_rulari(self.sursa_consum(), self.sursa_istoric(ESTIMARI_ISTORIC))
        cote = {agent: [c for c in citiri if c.la <= acum] for agent, citiri in
                estimari.citeste_cote(self.sursa_istoric(COTE_ISTORIC)).items()}
        identitati = {r.id for r in rulari}
        # Rulările încă nescrise în Consum pot împiedica atribuirea cotei. Starea salvată
        # înainte de Consum ajută și la recuperarea rezultatului după o întrerupere.
        for nr, st in self.stari_sarcini().items():
            for i in st.get("incercari", []):
                ident = estimari.camp(i.get("id"))
                la = estimari.numar(i.get("inceput"))
                durata = estimari.numar(i.get("durata"))
                if not ident or ident in identitati or la is None or durata is None:
                    continue
                sfarsit = la + durata
                profil = estimari.Profil.din_rand({**st, **i, "sarcina": nr})
                valori = self.valori_incercare(dict(i, durata=durata))
                rulari.append(estimari.Rulare(nr, profil, la, sfarsit, i.get("rezultat"), False,
                                               valori, dict.fromkeys(valori, sfarsit), ident))
                identitati.add(ident)
            la = estimari.numar(st.get("inceput"))
            log = estimari.camp(st.get("log"))
            if la is None or la > acum or not log or Path(log).stem in identitati:
                continue
            stari_finale = (("oprita_de_andrei", "neconfirmat"), ("eroare", "eroare"))
            oprire, rezultat = next(((st.get(k), r) for k, r in stari_finale
                                     if (st.get(k) or {}).get("faza") == "in_lucru"), (None, None))
            if st.get("faza") == "in_lucru" or oprire:
                sfarsit = estimari.numar((oprire or {}).get("ora")) or float("inf")
                profil = estimari.Profil.din_rand(st)
                rulari.append(estimari.Rulare(nr, profil, la, sfarsit, rezultat, False, {}, {}, Path(log).stem))
        return estimari.adauga_masuratori([r for r in rulari if r.inceput <= acum], cote), cote

    def noteaza_estimare(self, s, stare):
        try:
            la = stare["inceput"]
            profil = self.profil_estimare(s, stare)
            rulari, _ = self.date_estimari(la)
            eveniment = estimari.eveniment_estimare(
                Path(stare["log"]).stem, la, profil, estimari.estimeaza(rulari, profil, la))
            if self.baza_atelier:
                self.baza_atelier.noteaza_estimare(eveniment)
                return
            cale = self.stari / ESTIMARI_ISTORIC
            with lacat(self.stari / "estimari.lock"):
                # O singură estimare pe încercare, și după o reluare a pornirii (sarcina 253).
                if any(e.get("v") == 1 and e.get("tip") == "estimare" and e.get("id") == eveniment["id"]
                       for e in estimari.obiecte_jsonl(cale)):
                    return
                self.adauga_evenimente_estimari(cale, [eveniment])
        except (OSError, ValueError) as e:
            print(f"Dirijor: estimarea de pornire nu s-a scris: {e}", file=sys.stderr)

    @staticmethod
    def adauga_evenimente_estimari(cale, evenimente):
        if not evenimente:
            return
        text = "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in evenimente)
        with cale.open("a+b") as f:
            if f.tell():
                f.seek(-1, os.SEEK_END)
                if f.read(1) != b"\n":
                    f.write(b"\n")
            f.write(text.encode("utf-8"))

    def noteaza_rezultate_estimari(self, rezultate):
        if self.baza_atelier:
            if rezultate:
                self.baza_atelier.noteaza_rezultate(rezultate)
            return
        cale = self.stari / ESTIMARI_ISTORIC
        if not rezultate or not cale.is_file():
            return
        try:
            with lacat(self.stari / "estimari.lock"):
                prevazute, ultime = set(), {}
                for e in estimari.obiecte_jsonl(cale):
                    ident = estimari.camp(e.get("id"))
                    if not ident or e.get("v") != 1:
                        continue
                    if e.get("tip") == "estimare":
                        prevazute.add(ident)
                    elif (e.get("tip") == "rezultat" and isinstance(e.get("valori"), dict)
                          and estimari.camp(e.get("rezultat")) and estimari.numar(e.get("la")) is not None):
                        ultime[ident] = e
                noi = []
                for e in rezultate:
                    ident = e["id"]
                    if ident not in prevazute:
                        continue
                    anterior = ultime.get(ident)
                    if anterior:
                        # Păstrăm durata exactă și cotele deja măsurate, chiar dacă citirile vechi au fost rotite.
                        e["valori"].update({k: v for k, v in anterior["valori"].items() if v is not None})
                        if all(anterior[k] == e[k] for k in ("rezultat", "valori")):
                            continue
                        e["la"] = max(e["la"], estimari.numar(anterior["la"]))
                    noi.append(e)
                    ultime[ident] = e
                self.adauga_evenimente_estimari(cale, noi)
        except (OSError, ValueError) as e:
            print(f"Dirijor: rezultatul estimării nu s-a scris: {e}", file=sys.stderr)

    def completeaza_estimari(self, rulari, acum):
        self.noteaza_rezultate_estimari([
            estimari.eveniment_rezultat(r.id, acum, r.rezultat, r.valori)
            for r in rulari if r.id and r.rezultat and r.sfarsit <= acum
        ])

    def sfaturi_atribuire(self, date, candidati):
        return self.sfat_panou(date, time.time(), candidati)["atribuiri"]

    @staticmethod
    def imparte_dupa_cote(lucrari, cote, acum, codex_doar_saptamanal):
        plan = list(lucrari)
        alese = impartire.imparte(plan, cote, acum)
        if not codex_doar_saptamanal:
            return alese
        reseturi = {agent: next((f.reset for f in cote.get(agent, ()) if f.cheie == "saptamana"), None)
                    for agent in ("codex", "claude")}
        if any(reset is None or reset <= acum for reset in reseturi.values()):
            return alese
        if reseturi["codex"] >= reseturi["claude"]:
            return alese
        for i, lucrare in enumerate(lucrari):
            # Când doar Claude are fereastră de 5 ore, comparăm cele două cote săptămânale. O nouă
            # repartizare păstrează verificarea consumului și rezervările în toate ferestrele aplicabile.
            if (alese[i].stare != "atribuita" or alese[i].agent != "claude"
                    or {o.agent for o in impartire.optiuni_eligibile(lucrare)} != {"codex", "claude"}):
                continue
            plan[i] = replace(lucrare, optiuni=tuple(o for o in lucrare.optiuni if o.agent == "codex"))
            alternativa = impartire.imparte(plan, cote, acum)
            if alternativa[i].stare == "atribuita":
                alese = alternativa
            else:
                plan[i] = lucrare
        return alese

    @staticmethod
    def progres_lucrare(inceput, estimare, acum, abatere=None):
        """Sarcina 253: timpul scurs față de durata estimată la pornire, pentru bara din panou. Cu mediană,
        procentul e față de ea; fără mediană (sub cinci exemple), față de capetele intervalului."""
        scurs = max(0.0, (acum - inceput) / 60)
        limite = impartire.interval(estimare)
        rezultat = {"eticheta": "estimat", "scurs_min": scurs, "interval": list(limite) if limite else None,
                    "mediana": None, "procent": None, "procent_interval": None, "peste_min": None,
                    "abatere": abatere}
        if not limite:
            return rezultat
        mic, mare = limite
        mediana = estimari.numar((estimare or {}).get("mediana"))
        tinta = mediana if mediana is not None else mare
        def cat(din):
            return 100.0 if din <= 0 else min(100.0, 100 * scurs / din)
        rezultat.update(mediana=mediana, procent=cat(tinta))
        if mediana is None:
            rezultat["procent_interval"] = [cat(mare), cat(mic)]
        if scurs > tinta:
            rezultat["peste_min"] = scurs - tinta
        return rezultat

    def sfat_panou(self, date, acum, candidati=()):
        rulari, cote = self.date_estimari(acum)
        jurnal = self.sursa_istoric(ESTIMARI_ISTORIC)
        abateri = estimari.abateri_jurnal(jurnal, acum)
        grupe = estimari.abateri_pe_grupe(jurnal, acum)
        la_pornire = {}
        for e in estimari.obiecte_jsonl(jurnal):
            if e.get("v") == 1 and e.get("tip") == "estimare" and isinstance(e.get("estimari"), dict):
                la_pornire.setdefault(e.get("id"), e["estimari"])
        proiectii, lucrari, repartitie = {}, {}, []
        coada = date.get("coada") or {}
        joburi = coada.get("joburi") or []
        verificata = coada.get("verificata") is not False and not (date.get("panou") or {}).get("nota_stare")
        if verificata:
            for a in date.get("agenti", []):
                x = a.get("acum") or {}
                if x.get("stare") == "lucreaza" and not any(j["eticheta"] == x["eticheta"] for j in joburi):
                    joburi = [*joburi, dict(x, stare="Running", id=0)]
        curente = {a["agent"]: estimari.citire_cota(a.get("cote") or {}) for a in date.get("agenti", [])}
        for agent in sorted(curente.keys() | cote.keys()):
            istoric = {c.la: c for c in cote.get(agent, [])}
            curenta = curente.get(agent)
            if curenta is not None and curenta.la <= acum:
                istoric[curenta.la] = curenta
            if istoric:
                proiectii[agent] = estimari.proiecteaza_agent([istoric[la] for la in sorted(istoric)], acum)
                for f, p in proiectii[agent].items():
                    p["abatere"] = grupe["agent"].get(agent, {}).get(f)
        autori = impartire.furnizori_lucrari(rulari, acum)
        cote_tablou = {a["agent"]: a["cote"] for a in date.get("agenti", [])
                       if isinstance(a, dict) and a.get("agent") and isinstance(a.get("cote"), dict)}
        for job in sorted(joburi, key=lambda j: (j["stare"] != "Running", j["id"] or 0)):
            stare = job["stare"]
            if stare in ("Failed", "Killed", "Success", "DependencyFailed") or stare.startswith(("oprită", "Failed")):
                continue
            eticheta = job["eticheta"]
            nr = job.get("sarcina")
            if (not nr or not NUMAR.fullmatch(nr) or not eticheta.startswith(nr + "-")
                    or Path(eticheta).name != eticheta or eticheta.endswith(SUFIX_PAZA)):
                continue
            try:
                s = self.sarcina(nr)
            except (OSError, ValueError):
                s = None
            campuri = impartire.antet(self.coada / (eticheta + ".md"))
            st = self.citeste_stare(nr)
            activ = verificata and stare == "Running" and st.get("faza") == "in_lucru"
            inceput = estimari.numar(st.get("inceput")) if activ else None
            trecute = max(0, (acum - inceput) / 60) if inceput is not None else 0
            profil = self.profil_estimare(s, st if activ else None) if s else estimari.Profil(None, None, None, None)
            lucrari[eticheta] = {"estimari": estimari.estimeaza(rulari, profil, acum, trecute), "in_lucru": activ,
                                 "agent": profil.lucrator,
                                 "abateri": grupe["fel"].get(profil.fel or "", {})}
            if activ and s:
                pornire = la_pornire.get(Path(estimari.camp(st.get("log")) or "-").stem)
                if pornire is None:
                    pornire = estimari.estimeaza(rulari, profil, inceput)
                lucrari[eticheta]["progres"] = self.progres_lucrare(
                    inceput, pornire.get("minute"), acum, lucrari[eticheta]["abateri"].get("minute"))
            atribuire = st.get("atribuire")
            if isinstance(atribuire, dict) and atribuire.get("agent") and st.get("faza") != "publicat":
                lucrari[eticheta]["alegere"] = {"agent": atribuire["agent"], "motiv": atribuire.get("motiv"),
                                                "automat": bool(atribuire.get("automat"))}
            if not activ and s and s.tip == "comparatie":
                lucrari[eticheta]["optiuni"] = {
                    f"{impartire.nume(agent)} · {model or MODEL_IMPLICIT} · {efort}":
                        estimari.estimeaza(rulari, self.profil_estimare(s, {
                            "lucrator": agent, "model": model or MODEL_IMPLICIT, "efort": efort,
                        }), acum)
                    for agent, efort, model in s.configuratii
                }
            if not s or not verificata:
                continue
            if profil.fel:
                campuri["fel"] = profil.fel
            if s.asteapta_agent:
                # Un job dintr-un tablou vechi nu mai poate rula până la confirmare.
                if not candidati:
                    repartitie.append(self.lucrare_de_atribuit(s, rulari, autori, acum, cote_tablou))
                continue
            if campuri.get("lucrător") or stare == "Running" or not s.text_liber or s.optiuni_agent:
                campuri.update({"lucrător": profil.lucrator, "eligibili": profil.lucrator,
                                "model": profil.model, "efort": profil.efort})
            else:
                campuri["eligibili"] = ",".join(a.strip() for a in campuri.get("eligibili", "").split(",")
                                               if a.strip() in AGENTI_TABEL)
            def profil_agent(p):
                fel_tabel = s.fel if s.fel != "comparatie" else ""
                din_tabel = self.alegere_tabel(p.lucrator, fel_tabel, eticheta) if fel_tabel else {}
                return replace(p, model=p.model or din_tabel.get("model") or MODEL_IMPLICIT,
                               efort=p.efort or din_tabel.get("efort") or "medium")

            repartitie.append(impartire.lucrare_din_antet(eticheta, campuri, rulari, autori, acum, profil_agent))
        repartitie.extend(self.lucrare_de_atribuit(s, rulari, autori, acum, cote_tablou) for s in candidati)
        atribuiri = {}
        codex_doar_saptamanal = bool(cote_tablou.get("codex", {}).get("doar_saptamanala")
                                     and proiectii.get("codex", {}).get("sesiune", {}).get("stare") == "fara_citire")
        cote_plan = {
            a: [impartire.Fereastra(f, p.get("ramas") if p.get("stare") in
                                    ("estimat", "prea_putine_date", "epuizat") else None,
                                    p.get("reset"), "gemini" if a == "agy" else None)
                for f, p in ferestre.items()
                if not (a == "codex" and f == "sesiune" and codex_doar_saptamanal)]
            for a, ferestre in proiectii.items()
        }
        alegeri = self.imparte_dupa_cote(repartitie, cote_plan, acum, codex_doar_saptamanal)
        for lucrare, alegere in zip(repartitie, alegeri):
            if lucrare.impus:
                continue
            optiuni = impartire.optiuni_eligibile(lucrare) if lucrare.cere_confirmare else lucrare.optiuni
            if lucrare.cere_confirmare:
                atribuiri[lucrare.sarcina] = {
                    "propus": alegere.agent, "motiv": alegere.motiv, "eligibili": [o.agent for o in optiuni],
                    "stare": alegere.stare,
                    "intervale": {o.agent: {cheie: o.estimari[cheie]["interval"]
                                           for cheie in ("minute", "sesiune", "saptamana")} for o in optiuni},
                }
            if lucrare.sarcina in lucrari:
                fisa = lucrari[lucrare.sarcina]
                fisa["recomandare"] = alegere.motiv
                if optiuni:
                    fisa["optiuni"] = {impartire.nume(o.agent): o.estimari for o in optiuni
                                        if alegere.agent in (None, o.agent)}
        return {"agenti": proiectii, "lucrari": lucrari, "abateri": abateri, "atribuiri": atribuiri,
                "coada": self.sfarsitul_cozii(lucrari, acum, grupe["toate"]["minute"]),
                "marimi": estimari.MARIMI, "stari_cota": estimari.STARI_COTA}

    @staticmethod
    def sfarsitul_cozii(lucrari, acum, abatere):
        """Sarcina 253: când se termină ce rulează și ce e la rând, cu agenții în paralel și lucrările fiecăruia
        una după alta, fără pauze, limite sau așteptarea dependențelor. Fără estimare, sfârșitul e „cel puțin”."""
        benzi, fara_estimare, fara_agent = {}, [], []
        for eticheta, fisa in lucrari.items():
            agent = fisa.get("agent")
            if not agent:
                fara_agent.append(eticheta)
                continue
            limite = impartire.interval((fisa.get("estimari") or {}).get("minute"))
            if limite is None:
                fara_estimare.append(eticheta)
                continue
            banda = benzi.setdefault(agent, [0.0, 0.0])
            banda[0] += limite[0]
            banda[1] += limite[1]
        sfarsit = None
        if benzi:
            sfarsit = [acum + 60 * max(b[0] for b in benzi.values()), acum + 60 * max(b[1] for b in benzi.values())]
        return {"sfarsit": sfarsit, "lucrari": len(lucrari), "fara_estimare": fara_estimare,
                "fara_agent": fara_agent, "abatere": abatere,
                "pe_agent": {a: [acum + 60 * b[0], acum + 60 * b[1]] for a, b in benzi.items()}}

    def consum_pe_modele(self, zile=7, acum=None):
        """Din Consum.tsv, pe lucrător și model, pe ultimele `zile` zile: rulări, tokeni, tokeni în afara cache-ului,
        minute și, unde se poate, cât a scăzut cota (puncte procentuale)."""
        acum = ora_locala_fara_fus() if acum is None else acum
        tsv = self.sursa_consum()
        if not tsv.is_file():
            return []
        prag = acum.date() - timedelta(days=zile - 1)
        rulari = []
        with tsv.open(encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                try:
                    inceput = datetime.fromisoformat(r["data"])
                except (ValueError, TypeError, KeyError):
                    continue
                if not prag <= inceput.date() <= acum.date():
                    continue

                def numar(camp, tip=int):
                    try:
                        return tip(r.get(camp) or "")
                    except ValueError:
                        return None
                minute = numar("minute", float)
                model = (r.get("model") or "").strip()
                rulari.append({"lucrator": r.get("lucrator") or "?",
                               "model": model if model and model != "?" else "necunoscut",
                               "tokeni": numar("tokeni"), "cache": numar("cache"), "minute": minute,
                               "interval": (inceput.replace(tzinfo=FUS).timestamp(),
                                            inceput.replace(tzinfo=FUS).timestamp() + 60 * (minute or 0))})
        citiri = self.citiri_cote()
        grupuri = {}
        for r in rulari:
            g = grupuri.setdefault((r["lucrator"], r["model"]), {
                "lucrator": r["lucrator"], "model": r["model"], "rulari": 0, "tokeni": 0, "fara_tokeni": 0,
                "fara_cache": 0, "fara_cache_necunoscut": 0, "minute": 0.0, "masurate": 0,
                "cota": {cheie: 0.0 for cheie, _ in FERESTRE}, "masurate_fereastra": {cheie: 0 for cheie, _ in FERESTRE}})
            g["rulari"] += 1
            g["minute"] += r["minute"] or 0
            if r["tokeni"] is None:
                g["fara_tokeni"] += 1
            else:
                g["tokeni"] += r["tokeni"]
            if r["tokeni"] is not None and r["cache"] is not None:
                g["fara_cache"] += max(0, r["tokeni"] - r["cache"])
            else:
                g["fara_cache_necunoscut"] += 1
            # Alte rulări ale aceluiași agent între cele două citiri fac scăderea neatribuibilă.
            alte = [x["interval"] for x in rulari if x is not r and x["lucrator"] == r["lucrator"]]
            scaderi = self.scaderea_cotei(r["interval"], citiri.get(r["lucrator"], []), alte)
            if scaderi:
                g["masurate"] += 1
                for cheie, valoare in scaderi.items():
                    g["cota"][cheie] += valoare
                    g["masurate_fereastra"][cheie] += 1
        for g in grupuri.values():
            g["minute"] = round(g["minute"], 1)
            g["cota"] = {k: round(v, 1) for k, v in g["cota"].items()}
        return sorted(grupuri.values(), key=lambda g: (g["lucrator"], -g["rulari"], g["model"]))

    @staticmethod
    def text_cota_model(g):
        """„5 h −4,0% (−2,0%/rulare, 2 măsurate) · săpt. −1,0% (…)” sau „cota: nu se știe”."""
        parti = []
        for cheie, nume in FERESTRE:
            n = g["masurate_fereastra"][cheie]
            if n:
                parti.append(f"{nume} −{g['cota'][cheie]:.1f}% (−{g['cota'][cheie] / n:.1f}%/rulare, {n} "
                             f"{'măsurată' if n == 1 else 'măsurate'})")
        if g["lucrator"] == "ollama":
            return "model local, fără cotă"
        if not parti:
            return "cota: nu se știe (nicio citire a cotei înainte și după)"
        rest = g["rulari"] - g["masurate"]
        return "cota: " + " · ".join(parti) + (f"; la {rest} nu se știe" if rest else "")

    def text_consum_modele(self, grupuri, zile=7):
        if not grupuri:
            return f"Consumul pe model, ultimele {zile} zile: nicio rulare în Echipa/Consum.tsv."
        randuri = [f"Consumul pe model, ultimele {zile} zile (Echipa/Consum.tsv; cota din citirile CodexBar, "
                   "în puncte procentuale ale ferestrei, cu tot ce a mai folosit contul între citiri):"]
        for g in grupuri:
            tokeni = "tokeni necunoscuți" if g["fara_tokeni"] == g["rulari"] else \
                f"{tokeni_scurt(g['tokeni'])} tokeni" + (f" ({g['fara_tokeni']} fără număr)" if g["fara_tokeni"] else "")
            fara_cache = "în afara cache-ului: nu se știe" if g["fara_cache_necunoscut"] == g["rulari"] else \
                f"{tokeni_scurt(g['fara_cache'])} în afara cache-ului" + (
                    f" ({g['fara_cache_necunoscut']} fără cache cunoscut)" if g["fara_cache_necunoscut"] else "")
            randuri.append(f"- {g['lucrator']} · {g['model']}: {g['rulari']} "
                           f"{'rulare' if g['rulari'] == 1 else 'rulări'}, {tokeni}, {fara_cache}, "
                           f"{g['minute']:g} min; {self.text_cota_model(g)}.")
        return "\n".join(randuri)

    def rand_consum_modele(self, grupuri):
        """Rândul din Stare.md."""
        if not grupuri:
            return "- **Consum pe model, 7 zile** — nicio rulare."
        parti = []
        for g in grupuri:
            cota = []
            for cheie, nume in FERESTRE:
                n = g["masurate_fereastra"][cheie]
                if n:
                    cota.append(f"{nume} −{g['cota'][cheie] / n:.1f}%/rulare")
            fara_cache = "" if g["fara_cache_necunoscut"] == g["rulari"] else \
                f" ({tokeni_scurt(g['fara_cache'])} fără cache)"
            parti.append(f"{g['lucrator']}/{g['model']} {g['rulari']}× {tokeni_scurt(g['tokeni'])}{fara_cache}, "
                         f"{g['minute']:.0f} min" + ("" if g["lucrator"] == "ollama" else
                                                     ", " + (", ".join(cota) if cota else "cota nu se știe")))
        return "- **Consum pe model, 7 zile** — " + "; ".join(parti) + ". Detalii: `dirijor.py consum-modele`."

    def lucru_tinut(self, nr):
        """Un proces lucrează acum la sarcina `nr` (îi ține `lucru.lock`)."""
        cale = self.marcaj(nr).parent / "lucru.lock"
        if not cale.is_file():
            return False
        with lacat_liber(cale) as liber:
            return not liber

    def lucrul_agentului(self, agent, nr, pueue):
        """Sarcina 69 (defectul 12): None dacă agentul chiar lucrează la `nr`; altfel de ce stă: „prabusit”
        (nimeni nu ține lacătul agentului: procesul a murit cu faza „in_lucru”) sau „pauza” (jobul ei e pe pauză
        în Pueue, după `opreste`). Fără starea Pueue de acum, doar lacătul."""
        if not self.agent_ocupat(agent):
            return "prabusit"
        joburi = (pueue or {}).get("tasks") or {}
        # Sarcina 120: jobul de scriere al unei verificări sau producții stă „Queued” după `opreste`; contează
        # doar jobul de lucru.
        stari_job = [j.get("status") for j in joburi.values() if isinstance(j, dict)
                     and str(j.get("label") or "").split("-", 1)[0] == nr
                     and not str(j.get("label") or "").endswith((SUFIX_SCRIERE, SUFIX_PAZA))
                     and "Done" not in (j.get("status") or {})]
        if stari_job and all("Paused" in (st or {}) for st in stari_job):
            return "pauza"
        return None

    def consum_coada(self):
        coada = Counter()
        tsv = self.sursa_consum()
        if tsv.exists():
            azi = ora_locala().date()
            with tsv.open(encoding="utf-8") as f:
                for r in csv.DictReader(f, delimiter="\t"):
                    try:
                        zi = datetime.fromisoformat(r["data"]).date()
                    except (ValueError, TypeError, KeyError):
                        continue
                    if (r.get("tokeni") or "").isdigit() and 0 <= (azi - zi).days <= 6:
                        coada[(r["lucrator"], zi == azi)] += int(r["tokeni"])
        return coada

    def tablou_agenti(self, pueue=None, verificabil=True):
        """`pueue`: starea Pueue citită acum (None dacă nu se știe)."""
        acum = time.time()
        stari = self.stari_sarcini()
        date = self.date_agenti()
        coada = self.consum_coada()
        randuri = ["| Agent | Acum | Ultima sarcină terminată | Tokeni azi · 7 zile | Cotă rămasă |",
                   "|---|---|---|---|---|"]
        agenti = []
        limite = self.limite()
        for agent, nume in AGENTI:
            lucru = [nr for nr, st in stari.items() if st.get("lucrator") == agent and st.get("faza") == "in_lucru"]
            # Sarcina 120: dintre mai multe „in_lucru” (una rămasă prăbușită), întâi cea care își ține lacătul.
            lucru.sort(key=lambda nr: not self.lucru_tinut(nr))
            limita = limite.get(agent, {}).get("reluare", 0)
            oprit = self.lucrul_agentului(agent, lucru[0], pueue) if lucru and verificabil else None
            if lucru and not verificabil:
                acum_face = f"Ultima sarcină observată: „{self.titlu(lucru[0])}”. Activitate neverificată."
                stare_agent = {"stare": "neverificata", "sarcina": lucru[0], "titlu": self.titlu(lucru[0])}
            elif oprit:
                acum_face = f"oprit la „{self.titlu(lucru[0])}” (`{self.eticheta(lucru[0])}`): " + (
                    "procesul nu mai rulează" if oprit == "prabusit" else "coada e pe pauză")
                stare_agent = {"stare": "oprit", "motiv": oprit, "sarcina": lucru[0],
                               "eticheta": self.eticheta(lucru[0]), "titlu": self.titlu(lucru[0])}
            elif lucru:
                inceput = stari[lucru[0]].get("inceput")
                banda = stari[lucru[0]].get("banda", "lucru")
                acum_face = f"lucrează la „{self.titlu(lucru[0])}” (`{self.eticheta(lucru[0])}`), în " \
                            f"{NUME_BANDA[banda]}" + (f" (de la {ora_scurta(inceput, acum)})" if inceput else "") \
                            + f", {alegere_text(stari[lucru[0]])}"
                stare_agent = {"stare": "lucreaza", "sarcina": lucru[0], "eticheta": self.eticheta(lucru[0]),
                               "titlu": self.titlu(lucru[0]), "banda": banda, "de_la": inceput,
                               "model": model_folosit(stari[lucru[0]]),
                               "model_din": stari[lucru[0]].get("model_din"), "fel": stari[lucru[0]].get("fel")}
            elif limita > acum:
                acum_face = f"la limită până la {ora_scurta(limita, acum)}"
                stare_agent = {"stare": "limita", "pana_la": limita}
            else:
                acum_face = "liber"
                stare_agent = {"stare": "liber"}
            terminate = []
            for nr, st in stari.items():
                incercari = [x for x in st.get("incercari", []) if "inceput" in x]
                if st.get("lucrator") == agent and incercari and st.get("faza") != "in_lucru":
                    sfarsit = st.get("terminat") or incercari[-1]["inceput"] + incercari[-1].get("durata", 0)
                    terminate.append((sfarsit, nr, st.get("faza")))
            if terminate:
                sfarsit, nr, faza = max(terminate)
                ultima = f"`{self.eticheta(nr)}` · {faza} ({ora_scurta(sfarsit, acum)}) · {alegere_text(stari[nr])}"
            else:
                ultima = "—"
            if agent in date["tokeni"]:
                azi_t, sapt = date["tokeni"][agent]
                tokeni = f"{tokeni_scurt(azi_t)} · {tokeni_scurt(sapt)}"
                sursa_t = "ccusage"
            else:
                azi_t, sapt = coada[(agent, True)], coada[(agent, True)] + coada[(agent, False)]
                tokeni = f"{tokeni_scurt(azi_t)} · {tokeni_scurt(sapt)} (doar coada)"
                sursa_t = "coada"
            cote = date["cote"].get(agent) if isinstance(date["cote"].get(agent), dict) else None
            cota = cota_text(cote, acum) or ("locală, fără cotă" if agent == "ollama" else "necunoscută")
            limite_modele = [{"model": model, "pana_la": pana, "text": text_limita(agent, model, pana, acum)}
                             for model, pana in sorted(self.limite_modele(agent, limite, acum, cote).items())]
            if limite_modele:
                acum_face += " · " + " · ".join(l["text"] for l in limite_modele)
            randuri.append(f"| {nume} | {acum_face} | {ultima} | {tokeni} | {cota} |")
            agenti.append({"agent": agent, "nume": nume, "acum": stare_agent,
                           "ultima": {"sarcina": nr, "eticheta": self.eticheta(nr), "titlu": self.titlu(nr),
                                      "faza": faza, "la": sfarsit,
                                      "model": model_folosit(stari[nr]), "model_din": stari[nr].get("model_din"),
                                      "fel": stari[nr].get("fel")}
                           if terminate else None,
                           "tokeni": {"azi": azi_t, "sapte_zile": sapt, "sursa": sursa_t}, "cota": cota,
                           "cote": cote, "limite_modele": limite_modele})
        self.tablou("agenti", agenti)
        rtk = total_rtk(self.radacina)
        if rtk:
            self.tablou("rtk", rtk)
            procent = round(100 * rtk["scutiti"] / rtk["intrare"]) if rtk["intrare"] else 0
            randuri += ["", f"RTK în coadă: {rtk['comenzi']} comenzi, {tokeni_scurt(rtk['intrare'])} tokeni la "
                        f"intrare, {tokeni_scurt(rtk['scutiti'])} scutiți ({procent}%)."]
        octopus = self.octopus_activ()
        self.tablou("octopus", octopus)
        if octopus:
            randuri += ["", f"Octopus: o sesiune activă din {ora_scurta(octopus['de_la'], acum)}"
                        + (f" ({octopus['client']})" if octopus.get("client") else "")
                        + f", ultima acțiune la {ora_scurta(octopus['ultima'], acum)}."]
        ocupant = self.ocupant_date()
        self.tablou("banda_date", ocupant)
        if ocupant is None:
            randuri += ["", "Banda de date: liberă."]
        else:
            inceput = ocupant.get("inceput")
            randuri += ["", f"Banda de date: `{ocupant.get('sarcina') or '?'}` · {ocupant.get('pas') or 'scriere'}"
                        + (f" (de la {ora_scurta(inceput, acum)})" if isinstance(inceput, (int, float)) else "")
                        + "."]
        return randuri + self.ultimele_lucrari(stari, acum)

    def ultimele_lucrari(self, stari, acum):
        """Ultimele lucrări publicate, cu ora, agentul și rândul pentru Andrei. Sarcina 318: din Rapoarte.jsonl
        (cu cele publicate înainte, din stare); rândurile „nimic nou” nu apar, ci se adună pe capitol la import."""
        din_rapoarte = {}
        for r in self.rapoarte():
            din_rapoarte[(r["sarcina"], r.get("fel") == "capitol")] = r
        lucrari = []
        for nr, st in stari.items():
            if st.get("faza") != "publicat" or (nr, False) in din_rapoarte:
                continue
            ora = st.get("publicat_la") or st.get("inchisa_la") or st.get("terminat")
            if not isinstance(ora, (int, float)):
                f = self.marcaj(nr).parent / "rezultat.md"
                ora = f.stat().st_mtime if f.is_file() else 0
            lucrari.append((ora, nr, st, None))
        for (nr, capitol), r in din_rapoarte.items():
            if not capitol and (st := stari.get(nr)) is not None and st.get("faza") != "publicat":
                continue                                  # reluată după publicare: rândul vechi nu mai e de actualitate
            ora = r.get("la")
            if not isinstance(ora, (int, float)):
                try:
                    ora = datetime.strptime(r.get("ora") or "", "%Y-%m-%d %H:%M").replace(tzinfo=FUS).timestamp()
                except ValueError:
                    ora = 0
            lucrari.append((ora, nr, stari.get(nr) or {}, r))
        nume = dict(AGENTI)
        vizibile = []
        for ora, nr, st, r in lucrari:
            rand = r["pentru_andrei"] if r else self.rand_pentru_andrei(nr, st)
            if NIMIC_NOU.fullmatch(str(rand).strip().strip("*_` ")):
                continue
            vizibile.append((ora, nr, st, r, rand))
        vizibile.sort(key=lambda x: (x[0], x[3] is not None and x[3].get("fel") == "capitol"), reverse=True)
        azi = ora_locala(acum).date()
        self.tablou("gata_azi", [rand for ora, _, st, r, rand in vizibile
                                if ora and ora_locala(ora).date() == azi and not st.get("inchisa")
                                and str(rand or "").strip() not in ("", "(fără rând pentru Andrei)")])
        date, randuri = [], ["", "**Ultimele lucrări, pe scurt**", ""]
        for ora, nr, st, r, rand in vizibile[:ULTIMELE]:
            capitol = bool(r and r.get("fel") == "capitol")
            lucrator = (r or {}).get("agent") or st.get("lucrator")
            agent = "dirijorul" if capitol else nume.get(lucrator, lucrator or "?")
            titlu = r["titlu"] if capitol else self.titlu(nr)
            if not capitol and titlu == nr and r and r.get("titlu"):
                titlu = r["titlu"]
            if st.get("inchisa") and not capitol:
                # Sarcina 132: închisă de Andrei, fără lucrător; numele și când fișierul ei nu mai e în coadă.
                agent = "închisă de Andrei"
                if titlu == nr:
                    titlu = st.get("titlu") or self.titlu_din_git(nr) or f"Sarcina {nr}"
            randuri.append(f"- {ora_scurta(ora, acum) if ora else '?'} · {agent} · {titlu}: {rand}")
            date.append({"sarcina": nr, "eticheta": self.eticheta(nr), "titlu": titlu, "agent": lucrator,
                         "nume_agent": agent, "model": (r or {}).get("model") if r else model_folosit(st),
                         "la": ora or None, "pentru_andrei": rand,
                         **({"raport": r["cale"]} if r and r.get("cale") else {}),
                         **({"capitol": r.get("capitol"), "sarcini": r.get("sarcini", [])} if capitol else {})})
        self.tablou("ultimele_lucrari", date)
        return randuri if date else ["", "**Ultimele lucrări, pe scurt:** nimic publicat încă."]

    def citeste_pueue(self):
        """(date, ora, vie, eroare): starea Pueue de acum (vie=True) sau, fără daemon, ultima salvată (vie=False);
        date=None și eroarea dacă nu se poate citi nici una."""
        try:
            try:
                return json.loads(self.pueue("status", "--json")), ora_sursa(), True, None
            except (RuntimeError, subprocess.SubprocessError, OSError) as e:
                if acces_pueue_refuzat(e):
                    return None, None, False, e
                instantaneu = self.director_pueue() / "state.json"
                date = json.loads(instantaneu.read_text(encoding="utf-8"))
                moment = ora_locala(instantaneu.stat().st_mtime)
                return date, f"stare salvată la {moment:%d.%m.%Y %H:%M:%S %z}", False, None
        except (RuntimeError, subprocess.SubprocessError, OSError, ValueError) as e:
            return None, None, False, e

    def incercari_andrei(self, acum=None):
        """Sarcina 132: încercările lui Andrei, {azi, sapte_zile} (ultimele 7 zile calendaristice, cu azi), din
        Sistem/incercari.jsonl și tabelul `incercari` din cognito.db, numărate o singură dată după id. Doar citire;
        None dacă nu se poate citi niciuna dintre surse."""
        acum = acum or ora_locala_fara_fus()
        zile = {}                                    # id -> ziua (AAAA-LL-ZZ)
        citit = False
        jsonl = self.radacina / "Sistem/incercari.jsonl"
        try:
            with jsonl.open(encoding="utf-8") as f:
                citit = True
                for linie in f:
                    try:
                        x = json.loads(linie)
                    except ValueError:
                        continue
                    if isinstance(x, dict) and x.get("id") and isinstance(x.get("data"), str):
                        zile.setdefault(str(x["id"]), x["data"][:10])
        except OSError:
            pass
        baza = self.radacina / "Sistem/cognito.db"
        if baza.is_file():
            def citeste(cale):
                con = sqlite3.connect(f"file:{cale}?mode=ro", uri=True, timeout=2)
                try:
                    return con.execute("SELECT id, data FROM incercari").fetchall()
                finally:
                    con.close()
            try:
                try:
                    randuri = citeste(baza)
                except sqlite3.Error:
                    # Fără drept de scriere lângă bază (-shm), citește o copie (cu jurnalul WAL).
                    with tempfile.TemporaryDirectory() as tmp:
                        for sufix in ("", "-wal"):
                            if Path(f"{baza}{sufix}").is_file():
                                shutil.copy2(f"{baza}{sufix}", Path(tmp) / f"cognito.db{sufix}")
                        randuri = citeste(Path(tmp) / "cognito.db")
                citit = True
                for i, data in randuri:
                    if i and isinstance(data, str):
                        zile.setdefault(str(i), data[:10])
            except (sqlite3.Error, OSError):
                pass
        if not citit:
            return None
        azi = acum.date().isoformat()
        prima = (acum.date() - timedelta(days=6)).isoformat()
        return {"azi": sum(z == azi for z in zile.values()),
                "sapte_zile": sum(prima <= z <= azi for z in zile.values())}

    def noteaza_la_rand(self, eticheta, grup, tasks):
        """Sarcina 159: un job neînceput al unei lucrări (jobul ei de lucru, nu pasul de scriere) își primește
        motivul de acum: cine ține banda sau agentul, ori dependențele."""
        nr = eticheta.split("-", 1)[0]
        if not NUMAR.fullmatch(nr):
            return
        try:
            s = self.sarcina(nr)
        except (ValueError, OSError):
            return
        if eticheta != s.fisier.stem or self.citeste_stare(nr).get("faza") in ("publicat", "neconfirmat", "produs"):
            return
        self.noteaza_asteptarea(nr, self.motiv_la_rand(s, grup, tasks))

    def rezumat_alegeri(self):
        """Sarcina 253: agentul ales pentru lucrările cu `Eligibili:` încă nepublicate, cu motivul, în cuvinte."""
        randuri = []
        for nr in self.numere_coada():
            st = self.citeste_stare(nr)
            alegere = st.get("atribuire")
            if not isinstance(alegere, dict) or not alegere.get("agent") or st.get("faza") == "publicat":
                continue
            cine = "dirijorul" if alegere.get("automat") else "Octopus"
            randuri.append(f"- `{self.eticheta(nr)}` merge la {impartire.nume(alegere['agent'])} "
                           f"(ales de {cine}): {alegere.get('motiv') or 'fără motiv scris'}")
        return ["", "**Agentul ales pentru lucrările cu mai mulți eligibili**", "", *randuri, ""] if randuri else []

    def rezumat_asteptari(self, acum):
        """Rândurile din Stare.md cu lucrările care așteaptă acum să pornească: de cât timp și de ce."""
        try:
            asteptari = self.asteptari(acum)
        except (OSError, ValueError) as e:
            self.tablou("asteptari", None)
            return ["", f"- **Lucrări care așteaptă** — indisponibil ({e})."]
        self.tablou("asteptari", asteptari)
        if not asteptari:
            return []
        randuri = ["", "**Lucrări care așteaptă să pornească**", ""]
        for a in asteptari[:8]:
            rand = f"- `{a['eticheta']}` așteaptă de {durata_asteptare(acum - a['de_la'])}"
            if a.get("motiv"):
                rand += f": {a['motiv']}"
                if isinstance(a.get("motiv_de_la"), (int, float)) and a["motiv_de_la"] - a["de_la"] >= 60:
                    rand += f" (de {durata_asteptare(acum - a['motiv_de_la'])})"
            alte = [x for x in (a.get("motive") or "").split("; ") if a.get("motiv") and not x.startswith(a["motiv"])]
            if alte:
                rand += "; înainte: " + "; ".join(alte[:2])
            randuri.append(rand + ".")
        if len(asteptari) > 8:
            randuri.append(f"- Alte lucrări care așteaptă — {len(asteptari) - 8}.")
        return randuri + [""]

    def dependente_panou(self, nr):
        try:
            s = self.sarcina(nr)
        except (OSError, ValueError):
            return []
        return [{"sarcina": dep, "titlu": self.titlu(dep)} for dep in s.depinde
                if self.citeste_stare(dep).get("faza") != "publicat"]

    def rezumat(self, pueue=None):
        acum = ora_locala_fara_fus()
        date_pueue, ora_pueue, pueue_viu, eroare_pueue = pueue or self.citeste_pueue()
        # „De decis” vede coada blocată doar din starea de acum a lui Pueue, nu dintr-una salvată.
        randuri = [f"Actualizată la {acum:%d.%m.%Y %H:%M}.", ""]
        spatiu = self.spatiu_stari()
        self.tablou("spatiu_stari", spatiu)
        randuri += [f"- {spatiu['text']}"]
        try:
            repornita = (self.stari / "coada-repornita.txt").read_text(encoding="utf-8").strip()
        except FileNotFoundError:
            pass
        else:
            randuri += [f"- {repornita} · coada repornită după întrerupere."]
        self.tablou("pauza", (self.echipa / "PAUZA").is_file())
        if (self.echipa / "PAUZA").is_file():
            randuri += ["**Producția Cognito este în pauză.** Vezi `Echipa/PAUZA`.", ""]
        try:
            r = comanda(sys.executable, str(self.radacina / "Sistem/registru.py"),
                        "--dosar", str(self.radacina), "rezumat", check=True)
            ora_sqlite = ora_sursa()
            reg = json.loads(r.stdout)
            g, c = reg["grile"], reg["cerinte"]
            randuri += [f"- Grile (SQLite, {ora_sqlite}) — {g['verificat']} verificate, {g['nesigur']} nesigure.",
                        f"- Cerințe — {c['acoperite']}/{c['total']} cu itemi verificați, "
                        f"{c['testate']} testate, {c['confirmate']} confirmate."]
        except (subprocess.SubprocessError, ValueError, OSError, KeyError):
            randuri.append(f"- Registru (SQLite, {ora_sursa()}) — rezumat indisponibil.")
        # Sarcina 132: dacă Andrei a învățat ceva (doar afișare, fără ținte).
        incercari = self.incercari_andrei(acum)
        self.tablou("incercari", incercari)
        if incercari:
            randuri.append(f"- Încercări: {incercari['azi']} azi · {incercari['sapte_zile']} în 7 zile.")
        try:
            r = comanda(sys.executable, str(self.radacina / "Sistem/apis.py"),
                        "--dosar", str(self.radacina), "loturi", check=True)
            ora_tyto = ora_sursa()
            materie = ""
            loturi = {}
            for linie in r.stdout.splitlines():
                if not linie.startswith(" "):
                    materie = linie
                    continue
                campuri = linie.strip().split(" — ")
                if len(campuri) >= 2:
                    loturi.setdefault(campuri[1], []).append(f"{materie} #{campuri[0].split()[1]}")
            descriere = [f"{st} ({len(ls)}) " + ", ".join(ls[:4]) + (" și altele" if len(ls) > 4 else "")
                         for st, ls in loturi.items()]
            titlu = f"- Loturi Apis (Tyto, {ora_tyto})"
            randuri.append(titlu if descriere else titlu + " — niciun lot.")
            randuri.extend(f"  - {r}." for r in descriere)
        except (subprocess.SubprocessError, OSError, IndexError):
            randuri.append(f"- Loturi Apis (Tyto, {ora_sursa()}) — indisponibile.")
        for nr in self.numere_coada():
            st = self.citeste_stare(nr)
            try:
                s = self.sarcina(nr)
                avertismente = (st.get("avertismente_antet", []) if st.get("faza") == "publicat"
                                else self.verifica_antet(s) if s.tip == "productie" else [])
                motiv = self.asteapta_productia(s) if st.get("faza") != "publicat" else None
            except ValueError:
                continue
            for avertisment in avertismente:
                randuri.append(f"- Avertisment la `{s.fisier.stem}`: {avertisment}")
            if motiv:
                randuri.append(f"- `{s.fisier.stem}`: {motiv}.")
        randuri_predari, predari = self.rezumat_predari()
        randuri += randuri_predari
        randuri += ["", *self.tablou_agenti(date_pueue if pueue_viu else None,
                                            verificabil=not acces_pueue_refuzat(eroare_pueue))]
        try:
            if date_pueue is None:
                raise eroare_pueue
            date = date_pueue
            benzi = {g: v.get("status", "?") for g, v in date["groups"].items()
                     if g == BANDA_DATE or g in GRUPURI_BANDA_LUCRU}
            if not benzi:
                stare_coada = date["groups"].get("default", {}).get("status", "indisponibilă")
            elif len(set(benzi.values())) == 1:
                stare_coada = next(iter(benzi.values())) + ", ambele benzi"
            else:
                stare_coada = ", ".join(f"{g} {st}" for g, st in benzi.items())
            joburi = sorted(date["tasks"].values(), key=lambda j: j["id"])
            coada = {}
            veghe = self.veghe_serviciu_activa()
            for j in joburi:
                nume = j.get("label")
                status = j["status"]
                faza = next(iter(status)) if isinstance(status, dict) else status
                if nume == "veghe":
                    veghe = veghe or faza == "Running"
                    continue
                if not nume:
                    continue
                if self.baza_atelier and faza == "Done":
                    continue
                if faza in JOBURI_NEINCEPUTE and pueue_viu and not self.baza_atelier:
                    self.noteaza_la_rand(nume, j.get("group"), date["tasks"])
                if faza == "Done":
                    rezultat = status["Done"]["result"]
                    faza = next(iter(rezultat)) if isinstance(rezultat, dict) else str(rezultat)
                s = self.citeste_stare(nume.split("-", 1)[0])
                if s.get("faza") == "limita" and faza in ("Running", "Paused"):
                    # `acum` de aici e ora fără fus; ora_scurta vrea un moment, deci compară cu acum-ul ei.
                    faza = ("furnizorul e supraîncărcat (429), reia la " + ora_scurta(s["reluare"])
                            if s.get("supraincarcare") else
                            text_limita(s.get("lucrator"), s["model_limita"], s["reluare"])
                            if s.get("model_limita") else "limită, reia la " + ora_scurta(s["reluare"]))
                elif s.get("faza") == "neconfirmat" and "Done" in status:
                    faza = "oprită, vezi „De decis”"
                elif s.get("faza") in ("tyto_deschis", "tyto_neverificat", "cli_lipsa") and "Done" in status:
                    faza = s["motiv"]
                elif self.asteapta_construirea(s) and "Done" in status:
                    faza = "gata; instalarea aplicației așteaptă Tyto închis"
                elif s.get("amanare") and s.get("faza") != "publicat" and "Done" in status:
                    faza = "amânată: " + s["amanare"]
                coada[nume] = (j["id"], faza)
            ordine = sorted(coada.items(), key=lambda x: (x[1][1] == "Success", -x[1][0]))
            parti = [f"#{id_} {nume} — {faza}" for nume, (id_, faza) in ordine[:4]]
            if len(ordine) > 4:
                parti.append(f"alte sarcini — {len(ordine) - 4}")
            # Sarcina 68: pornită, dar pe loc (benzi pe pauză, veghe oprită); doar din starea de acum a lui Pueue.
            pornita = (self.stari / "automat").exists() and not (self.echipa / "PAUZA").is_file()
            blocata = self.coada_blocata(date) if pornita and pueue_viu else []
            joburi = [{"id": id_, "eticheta": nume, "sarcina": nume.split("-", 1)[0],
                       "titlu": self.titlu(nume.split("-", 1)[0]), "stare": faza}
                      for nume, (id_, faza) in ordine if faza != "Success"]
            if self.baza_atelier:
                active = {j["sarcina"] for j in joburi}
                for nr, st in self.stari_sarcini().items():
                    if nr not in active and self.fel_oprita(st):
                        joburi.append({"id": None, "eticheta": self.eticheta(nr), "sarcina": nr,
                                       "titlu": self.titlu(nr), "stare": "oprită, vezi „De decis”"})
                for a in self.asteptari():
                    nr = a["sarcina"]
                    if nr not in active:
                        joburi.append({"id": None, "eticheta": a["eticheta"], "sarcina": nr,
                                       "titlu": self.titlu(nr), "stare": a["motiv"] or "în așteptare"})
            for j in joburi:
                if (NUMAR.fullmatch(j["sarcina"]) and j["stare"] not in ("Running", "Failed", "Killed", "DependencyFailed")
                        and not j["stare"].startswith(("oprită", "Failed"))):
                    j["dependente"] = self.dependente_panou(j["sarcina"])
            self.tablou("coada", {"stare": stare_coada, "automat": (self.stari / "automat").exists(),
                                  "veghe": veghe, "blocata": blocata, "verificata": pueue_viu,
                                  "sursa": ora_pueue, "joburi": joburi})
            automat = "pornire automată" if (self.stari / "automat").exists() else "pornire manuală"
            nume_coada = "Coada atelierului" if self.baza_atelier else "Coada Pueue"
            antet = f"**{nume_coada}** ({stare_coada}, {automat}" + \
                (", veghe activă" if veghe else "") + f", {ora_pueue}): "
            randuri += ["", "- " + antet + ("; ".join(parti) if parti else "coada este goală") + "."]
        except (RuntimeError, subprocess.SubprocessError, OSError, ValueError, KeyError) as e:
            motiv = "daemon indisponibil"
            if acces_pueue_refuzat(e):
                motiv = "acces refuzat la socketul Pueue"
            randuri += ["", f"- **Coada Pueue** ({ora_sursa()}): {motiv}."]
            self.tablou("coada", {"stare": motiv, "automat": (self.stari / "automat").exists(),
                                  "verificata": False, "joburi": None})
            if nota := getattr(self, "nota_stare", None):
                randuri.append(f"- {nota}")
                coada = self.tablou_salvat().get("coada") or {}
                joburi = coada.get("joburi") or []
                if joburi:
                    randuri.append("  - Ultimele sarcini din tablou: " + ", ".join(
                        str(j.get("titlu") or j.get("eticheta") or "?") for j in joburi[:4]
                    ) + ".")
        randuri[:0] = ["# Stare Cognito", "", *self.de_decis(pueue=date_pueue if pueue_viu else None, predari=predari), ""]
        randuri += self.rezumat_asteptari(time.time())
        randuri += self.rezumat_alegeri()
        tsv = self.sursa_consum()
        tokeni = Counter()
        necunoscut = total = 0
        if tsv.exists():
            prag = acum.date() - timedelta(days=6)
            with tsv.open(encoding="utf-8") as f:
                for r in csv.DictReader(f, delimiter="\t"):
                    try:
                        zi = datetime.fromisoformat(r["data"]).date()
                    except (ValueError, TypeError, KeyError):
                        continue
                    if prag <= zi <= acum.date():
                        total += 1
                        if (r.get("tokeni") or "").isdigit():
                            tokeni[r["lucrator"]] += int(r["tokeni"])
                        else:
                            necunoscut += 1
        pe_lucrator = ", ".join(f"{n} {v}" for n, v in sorted(tokeni.items()))
        suma = f"{sum(tokeni.values())} tokeni în {total} {'rulare' if total == 1 else 'rulări'}"
        if pe_lucrator:
            suma += f" ({pe_lucrator})"
        if necunoscut:
            suma += f", {necunoscut} fără număr de tokeni"
        try:
            grupuri = self.consum_pe_modele(acum=acum)
            rand_modele = self.rand_consum_modele(grupuri)
        except (OSError, ValueError) as e:
            rand_modele = f"- **Consum pe model, 7 zile** — indisponibil ({e})."
        return "\n".join([*randuri, f"- **Consum coadă, ultimele 7 zile** — {suma}.", rand_modele, ""])


# --- Panoul de control (sarcina 47) ------------------------------------------------------------
# Fiecare acțiune a paginii e o comandă fixă a dirijorului; pagina nu poate rula nimic altceva.
# `fel` = felurile de la „Deciziile cozii” pe care se poate face acțiunea (None: oricând).
ACTIUNI_PANOU = {
    "porneste": {"fel": None},
    "opreste": {"fel": None},
    "ciorna": {"fel": None},
    "confirma_agent": {"fel": None},
    "aproba": {"fel": ("aproba",)},
    "reia": {"fel": ("reia", "construire", "commit", "pornire", "publicare_git")},
    "reia_forteaza": {"fel": ("oprita", "commit", "eroare", "pornire")},
    "fara_commit": {"fel": ("commit", "publicare_imposibila")},
    "inchide": {"fel": ("reia", "construire", "oprita", "eroare", "antet", "pornire", "publicare_imposibila")},
    # Sarcina 160: oprirea unei singure lucrări care rulează și rotirea jurnalului la cerere (implicit proba).
    "opreste_lucrarea": {"fel": None},
    "roteste_jurnalul": {"fel": None},
}
LIMITA_MOTIV = 300
FONTURI_PANOU = re.compile(r"(?:manrope|cormorant-garamond)-latin(?:-ext)?-[0-9]{3}-normal\.woff2")


class Panou:
    """Datele și acțiunile panoului, fără HTTP (ca să se poată proba direct)."""

    def __init__(self, dirijor, cod, port):
        self.d = dirijor
        self.cod = cod
        self.port = port
        self.actiune = threading.Lock()
        self.reimprospatare = threading.Lock()
        self.ultima = None                       # {ora, actiune, ok, text}
        self.nota_stare = None
        self.tyto_neverificat = None

    def origini(self):
        return {f"http://{g}:{self.port}" for g in (GAZDA_PANOU, "localhost")}

    def tablou(self):
        return self.d.tablou_salvat()

    def date(self):
        """tablou.json, plus ciornele și ultima acțiune a paginii."""
        date = self.tablou()
        date["ciorne"] = self.d.ciorne()
        date["panou"] = {"ultima_actiune": self.ultima, "acum": time.time(), "nota_stare": self.nota_stare}
        if self.nota_stare:
            date["de_decis"] = [d for d in date.get("de_decis", [])
                                if d["fel"] not in ("tyto_scrie", "inchide_tyto", "tyto_neverificat")]
            if self.tyto_neverificat:
                date["de_decis"].append(self.tyto_neverificat)
            date["de_facut_andrei"] = [d["pentru_andrei"] for d in date["de_decis"] if d.get("pentru_andrei")]
            varsta = self.d.vechime_tablou()
            date["vechime_secunde"] = max(0, round(varsta)) if varsta is not None else None
        if self.d.baza_atelier:
            date["statistici"] = self.d.baza_atelier.statistici()
        try:
            date["sfat"] = self.d.sfat_panou(date, date["panou"]["acum"])
        except (OSError, ValueError) as e:
            print(f"Dirijor: sfatul din panou nu s-a putut calcula: {e}", file=sys.stderr)
            date["sfat"] = {"lipsa": True}
        self.reimprospateaza()
        return date

    def reimprospateaza(self, forteaza=False):
        """Rescrie tablou.json (prin `stare`) dacă e mai vechi de 30 s, într-un fir separat, câte unul odată."""
        vechime = self.d.vechime_tablou()
        if not forteaza and vechime is not None and vechime < 30:
            return
        if not self.reimprospatare.acquire(blocking=False):
            return

        def ruleaza():
            try:
                d = Dirijor(self.d.radacina)
                d.stare()
                self.tyto_neverificat = next((x for x in d._tablou.get("de_decis", [])
                                               if x["fel"] == "tyto_neverificat"), None)
                self.nota_stare = d.nota_stare
            except Exception as e:                          # panoul rămâne pornit
                print(f"Panou: stare indisponibilă: {e}", flush=True)
            finally:
                self.reimprospatare.release()
        threading.Thread(target=ruleaza, daemon=True).start()

    def argumente(self, cerere):
        """Comanda dirijorului pentru o cerere {actiune, sarcina?, motiv?}; ValueError dacă nu e permisă."""
        if not isinstance(cerere, dict):
            raise ValueError("Cerere nevalidă.")
        actiune = cerere.get("actiune")
        if not isinstance(actiune, str) or actiune not in ACTIUNI_PANOU:      # sarcina 69: [] nu e o cheie
            raise ValueError("Acțiune necunoscută.")
        if actiune in ("porneste", "opreste"):
            return [actiune]
        if actiune == "roteste_jurnalul":
            proba = cerere.get("proba", True)
            if not isinstance(proba, bool):
                raise ValueError("proba e adevărat sau fals.")
            return ["roteste-jurnalul", "--proba"] if proba else ["roteste-jurnalul"]
        nr = cerere.get("sarcina")
        if not isinstance(nr, str) or not NUMAR.fullmatch(nr):
            raise ValueError("Număr de sarcină nevalid.")
        if actiune == "ciorna":
            if nr not in {c["sarcina"] for c in self.d.ciorne()}:
                raise ValueError(f"Nu există ciorna {nr}.")
            return ["ciorna", nr]
        if actiune == "confirma_agent":
            agent, motiv = cerere.get("agent"), cerere.get("motiv") or ""
            if not isinstance(agent, str) or agent not in FURNIZORI:
                raise ValueError("Alege un agent cunoscut.")
            if not isinstance(motiv, str) or len(motiv) > LIMITA_MOTIV:
                raise ValueError(f"Motivul trebuie să fie text de cel mult {LIMITA_MOTIV} de caractere.")
            return ["confirma-agent", nr, f"--agent={agent}", f"--motiv={motiv}"]
        if actiune == "opreste_lucrarea":
            # Pe starea de acum: lucrarea trebuie să ruleze chiar acum (jobul ei ține lucru.lock).
            if self.d.pid_lucrare(nr) is None:
                raise ValueError(f"Lucrarea {nr} nu rulează acum (veghea și paza datelor nu se opresc de aici).")
            return ["opreste-lucrarea", nr]
        # Sarcina 69: pe starea de acum a sarcinii, nu pe tablou.json (vechi de până la 30 s: sarcina poate fi
        # reluată din Terminal între timp).
        if not self.d.feluri_de_decis(nr) & set(ACTIUNI_PANOU[actiune]["fel"]):
            raise ValueError(f"Sarcina {nr} nu așteaptă această decizie.")
        if actiune == "reia":
            return ["reia", nr]
        if actiune == "reia_forteaza":
            return ["reia", nr, "--forteaza"]
        if actiune == "fara_commit":
            forteaza = cerere.get("forteaza", False)
            if not isinstance(forteaza, bool):
                raise ValueError("forteaza e adevărat sau fals.")
            return ["reia", nr, "--fara-commit"] + (["--forteaza"] if forteaza else [])
        motiv = " ".join(str(cerere.get("motiv") or "").split())
        if not motiv:
            raise ValueError("Aprobarea cere motivul." if actiune == "aproba" else "Închiderea cere motivul.")
        if len(motiv) > LIMITA_MOTIV:
            raise ValueError(f"Motivul are peste {LIMITA_MOTIV} de caractere.")
        return [actiune, nr, f"--motiv={motiv}"]        # un motiv cu „-” în față nu e luat drept opțiune

    def executa(self, argumente):
        """Rulează comanda dirijorului; întoarce (reușit, textul afișat)."""
        try:
            r = comanda(*self.d.cli, *argumente, timeout=900, stdin=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError) as e:
            return False, f"Comanda nu a rulat: {e}"
        text = "\n".join(x for x in (r.stdout.strip(), r.stderr.strip()) if x)
        return r.returncode == 0, text[-2000:] or ("Gata." if r.returncode == 0 else "Eșuată, fără mesaj.")

    def actioneaza(self, cerere):
        argumente = self.argumente(cerere)
        if not self.actiune.acquire(blocking=False):
            raise BlockingIOError("Altă acțiune rulează încă; încearcă după ea.")
        try:
            ok, text = self.executa(argumente)
        finally:
            self.actiune.release()
        self.ultima = {"ora": time.time(), "actiune": cerere["actiune"], "sarcina": cerere.get("sarcina"),
                       "ok": ok, "text": text}
        self.reimprospateaza(forteaza=True)
        return ok, text


class ServerPanou(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, adresa, panou, leaga=True):
        self.panou = panou
        super().__init__(adresa, CererePanou, bind_and_activate=leaga)
        if not panou.port:                       # portul 0, în probe: cel ales de sistem
            panou.port = self.server_address[1]


class CererePanou(BaseHTTPRequestHandler):
    server_version = "Cognito"
    sys_version = ""

    def log_message(self, format, *args):
        if self.command == "POST":
            print(f"Panou {ora_locala():%d.%m %H:%M:%S}: {format % args}", flush=True)

    def raspunde(self, cod, corp, tip="application/json; charset=utf-8", nonce=None):
        if not isinstance(corp, bytes):
            corp = json.dumps(corp, ensure_ascii=False).encode("utf-8")
        self.send_response(cod)
        self.send_header("Content-Type", tip)
        self.send_header("Content-Length", str(len(corp)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; connect-src 'self'; font-src 'self'; "
                         f"style-src 'unsafe-inline'; script-src 'nonce-{nonce or 'x'}'; img-src 'self' data:; "
                         "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(corp)

    def gazda_buna(self):
        """Doar Host 127.0.0.1/localhost cu portul panoului (pază contra DNS rebinding)."""
        panou = self.server.panou
        return f"http://{self.headers.get('Host', '')}" in panou.origini()

    def do_GET(self):
        if not self.gazda_buna():
            return self.raspunde(403, {"eroare": "Gazdă nepermisă."})
        panou = self.server.panou
        cale = self.path.split("?", 1)[0]
        if cale == "/":
            nonce = secrets.token_urlsafe(16)
            try:
                pagina = PAGINA_PANOU.read_text(encoding="utf-8")
            except OSError:
                return self.raspunde(500, {"eroare": "Lipsește panou.html."})
            pagina = pagina.replace("__COD_PANOU__", panou.cod).replace("__NONCE__", nonce)
            return self.raspunde(200, pagina.encode("utf-8"), "text/html; charset=utf-8", nonce)
        if cale == "/date":
            return self.raspunde(200, panou.date())
        if cale.startswith("/fonturi/") and FONTURI_PANOU.fullmatch(cale[9:]):
            f = panou.d.radacina.parent / "Tyto-nou" / "fonturi" / cale[9:]
            if f.is_file():
                return self.raspunde(200, f.read_bytes(), "font/woff2")
        return self.raspunde(404, {"eroare": "Nu există."})

    def do_POST(self):
        panou = self.server.panou
        if not self.gazda_buna():
            return self.raspunde(403, {"eroare": "Gazdă nepermisă."})
        # Sarcina 69: Origin e obligatoriu (browserul îl trimite la orice POST; pagina panoului, din origini()).
        if self.headers.get("Origin") not in panou.origini():
            return self.raspunde(403, {"eroare": "Cerere din altă pagină."})
        if self.headers.get("Sec-Fetch-Site") not in (None, "same-origin"):
            return self.raspunde(403, {"eroare": "Cerere din altă pagină."})
        if not hmac.compare_digest(self.headers.get("X-Cod-Panou", "").encode(), panou.cod.encode()):
            return self.raspunde(403, {"eroare": "Cod lipsă sau greșit; reîncarcă pagina."})
        if self.path != "/actiune":
            return self.raspunde(404, {"eroare": "Nu există."})
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            return self.raspunde(415, {"eroare": "Se așteaptă JSON."})
        try:
            lungime = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            lungime = -1
        if not 0 < lungime <= 4096:
            return self.raspunde(413, {"eroare": "Cerere prea mare sau goală."})
        cerere = obiect(self.rfile.read(lungime).decode("utf-8", errors="replace"))
        try:
            ok, text = panou.actioneaza(cerere)
        except ValueError as e:
            return self.raspunde(400, {"eroare": str(e)})
        except BlockingIOError as e:
            return self.raspunde(409, {"eroare": str(e)})
        return self.raspunde(200, {"ok": ok, "text": text})


def parser_cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dosar", type=Path, default=COGNITO)
    parser.add_argument("comanda", choices=("adauga", "porneste", "reia", "inchide", "stare", "opreste",
                                            "ciorna", "panou", "aproba", "consum-modele", "roteste-jurnalul", "adauga-raport",
                                            "adauga-mesaj", "jurnal", "opreste-lucrarea", "_ruleaza", "_pazeste", "_stare", "_veghe",
                                            "_panou", "confirma-agent"),
                        metavar="{porneste,adauga,reia,aproba,inchide,stare,opreste,opreste-lucrarea,ciorna,panou,"
                                "confirma-agent,consum-modele,roteste-jurnalul,adauga-mesaj,jurnal}")
    parser.add_argument("numere", nargs="*")
    parser.add_argument("--forteaza", action="store_true",
                        help="reia: după controlul tău, și o sarcină care poate avea scrieri")
    parser.add_argument("--fara-planificare", action="store_true",
                        help="porneste: ține veghea în prim-plan, fără să modifice modul automat sau să planifice la pornire")
    parser.add_argument("--fara-commit", action="store_true",
                        help="reia: sarcina al cărei commit în aplicație n-a mers merge mai departe fără el")
    parser.add_argument("--motiv", default="", help="Motivul închiderii, aprobării sau alegerii agentului.")
    parser.add_argument("--agent", choices=tuple(FURNIZORI), help="confirma-agent: agentul ales pentru sarcină")
    parser.add_argument("--executie", help=argparse.SUPPRESS)
    parser.add_argument("--banda", choices=tuple(NUME_BANDA), help=argparse.SUPPRESS)   # pus de adauga
    parser.add_argument("--proba", action="store_true",
                        help="roteste-jurnalul: doar spune ce intrări ar muta, fără să scrie nimic")
    parser.add_argument("--acum", help="roteste-jurnalul: ora de referință („AAAA-LL-ZZ HH:MM”), pentru probe pe copii")
    parser.add_argument("--pentru", choices=DESTINATARI, help="jurnal: intrările noi pentru acest destinatar (și toți)")
    parser.add_argument("--de-la", help="jurnal: numărul ultimei intrări citite sau „mea” (implicit)")
    return parser


def main():
    parser = parser_cli()
    a = parser.parse_args()
    if a.fara_planificare and a.comanda != "porneste":
        parser.error("--fara-planificare se folosește cu porneste.")
    try:
        d = Dirijor(a.dosar.expanduser().resolve())
    except AtelierGresit as e:
        print(f"Dirijor: {e}", file=sys.stderr)
        return 2
    d.banda_curenta = a.banda if a.comanda == "_ruleaza" else None
    try:
        if a.comanda == "adauga" and a.numere:
            d.adauga(a.numere)
        elif a.comanda == "porneste" and not a.numere:
            d.porneste(fara_planificare=a.fara_planificare)
        elif a.comanda == "reia" and len(a.numere) == 1:
            d.reia(a.numere[0], a.forteaza, a.fara_commit)
        elif a.comanda == "aproba" and len(a.numere) == 1:
            d.aproba(a.numere[0], a.motiv)
        elif a.comanda == "inchide" and len(a.numere) == 1:
            d.inchide(a.numere[0], a.motiv)
        elif a.comanda == "_ruleaza" and len(a.numere) == 1 and NUMAR.fullmatch(a.numere[0]):
            # Sarcina 160: SIGTERM (`opreste-lucrarea`) oprește doar lucrarea asta, cu paza datelor.
            if os.getpgrp() != os.getpid():
                os.setpgid(0, 0)
            os.environ[VAR_LUCRARE_PROCES] = uuid4().hex
            signal.signal(signal.SIGTERM, d.la_semnal)
            with urmareste_procesele_lucrarii(d._procese_observate), d.executie_sqlite(a.numere[0], a.executie) as ruleaza:
                return d.ruleaza(a.numere[0], amana=True) if ruleaza else 0
        elif a.comanda == "opreste-lucrarea" and len(a.numere) == 1:
            d.opreste_lucrarea(a.numere[0])
        elif a.comanda == "_pazeste" and len(a.numere) == 1 and NUMAR.fullmatch(a.numere[0]):
            return d.pazeste_amanat(a.numere[0])
        elif a.comanda == "_veghe" and not a.numere:
            d.veghe()
        elif a.comanda == "ciorna" and len(a.numere) == 1:
            d.ciorna(a.numere[0])
        elif a.comanda == "confirma-agent" and len(a.numere) == 1 and a.agent:
            d.confirma_agent(a.numere[0], a.agent, a.motiv)
        elif a.comanda == "panou" and not a.numere:
            d.porneste_daemon()
            (d.stari / "panou-oprit").unlink(missing_ok=True)
            d.asigura_panou()
            print(f"Panoul de control: {ADRESA_PANOU}")
        elif a.comanda == "_panou" and not a.numere:
            return d.panou()
        elif a.comanda in ("adauga-mesaj", "adauga-raport") and not a.numere:
            n = d.adauga_mesaj(sys.stdin.buffer.read().decode("utf-8"))
            print(f"Mesajul a intrat în jurnal (intrarea {n}).")
        elif a.comanda == "jurnal" and not a.numere and a.pentru:
            de_la = None if a.de_la in (None, "mea") else int(a.de_la) if a.de_la.isdigit() else a.de_la
            r = d.jurnal_pentru(a.pentru, de_la)
            for x in r["intrari"]:
                print(f"<!-- intrarea {x['intrare']} -->\n{x['text']}\n")
            print(f"De la intrarea {r['de_la']}: {cate_intrari(len(r['intrari']))} pentru {a.pentru}"
                  + (f", încă {r['mai_sunt']} (--de-la {r['urmatorul_de_la']})" if r["mai_sunt"] else "")
                  + f". Data viitoare: --de-la {r['urmatorul_de_la']}.", file=sys.stderr)
        elif a.comanda == "roteste-jurnalul" and not a.numere:
            acum = datetime.fromisoformat(a.acum) if a.acum else None
            if not a.proba:
                d.stari.mkdir(mode=0o700, parents=True, exist_ok=True)
            # De mână: pe rând cu veghea.
            with (nullcontext() if a.proba else lacat(d.stari / "veghe.lock")):
                r = d.roteste_jurnalul(acum, proba=a.proba)
            print("Jurnal: " + d.text_rotire(r))
            return 1 if r["rezultat"] in ("esuat", "renuntat") else 0
        elif a.comanda == "consum-modele" and not a.numere:
            print(d.text_consum_modele(d.consum_pe_modele()))
        elif a.comanda in ("stare", "_stare", "opreste") and not a.numere:
            if a.comanda == "_stare":
                # Callbackul aparține unui daemon deja pornit. La mutare nu mai scrie și nu recreează coada.
                if not d.stari.is_dir() or (d.stari / "servicii-oprite").exists():
                    return 0
            else:
                d.stari.mkdir(mode=0o700, parents=True, exist_ok=True)
            if a.comanda == "opreste":
                with lacat(d.stari / "coada.lock"):
                    if d.baza_atelier:
                        d.baza_atelier.suspenda_cereri()
                    print(d.pueue("pause", "--all").strip())
                    (d.stari / "automat").unlink(missing_ok=True)
                    (d.stari / "panou-oprit").touch()
            elif a.comanda == "_stare":
                # Apelul de la sfârșitul fiecărei sarcini (rulează cu codul de pe disc): ia sarcinile noi, dacă
                # pornirea e automată, ține veghea pe codul de pe disc și curăță copiile de lucru publicate.
                for pas in (d.planifica, d.asigura_veghe, d.asigura_panou, d.curata_copii):
                    try:
                        pas()
                    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyError) as e:
                        print(f"Dirijor ({pas.__name__}): {e}", file=sys.stderr)
            cale = d.stare()
            if a.comanda == "opreste":
                d.asteapta_oprirea_panoului()
            if a.comanda == "stare":
                if d.nota_stare:
                    print(d.nota_stare, file=sys.stderr)
                    for punct in d._tablou.get("de_decis", []):
                        if punct["fel"] == "tyto_neverificat":
                            print(punct["motiv"], file=sys.stderr)
                print(cale.read_text(encoding="utf-8"), end="")
        else:
            parser.error("adauga cere numere de sarcini. reia, aproba, inchide, opreste-lucrarea și ciorna cer un "
                         "singur număr. confirma-agent cere un număr și --agent.")
    except (OSError, ValueError, RuntimeError, sqlite3.Error, subprocess.SubprocessError, OpritaDeAndrei) as e:
        print(f"Dirijor: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
