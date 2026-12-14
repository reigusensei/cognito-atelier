#!/usr/bin/env python3
"""Probe izolate pentru dirijor. Toate scrierile merg în /tmp."""
from concurrent.futures import ThreadPoolExecutor
import contextlib
import csv
import fcntl
import gzip
from datetime import datetime
import io
import json
import os
import re
from pathlib import Path
import shlex
import shutil
import signal
import subprocess
import sqlite3
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import atelier_db
import dirijor
from test_sprijin import ECHIPA_SURSA, FARA_SISTEM, SISTEM, init_git
from dirijor import COLOANE_VECHI, Dirijor, SCRIPT, VERDICTE, aplica_corectie, reluare_la
from dirijor import PROBA_ELECTRON as PROBA_ELECTRON_NUME

# Probele nu trimit notificări, nu pornesc panoul pe portul real și nu întreabă CodexBar-ul real.
os.environ.update({"COGNITO_FARA_ANUNT": "1", "COGNITO_FARA_PANOU": "1", "COGNITO_CODEXBAR": ""})

PROBA_LIMITA_CLAUDE = Path(__file__).with_name("proba_limita_claude.jsonl")

LUCRATOR = r"""
import json, os, sys, time
from pathlib import Path

def emit(**event):
    print(json.dumps(event), flush=True)

mode = os.environ["COGNITO_PROBA"]
worker = Path(sys.argv[0]).name
args = sys.argv[1:]
if not any(a in ("exec", "-p") or a.startswith("-p=") for a in args):
    sys.exit(1)
verificare = "--json-schema" in args or "--output-schema" in args
observatii = Path(os.environ.get("COGNITO_PROBA_APELURI", "apeluri")).parent
calls = Path("apeluri") if verificare else observatii / "apeluri"
intrare = sys.stdin.read() if verificare and args[-1] != "Răspunsul" else ""
with calls.open("a") as f:
    f.write(json.dumps(args) + "\n")
limited = mode in ("ora", "fara_ora", "429") and len(calls.read_text().splitlines()) == 1
if not verificare and os.environ.get("COGNITO_PROBA_LUCRU"):
    # Ce „lucrează” agentul în probă (sarcina 58: schimbă fișiere în depozitul aplicației).
    exec(Path(os.environ["COGNITO_PROBA_LUCRU"]).read_text())
if not verificare and mode in ("agatat", "agatat_scrie"):
    # Sarcina 160: o lucrare blocată, cu un proces-nepot (ca uneltele pornite de agent).
    import subprocess
    if mode == "agatat_scrie":
        Path("Sistem/cognito.db").write_text("scrisă de lucrarea oprită")
    nepot = subprocess.Popen(["sleep", "300"])
    (observatii / f"nepot-{worker}.pid").write_text(str(nepot.pid))
    (observatii / f"pornit-{worker}").touch()
    time.sleep(300)
if not verificare and mode == "desprins":
    import subprocess
    for tip in ("grup", "sesiune", "sistem"):
        # Intermediarul iese, iar procesul lung rămâne adoptat de sistem.
        cod = "import shutil, subprocess, sys; tip = sys.argv[1];" \
              " argv = [shutil.which('node'), '-e', 'setTimeout(() => {}, 300000)'] if tip == 'sesiune'" \
              " else ['/bin/sleep', '300'];" \
              " p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL," \
              " stderr=subprocess.DEVNULL, start_new_session=tip != 'grup'); print(p.pid)"
        pid = subprocess.check_output([sys.executable, "-c", cod, tip], text=True).strip()
        (observatii / f"nepot-{worker}-{tip}.pid").write_text(pid)
    (observatii / f"pornit-{worker}").touch()
    time.sleep(300)
if mode == "lent":
    # Fereastra de lucru a fiecărui apel, ca probele benzilor să vadă ce a rulat deodată.
    inceput = time.time()
    time.sleep(1.5)
    with (observatii / "ferestre").open("a") as f:
        f.write(json.dumps([worker, inceput, time.time()]) + "\n")
if not verificare and mode == "esec":
    sys.exit(1)
if not verificare and mode == "esec_scrie":
    Path("Lucru").mkdir(exist_ok=True)
    Path("Lucru/jumatate.md").write_text("scris")
    sys.exit(1)
if not verificare and mode == "scrie_date":
    Path("Sistem/.copii").mkdir(parents=True, exist_ok=True)
    Path("Sistem/.copii/cognito-2026-01-01T00-00-00-000000.db").write_text("starea dinainte")
    Path("Sistem/cognito.db").write_text("stricată")
if verificare:
    apel = len(calls.read_text().splitlines())
    imagini = []
    if worker == "claude":
        schema = json.loads(args[args.index("--json-schema") + 1])
    else:
        optiune = "--json-schema" if worker == "agy" else "--output-schema"
        schema = json.loads(Path(args[args.index(optiune) + 1]).read_text())
    import re
    # API-ul refuză cheile de schemă cu alte caractere (400 la Claude).
    assert all(re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}", k) for k in schema["properties"]), schema["properties"]
    cheie = next(iter(schema["properties"]))
    if worker == "agy":
        assert args[0] == "-p=" and "--mode" in args and args[args.index("--mode") + 1] == "plan"
        assert "write_file(**)" in args[args.index("--settings") + 1]
        assert Path(args[args.index("--json-schema") + 1]).is_file()
        prompt = json.loads(intrare)["message"]["content"]
        sesiune = args[args.index("--conversation") + 1] if "--conversation" in args else None
    elif worker == "claude":
        assert args[args.index("--tools") + 1] == ""
        assert json.loads(args[args.index("--settings") + 1]) == {"autoMemoryEnabled": False}
        json.loads(args[args.index("--json-schema") + 1])
        blocuri = json.loads(intrare)["message"]["content"]
        prompt = blocuri[0]["text"]
        imagini = [b for b in blocuri if b["type"] == "image"]
        sesiune = args[args.index("--resume") + 1] if "--resume" in args else None
    else:
        assert "read-only" in " ".join(args)
        sesiune = args[args.index(args[-2])] if "resume" in args else None
        prompt = args[-1] if sesiune else intrare
        imagini = [args[i + 1] for i, x in enumerate(args) if x == "-i"]
    Path(f"prompt-{apel}.txt").write_text(prompt)
    corectie = prompt.startswith("Răspunsul anterior")
    if corectie:
        assert sesiune and "## Pachetul" not in prompt
        faza_chei = Path("etapa").read_text() == "1"
    else:
        assert sesiune is None and "## Pachetul" in prompt
        assert "p069.png" in prompt and Path("p069.png").is_file()
        assert str(Path.cwd().resolve()) not in prompt
        if worker != "agy":
            assert len(imagini) == 1
        faza_chei = "Etapa 1" in prompt
        assert Path("propunere.json").exists() != faza_chei
        assert ("## Propunerea" in prompt) != faza_chei
        Path("etapa").write_text("1" if faza_chei else "2")
    if faza_chei:
        doc = {cheie: {"cheia_din_sursa": "AC"}}
    else:
        assert f'"{cheie}": "AC"' in prompt or corectie
        doc = {cheie: {"verdict": "ok", "motiv": "Probă", "pagina": 69, "variante_corectate": None}}
        if mode == "schimba_cheia":
            doc[cheie]["cheia_din_sursa"] = "AB"
        if mode == "corectura":
            doc[cheie].update(verdict="corectura", variante_corectate=[
                {"litera": "B", "text": "Nou", "corecta": True, "justificare": "Sursa", "pagina": 69}])
    text = json.dumps(doc)
    structurat = doc
    if mode == "json_rau" and apel == 1:
        text, structurat = "nu e JSON", None
    refuz = []
    if (mode == "refuz" and apel == 1) or (mode == "refuz_comparatie" and apel == 2):
        refuz = [{"action": "read_file"}]
    if mode == "gol" or (mode == "gol_comparatie" and not faza_chei):
        text, structurat = "  ", None
    uz = {"input_tokens": 30, "cache_read_tokens": 20, "output_tokens": 10,
          "thinking_tokens": 3, "total_tokens": 40}
    if mode == "partial":
        emit(event="step_update", step_update={"step_index": 1, "state": "DONE", "usage": uz})
        sys.exit(1)
    if worker == "agy":
        emit(event="step_update", step_update={"step_index": 1, "state": "DONE", "usage": uz})
        emit(event="result", result={"conversation_id": "sesiune-agy", "status": "SUCCESS",
                                     "response": text, "structured_output": structurat,
                                     "usage": uz, "denied_actions": refuz})
    elif worker == "claude":
        emit(type="assistant", session_id="sesiune-claude",
             message={"id": f"m{apel}", "usage": {"input_tokens": 30, "output_tokens": 10}})
        emit(type="result", subtype="success", is_error=False, session_id="sesiune-claude", result=text,
             structured_output=structurat, usage={"input_tokens": 30, "output_tokens": 10})
    else:
        emit(type="thread.started", thread_id="sesiune-codex")
        emit(type="item.completed", item={"type": "agent_message", "text": text})
        emit(type="turn.completed", usage={"input_tokens": 30, "output_tokens": 10})
elif worker == "codex":
    emit(type="thread.started", thread_id="sesiune-codex")
    if limited and mode == "429":
        # Codex, 12.12, 18:27: supraîncărcare la OpenAI, cu cota contului departe de limită.
        emit(type="error", message="exceeded retry limit, last status: 429 Too Many Requests")
        emit(type="turn.failed", error={"message": "exceeded retry limit, last status: 429 Too Many Requests"},
             usage={"input_tokens": 2, "output_tokens": 0})
        sys.exit(1)
    if limited:
        reason = "Usage limit; try again at 23:59" if mode == "ora" else "Usage limit"
        emit(type="turn.failed", error={"message": reason}, usage={"input_tokens": 2, "output_tokens": 0})
        sys.exit(1)
    emit(type="item.completed", item={"type": "agent_message", "text": "Rezultat Codex\nREZULTAT: făcut"})
    emit(type="turn.completed", usage={"input_tokens": 10, "cached_input_tokens": 3,
                                      "output_tokens": 5, "reasoning_output_tokens": 2})
elif worker == "claude" and mode == "limita_claude" and len(calls.read_text().splitlines()) == 1:
    # Rezultatul real de la 20:42 (11.12), cu resetsAt mutat peste o oră ca proba să nu depindă de ceas.
    real = Path(os.environ["COGNITO_PROBA_LIMITA"]).read_text()
    print(real.replace("1797016800", str(int(time.time()) + 3600)), end="", flush=True)
    sys.exit(1)
elif worker == "claude":
    # Ca CLI-ul real: evenimentul init spune modelul (aliasul din --model, rezolvat), apoi rezultatul.
    model = args[args.index("--model") + 1] if "--model" in args else "opus"
    emit(type="system", subtype="init", session_id="sesiune-claude",
         model={"opus": "claude-opus-5-5", "sonnet": "claude-sonnet-5-5"}.get(model, model))
    emit(type="result", subtype="success", is_error=False, session_id="sesiune-claude",
         result={"nefacut": "Nu am lucrat.\n\n**REZULTAT: nefăcut — fără Bash**", "fara_linie": "Am terminat.",
                 "andrei": "Detalii tehnice.\n\n**PENTRU ANDREI:** Tyto nou arată explicațiile. Nu ai nimic de "
                           "făcut.\nREZULTAT: făcut",
                 "nimic": "Detalii.\n\nPENTRU ANDREI: nimic nou\nREZULTAT: făcut"}.get(
             mode, "Rezultat Claude\nREZULTAT: făcut"), usage={"input_tokens": 10, "output_tokens": 5,
                                         "cache_read_input_tokens": 2})
else:
    emit(event="result", result={"conversation_id": "sesiune-agy", "status": "SUCCESS",
                                 "response": "Rezultat agy\nREZULTAT: făcut", "usage": {"total_tokens": 13}})
if mode == "oprire":
    (observatii / "rezultat-produs").touch()
    time.sleep(60)
"""


class PueueSimulat:
    """O coadă Pueue în memorie (sarcina 131): add cu --after, status --json, remove (doar joburi neîncepute, cu
    tot cu dependenții lor, ca Pueue) și ce ar porni acum."""

    def __init__(self):
        self.tasks, self.urmator, self.scoase = {}, 100, []

    def __call__(self, *args):
        if args[0] == "add":
            dupa, k = [], (args.index("--after") + 1 if "--after" in args else len(args))
            while k < len(args) and not args[k].startswith("--"):
                dupa.append(int(args[k]))
                k += 1
            self.urmator += 1
            self.tasks[str(self.urmator)] = {"id": self.urmator, "label": args[args.index("--label") + 1],
                                             "group": args[args.index("--group") + 1], "dependencies": dupa,
                                             "command": args[-1], "status": {"Queued": {}}}
            return str(self.urmator)
        if args[:2] == ("status", "--json"):
            return json.dumps({"groups": {}, "tasks": self.tasks})
        if args[0] == "remove":
            for i in args[1:]:
                assert "Queued" in self.tasks[i]["status"], i
                assert not any(int(i) in t["dependencies"] for k, t in self.tasks.items() if k not in args[1:]), i
            for i in args[1:]:
                del self.tasks[i]
            self.scoase += args[1:]
        return ""

    def status(self):
        return json.loads(self("status", "--json"))

    def job(self, eticheta, fel="Queued"):
        return next(i for i, t in self.tasks.items() if t["label"] == eticheta and fel in t["status"])

    def vechi(self, eticheta, dupa=(), fel="Queued"):
        self.urmator += 1
        self.tasks[str(self.urmator)] = {"id": self.urmator, "label": eticheta, "group": "lucru-codex",
                                         "dependencies": list(dupa), "status": {fel: {}}}
        return str(self.urmator)

    def porneste(self, i):
        self.tasks[i]["status"] = {"Running": {}}

    def termina(self, i):
        self.tasks[i]["status"] = {"Done": {"result": "Success"}}

    def gata(self):
        """Joburile pe care Pueue le-ar porni acum: neîncepute, cu toate dependențele terminate."""
        return [i for i, t in self.tasks.items() if "Queued" in t["status"]
                and all("Done" in self.tasks[str(d)]["status"] for d in t["dependencies"] if str(d) in self.tasks)]


class ProbeDirijor(unittest.TestCase):
    def setUp(self):
        self.dosar = Path(tempfile.mkdtemp(prefix="cognito-dirijor-", dir="/tmp"))
        self.addCleanup(shutil.rmtree, self.dosar, ignore_errors=True)
        for args in (("init", "-q", "-b", "main"), ("config", "user.name", "Probă"),
                     ("config", "user.email", "proba@example.invalid"),
                     ("commit", "-qm", "Pornirea probei", "--allow-empty")):
            subprocess.run(["git", "-C", str(self.dosar), *args], check=True, capture_output=True)
        (self.dosar / ".git/info/exclude").write_text(
            "apeluri\nferestre\nrtk_db\nrezultat-produs\nnepot-*.pid\npornit-*\nbin/\nLucru/rtk/\nEchipa/Coada/stare/\n*.lock\n*.db*\n")
        self.d = Dirijor(self.dosar)
        self.d.coada.mkdir(parents=True)
        self.d.stari.mkdir()
        (self.d.coada / "_comun.md").write_text("Reguli de probă.\n")
        binare = self.dosar / "bin"
        binare.mkdir()
        for worker in ("codex", "claude", "agy"):
            self.executabil(binare / worker, LUCRATOR)
        self.executabil(binare / "pgrep", "raise SystemExit(1)\n")
        self.executabil(binare / "ccusage", """import json, sys
assert '--json' in sys.argv and 'session' in sys.argv
sessions = [{"sessionId": "sesiune-codex", "totalTokens": 42},
            {"sessionId": "alta-sesiune", "totalTokens": 9000}] if sys.argv[1] == "codex" else []
print(json.dumps({"sessions": sessions}))
""")
        env = patch.dict(os.environ, {"PATH": f"{binare}:{os.environ['PATH']}", "COGNITO_PROBA": "succes",
                                      "COGNITO_PROBA_APELURI": str(self.dosar / "apeluri")})
        env.start()
        self.addCleanup(env.stop)

    def executabil(self, cale, sursa):
        cale.write_text(f"#!{sys.executable}\n" + sursa)
        cale.chmod(0o700)

    def sarcina(self, nr="1", worker="codex", dupa="", extra=""):
        (self.d.coada / f"{nr}-proba.md").write_text(
            f"Lucrător: {worker}\nEfort: high\nDosar: {self.dosar}\nDepinde de: {dupa}\n{extra}\n# Probă\n"
        )

    def apeluri(self):
        return [json.loads(x) for x in (self.dosar / "apeluri").read_text().splitlines()]

    def consum(self):
        return (self.d.echipa / "Consum.tsv").read_text().splitlines()

    def randuri_consum(self):
        return list(csv.DictReader(self.consum(), delimiter="\t"))

    def test_302_timeout_opreste_descendentii_si_reia_o_data(self):
        self.sarcina(extra="Timp maxim: 20")
        self.executabil(self.dosar / "bin/codex", """
import json, os, subprocess, time
from pathlib import Path
copil = subprocess.Popen(["/bin/sleep", "15"], start_new_session=True)
observatii = Path(os.environ["COGNITO_PROBA_APELURI"]).parent
(observatii / "nepot-proba.pid").write_text(str(copil.pid))
print(json.dumps({"type": "thread.started", "thread_id": "sesiune-proba"}), flush=True)
if "resume" in __import__("sys").argv:
    (observatii / "pornit-reluare").touch()
time.sleep(5)
""")
        (self.d.stari / "automat").touch()
        self.d.salveaza("1", {"faza": "in_lucru", "inceput": time.time() - 13 * 60,
                              "timp_maxim": 20, "estimare_minute": 6})
        job = {"tasks": {"1": {"label": "1-proba", "status": {"Running": {}}, "id": 1},
                         "2": {"label": "2-alta", "status": {"Running": {}}, "id": 2}}}
        with self.subTest("panou"):
            self.d._tablou = {}
            self.assertIn("estimat 6", self.d.motiv_repaus(job)[0])
            self.d.de_decis(job)
            self.assertIn("intepenita", [d["fel"] for d in self.d._tablou["de_decis"]])
        self.d.salveaza("1", {})
        with patch.object(self.d, "timp_maxim", return_value=0.02, create=True):
            for rezultat in (0, 1):
                self.assertEqual(self.d.ruleaza("1", amana=True), rezultat)
                stare = self.d.citeste_stare("1")
                self.assertEqual("timp_depasit", stare["incercari"][-1]["rezultat"])
                self.assertGreaterEqual(stare["incercari"][-1]["durata"], 1.2)
                nepot = int((self.dosar / "nepot-proba.pid").read_text())
                self.assertIsNone(dirijor.info_proces(nepot))
        self.assertTrue((self.dosar / "pornit-reluare").exists())
        self.assertEqual("neconfirmat", stare["faza"])
        self.assertIn("de două ori", stare["motiv"])
        self.assertEqual(["timp_depasit"] * 2, [r["rezultat"] for r in self.randuri_consum()])
        self.assertIn("de două ori", "\n".join(self.d.de_decis()))

    def test_302_verificarea_reincearca_de_doua_ori_dar_scrierile_opresc(self):
        self.pachet_verificare("succes", worker="claude")
        self.executabil(self.dosar / "bin/claude", """
import json
print(json.dumps({"type": "system", "subtype": "init", "session_id": "sesiune-proba"}))
raise SystemExit(1)
""")
        for minute in (5, 15, None):
            with self.subTest(minute=minute):
                inceput = time.time()
                self.assertEqual(self.d.ruleaza("1", amana=True), 0 if minute else 1)
                stare = self.d.citeste_stare("1")
                if minute:
                    self.assertGreaterEqual(stare["reluare"], inceput + minute * 60)
                    self.assertLess(stare["reluare"], time.time() + minute * 60 + 1)
                    self.assertEqual("sesiune-proba", stare["sesiune"])
                    self.assertNotIn("1", self.d.gata_de_pornire()[0])
                    self.d.salveaza("1", {**stare, "reluare": time.time() - 1})
        self.assertEqual("neconfirmat", stare["faza"])
        self.assertTrue(stare["moarta"])
        self.assertEqual(3, len(stare["incercari"]))
        self.assertIn("oprită după trei încercări", "\n".join(self.d.de_decis()))
        self.sarcina("2", worker="codex", extra="Scrie în Sistem: da")
        with patch.dict(os.environ, {"COGNITO_PROBA": "esec_scrie"}):
            self.assertEqual(self.d.ruleaza("2", amana=True), 1)
        self.assertEqual("neconfirmat", self.d.citeste_stare("2")["faza"])
        self.assertFalse(self.d.citeste_stare("2")["fara_scrieri"])

    def test_302_sqlite_porneste_cu_tyto_deschis_sau_neverificat(self):
        self.sarcina("1", worker="claude", extra="Scrie în Sistem: da\nDate separate: lexic.json")
        self.d.salveaza("1", {"faza": "produs", "copie_baza": {"id": "dif", "fisiere": ["lexic.json"]}})
        self.d.marcaj("1").with_name("dif.json").write_text('{"fisiere": {"lexic.json": {}}}')
        for nr, cod in (("2", 0), ("3", 3)):
            with self.subTest(pgrep=cod):
                self.sarcina(nr, worker="claude", extra="Fel: import\nDate: sqlite")
                self.executabil(self.dosar / "bin/pgrep", "print('300 Tyto')\n" if cod == 0
                                 else f"raise SystemExit({cod})\n")
                with patch.object(self.d, "scoate_joburi_moarte"), patch.object(self.d, "adauga"):
                    self.assertEqual([nr], self.d.planifica(automat=False))
                self.assertFalse(self.d.scrie_acum(nr))
                self.assertEqual(0, self.d.ruleaza(nr, amana=True))
        self.assertEqual("publicat", self.d.citeste_stare("3")["faza"])
        self.assertIn("Nu pot verifica", self.d.citeste_asteptarea("1")["curent"][0])

    def test_apis_local_publica_candidati_o_singura_data_si_respecta_pauza(self):
        dosar = self.dosar / "Sistem/local"
        dosar.mkdir(parents=True)
        self.executabil(self.dosar / "bin/ollama", "raise SystemExit(99)\n")
        (dosar / "apis_local.py").write_text("""
import json, sys
from pathlib import Path
assert sys.argv[1:5] == ['--text-ocr', 'Texte cu spații', '--pagini', '51-57']
assert Path(sys.argv[-1]).read_text() == 'copie'
with Path('apeluri').open('a') as f:
    f.write(json.dumps(sys.argv[1:]) + '\\n')
print(json.dumps(dict(model='apis-local-v2:latest', pagini=[{'pagina': 51}],
                      secunde=0.25, tokeni_intrare=7, tokeni_iesire=5,
                      candidati=[{'potriviri_registru': []}], respinse=[])))
""", encoding="utf-8")
        registru = dosar.parent / "registru_apis.json"
        registru.write_text("copie", encoding="utf-8")
        (self.d.coada / "8-apis-local.md").write_text(
            "Tip: apis-local\nText OCR: Texte cu spații\nPagini: 51-57\n\n# Probă\n",
            encoding="utf-8",
        )
        pauza = self.d.echipa / "PAUZA"
        pauza.touch()
        with self.assertRaisesRegex(RuntimeError, "pauză"):
            self.d.ruleaza("8")
        pauza.unlink()
        self.assertEqual(self.d.ruleaza("8"), 0)
        self.assertEqual(self.d.ruleaza("8"), 0)
        self.assertEqual("publicat", self.d.citeste_stare("8")["faza"])
        self.assertEqual("12", self.randuri_consum()[0]["tokeni"])
        self.assertEqual(1, len(self.apeluri()))
        self.assertEqual("copie", registru.read_text(encoding="utf-8"))
        rezultat = self.d.marcaj("8").parent / "candidati.json"
        self.assertEqual("apis-local-v2:latest", json.loads(rezultat.read_text())["model"])

    def apis_local_proba(self, sursa):
        """Sarcina 146: o sarcină apis-local cu un apis_local.py de probă."""
        dosar = self.dosar / "Sistem/local"
        dosar.mkdir(parents=True)
        self.executabil(self.dosar / "bin/ollama", "raise SystemExit(99)\n")
        (dosar / "apis_local.py").write_text(sursa, encoding="utf-8")
        (dosar.parent / "registru_apis.json").write_text("copie", encoding="utf-8")
        (self.d.coada / "8-apis-local.md").write_text(
            "Tip: apis-local\nText OCR: Texte\nPagini: 7-50\n\n# Probă\n", encoding="utf-8")

    def test_146_apis_local_fara_rezultat_nu_poate_avea_scrieri(self):
        # Alt lucru, în paralel, schimbă fișiere în dosar cât rulează modelul local (ca la 134).
        self.apis_local_proba("from pathlib import Path\nPath('Lucru').mkdir(exist_ok=True)\n"
                              "Path('Lucru/alta-sarcina.md').write_text('altă sarcină')\n")
        self.assertEqual(self.d.ruleaza("8"), 1)
        stare = self.d.citeste_stare("8")
        self.assertEqual("neconfirmat", stare["faza"])
        self.assertTrue(stare["fara_scrieri"])
        self.assertNotIn("Fișiere schimbate", stare["motiv"])
        self.assertIn("jurnalul încercării e gol", stare["motiv"])
        with patch.object(self.d, "adauga"):
            self.d.reia("8")                              # fără --forteaza
        self.assertNotIn("faza", self.d.citeste_stare("8"))

    def test_146_stare_veche_apis_local_se_reia_fara_forteaza(self):
        # Starea lui 134, salvată înainte de reparație: fara_scrieri False.
        self.apis_local_proba("")
        self.d.salveaza("8", {"faza": "neconfirmat", "fara_scrieri": False, "incercari": [],
                              "motiv": "Fără rezultat terminal (cod CLI: 0). Fișiere schimbate: De_facut.md."})
        with patch.object(self.d, "adauga"):
            self.d.reia("8")
        self.assertNotIn("faza", self.d.citeste_stare("8"))

    def test_146_durata_din_ceas_nu_din_jurnalul_gol(self):
        self.apis_local_proba("import time\ntime.sleep(0.4)\n")
        self.assertEqual(self.d.ruleaza("8"), 1)
        self.assertGreaterEqual(self.d.citeste_stare("8")["incercari"][-1]["durata"], 0.35)

    def test_146_jurnal_inlocuit_in_timpul_rularii_se_recupereaza(self):
        stari = self.d.marcaj("8").parent
        self.apis_local_proba(f"""
import json
from pathlib import Path
for log in Path({str(stari)!r}).glob('*.log'):
    log.unlink()
    log.touch()
print(json.dumps(dict(model='apis-local-v2:latest', pagini=[{{'pagina': 7}}], secunde=0.1,
                      tokeni_intrare=1, tokeni_iesire=1, candidati=[], respinse=[])))
""")
        self.assertEqual(self.d.ruleaza("8"), 0)
        stare = self.d.citeste_stare("8")
        self.assertEqual("publicat", stare["faza"])
        self.assertIn("apis-local-v2", (stari / stare["log"]).read_text())
        self.assertTrue(stare["incercari"][-1]["jurnal_inlocuit"])

    def test_succes_si_consum_pe_incercare(self):
        tsv = self.d.echipa / "Consum.tsv"
        vechi = "2026-01-01 17:00\t0-vechi\tcodex\thigh\t900\t6"
        tsv.write_text(COLOANE_VECHI + "\n" + vechi + "\n")
        for nr, cli, asteptat in (("1", "codex", "15"), ("2", "claude", "17"), ("3", "agy", "13")):
            with self.subTest(cli=cli):
                self.sarcina(nr, cli)
                self.assertEqual(self.d.ruleaza(nr), 0)
                self.assertEqual(self.d.ruleaza(nr), 0)
                self.assertEqual(self.d.citeste_stare(nr)["faza"], "publicat")
                self.assertEqual(self.randuri_consum()[-1]["tokeni"], asteptat)
                self.assertEqual(self.randuri_consum()[-1]["rezultat"], "produs")
        # + coloana model (46b), ocoliri_rtk (62), asteptare_min și motiv_asteptare (159)
        self.assertEqual(self.consum()[1], vechi + "\t" * 12)
        codex = self.randuri_consum()[1]
        self.assertEqual([codex[k] for k in ("intrare_fara_cache", "cache", "iesire", "rationament")],
                         ["7", "3", "3", "2"])
        self.assertEqual(len(self.apeluri()), 3)
        evenimente = list(dirijor.estimari.obiecte_jsonl(self.d.stari / dirijor.ESTIMARI_ISTORIC))
        self.assertEqual([x["tip"] for x in evenimente], ["estimare", "rezultat"] * 3)
        self.assertEqual(evenimente[0]["id"], codex["incercare"])
        self.assertEqual(evenimente[1]["valori"]["tokeni_fara_cache"], 12)
        self.assertIn("workspace-write", self.apeluri()[0])
        self.assertIn('approval_policy="never"', self.apeluri()[0])
        self.assertIn("dontAsk", self.apeluri()[1])
        self.assertIn("--sandbox", self.apeluri()[2])

    def proba_limita(self, mod, text_limita):
        self.sarcina()
        os.environ["COGNITO_PROBA"] = mod
        ceas = time.time()
        asteptat = None

        def somn(secunde):
            nonlocal ceas, asteptat
            stare = self.d.citeste_stare("1")
            if asteptat is None:
                # Sarcina 146: sfârșitul încercării e ora ceasului dirijorului (aici, cel simulat).
                asteptat = reluare_la(text_limita, ceas)
                self.assertEqual(stare["reluare"], asteptat)
                self.assertEqual(len(self.apeluri()), 1)
            ceas = min(asteptat, ceas + secunde)
            self.assertLessEqual(secunde, 60)

        with patch("dirijor.time", SimpleNamespace(time=lambda: ceas, sleep=somn)), \
                patch.object(self.d, "stare"):
            self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertIsNotNone(asteptat)
        self.assertEqual(len(self.apeluri()), 2)
        self.assertIn("resume", self.apeluri()[1])
        self.assertIn("sesiune-codex", self.apeluri()[1])
        self.assertEqual([r["rezultat"] for r in self.randuri_consum()], ["limita", "produs"])
        self.assertEqual([r["tokeni"] for r in self.randuri_consum()], ["2", "15"])

    def test_limita_cu_ora(self):
        self.proba_limita("ora", "Try again at 23:59")
        acum = datetime(2026, 12, 10, 23, 50).timestamp()
        self.assertEqual(datetime.fromtimestamp(reluare_la("Try again at 00:17", acum)),
                         datetime(2026, 12, 11, 0, 17))

    def test_limita_fara_ora(self):
        self.proba_limita("fara_ora", "Usage limit")
        self.assertEqual(reluare_la("Usage limit", 100), 1900)

    def test_oprire_dupa_evenimentul_final(self):
        self.sarcina()
        comanda = [sys.executable, str(SCRIPT), "--dosar", str(self.dosar), "_ruleaza", "1"]
        env = {**os.environ, "COGNITO_PROBA": "oprire"}
        proc = subprocess.Popen(comanda, env=env, start_new_session=True)
        try:
            termen = time.monotonic() + 10
            while not (self.dosar / "rezultat-produs").exists():
                self.assertIsNone(proc.poll())
                self.assertLess(time.monotonic(), termen)
                time.sleep(0.01)
            self.assertEqual(self.d.citeste_stare("1")["faza"], "in_lucru")
        finally:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait(timeout=5)
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(len(self.apeluri()), 1)
        self.assertEqual(len(self.consum()), 2)
        f = self.d.marcaj("1").parent / "rezultat.md"
        self.assertEqual(f.read_text(), "Rezultat Codex\nREZULTAT: făcut\n")

        # Și o întrerupere între scrierea TSV și marcajul final poate fi reluată.
        stare = self.d.citeste_stare("1")
        stare.update(faza="produs", rezultat="Rezultat Codex\nREZULTAT: făcut")
        self.d.salveaza("1", stare)
        inainte = f.stat().st_mtime_ns
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(len(self.apeluri()), 1)
        self.assertEqual(len(self.consum()), 2)
        self.assertEqual(f.stat().st_mtime_ns, inainte)

    def test_dependente_pueue_si_tyto(self):
        self.sarcina("1", dupa="2, 3")
        self.sarcina("2", dupa="3")
        self.sarcina("3", extra="Scrie în Sistem: da\n")
        comenzi = []

        def pueue(*args):
            comenzi.append(args)
            return str(len(comenzi)) if args[0] == "add" else ""

        with patch.object(self.d, "porneste_daemon", return_value={"groups": {"default": {}}, "tasks": {}}), \
                patch.object(self.d, "pueue", side_effect=pueue), patch.object(self.d, "stare"):
            self.d.adauga(["1"])
        # Fiecare bandă (și grupul vechi) are câte o sarcină odată; banda de lucru, un grup pe agent.
        for grup in ("default", "date", "lucru-claude", "lucru-codex", "lucru-agy", "lucru-ollama"):
            self.assertIn(("parallel", "1", "--group", grup), comenzi)
        id3, id2, _ = (str(comenzi.index(c) + 1) for c in comenzi if c[0] == "add" and "--label" in c)
        trei, doi, unu = (c for c in comenzi if c[0] == "add" and "--label" in c)
        self.assertNotIn("--after", trei)
        self.assertEqual(trei[trei.index("--group") + 1], "date")                  # 3 scrie în Sistem/
        self.assertEqual(doi[doi.index("--group") + 1], "lucru-codex")
        self.assertEqual(doi[doi.index("--after") + 1:-2], (id3,))
        self.assertEqual(unu[unu.index("--after") + 1:-2], (id2, id3))
        self.assertEqual(comenzi[-1], ("start", "--all"))
        with patch("dirijor.tyto_deschis", return_value=True):
            with self.assertRaisesRegex(RuntimeError, "Tyto"):
                self.d.adauga(["3"])
            self.assertEqual(self.d.ruleaza("3"), 75)
        with patch("dirijor.shutil.which", return_value=None):
            self.assertEqual(self.d.ruleaza("3"), 127)
        # Sarcina 68 (defectul 5): oprită la „De decis”, nu „cli_lipsa”, pe care planifica o repornea mereu.
        self.assertEqual(self.d.citeste_stare("3")["faza"], "neconfirmat")
        self.assertIn("CLI lipsă: codex", self.d.citeste_stare("3")["motiv"])

    def coada_simulata(self):
        p = PueueSimulat()
        self.d.config.write_text("")                            # daemonul cozii „există”
        return p, (patch.object(self.d, "porneste_daemon", side_effect=p.status),
                   patch.object(self.d, "pueue", side_effect=p), patch.object(self.d, "stare"))

    def test_322_aceeasi_zi_in_ambele_moduri(self):
        def zi(sqlite, radacina):
            d = Dirijor(radacina)               # pregătirea copiei se face înainte să activăm comutatorul
            d.stari.mkdir(parents=True)
            (d.coada / "_comun.md").write_text("Reguli de probă.\n")
            init_git(radacina)
            (radacina / ".git/info/exclude").write_text("apeluri\nEchipa/Coada/stare/\n*.lock\n")
            for nr, agent, dep in (("1", "codex", ""), ("2", "agy", "1"), ("3", "claude", ""),
                                  ("4", "codex", "2"), ("5", "agy", "4")):
                (d.coada / f"{nr}-proba.md").write_text(
                    f"Lucrător: {agent}\nEfort: high\nDosar: {radacina}\nDepinde de: {dep}\n\n# Probă\n")
            if sqlite:
                atelier_db.importa(d.stari, d.echipa / "Consum.tsv")
                with patch.dict(os.environ, {"COGNITO_ATELIER_DB": "1"}):
                    d = Dirijor(radacina)
            (d.stari / "automat").touch()
            d.config.write_text("")
            p = PueueSimulat()
            t = [1797000000.0]
            rulare_reala = subprocess.run
            istoric = []
            mod = ["succes"]
            asteptari = {}
            apeluri = radacina / "apeluri"

            def lanseaza(argv, **kwargs):
                if str(argv[0]) in ("codex", "claude", "agy"):
                    t[0] += 60
                    if mod[0] == "opreste":
                        raise dirijor.OpritaDeAndrei("Oprire în probe", True)
                return rulare_reala(argv, **kwargs)

            def executa(nr, ora, mod_agent="succes", amana=False):
                t[0] = ora
                mod[0] = mod_agent
                job = p.job(f"{nr}-proba")
                self.assertIn(job, p.gata())
                p.porneste(job)
                d.banda_curenta = "lucru"
                token = p.tasks[job]["command"].split(" --executie ")[1] if sqlite else None

                def lucrare():
                    if mod_agent == "opreste":
                        with self.assertRaises(dirijor.OpritaDeAndrei):
                            d.ruleaza(nr, amana=True)
                    else:
                        self.assertEqual(d.ruleaza(nr, amana=True), 0)

                with d.executie_sqlite(nr, token) as continua, patch.dict(os.environ, {"COGNITO_PROBA": mod_agent}):
                    self.assertTrue(continua)
                    if amana:
                        with patch.object(d, "ia_agentul", return_value=False):
                            lucrare()
                    else:
                        lucrare()
                p.termina(job)
                st = d.citeste_stare(nr)
                istoric.append((nr, st.get("faza"), st.get("reluare")))
                d.planifica()
                d.banda_curenta = None

            with contextlib.ExitStack() as stiva:
                for petic in (
                    patch.object(d, "porneste_daemon", side_effect=p.status),
                    patch.object(d, "pueue", side_effect=p),
                    patch.object(d, "stare"),
                    patch.object(d, "lucreaza_in_copie", return_value=False),
                    patch.object(d, "comite_codex", return_value=None),
                    patch.object(d, "comite_raportul", return_value=None),
                    patch.object(d, "curata_copii_sigur"),
                    patch.object(dirijor, "tyto_deschis", return_value=False),
                    patch.object(dirijor.time, "time", side_effect=lambda: t[0]),
                    patch.object(dirijor.subprocess, "run", side_effect=lanseaza),
                    patch.dict(os.environ, {"COGNITO_PROBA_APELURI": str(apeluri)}),
                ):
                    stiva.enter_context(petic)
                baza_timp = t[0]
                d.noteaza_limita("claude", baza_timp + 1200, "3")
                d.planifica()
                if sqlite:
                    self.assertEqual([j["label"] for j in p.tasks.values()], ["1-proba"])
                executa("1", baza_timp + 60, amana=True)
                executa("1", baza_timp + 120, "429")
                self.assertEqual(d.citeste_stare("1")["faza"], "limita")
                self.assertTrue(d.citeste_stare("1")["supraincarcare"])
                self.assertNotIn("codex", d.limite())
                t[0] = baza_timp + 720
                d.planifica()
                executa("1", baza_timp + 780)
                executa("2", baza_timp + 900)
                executa("4", baza_timp + 1020, "opreste")
                t[0] = baza_timp + 1260
                d.planifica()
                executa("3", baza_timp + 1320)
                for nr in ("1", "2", "3", "4", "5"):
                    a = d.citeste_asteptarea(nr)
                    if a:
                        asteptari[nr] = (a["de_la"], a["curent"][0])
            if sqlite:
                self.assertTrue(all(not j["dependencies"] for j in p.tasks.values()))
                self.assertEqual(p.scoase, [])
                self.assertEqual(d.baza_atelier.executii(), {})
                self.assertEqual(d.baza_atelier.citeste("PRAGMA integrity_check")[0][0], "ok")
                self.assertFalse((d.stari / "1/stare.json").exists())
                self.assertFalse((d.echipa / "Consum.tsv").exists())
            stari = {nr: d.citeste_stare(nr).get("faza") for nr in ("1", "2", "3", "4", "5")}
            with d.sursa_consum().open(encoding="utf-8") as f:
                consum = [{k: v for k, v in r.items() if k != "incercare"}
                          for r in csv.DictReader(f, delimiter="\t")]
            return stari, istoric, asteptari, consum

        rezultate = [zi(sqlite, self.dosar / cale) for sqlite, cale in ((False, "fisiere"), (True, "baza"))]
        self.assertEqual(rezultate[0], rezultate[1])
        self.assertEqual(rezultate[1][0], {"1": "publicat", "2": "publicat", "3": "publicat",
                                          "4": "neconfirmat", "5": None})

    def test_322_recupereaza_idul_dupa_eroarea_la_trimitere(self):
        self.sarcina("1")
        atelier_db.importa(self.d.stari, self.d.echipa / "Consum.tsv")
        with patch.dict(os.environ, {"COGNITO_ATELIER_DB": "1"}):
            self.d = Dirijor(self.dosar)
        p, peticuri = self.coada_simulata()
        (self.d.stari / "automat").touch()
        with contextlib.ExitStack() as stiva:
            for x in peticuri:
                stiva.enter_context(x)
            with patch.object(self.d.baza_atelier, "trimisa", side_effect=RuntimeError("întrerupere")):
                with self.assertRaisesRegex(RuntimeError, "întrerupere"):
                    self.d.planifica()
            id_ = p.job("1-proba")
            self.assertIsNone(self.d.baza_atelier.executii()["1"]["pueue_id"])
            self.assertEqual(self.d.planifica(), [])
            self.assertEqual(self.d.baza_atelier.executii()["1"]["pueue_id"], id_)
            self.assertEqual(len(p.tasks), 1)
            p.porneste(id_)
            token = self.d.baza_atelier.executii()["1"]["token"]
            self.assertTrue(self.d.baza_atelier.revendica("1", token, "lucru"))
            p.tasks[id_]["status"] = {"Done": {"result": "Killed"}}
            self.assertEqual(self.d.planifica(), [])
            self.assertEqual(self.d.citeste_stare("1")["faza"], "neconfirmat")
            self.assertEqual(self.d.baza_atelier.executii(), {})

    def test_322_adaugarea_manuala_publica_in_banda_de_date_inaintea_dependentului(self):
        self.sarcina("1", "agy", extra="Tip: verificare\nProfil: proba\n")
        self.sarcina("2", "claude", dupa="1")
        atelier_db.importa(self.d.stari, self.d.echipa / "Consum.tsv")
        with patch.dict(os.environ, {"COGNITO_ATELIER_DB": "1"}):
            self.d = Dirijor(self.dosar)

        p, peticuri = self.coada_simulata()
        with contextlib.ExitStack() as stiva:
            for x in (*peticuri, patch.object(dirijor, "tyto_deschis", return_value=False)):
                stiva.enter_context(x)
            self.assertEqual(self.d.adauga(["2"]), ["1"])
            self.assertEqual(self.d.baza_atelier.cerute(), {"1", "2"})
            for faza, eticheta, banda, urmatoarea in (
                ("produs", "1-proba", "lucru", ["1"]),
                ("publicat", "1-proba" + dirijor.SUFIX_SCRIERE, "date", ["2"]),
                ("publicat", "2-proba", "lucru", []),
            ):
                id_ = p.job(eticheta)
                nr = eticheta[0]
                self.assertEqual(p.tasks[id_]["dependencies"], [])
                p.porneste(id_)
                self.d.banda_curenta = banda
                token = self.d.baza_atelier.executii()[nr]["token"]
                with self.d.executie_sqlite(nr, token) as continua:
                    self.assertTrue(continua)
                    self.d.salveaza(nr, {"faza": faza})
                p.termina(id_)
                self.assertEqual(self.d.planifica(), urmatoarea)
            self.assertEqual(self.d.baza_atelier.cerute(), set())
            self.assertEqual(self.d.baza_atelier.executii(), {})
            self.assertEqual(p.scoase, [])

    def test_131_amanarea_scoate_joburile_de_dupa_ea(self):
        self.sarcina("1")
        self.sarcina("2", dupa="1")
        self.sarcina("3", dupa="2")
        p, peticuri = self.coada_simulata()
        with contextlib.ExitStack() as stiva:
            for x in peticuri:
                stiva.enter_context(x)
            self.d.adauga(["3"])
            a, b, c = (p.job(f"{n}-proba") for n in "123")
            self.assertEqual((p.tasks[b]["dependencies"], p.tasks[c]["dependencies"]), ([int(a)], [int(b)]))
            # A pornește și se amână (agentul ei lucrează la altceva): B și C nu mai rămân după jobul ei încheiat.
            p.porneste(a)
            with patch.object(self.d, "ia_agentul", return_value=False):
                self.assertEqual(self.d.ruleaza("1", amana=True), 0)
            self.assertEqual(sorted(p.scoase), sorted([b, c]))
            self.assertEqual([t["label"] for t in p.tasks.values()], ["1-proba"])
            p.termina(a)
            self.assertEqual(p.gata(), [])                      # niciun job care ar porni doar ca să se amâne
            # Callbackul (planifica) le pune din nou, cu dependențele de acum.
            (self.d.stari / "automat").touch()
            self.assertEqual(self.d.planifica(), ["1", "2", "3"])
            a2, b2, c2 = (p.job(f"{n}-proba") for n in "123")
            self.assertEqual((p.tasks[b2]["dependencies"], p.tasks[c2]["dependencies"]), ([int(a2)], [int(b2)]))
            self.assertEqual(p.gata(), [a2])
            # Cât lucrează A, planificarea nu scoate nimic; după publicarea ei pornesc B, apoi C.
            p.porneste(a2)
            self.d.planifica()
            self.assertEqual(sorted(p.scoase), sorted([b, c]))
            self.d.salveaza("1", {"faza": "publicat"})
            p.termina(a2)
            self.assertEqual(p.gata(), [b2])
            p.porneste(b2)
            self.d.salveaza("2", {"faza": "publicat"})
            p.termina(b2)
            self.d.planifica()
            self.assertEqual(p.gata(), [c2])
            self.assertEqual(sorted(p.scoase), sorted([b, c]))

    def test_131_planificarea_scoate_joburile_vechi_fara_rost(self):
        # Ca după reordonarea de la 02:30: jobul vechi al lui A s-a încheiat (amânat), A are un job nou, iar B și C
        # stau încă după cel vechi, deci ar porni înaintea lui A doar ca să se amâne.
        for nr, dupa in (("1", ""), ("2", "1"), ("3", "2"), ("4", "5"), ("5", ""), ("6", ""), ("7", ""),
                         ("8", "1")):
            self.sarcina(nr, dupa=dupa)
        self.d.salveaza("5", {"faza": "publicat"})
        self.d.salveaza("6", {"faza": "produs"})
        p, peticuri = self.coada_simulata()
        a_vechi = p.vechi("1-proba", fel="Done")
        b = p.vechi("2-proba", [a_vechi])
        c = p.vechi("3-proba", [b])
        a = p.vechi("1-proba")
        h = p.vechi("8-proba", [a])                             # după jobul nou al lui A: are rost
        d = p.vechi("4-proba", [p.vechi("5-proba", fel="Done")])     # dependența publicată: are rost
        f = p.vechi("6-proba" + dirijor.SUFIX_SCRIERE, [p.vechi("6-proba", fel="Done")])  # lucrul gata: scrie
        g = p.vechi("7-proba" + dirijor.SUFIX_SCRIERE, [p.vechi("7-proba", fel="Done")])  # nimic de scris
        (self.d.stari / "automat").touch()
        with contextlib.ExitStack() as stiva:
            for x in peticuri:
                stiva.enter_context(x)
            self.d.planifica()
        self.assertEqual(sorted(p.scoase, key=int), [b, c, g])
        for i in (a, d, f, h):
            self.assertIn(i, p.tasks)
        b2, c2 = p.job("2-proba"), p.job("3-proba")
        self.assertEqual((p.tasks[b2]["dependencies"], p.tasks[c2]["dependencies"]), ([int(a)], [int(b2)]))
        self.assertNotIn(b2, p.gata())

    def test_claude_cu_text_liber_are_unelte_fara_intrebari(self):
        self.sarcina("1", "claude")
        self.assertEqual(self.d.ruleaza("1"), 0)
        argv = self.apeluri()[0]
        self.assertEqual(argv[argv.index("--permission-mode") + 1], "dontAsk")
        self.assertEqual(argv[argv.index("--allowedTools") + 1],
                         "Bash,Read,Edit,Write,Glob,Grep,mcp__cognito__stare,mcp__cognito__sarcina,mcp__cognito__jurnal")
        self.assertEqual(argv[argv.index("--add-dir") + 1:argv.index("--add-dir") + 3], [str(self.dosar.parent), "/tmp"])
        # Sarcina 49: pornirea fără unelte, skills, MCP și memorie nefolosite; copiile de lucru rămân posibile.
        self.assertEqual(argv[argv.index("--tools") + 1],
                         "Bash,Read,Edit,Write,Glob,Grep,EnterWorktree,ExitWorktree,ToolSearch")
        self.assertIn("--disable-slash-commands", argv)
        self.assertIn("--strict-mcp-config", argv)
        self.assertFalse(json.loads(argv[argv.index("--settings") + 1])["autoMemoryEnabled"])
        for variadica in ("--tools", "--add-dir", "--allowedTools"):      # nu înghit promptul de la sfârșit
            self.assertTrue(argv[argv.index(variadica) + 2 + (variadica == "--add-dir")].startswith("--"))
        setari = json.loads(argv[argv.index("--settings") + 1])["sandbox"]
        self.assertEqual((setari["enabled"], setari["allowUnsandboxedCommands"]), (True, False))
        scrieri = setari["filesystem"]["allowWrite"]
        self.assertEqual(scrieri[:3], [str(self.dosar.parent), "/tmp", "/private/tmp"])
        for x in ("~/.tyto-build", "~/.tyto-nou-build"):
            self.assertIn(str(Path(x).expanduser()), scrieri)

    def test_mediul_lucratorului_are_node_si_arhiva_electron(self):
        from dirijor import mediu_lucrator
        acasa = self.dosar / "acasa"
        for nume, timp in (("vechi", 1), ("nou", 2)):
            arhiva = acasa / f"Library/Caches/electron/{nume}/electron-v45.6.2-darwin-arm64.zip"
            arhiva.parent.mkdir(parents=True)
            arhiva.write_bytes(b"zip")
            os.utime(arhiva, (timp, timp))
        with patch.dict(os.environ, {"HOME": str(acasa)}):
            os.environ.pop("TYTO_ELECTRON_ZIP_DIR", None)
            mediu = mediu_lucrator()
        self.assertTrue(mediu["PATH"].startswith(str(Path("~/.local/node/bin").expanduser())))
        self.assertEqual(mediu["TYTO_ELECTRON_ZIP_DIR"], str(acasa / "Library/Caches/electron/nou"))

    def test_nefacut_sau_fara_linie_nu_se_publica_si_opreste_dependentele(self):
        for mod, motiv in (("nefacut", "Lucrătorul raportează: nefăcut — fără Bash."),
                           ("fara_linie", "nu se încheie cu „REZULTAT: făcut”")):
            with self.subTest(mod=mod):
                self.setUp()
                os.environ["COGNITO_PROBA"] = mod
                self.sarcina("1", "claude")
                self.sarcina("2", "claude", dupa="1")
                self.assertEqual(self.d.ruleaza("1"), 1)
                stare = self.d.citeste_stare("1")
                self.assertEqual(stare["faza"], "neconfirmat")
                self.assertIn(motiv, stare["motiv"])
                self.assertTrue(stare["fara_scrieri"])
                self.assertFalse((self.d.marcaj("1").parent / "rezultat.md").exists())
                self.assertEqual(len(list(self.d.marcaj("1").parent.glob("raspuns-*.md"))), 1)
                self.assertIn("`1-proba` a eșuat fără scrieri", "\n".join(self.d.de_decis()))
                self.assertEqual(self.d.ruleaza("2"), 1)
                self.assertEqual(self.d.planifica(automat=False), [])
                self.assertEqual(len(self.apeluri()), 1)

    def test_reia_forteaza_redeschide_o_publicare_fara_rezultat_facut(self):
        self.sarcina("1", "claude")
        dosar = self.d.marcaj("1").parent
        self.d.salveaza("1", {"faza": "publicat", "lucrator": "claude", "efort": "high", "log": "vechi.log",
                              "terminat": 1, "incercari": [{"id": "vechi", "sesiune": "s"}]})
        (dosar / "rezultat.md").write_text("I didn't do task 39.\n")
        with self.assertRaisesRegex(ValueError, "publicat"):
            self.d.reia("1")
        with patch.object(self.d, "adauga") as adauga:
            self.d.reia("1", forteaza=True)
        adauga.assert_called_once_with(["1"])
        stare = self.d.citeste_stare("1")
        self.assertNotIn("faza", stare)
        self.assertNotIn("sesiune", stare)
        self.assertEqual(stare["incercari_anterioare"], [{"id": "vechi", "sesiune": "s"}])
        self.assertEqual((dosar / "rezultat-vechi.md").read_text(), "I didn't do task 39.\n")
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
        # O publicare cu „REZULTAT: făcut” nu se redeschide.
        with self.assertRaisesRegex(ValueError, "publicat"):
            self.d.reia("1", forteaza=True)

    def test_tyto_deschis_nu_se_gaseste_pe_sine(self):
        from dirijor import tyto_deschis
        import dirijor
        # Rezultatul din 11.12 (sarcina 40): un pgrep paralel, nu aplicația.
        self.executabil(self.dosar / "bin/pgrep", """import sys
with open(%r, "a") as f:
    f.write(" ".join(sys.argv[1:]) + "\\n")
print("71233 pgrep -l -f Tyto nou")
""" % str(self.dosar / "pgrep.txt"))
        self.assertFalse(tyto_deschis())
        self.assertEqual((self.dosar / "pgrep.txt").read_text().splitlines(), ["-l -x Tyto", "-l -x Tyto nou",
                                                                              "-l -x Cognito"])
        # Sarcina 69: fără lista reală de procese (în sandbox, pgrep-ul real nu vede nimic). Un pgrep simulat care
        # găsește doar numele exact „Tyto nou”, cât timp „rulează” (fișierul-semn există).
        semn = self.dosar / "tyto-nou-ruleaza"
        self.executabil(self.dosar / "bin/pgrep", """import sys
from pathlib import Path
nume = sys.argv[-1]
if sys.argv[1:3] != ["-l", "-x"]:
    sys.exit(3)
if nume == "Tyto nou" and Path(%r).exists():
    print("4242 Tyto nou")
    sys.exit(0)
sys.exit(1)
""" % str(semn))
        self.assertFalse(tyto_deschis())
        semn.touch()
        self.assertTrue(tyto_deschis())
        self.assertIn("4242 Tyto nou", dirijor.motiv_tyto(True))
        semn.unlink()
        self.assertFalse(tyto_deschis())
        self.executabil(self.dosar / "bin/pgrep", "import sys\nprint('pgrep: eroare', file=sys.stderr)\nsys.exit(3)\n")
        self.assertIsNone(tyto_deschis())
        self.assertIn("pgrep -x Tyto: cod 3, pgrep: eroare", dirijor.motiv_tyto(None))

    def test_343_dirijorul_cunoaste_cognito(self):
        import dirijor
        # Sarcina 343: aplicația din ../Tyto-nou se numește „Cognito” (lucrarea 341); procesul ei ține instalările.
        self.executabil(self.dosar / "bin/pgrep", """import sys
if sys.argv[1:] == ["-l", "-x", "Cognito"]:
    print("5151 Cognito")
    sys.exit(0)
sys.exit(1)
""")
        self.assertTrue(dirijor.tyto_deschis())
        self.assertIn("5151 Cognito", dirijor.motiv_tyto(True))
        self.assertIn("Cognito este deschis", dirijor.motiv_tyto(True))
        self.assertEqual(dirijor.APLICATII["tyto-nou"][0], "Cognito")
        self.assertEqual(dirijor.CONSTRUIRI["cognito"], ("tyto-nou",))
        self.sarcina("1", "claude", extra="Construiește: cognito\n")
        self.assertEqual(self.d.sarcina("1").construieste, ("tyto-nou",))
        self.assertEqual(self.d.campuri_construire("1"), "tyto-nou")

    def test_147_stare_cu_socket_refuzat_si_tyto_neverificat(self):
        self.sarcina("1", "claude", extra="Scrie în Sistem: da\n")
        (self.d.stari / "automat").touch()
        tablou = self.d.stari / "tablou.json"
        tablou.write_text('{"coada":{"automat":true,"joburi":[]}}')
        acum = time.time()
        vechi = acum - 70
        os.utime(tablou, (vechi, vechi))
        self.executabil(self.dosar / "bin/pgrep", "import sys\nprint('sysmon request failed', file=sys.stderr)\nsys.exit(3)\n")
        self.executabil(self.dosar / "bin/pueue", "import sys\nprint('Operation not permitted', file=sys.stderr)\nsys.exit(1)\n")
        with patch.object(self.d, "porneste_daemon") as pornire, patch.object(dirijor.time, "time", return_value=acum):
            raport = self.d.stare().read_text()
            pornire.assert_not_called()
        self.assertIn("Nu pot verifica dacă Tyto, Tyto nou și Cognito sunt închise", raport)
        self.assertIn("sysmon request failed", raport)
        self.assertIn("Tablou salvat acum 70 s", raport)
        self.assertNotIn("Închide Tyto", raport)
        self.assertEqual(round(tablou.stat().st_mtime), round(vechi))
        self.assertTrue(json.loads(tablou.read_text())["coada"]["automat"])
        self.assertEqual(self.d.ruleaza("1"), 75)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "tyto_neverificat")
        self.assertFalse((self.dosar / "apeluri").exists())
        rezultat = subprocess.run([*self.d.cli, "opreste"], text=True, capture_output=True)
        self.assertNotEqual(rezultat.returncode, 0)
        self.assertTrue((self.d.stari / "automat").is_file())

    def test_147_daemonul_nu_porneste_dublu_si_nu_scrie_sub_refuz(self):
        date = {"groups": {}, "tasks": {}}
        director = self.d.stari / "pueue"
        director.mkdir()
        state = director / "state.json"
        pid = director / "pueue.pid"
        stare = json.dumps(date)
        state.write_text(stare)
        porniri = []

        def status():
            if not pid.exists():
                raise RuntimeError("Connection refused")
            return json.loads(state.read_text())

        def porneste(*args, **kw):
            porniri.append(args)
            time.sleep(0.1)
            pid.write_text(str(os.getpid()))

        alte = Dirijor(self.dosar)
        with patch.object(Dirijor, "stare_daemon", side_effect=status), \
                patch("dirijor.socket.socket"), patch("dirijor.subprocess.run", side_effect=porneste):
            with ThreadPoolExecutor(max_workers=2) as fire:
                viitor = [fire.submit(d.porneste_daemon) for d in (self.d, alte)]
                self.assertEqual([date, date], [f.result(timeout=5) for f in viitor])
        self.assertEqual(len(porniri), 1)
        self.assertEqual(state.read_text(), stare)
        with patch.object(self.d, "stare_daemon", side_effect=RuntimeError("Connection refused")), \
                patch("dirijor.subprocess.run") as pornire:
            with self.assertRaisesRegex(RuntimeError, "Connection refused"):
                self.d.porneste_daemon()
            pornire.assert_not_called()
        pid.unlink()
        with patch.object(self.d, "stare_daemon", side_effect=RuntimeError("Operation not permitted")), \
                patch("dirijor.subprocess.run") as pornire:
            with self.assertRaisesRegex(RuntimeError, "Operation not permitted"):
                self.d.porneste_daemon()
            pornire.assert_not_called()
        self.assertEqual(state.read_text(), stare)

    def test_147_aprobarea_pilotului_deblocheaza_urmatoarea_sarcina(self):
        self.sarcina("81", "agy")
        self.sarcina("84", "claude", dupa="82")
        pilot = self.d.coada / (dirijor.PILOT_EXPLICATII + ".md")
        pilot.write_text("Lucrător: claude\nDepinde de: 81\n\n# Pilot\n" + dirijor.APROBARE_PILOT_0426)
        probe = self.dosar / "Lucru/explicatii-verificare"
        probe.mkdir(parents=True)
        for nr in (3, 9):
            (probe / f"pascanu2005-c{nr}.json").write_text(json.dumps(
                [{"trece": i < 27, "pica": [] if i < 27 else [2]} for i in range(36)]
            ))
        (self.d.echipa / "Consum.tsv").write_text(
            "sarcina\ttokeni\n80-scriere\t200\n81-verificare\t400\n83-indreptare\t200\n"
        )
        self.d.salveaza("81", {"faza": "publicat"})
        self.d.salveaza("83", {"faza": "publicat"})
        self.d.salveaza("82", {"faza": "neconfirmat", "motiv": "pilotul sub prag, încercarea veche"})
        date = {"tokeni": {"claude": [0, 10000]}, "cote": {"claude": {"saptamana": {"ramas": 20}}}}
        with patch.object(self.d, "date_agenti", return_value=date):
            self.assertIn("82", self.d.gata_de_pornire()[0])
            self.assertEqual(self.d.ruleaza("84"), 1)
            self.assertEqual(self.d.ruleaza("82"), 1)
            blocaj = self.d.citeste_stare("82")
            self.assertEqual(blocaj["prag_pilot"]["fel"], "consum")
            self.assertIn("2 k (20%)", blocaj["motiv"])
            self.assertNotIn("84", self.d.gata_de_pornire()[0])
            self.d.aproba("82", "Pornesc capitolele cu acest consum.")
            self.assertIn("82", self.d.gata_de_pornire()[0])
            self.assertEqual(self.d.ruleaza("82"), 0)
            self.assertEqual(self.d.ruleaza("82"), 0)
        self.assertEqual(self.d.gata_de_pornire()[0], ["84"])
        self.assertEqual(self.d.citeste_stare("82")["aprobari"]["calitate"]["probe"], [54, 72, 0])
        self.assertFalse((self.dosar / "apeluri").exists())

    def test_147_un_lot_apis_esuat_lasa_urmatorul_sa_porneasca(self):
        for nr in ("134", "135"):
            depinde = "Depinde de: 134\n" if nr == "135" else ""
            (self.d.coada / f"{nr}-lot.md").write_text(
                "Tip: apis-local\nText OCR: OCR\nPagini: 1\n" + depinde + "\n# Lot\n")
        self.d.salveaza("134", {"faza": "neconfirmat"})
        tasks = {"1": {"label": "134-lot", "status": {"Done": {"result": "Failed"}}},
                 "2": {"label": "135-lot", "status": "Locked", "dependencies": [1]}}
        self.assertEqual(self.d.joburi_moarte(tasks), ["2"])
        p, (daemon, pueue, stare) = self.coada_simulata()
        p.tasks.update({i: {"id": int(i), **j} for i, j in tasks.items()})
        p.tasks["2"]["status"] = {"Queued": {}}  # simulatorul folosește doar Queued pentru joburile neîncepute
        p.tasks["1"]["dependencies"] = []
        with daemon, pueue, stare:
            self.assertEqual(self.d.planifica(automat=False), ["135"])
        job = next(j for j in p.tasks.values() if j.get("label") == "135-lot")
        self.assertFalse(job.get("dependencies"))

    def test_147_repaus_apare_la_octopus_dupa_cinci_minute(self):
        (self.d.stari / "automat").touch()
        date = {"groups": {"date": {"status": "Running"}, "veghe": {"status": "Running"}},
                "tasks": {"1": {"label": "veghe", "status": {"Running": {}}}}}
        with patch("dirijor.anunta", return_value=True) as anunta:
            self.assertIsNone(self.d.urmareste_repausul(date, acum=100))
            self.assertIsNone(self.d.urmareste_repausul(date, acum=399))
            self.assertEqual(self.d.urmareste_repausul(date, acum=400)["motiv"], "Nu mai sunt sarcini de pornit")
            with patch("dirijor.time.time", return_value=401):
                self.assertEqual([d["fel"] for d in self.decizii(date)], ["repaus"])
                self.assertEqual([d["fel"] for d in self.decizii(date)], ["repaus"])
            self.assertEqual(self.d._tablou["de_facut_andrei"], [])
            date["groups"]["date"]["status"] = "Paused"
            self.assertEqual(self.d.urmareste_repausul(date, acum=410)["buton"], "porneste")
            anunta.assert_not_called()
            date["tasks"]["2"] = {"label": "1-proba", "status": {"Running": {}}}
            self.assertIsNone(self.d.urmareste_repausul(date, acum=411))

    def test_147_reincercarea_429_nu_ascunde_rezultatul(self):
        log = self.d.stari / "agent.log"
        succes = {"type": "result", "subtype": "success", "structured_output": {"rezultat": True}}
        log.write_text("HTTP 429 retrying\n" + json.dumps(succes) + "\n")
        rezultat = dirijor.citeste_log(log, "claude")
        self.assertEqual(rezultat["structurat"], {"rezultat": True})
        self.assertFalse(rezultat["limita"])
        log.write_text("HTTP 429 retrying\n")
        self.assertTrue(dirijor.citeste_log(log, "claude")["limita"])

    def test_150_paza_unei_rulari_intrerupte_nu_tine_banda_agentului(self):
        # 12.12, 14:30: sarcina 102, oprită la reluare („Rularea a fost întreruptă”), a ținut 15 minute banda lui
        # Claude, cât aștepta banda de date (ținută de 147) pentru paza datelor; `reia --forteaza`: „rulează acum”.
        self.sarcina("1", "claude")
        self.d.salveaza("1", {"faza": "in_lucru", "lucrator": "claude", "inceput": time.time() - 600,
                              "log": "vechi.log", "incercari": []})
        verificari = []
        p, (daemon, pueue, stare) = self.coada_simulata()
        self.d.banda_curenta = "lucru"
        rezultat = []
        with daemon, pueue, stare, \
                patch.object(Dirijor, "verifica_datele", side_effect=lambda *a: (verificari.append(1), (True, "ok"))[1]):
            with (self.d.stari / "date.lock").open("a") as alt:      # alt proces ține banda de date (147)
                fcntl.flock(alt, fcntl.LOCK_EX)
                (self.d.stari / "banda_date.json").write_text('{"sarcina": "147-coada", "pas": "sarcina"}')
                fir = threading.Thread(target=lambda: rezultat.append(self.d.ruleaza("1", amana=True)), daemon=True)
                fir.start()
                fir.join(10)
                self.assertFalse(fir.is_alive(), "jobul din banda agentului așteaptă banda de date")
                self.assertEqual(verificari, [])
                self.assertFalse(self.d.lucru_tinut("1"))               # `reia` nu mai răspunde „rulează acum”
                (job,) = [j for j in p.tasks.values() if j["label"] == "1-proba" + dirijor.SUFIX_PAZA]
                self.assertEqual(job["group"], dirijor.BANDA_DATE)
                self.assertTrue((self.d.marcaj("1").parent / "paza.json").is_file())
                fcntl.flock(alt, fcntl.LOCK_UN)
            (self.d.stari / "banda_date.json").unlink()
            st = self.d.citeste_stare("1")
            self.assertEqual(st["faza"], "neconfirmat")
            self.assertIn("întreruptă", st["motiv"])
            # Jobul din banda de date face paza, o singură dată.
            self.assertEqual(self.d.pazeste_amanat("1"), 0)
            self.assertEqual(self.d.pazeste_amanat("1"), 0)
            self.assertEqual(verificari, [1])
            self.assertFalse((self.d.marcaj("1").parent / "paza.json").exists())
            # Cu banda de date liberă, paza se face pe loc, ca înainte, fără job nou.
            self.d.salveaza("1", {**self.d.citeste_stare("1"), "faza": "in_lucru"})
            self.d.ruleaza("1", amana=True)
            self.assertEqual(verificari, [1, 1])
            self.assertEqual(len([j for j in p.tasks.values() if j["label"].endswith(dirijor.SUFIX_PAZA)]), 1)

    def test_tyto_deschis_opreste_doar_scrierile_in_sistem(self):
        self.sarcina("1", "claude")
        self.sarcina("2", "claude", extra="Scrie în Sistem: da\n")
        with patch("dirijor.tyto_deschis", return_value=True):
            self.assertEqual(self.d.ruleaza("1"), 0)
            self.assertEqual(self.d.ruleaza("2"), 75)
            self.assertEqual(self.d.citeste_stare("2")["faza"], "tyto_deschis")
            (self.d.stari / "automat").touch()
            with patch.object(self.d, "adauga") as adauga:
                self.assertEqual(self.d.planifica(), [])
                adauga.assert_not_called()
            self.sarcina("3", "claude")
            with patch.object(self.d, "adauga") as adauga:
                self.assertEqual(self.d.planifica(), ["3"])
            with self.assertRaisesRegex(RuntimeError, "sarcinile 2 scriu"):
                self.d.adauga(["2"])
        (self.d.coada / "4-proba.md").write_text("Scrie în Sistem: poate\n\n# Probă\n")
        with self.assertRaises(ValueError):
            self.d.sarcina("4")

    def test_stare(self):
        sistem = self.dosar / "Sistem"
        sistem.mkdir()
        registru = json.dumps({"grile": {"verificat": 3, "nesigur": 5},
                               "cerinte": {"acoperite": 2, "total": 4, "testate": 1, "confirmate": 0}})
        (sistem / "registru.py").write_text(f"print({registru!r})\n")
        if not (SISTEM / "apis.py").is_file():
            self.skipTest(FARA_SISTEM)
        shutil.copy(SISTEM / "apis.py", sistem)
        (self.dosar / "Harta").mkdir()
        (self.dosar / "Harta/Harta_cunoasterii.md").touch()
        loturi = {f"Genetică#{nr}": {"nr": nr, "materie": "Genetică", "data": "2026-12-10"} for nr in range(1, 5)}
        (sistem / "registru_apis.json").write_text(json.dumps(
            {"loturi": loturi, "elemente": [{"lot": i} for i in loturi]}))
        (sistem / "lexic.json").write_text(json.dumps({
            "tyto_app": {"stari_loturi": {"Genetică#1": "activ", "Genetică#2": "pauza", "Genetică#4": "activ"}}
        }))
        self.sarcina()
        self.assertEqual(self.d.ruleaza("1"), 0)
        date = {"groups": {"default": {"status": "Running"}}, "tasks": {
            "1": {"id": 1, "label": "1-proba", "status": {"Done": {"result": "Success"}}},
            **{str(i): {"id": i, "label": f"{i}-proba", "status": {"Queued": {}}} for i in range(2, 20)},
        }}
        with patch.object(self.d, "pueue", return_value=json.dumps(date)):
            pagina = self.d.stare().read_text()
        for fragment in ("3 verificate, 5 nesigure", "2/4 cu itemi verificați",
                         "în pauză (1) Genetică #2", "deschis (2) Genetică #1, Genetică #4",
                         "în așteptare (1) Genetică #3", "19-proba — Queued",
                         "alte sarcini", "15 tokeni în 1 rulare"):
            self.assertIn(fragment.lower(), pagina.lower())
        for sursa in ("SQLite", "Tyto", "Coada Pueue"):
            self.assertRegex(pagina, rf"{sursa}[^\n]*\d{{2}}:\d{{2}}:\d{{2}}")
        # 25 de rânduri înainte de sarcina 46, plus „Ultimele lucrări, pe scurt” (titlu și cel mult 5 rânduri).
        self.assertLessEqual(len(pagina.splitlines()), 33)
        self.assertIn("**Ultimele lucrări, pe scurt**", pagina)

    def test_stare_afiseaza_predarile_din_propriile_fise(self):
        dosar = self.d.echipa / "Predari"
        dosar.mkdir()
        fisa = {"id": "123456abcdef", "subiect": "Revizia pilot",
                "traseu": ["gemini", "andrei"], "evenimente": [{"stare": "blocat"}]}
        cale = dosar / "123456abcdef.json"
        initial = json.dumps(fisa)
        cale.write_text(initial, encoding="utf-8")
        (self.d.echipa / "PAUZA").touch()
        with patch.object(self.d, "pueue", return_value='{"groups": {}, "tasks": {}}'):
            pagina = self.d.stare().read_text(encoding="utf-8")
        self.assertIn("Producția Cognito este în pauză", pagina)
        self.assertIn("`123456abcdef` Revizia pilot · blocată · la gemini.", pagina)
        self.assertIn("Coada Pueue", pagina)
        self.assertEqual(initial, cale.read_text(encoding="utf-8"))
        self.assertEqual(self.d._tablou["de_facut_andrei"], [])
        fisa["evenimente"].append({"stare": "predat", "urmatorul_pas": "Alege explicația."})
        cale.write_text(json.dumps(fisa), encoding="utf-8")
        with patch.object(self.d, "pueue", return_value='{"groups": {}, "tasks": {}}'):
            pagina = self.d.stare().read_text(encoding="utf-8")
        self.assertEqual(self.d._tablou["de_facut_andrei"], ["Spune în chat ce decizi despre „Revizia pilot”."])

    def pachet_verificare(self, mod, *, imagine=True, worker="agy", cheie="AC", semnale=(), aplica="OK", id_="id",
                          antet="", nr="1"):
        os.environ["COGNITO_PROBA"] = mod
        self.sarcina(nr=nr, worker=worker)
        sarcina = self.d.coada / f"{nr}-proba.md"
        sarcina.write_text("Tip: verificare\nProfil: proba\n" + antet + sarcina.read_text())
        pachet = self.dosar / "Lucru/pachet"
        pachet.mkdir(parents=True)
        (pachet / "pachet.md").write_text(f"Grila {id_}.\n\n![Scanul paginii 69](p069.png)\n")
        if imagine:
            (pachet / "p069.png").write_bytes(b"\x89PNG proba")
        (pachet / VERDICTE).write_text(json.dumps({id_: {"amprenta": "123", "cheia_din_sursa": None,
                                                          "verdict": None, "motiv": None, "pagina": None}}))
        sistem = self.dosar / "Sistem"
        sistem.mkdir(exist_ok=True)
        propunere = {"grile": {id_: {"cheie": cheie, "semnale": list(semnale)}}, "semnale_mecanice": []}
        (sistem / "pachet_verificare.py").write_text(f"""import json, sys
from pathlib import Path
pachet = Path({str(pachet)!r})
if sys.argv[1] == "pregateste":
    assert "--fara-propunere" in sys.argv
    verificator = next(a for a in sys.argv if a.startswith("--verificator="))
    if {mod!r} == "acelasi_furnizor":
        sys.exit("EROARE: verificatorul are același furnizor ca producătorul: id (GPT)")
    print(pachet)
elif sys.argv[1] == "dezvaluie":
    verdicte = json.loads((pachet / {VERDICTE!r}).read_text())
    assert verdicte[{id_!r}]["cheia_din_sursa"] == "AC"
    stare = json.loads(Path("Echipa/Coada/stare/{nr}/stare.json").read_text())
    assert stare["chei_fixate"] == {{{id_!r}: "AC"}}
    print(json.dumps({propunere!r}))
else:
    lot = json.loads(Path(sys.argv[sys.argv.index("--dosar") + 2]).read_text())
    with (pachet / "aplicat").open("a") as f:
        f.write(json.dumps([sys.argv[1:], lot]) + "\\n")
    for i in lot:
        print("OK " + i + ": verificare ok" if {aplica!r} == "OK" else "REFUZAT " + i + ": registrul refuză grila")
""")
        return pachet

    def aplicari(self, pachet):
        cale = pachet / "aplicat"
        return [json.loads(x) for x in cale.read_text().splitlines()] if cale.exists() else []

    def rezultat(self):
        return (self.d.marcaj("1").parent / "rezultat.md").read_text()

    def test_verificare_un_apel_pe_etapa_si_promovare_automata(self):
        for worker, model in (("agy", "Gemini Neon"), ("claude", "Claude Opus"), ("codex", "GPT (Codex)")):
            with self.subTest(worker=worker):
                if worker != "agy":
                    self.setUp()
                pachet = self.pachet_verificare("succes", worker=worker)
                self.assertEqual(self.d.ruleaza("1"), 0)
                self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
                self.assertEqual(len((pachet / "apeluri").read_text().splitlines()), 2)
                verdicte = json.loads((pachet / VERDICTE).read_text())
                self.assertEqual(verdicte["id"], {"amprenta": "123", "cheia_din_sursa": "AC", "verdict": "ok",
                                                  "motiv": "Probă", "pagina": 69})
                (argv, lot), = self.aplicari(pachet)
                self.assertIn(f"--de={model}", argv)
                self.assertEqual(lot, {"id": verdicte["id"]})
                self.assertIn("1 promovate automat, 0 de arbitrat", self.rezultat())
                randuri = self.randuri_consum()
                self.assertEqual([r["rezultat"] for r in randuri], ["chei_fixate", "produs"])
                self.assertEqual([r["apeluri"] for r in randuri], ["1", "1"])
                self.assertEqual(randuri[0]["tokeni_pe_apel"], randuri[0]["tokeni"])

    def test_semnalul_ocr_nu_opreste_promovarea_dar_intra_la_sondat(self):
        self.pachet_verificare(mod="succes", semnale=["p, p. 69 · OCR · semnalare OCR"])
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertIn("1 promovate automat, 0 de arbitrat", self.rezultat())
        self.assertIn("## De sondat pe scan (promovate cu semnal OCR)\n\n- `id`", self.rezultat())

    def test_cheie_diferita_semnal_sau_corectura_raman_de_arbitrat(self):
        cazuri = ((dict(mod="succes", cheie="AB"), "cheia oarbă AC ≠ cheia propunerii AB"),
                  (dict(mod="succes", semnale=["id · format · lipsește pas_decisiv"]), "semnale: id · format"),
                  (dict(mod="corectura"), "verdict corectura: Probă"),
                  (dict(mod="succes", semnale=["id, B, p. 69 · justificare · potrivire slabă", "fără categorie"]),
                   "semnale: fără categorie"),
                  (dict(mod="succes", aplica="REFUZAT"), "aplicarea a refuzat: registrul refuză grila"))
        for i, (opt, motiv) in enumerate(cazuri):
            with self.subTest(motiv=motiv):
                if i:
                    self.setUp()
                pachet = self.pachet_verificare(**opt)
                self.assertEqual(self.d.ruleaza("1"), 0)
                self.assertIn("0 promovate automat, 1 de arbitrat", self.rezultat())
                self.assertIn(f"- `id` — {motiv}", self.rezultat())
                self.assertEqual(len(self.aplicari(pachet)), 1 if "aplica" in opt else 0)

    def test_promovarea_asteapta_tyto_inchis(self):
        pachet = self.pachet_verificare("succes")
        with patch("dirijor.tyto_deschis", return_value=True):
            self.assertEqual(self.d.ruleaza("1"), 75)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "produs")
        self.assertEqual(self.aplicari(pachet), [])
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(len(self.aplicari(pachet)), 1)
        self.assertEqual(len((pachet / "apeluri").read_text().splitlines()), 2)

    def test_promovarea_pornita_nu_se_repeta(self):
        pachet = self.pachet_verificare("succes")
        with patch.object(self.d, "promoveaza", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.d.ruleaza("1")
        self.assertEqual(self.d.citeste_stare("1")["faza"], "produs")
        # Sarcina 67 (defectul 2): promovarea întreruptă nu se publică; ajunge la „De decis”, iar cele
        # dependente nu pornesc. Până la sarcina 67, aici se publica (0, „publicat”).
        self.sarcina("2", "claude", dupa="1")
        self.assertEqual(self.d.ruleaza("1"), 1)
        stare = self.d.citeste_stare("1")
        self.assertEqual((stare["faza"], stare["fara_scrieri"]), ("neconfirmat", False))
        self.assertIn("Promovarea grilelor a fost întreruptă", stare["motiv"])
        self.assertIn("`1-proba` e oprită și poate avea scrieri", "\n".join(self.d.de_decis()))
        self.assertEqual(self.d.ruleaza("2"), 1)
        self.assertEqual(self.d.planifica(automat=False), [])
        with self.assertRaisesRegex(RuntimeError, "poate avea scrieri"):
            self.d.reia("1")
        # După control: publicată fără o nouă aplicare, cu avertismentul.
        with patch.object(self.d, "adauga"):
            self.d.reia("1", forteaza=True)
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
        self.assertEqual(self.aplicari(pachet), [])
        self.assertIn("nu s-a confirmat", self.rezultat())
        self.assertIn("nu se știe dacă a intrat", self.d.citeste_stare("1")["pentru_andrei"])

    # --- Revizia lui Gemini, datele (sarcina 67) -------------------------------------------------
    def verificare_produsa(self, aplica):
        """O verificare cu două grile sigure, gata de promovat; `aplica` e scriptul simulat al aplicării."""
        self.sarcina("1", "agy", extra="Tip: verificare\nProfil: proba\n")
        self.sarcina("2", "claude", dupa="1")
        pachet = self.dosar / "Lucru/pachet"
        pachet.mkdir(parents=True)
        (pachet / VERDICTE).write_text(json.dumps({i: {"verdict": "ok", "motiv": "Probă"} for i in "ab"}))
        (pachet / "propunere.json").write_text(json.dumps({"grile": {i: {"cheie": "AC", "semnale": []} for i in "ab"}}))
        (self.dosar / "Sistem").mkdir(exist_ok=True)
        (self.dosar / "Sistem/pachet_verificare.py").write_text(aplica)
        self.d.salveaza("1", {"faza": "produs", "lucrator": "agy", "efort": "high", "pachet": str(pachet),
                              "chei_fixate": {"a": "AC", "b": "AC"}, "sablon_verdicte": {"a": {}, "b": {}},
                              "incercari": [], "rezultat": "verificare"})
        return pachet

    def test_promovarea_neincheiata_pastreaza_ce_a_intrat_si_opreste_sarcina(self):
        # Defectul 3: aplicarea confirmă grila `a`, apoi trece de timp. `b` poate fi intrată sau nu.
        pachet = self.verificare_produsa("import pathlib, sys, time\n"
                                         f"open({str(self.dosar / 'aplicari')!r}, 'a').write('x\\n')\n"
                                         "print('OK a: verificare ok', flush=True)\ntime.sleep(30)\n")
        rulare = subprocess.run

        def scurt(*args, **kw):
            if "aplica" in args[0]:
                kw["timeout"] = 1
            return rulare(*args, **kw)
        self.d.banda_curenta = "date"
        with patch("dirijor.subprocess.run", side_effect=scurt):
            self.assertEqual(self.d.ruleaza("1"), 1)
        stare = self.d.citeste_stare("1")
        self.assertEqual((stare["faza"], stare["fara_scrieri"]), ("neconfirmat", False))
        self.assertEqual(stare["promovare"]["promovate"], ["a"])
        self.assertIn("`b`", stare["promovare"]["neconfirmata"])
        self.assertIn("nu s-a încheiat (a depășit 1 s)", stare["promovare"]["neconfirmata"])
        self.assertIn("(a depășit 1 s); 1 confirmate", stare["motiv"])
        self.assertIn("`1-proba` e oprită și poate avea scrieri", "\n".join(self.d.de_decis()))
        self.assertEqual(self.d.ruleaza("2"), 1)                     # cele dependente nu pornesc
        with patch.object(self.d, "adauga"):
            self.d.reia("1", forteaza=True)
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual((self.dosar / "aplicari").read_text(), "x\n")       # fără o nouă aplicare
        stare = self.d.citeste_stare("1")
        self.assertEqual(stare["faza"], "publicat")
        self.assertNotIn("niciuna", stare["pentru_andrei"])
        self.assertIn("1 a intrat sigur", stare["pentru_andrei"])
        self.assertIn("**Atenție:** aplicarea automată nu s-a încheiat", self.rezultat())

    def test_120_promovarea_la_timeout_pastreaza_iesirea_fara_flush(self):
        # Sarcina 120 (defectul nou 3): pe pipe, fără `-u`, un `print` fără flush rămâne în bufferul procesului
        # omorât la timeout; grila deja confirmată trebuie totuși să rămână promovată.
        self.verificare_produsa("import time\nprint('OK a: verificare ok')\ntime.sleep(30)\n")
        rulare = subprocess.run

        def scurt(*args, **kw):
            if "aplica" in args[0]:
                kw["timeout"] = 1
            return rulare(*args, **kw)
        self.d.banda_curenta = "date"
        with patch("dirijor.subprocess.run", side_effect=scurt):
            self.assertEqual(self.d.ruleaza("1"), 1)
        self.assertEqual(self.d.citeste_stare("1")["promovare"]["promovate"], ["a"])

    def test_refuzul_curat_al_aplicarii_nu_opreste_sarcina(self):
        # Refuzurile explicite (REFUZAT) sunt sigure: grila nu a intrat, rămâne de arbitrat, sarcina se publică.
        self.verificare_produsa("import sys\nprint('OK a: verificare ok')\nprint('REFUZAT b: registrul refuză')\n"
                                "print('1 scrieri efectuate, 1 refuzate.')\nsys.exit(1)\n")
        self.d.banda_curenta = "date"
        self.assertEqual(self.d.ruleaza("1"), 0)
        stare = self.d.citeste_stare("1")
        self.assertEqual(stare["faza"], "publicat")
        self.assertNotIn("neconfirmata", stare["promovare"])
        self.assertIn("1 a intrat singură", stare["pentru_andrei"])

    def test_paza_datelor_inaintea_publicarii_cu_banda_tinuta(self):
        # Defectul 6: verificarea bazei se face înainte de „publicat”, fără să elibereze banda de date între ele.
        pachet = self.verificare_produsa(
            "import pathlib, sys\n"
            "pathlib.Path('Sistem/cognito.db').write_text('stricată')\n"
            "print('OK a: verificare ok')\nprint('OK b: verificare ok')\n")
        (self.dosar / "Sistem/cognito.db").write_text("bună")
        (self.dosar / "Sistem/registru.py").write_text(
            "import json, pathlib, sys\n"
            "d = pathlib.Path(sys.argv[sys.argv.index('--dosar') + 1])\n"
            "faza = json.loads((d / 'Echipa/Coada/stare/1/stare.json').read_text())['faza']\n"
            "open(d / 'paza.txt', 'a').write(faza + '\\n')\n"
            "if (d / 'Sistem/cognito.db').read_text() != 'bună':\n"
            "    sys.exit('EROARE: 1 probleme:\\n  itemul a e stricat')\n")
        tinut = []
        pazeste = self.d.pazeste_datele

        def urmarita(*args):
            tinut.append(self.d._date_tinut)
            return pazeste(*args)
        comenzi, pueue = self.pueue_simulat()
        self.d.banda_curenta = "date"
        with patch.object(self.d, "pazeste_datele", side_effect=urmarita), \
                patch.object(self.d, "pueue", side_effect=pueue), patch.object(self.d, "stare"):
            self.assertEqual(self.d.ruleaza("1"), 1)
        self.assertEqual(tinut, [True])                      # o singură pază, cu banda încă ținută
        self.assertEqual((self.dosar / "paza.txt").read_text(), "produs\n")      # înainte de „publicat”
        stare = self.d.citeste_stare("1")
        self.assertEqual((stare["faza"], stare["fara_scrieri"]), ("neconfirmat", False))
        self.assertIn("Datele au picat verificarea după promovare", stare["motiv"])
        self.assertIn(("pause", "--all"), comenzi)
        self.assertFalse((self.d.marcaj("1").parent / "rezultat.md").exists())
        self.assertNotIn("pentru_andrei", stare)
        # După decizia lui Andrei (PAUZA ștearsă), sarcina rămâne oprită, iar cea dependentă nu pornește.
        (self.d.echipa / "PAUZA").unlink()
        self.assertEqual(self.d.planifica(automat=False), [])
        self.assertEqual(self.d.ruleaza("2"), 1)

    def test_120_text_liber_care_scrie_in_date_e_pazit_inainte_de_publicat(self):
        # Sarcina 120 (defectul nou 1): o sarcină cu text liber care scrie în date (aici „Scrie în Sistem: da”)
        # nu ajunge „publicat” dacă baza pică verificarea; cea dependentă nu pornește după ștergerea PAUZA.
        sistem = self.dosar / "Sistem"
        (sistem / ".copii").mkdir(parents=True)
        (sistem / "cognito.db").write_text("bună")
        (sistem / "registru.py").write_text(
            "import json, pathlib, sys\n"
            "d = pathlib.Path(sys.argv[sys.argv.index('--dosar') + 1])\n"
            "faza = json.loads((d / 'Echipa/Coada/stare/1/stare.json').read_text())['faza']\n"
            "open(d / 'paza.txt', 'a').write(faza + '\\n')\n"
            "if (d / 'Sistem/cognito.db').read_text() != 'bună':\n"
            "    sys.exit('EROARE: 1 probleme:\\n  itemul x e stricat')\n")
        self.sarcina("1", "claude", extra="Scrie în Sistem: da\n")
        self.sarcina("2", "claude", dupa="1")
        os.environ["COGNITO_PROBA"] = "scrie_date"
        tinut = []
        pazeste = self.d.pazeste_datele

        def urmarita(*args):
            tinut.append(self.d._date_tinut)
            return pazeste(*args)
        comenzi, pueue = self.pueue_simulat()
        with patch.object(self.d, "pazeste_datele", side_effect=urmarita), \
                patch.object(self.d, "pueue", side_effect=pueue), patch.object(self.d, "stare"):
            self.assertEqual(self.d.ruleaza("1", amana=True), 1)
        self.assertEqual(tinut, [True])                      # o singură pază, cu banda încă ținută
        self.assertEqual((self.dosar / "paza.txt").read_text(), "produs\n")      # înainte de „publicat”
        stare = self.d.citeste_stare("1")
        self.assertEqual((stare["faza"], stare["fara_scrieri"]), ("neconfirmat", False))
        self.assertIn("Datele au picat verificarea după lucrul sarcinii", stare["motiv"])
        self.assertIn(("pause", "--all"), comenzi)
        self.assertFalse((self.d.marcaj("1").parent / "rezultat.md").exists())
        (self.d.echipa / "PAUZA").unlink()
        self.assertEqual(self.d.planifica(automat=False), [])
        os.environ["COGNITO_PROBA"] = "succes"
        self.assertEqual(self.d.ruleaza("2"), 1)
        # După control, `reia --forteaza` publică fără un nou apel al agentului.
        (sistem / "cognito.db").write_text("bună")
        with patch.object(self.d, "adauga"):
            self.d.reia("1", forteaza=True)
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
        self.assertEqual(len([a for a in self.apeluri() if "--json-schema" not in a]), 1)

    def test_codex_si_agy_in_dosarul_datelor_trec_prin_banda_de_date(self):
        # Defectul 1: codex și agy pot scrie oriunde în dosarul lor; cu datele reale acolo, sarcina lor
        # așteaptă Tyto închis și ține banda de date, ca una cu „Scrie în Sistem: da”.
        (self.dosar / "Sistem").mkdir()
        self.sarcina("1", "codex")
        self.sarcina("2", "agy")
        self.sarcina("3", "claude")                        # claude: Sistem/ interzis prin sandbox
        copie = Path(tempfile.mkdtemp(prefix="cognito-copie-", dir="/tmp"))
        self.addCleanup(shutil.rmtree, copie, True)
        (copie / "Sistem").mkdir()                         # o copie de lucru are alt Sistem/, nu datele reale
        (copie / "Sistem/registru.py").touch()
        init_git(copie)
        (self.d.coada / "4-proba.md").write_text(f"Lucrător: codex\nDosar: {copie}\n\n# Probă\n")
        comenzi, pueue = self.pueue_simulat()
        with patch.object(self.d, "porneste_daemon", return_value={"groups": {}, "tasks": {}}), \
                patch.object(self.d, "pueue", side_effect=pueue), patch.object(self.d, "stare"):
            self.d.adauga(["1", "2", "3", "4"])
        grupuri = {c[c.index("--label") + 1]: c[c.index("--group") + 1] for c in comenzi if c[0] == "add"}
        self.assertEqual(grupuri, {"1-proba": "date", "2-proba": "date", "3-proba": "lucru-claude",
                                   "4-proba": "lucru-codex"})
        with patch("dirijor.tyto_deschis", return_value=True):
            with self.assertRaisesRegex(RuntimeError, "sarcinile 1, 2 scriu"):
                self.d.adauga(["1", "2"])
            self.assertEqual(self.d.ruleaza("1"), 75)
            self.assertEqual(self.d.citeste_stare("1")["faza"], "tyto_deschis")
            self.assertEqual(self.d.ruleaza("3"), 0)
            self.assertEqual(self.d.ruleaza("4"), 0)
        # Cât ține altă sarcină banda de date, sarcina codex din dosarul datelor așteaptă.
        tinut = self.tine_lacat(self.d.stari / "date.lock", 1.5)
        inceput = time.monotonic()
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertGreater(time.monotonic() - inceput, 1)
        self.assertEqual(tinut.wait(timeout=5), 0)
        self.assertEqual(self.d.citeste_stare("1")["banda"], "date")

    def test_acelasi_furnizor_refuza_sarcina(self):
        pachet = self.pachet_verificare("acelasi_furnizor")
        self.assertEqual(self.d.ruleaza("1"), 1)
        self.assertIn("același furnizor", self.d.citeste_stare("1")["motiv"])
        self.assertFalse((pachet / "apeluri").exists())

    def test_verificatorul_si_furnizorii(self):
        if not (SISTEM / "pachet_verificare.py").is_file():
            self.skipTest(FARA_SISTEM)
        sys.path.insert(0, str(SISTEM))
        self.addCleanup(sys.path.remove, str(SISTEM))
        import pachet_verificare as pv
        for nume, furnizor in (("GPT", "openai"), ("Claude", "anthropic"), ("Gemini Neon", "google"),
                               ("GPT (Codex)", "openai"), ("Claude Opus", "anthropic"), ("Altul", None)):
            self.assertEqual(pv.furnizor(nume), furnizor)
        for producator, verificator in (("GPT", "GPT (Codex)"), ("Claude", "Claude Opus"), ("Necunoscut", "Gemini Neon")):
            with self.assertRaises(pv.registru.Eroare):
                pv.refuza_acelasi_furnizor({"generat_de": producator}, verificator)
        pv.refuza_acelasi_furnizor({"generat_de": "GPT"}, "Gemini Neon")
        sarcina = self.d.coada / "1-proba.md"
        for worker in ("agy", "claude", "codex"):
            sarcina.write_text(f"Tip: verificare\nProfil: p\nLucrător: {worker}\n\n# Probă\n")
            self.assertEqual(self.d.sarcina("1").lucrator, worker)
        sarcina.write_text("Tip: verificare\nProfil: p\nLucrător: ollama\n\n# Probă\n")
        with self.assertRaises(ValueError):
            self.d.sarcina("1")

    def test_json_nevalid_retrimis_o_data_doar_cu_erorile(self):
        pachet = self.pachet_verificare("json_rau")
        self.assertEqual(self.d.ruleaza("1"), 0)
        apeluri = [json.loads(x) for x in (pachet / "apeluri").read_text().splitlines()]
        self.assertEqual(len(apeluri), 3)
        self.assertEqual(apeluri[1][apeluri[1].index("--conversation") + 1], "sesiune-agy")
        corectie = (pachet / "prompt-2.txt").read_text()
        self.assertIn("nu este JSON valid", corectie)
        self.assertLess(len(corectie), 300)
        self.assertEqual([r["rezultat"] for r in self.randuri_consum()],
                         ["reluare_verificare", "chei_fixate", "produs"])

    def proba_refuz(self, mod, rezultate):
        pachet = self.pachet_verificare(mod)
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
        self.assertEqual(len((pachet / "apeluri").read_text().splitlines()), 3)
        self.assertEqual([r["rezultat"] for r in self.randuri_consum()], rezultate)
        self.assertEqual(self.randuri_consum()[0]["iesire"], "7")
        self.assertEqual(self.randuri_consum()[0]["tokeni"], "60")

    def test_reia_refuzul_in_etapa_cheilor(self):
        self.proba_refuz("refuz", ["reluare_verificare", "chei_fixate", "produs"])

    def test_reia_refuzul_in_etapa_comparatiei(self):
        self.proba_refuz("refuz_comparatie", ["chei_fixate", "reluare_verificare", "produs"])

    def test_raspuns_gol_de_doua_ori(self):
        pachet = self.pachet_verificare("gol")
        self.assertEqual(self.d.ruleaza("1"), 1)
        self.assertEqual(self.d.ruleaza("1"), 1)
        self.assertEqual(len((pachet / "apeluri").read_text().splitlines()), 2)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "neconfirmat")
        self.assertEqual([r["rezultat"] for r in self.randuri_consum()], ["reluare_verificare", "neconfirmat"])
        self.assertFalse((pachet / "propunere.json").exists())

    def test_cmp_nu_poate_schimba_cheia(self):
        pachet = self.pachet_verificare("schimba_cheia")
        self.assertEqual(self.d.ruleaza("1"), 1)
        stare = self.d.citeste_stare("1")
        self.assertIn("câmpuri nepermise", stare["motiv"])
        self.assertEqual(stare["chei_fixate"], {"id": "AC"})
        self.assertEqual(self.aplicari(pachet), [])

    def test_imagine_lipsa_opreste_inainte_de_cli(self):
        pachet = self.pachet_verificare("succes", imagine=False)
        self.assertEqual(self.d.ruleaza("1"), 1)
        self.assertIn("p069.png", self.d.citeste_stare("1")["motiv"])
        self.assertFalse((pachet / "apeluri").exists())

    def test_consum_partial_fara_eveniment_terminal(self):
        self.pachet_verificare("partial")
        self.assertEqual(self.d.ruleaza("1"), 1)
        rand, = self.randuri_consum()
        self.assertEqual((rand["rezultat"], rand["cache"], rand["rationament"]), ("neconfirmat", "20", "3"))

    # --- Sarcina 30 ---------------------------------------------------------------------------
    def test_id_cu_doua_puncte_are_cheie_sigura_in_schema(self):
        id_ = "pascanu2005:c3:g011"
        pachet = self.pachet_verificare("succes", worker="claude", id_=id_)
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
        verdicte = json.loads((pachet / VERDICTE).read_text())
        self.assertEqual(list(verdicte), [id_])
        self.assertEqual(verdicte[id_]["verdict"], "ok")
        self.assertEqual(self.d.citeste_stare("1")["chei_fixate"], {id_: "AC"})
        self.assertIn("g1 = pascanu2005:c3:g011", (pachet / "prompt-1.txt").read_text())
        (_, lot), = self.aplicari(pachet)
        self.assertEqual(list(lot), [id_])

    def test_chei_schema(self):
        from dirijor import chei_schema
        self.assertEqual(chei_schema(["a:1", "g1", "b-2", "c:3"]), {"a:1": "g2", "g1": "g1", "b-2": "b-2", "c:3": "g3"})

    def pueue_simulat(self, tasks=None, grupuri=("default",)):
        comenzi = []

        def pueue(*args):
            comenzi.append(args)
            if args[0] == "add":
                return str(100 + len(comenzi))
            if args[:2] == ("status", "--json"):
                return json.dumps({"groups": {g: {"status": "Running"} for g in grupuri}, "tasks": tasks or {}})
            return ""
        return comenzi, pueue

    def test_porneste_fara_numere_in_ordine_si_cu_dependente(self):
        self.sarcina("3")
        self.sarcina("10", dupa="12")
        self.sarcina("12")
        self.sarcina("2b")
        self.sarcina("5")                   # publicată
        self.sarcina("7")                   # oprită cu scrieri posibile
        self.sarcina("8", dupa="7")         # depinde de una oprită
        self.d.salveaza("5", {"faza": "publicat"})
        self.d.salveaza("7", {"faza": "neconfirmat", "motiv": "x"})
        comenzi, pueue = self.pueue_simulat()
        with patch.object(self.d, "porneste_daemon", return_value={"groups": {"default": {}}, "tasks": {}}), \
                patch.object(self.d, "pueue", side_effect=pueue), patch.object(self.d, "stare"):
            self.d.porneste()
        adaugate = [c[c.index("--label") + 1] for c in comenzi if c[0] == "add" and "--label" in c]
        # Sarcina 68: veghea pornește înaintea planificării (Stare.md, scris la adăugare, o vede deja vie).
        self.assertEqual(adaugate, ["veghe", "2b-proba", "3-proba", "12-proba", "10-proba"])
        dupa12 = next(c for c in comenzi if c[0] == "add" and "10-proba" in c)
        id12 = str(100 + 1 + comenzi.index(next(c for c in comenzi if c[0] == "add" and "12-proba" in c)))
        self.assertEqual(dupa12[dupa12.index("--after") + 1], id12)
        self.assertIn(("start", "--all"), comenzi)
        self.assertTrue((self.d.stari / "automat").exists())

        # O sarcină nouă e luată la sfârșitul celei curente (callback) doar în modul automat, fără „start”.
        self.sarcina("13")
        comenzi.clear()
        activi = {str(i): {"id": i, "label": e, "status": {"Queued": {}}}
                  for i, e in enumerate(["2b-proba", "3-proba", "12-proba", "10-proba"])}
        with patch.object(self.d, "porneste_daemon", return_value={"groups": {"default": {}}, "tasks": activi}), \
                patch.object(self.d, "pueue", side_effect=pueue), patch.object(self.d, "stare"):
            self.assertEqual(self.d.planifica(), ["2b", "3", "10", "12", "13"])
        adaugate = [c[c.index("--label") + 1] for c in comenzi if c[0] == "add"]
        self.assertEqual(adaugate, ["13-proba"])
        self.assertFalse([c for c in comenzi if c[0] == "start"])
        (self.d.stari / "automat").unlink()
        self.assertEqual(self.d.planifica(), [])

    def test_limita_claude_reala_din_campurile_api(self):
        from dirijor import LIMITA, citeste_log
        citit = citeste_log(PROBA_LIMITA_CLAUDE, "claude")
        self.assertEqual(citit["limita"], "You've hit your 5-hour limit · resets 9:20pm (Europe/Bucharest)")
        self.assertEqual(citit["reluare"], 1797016800)          # 11.12, 21:20 la București
        self.assertIsNone(citit["rezultat"])
        self.assertEqual(citit["sesiune"], "5ab14d7b-636e-40f5-a8fa-a59619ca8996")
        self.assertTrue(LIMITA.search("You've hit your 5-hour limit"))
        acum = datetime(2026, 12, 11, 20, 42).timestamp()
        self.assertEqual(datetime.fromtimestamp(reluare_la(citit["limita"], acum)), datetime(2026, 12, 11, 21, 20))
        # Câmpurile singure ajung, oricare ar fi textul.
        fals = self.dosar / "fals.jsonl"
        fals.write_text(json.dumps({"type": "result", "subtype": "success", "is_error": True, "session_id": "s",
                                    "api_error_type": "rate_limit_error", "result": "Altceva"}) + "\n")
        self.assertTrue(citeste_log(fals, "claude")["limita"])
        fals.write_text(json.dumps({"type": "result", "subtype": "success", "is_error": True, "session_id": "s",
                                    "api_error_status": 500, "result": "Overloaded"}) + "\n")
        self.assertFalse(citeste_log(fals, "claude")["limita"])

    def test_limita_claude_amana_si_dependentele_asteapta(self):
        os.environ.update(COGNITO_PROBA="limita_claude", COGNITO_PROBA_LIMITA=str(PROBA_LIMITA_CLAUDE))
        self.sarcina("1", "claude")
        self.sarcina("2", "codex", dupa="1")
        with patch.object(self.d, "stare"):
            self.assertEqual(self.d.ruleaza("1", amana=True), 0)
            stare = self.d.citeste_stare("1")
            self.assertEqual(stare["faza"], "limita")
            self.assertEqual(stare["sesiune"], "5ab14d7b-636e-40f5-a8fa-a59619ca8996")
            self.assertAlmostEqual(stare["reluare"], time.time() + 3600, delta=30)   # din resetsAt
            self.assertIn("claude", self.d.limite())
            self.assertEqual(self.d.ruleaza("2", amana=True), 0)            # dependenta: așteaptă, nu cade
            self.assertIn("așteaptă sarcina 1", self.d.citeste_stare("2")["amanare"])
            self.assertNotEqual(self.d.citeste_stare("2").get("faza"), "neconfirmat")
            self.assertFalse(any(x in "\n".join(self.d.de_decis()) for x in ("1-proba", "2-proba")))
            (self.d.stari / "automat").touch()
            with patch.object(self.d, "adauga") as adauga:
                self.d.planifica()
            adauga.assert_not_called()                                      # până la ora resetării
            stare.update(reluare=time.time() - 1)
            self.d.salveaza("1", stare)
            self.d.sterge_limita("claude")
            with patch.object(self.d, "adauga") as adauga:
                self.assertEqual(self.d.planifica(), ["1", "2"])
            self.assertEqual(self.d.ruleaza("1", amana=True), 0)            # reluată în aceeași sesiune
            self.assertIn("5ab14d7b-636e-40f5-a8fa-a59619ca8996", self.apeluri()[1])
            self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
            self.assertEqual(self.d.ruleaza("2", amana=True), 0)
            self.assertEqual(self.d.citeste_stare("2")["faza"], "publicat")

    def test_limita_fable_din_cli_lasa_opus_sa_lucreze(self):
        log = self.dosar / "fable.jsonl"
        log.write_text(json.dumps({
            "type": "assistant", "api_error_type": "rate_limit_error",
            "api_error_params": {"plan_limit_line": "You've hit your Fable limit · resets 10am (Europe/Bucharest)",
                                 "rate_limit_info": {"resetsAt": 1797016800}},
        }) + "\n", encoding="utf-8")
        os.environ.update(COGNITO_PROBA="limita_claude", COGNITO_PROBA_LIMITA=str(log))
        for nr, model in (("1", "fable"), ("2", "opus"), ("3", "claude-fable-5-2"), ("4", "implicit")):
            self.sarcina(nr, "claude", extra=f"Model: {model}\n")
        with patch.object(self.d, "stare"):
            self.assertEqual(self.d.ruleaza("1", amana=True), 0)
            reluare = self.d.citeste_stare("1")["reluare"]
            self.assertEqual(self.d.gata_de_pornire()[0], ["2", "4"])
            self.assertEqual(self.d.ruleaza("2", amana=True), 0)
            self.assertEqual(self.d.citeste_stare("2")["faza"], "publicat")
            self.assertEqual(self.d.ruleaza("3", amana=True), 0)
            self.assertEqual(len(self.apeluri()), 2)
            self.assertIn("fable", self.d.citeste_stare("3")["amanare"].lower())
            self.assertIn("fable", "\n".join(self.d.de_decis()).lower())
            self.assertIn(dirijor.ora_scurta(reluare), "\n".join(self.d.de_decis()))
            self.assertIn("fable", "\n".join(self.d.tablou_agenti()).lower())
            with patch.object(dirijor.time, "time", return_value=reluare + 1):
                self.assertEqual(self.d.gata_de_pornire()[0], ["1", "3", "4"])

    def test_codexbar_fereastra_fable_nu_inlocuieste_cota_comuna(self):
        acum = time.time()
        fable = {"id": "claude-weekly-scoped-fable", "title": "Fable only",
                 "window": {"usedPercent": 100, "windowMinutes": 10080, "resetsAt": acum + 3600}}
        ferestre = {
            "primary": {"usedPercent": 13, "windowMinutes": 300},
            "secondary": {"usedPercent": 74, "windowMinutes": 10080},
            "extraRateWindows": [fable, {"id": "claude-designs", "title": "Designs", "window": fable["window"]}],
        }
        citire = SimpleNamespace(stdout=json.dumps([{"provider": "claude", "usage": ferestre}]))
        self.sarcina("1", "claude", extra="Model: fable\n")
        self.sarcina("2", "claude", extra="Model: opus\n")
        with patch.object(dirijor, "cale_codexbar", return_value="codexbar"), \
                patch.object(dirijor, "comanda", return_value=citire):
            cote = dirijor.cote_codexbar()
        self.assertEqual(cote["claude"]["sesiune"]["ramas"], 87)
        self.assertEqual(cote["claude"]["saptamana"]["ramas"], 26)
        cache = self.d.stari / "agenti.json"
        cache.write_text(json.dumps({"ora": acum, "tokeni": {}, "cote": cote}))
        self.assertEqual(self.d.gata_de_pornire()[0], ["2"])
        self.assertIn("Fable", "\n".join(self.d.tablou_agenti()))
        self.assertIn("Fable", "\n".join(self.d.de_decis()))
        with patch.object(dirijor.time, "time", return_value=acum + 3601):
            self.assertEqual(self.d.gata_de_pornire()[0], ["1", "2"])

    def test_255_429_e_supraincarcare_trecatoare_nu_limita_contului(self):
        from dirijor import citeste_log
        log = self.dosar / "429.jsonl"
        for text in ("exceeded retry limit, last status: 429 Too Many Requests", "429 Too Many Requests",
                     "stream error: exceeded retry limit", "unexpected status: 429"):
            with self.subTest(text=text):
                log.write_text(json.dumps({"type": "error", "message": text}) + "\n")
                citit = citeste_log(log, "codex")
                self.assertEqual((citit["limita"], citit["supraincarcare"]), (text, True))
        # Limita contului rămâne limită, și când vine cu 429; un răspuns reușit după reîncercări le șterge pe amândouă.
        for text in ("Usage limit reached; try again at 23:59 (HTTP 429 Too Many Requests)", "HTTP 429", "Usage limit"):
            with self.subTest(text=text):
                log.write_text(json.dumps({"type": "error", "message": text}) + "\n")
                self.assertEqual(citeste_log(log, "codex")["supraincarcare"], False)
                self.assertTrue(citeste_log(log, "codex")["limita"])
        log.write_text("\n".join(json.dumps(e) for e in (
            {"type": "error", "message": "exceeded retry limit, last status: 429 Too Many Requests"},
            {"type": "turn.failed", "error": {"message": "You've hit your usage limit. Try again at 23:59."}})) + "\n")
        self.assertEqual(citeste_log(log, "codex")["supraincarcare"], False)
        log.write_text("\n".join(json.dumps(e) for e in (
            {"type": "error", "message": "429 Too Many Requests"},
            {"type": "item.completed", "item": {"type": "agent_message", "text": "REZULTAT: făcut"}},
            {"type": "turn.completed"})) + "\n")
        self.assertEqual((citeste_log(log, "codex")["limita"], citeste_log(log, "codex")["supraincarcare"]),
                         ("", False))
        self.assertEqual([dirijor.pauza_supraincarcare([{"supraincarcare": True}] * n) for n in (1, 2, 9)],
                         [300, 600, 1800])
        self.assertEqual(dirijor.pauza_supraincarcare([{"supraincarcare": True}, {"rezultat": "produs"}]), 300)

    def test_255_supraincarcarea_se_reia_dupa_minute_fara_de_decis_si_fara_limita(self):
        os.environ["COGNITO_PROBA"] = "429"
        self.sarcina("1", "codex")
        self.sarcina("2", "codex")
        with patch.object(self.d, "stare"):
            inainte = time.time()
            self.assertEqual(self.d.ruleaza("1", amana=True), 0)
            stare = self.d.citeste_stare("1")
            self.assertEqual(stare["faza"], "limita")
            self.assertTrue(stare["supraincarcare"])
            self.assertTrue(stare["incercari"][-1]["supraincarcare"])
            self.assertGreaterEqual(stare["reluare"], inainte + dirijor.SUPRAINCARCARE_PAUZA)
            self.assertLess(stare["reluare"], time.time() + dirijor.SUPRAINCARCARE_PAUZA + 1)
            self.assertEqual(stare["sesiune"], "sesiune-codex")
            self.assertNotIn("codex", self.d.limite())                     # nu e limita contului
            self.assertFalse(any("1-proba" in x for x in self.d.de_decis()))
            self.assertEqual(self.d.ruleaza("1", amana=True), 0)            # tot amânată, fără apel nou
            self.assertEqual(len(self.apeluri()), 1)
            self.assertIn("supraîncărcat", self.d.citeste_stare("1")["amanare"])
            self.assertEqual(self.d.ruleaza("2", amana=True), 0)            # același agent: lucrează
            self.assertEqual(self.d.citeste_stare("2")["faza"], "publicat")
            with patch.object(dirijor.time, "time", return_value=stare["reluare"] + 1):
                self.assertIn("1", self.d.gata_de_pornire()[0])
            stare.update(reluare=time.time() - 1)
            self.d.salveaza("1", stare)
            self.assertEqual(self.d.ruleaza("1", amana=True), 0)            # reluată în aceeași sesiune
            self.assertIn("sesiune-codex", self.apeluri()[2])
            self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
            self.assertNotIn("supraincarcare", self.d.citeste_stare("1"))

    def test_354_supraincarcarea_codex_cu_diagnostic_structurat_si_429_generic(self):
        text = "exceeded retry limit, last status: 429 Too Many Requests"
        eroare = {"type": "turn.failed", "error": {"code": "rate_limit_exceeded", "message": text}}
        log = self.dosar / "429.jsonl"
        for linii in (("HTTP 429", json.dumps(eroare)), (json.dumps(eroare), "HTTP 429")):
            log.write_text("\n".join(linii) + "\n")
            rezultat = dirijor.citeste_log(log, "codex")
            self.assertEqual((rezultat["limita"], rezultat["supraincarcare"]), (text, True))
        eroare["error"]["code"] = "usage_limit_reached"
        log.write_text(json.dumps(eroare) + "\n")
        self.assertFalse(dirijor.citeste_log(log, "codex")["supraincarcare"])

    def test_limita_unui_agent_nu_opreste_ceilalti(self):
        os.environ["COGNITO_PROBA"] = "ora"
        self.sarcina("1", "codex")
        self.sarcina("2", "codex")
        self.sarcina("3", "claude")
        with patch.object(self.d, "stare"):
            self.assertEqual(self.d.ruleaza("1", amana=True), 0)   # limită: eliberează locul
        self.assertEqual(self.d.citeste_stare("1")["faza"], "limita")
        self.assertIn("codex", self.d.limite())
        self.assertEqual(self.d.ruleaza("2", amana=True), 0)        # același agent: amânată, fără apel
        self.assertEqual(len(self.apeluri()), 1)
        self.assertIn("codex la limită", self.d.citeste_stare("2")["amanare"])
        self.assertEqual(self.d.ruleaza("3", amana=True), 0)        # alt agent: merge
        self.assertEqual(self.d.citeste_stare("3")["faza"], "publicat")
        (self.d.stari / "automat").touch()
        with patch.object(self.d, "adauga") as adauga:
            self.d.planifica()
        adauga.assert_not_called()                                 # 1 și 2 așteaptă ora de reluare
        self.assertIn("la limită până la", "\n".join(self.d.tablou_agenti()))

    def test_verificatorul_la_limita_e_inlocuit_de_alt_furnizor(self):
        pachet = self.pachet_verificare("succes", worker="claude", antet="Producător: agy\n")
        self.d.noteaza_limita("claude", time.time() + 3600, "0")
        self.assertEqual(self.d.ruleaza("1", amana=True), 0)
        stare = self.d.citeste_stare("1")
        self.assertEqual((stare["faza"], stare["lucrator"], stare["inlocuit"]["numit"]), ("publicat", "codex", "claude"))
        (argv, _), = self.aplicari(pachet)
        self.assertIn("--de=GPT (Codex)", argv)
        # Fără producător cunoscut, sarcina așteaptă verificatorul numit.
        self.setUp()
        self.pachet_verificare("succes", worker="claude")
        self.d.noteaza_limita("claude", time.time() + 3600, "0")
        self.assertEqual(self.d.ruleaza("1", amana=True), 0)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "limita")
        self.assertFalse((self.dosar / "apeluri").exists())

    # --- Revizia lui Gemini, defectul 10 (sarcina 70) ----------------------------------------------
    def oprita_cu_pachet(self, antet):
        """Sarcina 1 oprită fără scrieri, cu pachetul, șablonul și cheile fixate ale setărilor din `antet`."""
        (self.d.coada / "1-proba.md").write_text(f"Dosar: {self.dosar}\nEfort: high\n{antet}\n# Probă\n")
        s = self.d.sarcina("1")
        pachet = self.dosar / "Lucru/pachet-vechi"
        pachet.mkdir(parents=True, exist_ok=True)
        stare = {"faza": "neconfirmat", "fara_scrieri": True, "motiv": "probă", "lucrator": s.lucrator,
                 "efort": "high", "incercari": [{}], "pachet": str(pachet), "sablon_verdicte": {"a": {}},
                 "chei_fixate": {"a": "AC"}}
        stare.update({k: v for k, v in zip(("verificare", "apis_local", "productie"), self.d.setari_tip(s)) if v})
        self.d.salveaza("1", stare)

    def reluata(self, antet):
        (self.d.coada / "1-proba.md").write_text(f"Dosar: {self.dosar}\nEfort: high\n{antet}\n# Probă\n")
        with patch.object(self.d, "adauga"), contextlib.redirect_stdout(io.StringIO()):
            self.d.reia("1")
        return {k for k in ("pachet", "sablon_verdicte", "chei_fixate") if k in self.d.citeste_stare("1")}

    def test_reia_fara_scrieri_pastreaza_pachetul_doar_cu_aceleasi_setari(self):
        verif = "Tip: verificare\nLucrător: agy\nProfil: proba\n"
        prod = "Tip: productie\nLucrător: agy\nSursa: src\nPagini: 1-2\nProfil: p\n"
        cazuri = [(verif, verif, True), (verif, verif.replace("proba", "alta"), False),
                  (verif, verif.replace("agy", "claude"), False), (verif, verif + "Număr: 3\n", False),
                  (prod, prod, True), (prod, prod.replace("1-2", "3-4"), False),
                  (prod, prod.replace("Profil: p", "Profil: q"), False)]
        for vechi, nou, pastreaza in cazuri:
            with self.subTest(vechi=vechi, nou=nou):
                self.oprita_cu_pachet(vechi)
                ramase = self.reluata(nou)
                self.assertEqual(ramase, {"pachet", "sablon_verdicte", "chei_fixate"} if pastreaza else set())

    def test_esec_fara_scrieri_se_reia_iar_cel_cu_scrieri_ramane_oprit(self):
        self.sarcina("1", "codex")
        os.environ["COGNITO_PROBA"] = "esec"
        for _ in range(2):
            self.assertEqual(self.d.ruleaza("1", amana=True), 0)
            stare = self.d.citeste_stare("1")
            self.d.salveaza("1", {**stare, "reluare": time.time() - 1})
        self.assertEqual(self.d.ruleaza("1", amana=True), 1)
        stare = self.d.citeste_stare("1")
        self.assertEqual((stare["faza"], stare["fara_scrieri"]), ("neconfirmat", True))
        self.assertIn("reia 1`", "\n".join(self.d.de_decis()))
        with patch.object(self.d, "adauga") as adauga:
            self.d.reia("1")
        adauga.assert_called_once_with(["1"])
        self.assertNotIn("faza", self.d.citeste_stare("1"))
        os.environ["COGNITO_PROBA"] = "succes"
        self.assertEqual(self.d.ruleaza("1", amana=True), 0)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")

        self.sarcina("2", "codex")
        os.environ["COGNITO_PROBA"] = "esec_scrie"
        self.assertEqual(self.d.ruleaza("2", amana=True), 1)
        stare = self.d.citeste_stare("2")
        self.assertFalse(stare["fara_scrieri"])
        self.assertIn("jumatate.md", stare["motiv"])
        self.assertIn("`2-proba` e oprită și poate avea scrieri", "\n".join(self.d.de_decis()))
        with self.assertRaisesRegex(RuntimeError, "poate avea scrieri"), patch.object(self.d, "adauga"):
            self.d.reia("2")
        with patch.object(self.d, "adauga"):
            self.d.reia("2", forteaza=True)
        stare = self.d.citeste_stare("2")
        self.assertNotIn("faza", stare)
        self.assertEqual(len(stare["incercari"]), 1)             # istoria rămâne; sesiunea, dacă există, continuă
        with patch.object(self.d, "stare"):
            self.d.inchide("2", "verificat de Octopus")
        self.assertEqual(self.d.citeste_stare("2")["faza"], "publicat")

    def test_paza_datelor_opreste_coada(self):
        # Proba simulează o sesiune veche, care poate încă scrie în dosarul comun.
        veche = patch.object(self.d, "lucreaza_in_copie", return_value=False)
        veche.start()
        self.addCleanup(veche.stop)
        sistem = self.dosar / "Sistem"
        (sistem / ".copii").mkdir(parents=True)
        (sistem / ".copii/cognito-2025-12-31T00-00-00-000000.db").write_text("veche")
        (sistem / "cognito.db").write_text("bună")
        (sistem / "registru.py").write_text("import sys, pathlib\n"
                                           "d = pathlib.Path(sys.argv[sys.argv.index('--dosar') + 1])\n"
                                           "if (d / 'Sistem/cognito.db').read_text() != 'bună':\n"
                                           "    sys.exit('EROARE: 1 probleme:\\n  itemul x e stricat')\n"
                                           "print('OK: baza trece')\n")
        self.sarcina("1", "codex")
        self.sarcina("2", "codex")
        self.assertEqual(self.d.ruleaza("1", amana=True), 0)
        self.assertFalse((self.d.echipa / "PAUZA").exists())      # nimic scris în date: fără verificare
        os.environ["COGNITO_PROBA"] = "scrie_date"
        comenzi, pueue = self.pueue_simulat()
        with patch.object(self.d, "pueue", side_effect=pueue), patch.object(self.d, "stare"):
            self.assertEqual(self.d.ruleaza("2", amana=True), 1)   # sarcina 120: oprită, nepublicată
        self.assertEqual(self.d.citeste_stare("2")["faza"], "neconfirmat")
        self.assertIn(("pause", "--all"), comenzi)                 # toate benzile
        pauza = (self.d.echipa / "PAUZA").read_text()
        self.assertIn("cognito-2026-01-01T00-00-00-000000.db", pauza)
        self.assertIn("itemul x e stricat", pauza)
        self.assertEqual((sistem / "cognito.db").read_text(), "stricată")       # nu restaurează
        self.assertIn("Datele au picat verificarea", "\n".join(self.d.de_decis()))
        self.sarcina("3")
        with self.assertRaisesRegex(RuntimeError, "pauză"):
            self.d.porneste()
        self.assertEqual(self.d.planifica(automat=False), [])

    def test_tabloul_agentilor(self):
        self.sarcina("1", "claude")
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.d.salveaza("2", {"faza": "in_lucru", "lucrator": "agy", "inceput": time.time()})
        self.tine_lacat(self.d.stari / "agent-agy.lock")         # sarcina 69: agentul chiar lucrează
        (self.d.coada / "2-lunga.md").write_text("Lucrător: agy\n\n# Probă\n")
        tablou = "\n".join(self.d.tablou_agenti())
        self.assertIn("| Claude | liber | `1-proba` · publicat", tablou)
        self.assertIn("| Gemini/agy | lucrează la „Probă” (`2-lunga`)", tablou)
        self.assertIn("| Model local | liber | — | 0 · 0 (doar coada) | locală, fără cotă |", tablou)
        self.assertIn("17 · 17 (doar coada)", tablou)

    # --- Oprirea unei singure lucrări (sarcina 160) --------------------------------------------------
    def asteapta_fisier(self, nume, termen=30):
        sfarsit = time.monotonic() + termen
        while not (self.dosar / nume).exists():
            self.assertLess(time.monotonic(), sfarsit, f"{nume} n-a apărut")
            time.sleep(0.05)

    def asteapta_mort(self, pid, termen=15):
        sfarsit = time.monotonic() + termen
        while dirijor.proces_viu(pid):
            self.assertLess(time.monotonic(), sfarsit, f"procesul {pid} trăiește încă")
            time.sleep(0.05)

    def opreste_la_final(self, proc):
        def opreste():
            if proc.poll() is None:
                for p in dirijor.descendenti(proc.pid):
                    with contextlib.suppress(OSError):
                        os.kill(p, signal.SIGKILL)
                proc.kill()
            proc.wait()
        self.addCleanup(opreste)

    @unittest.skipUnless(shutil.which("node"), "Proba sesiunii separate cere Node.")
    def test_200_opreste_procesele_desprinse_doar_ale_lucrarii_alese(self):
        os.environ["COGNITO_PROBA"] = "desprins"
        self.sarcina("1", "claude")
        self.sarcina("2", "codex")
        pids = {}
        for nr, agent in (("1", "claude"), ("2", "codex")):
            job = self.jobul(nr, "lucru")
            self.opreste_la_final(job)
            self.asteapta_fisier(f"pornit-{agent}")
            pids[agent] = [int((self.dosar / f"nepot-{agent}-{tip}.pid").read_text())
                           for tip in ("grup", "sesiune", "sistem")]
            for pid in pids[agent]:
                def curata(p=pid):
                    with contextlib.suppress(ProcessLookupError):
                        os.kill(p, signal.SIGKILL)
                self.addCleanup(curata)
                self.assertNotIn(pid, dirijor.descendenti(job.pid))
                if sys.platform == "darwin":
                    self.assertEqual(dirijor.info_proces(pid)[0], 1)
        with patch.object(self.d, "stare"):
            self.d.opreste_lucrarea("1")
        self.assertEqual("neconfirmat", self.d.citeste_stare("1")["faza"])
        for pid in pids["claude"]:
            self.assertIsNone(dirijor.info_proces(pid), f"Procesul desprins {pid} încă rulează")
        self.assertTrue(all(dirijor.info_proces(p) is not None for p in pids["codex"]))

    def test_160_opreste_doar_lucrarea_asta_si_elibereaza_agentul(self):
        os.environ["COGNITO_PROBA"] = "agatat"
        self.sarcina("1", "claude")
        self.sarcina("2", "codex")
        unu, doi = self.jobul("1", "lucru"), self.jobul("2", "lucru")
        for proc in (unu, doi):
            self.opreste_la_final(proc)
        self.asteapta_fisier("pornit-claude")
        self.asteapta_fisier("pornit-codex")
        nepot_claude = int((self.dosar / "nepot-claude.pid").read_text())
        nepot_codex = int((self.dosar / "nepot-codex.pid").read_text())
        self.assertTrue(self.d.agent_ocupat("claude"))
        self.assertEqual(unu.pid, self.d.pid_lucrare("1"))
        panou = dirijor.Panou(self.d, "cod", 0)
        self.assertEqual(["opreste-lucrarea", "1"], panou.argumente({"actiune": "opreste_lucrarea", "sarcina": "1"}))
        inceput = time.monotonic()
        with patch.object(self.d, "stare"), contextlib.redirect_stdout(io.StringIO()) as iesire:
            self.d.opreste_lucrarea("1")
        self.assertLess(time.monotonic() - inceput, 30)
        self.assertIn("Lucrarea 1 e oprită. Poate avea scrieri", iesire.getvalue())
        self.assertEqual(1, unu.wait(timeout=30))
        self.asteapta_mort(nepot_claude)                       # și urmașii agentului
        # Restul cozii, neatins: jobul lui 2, agentul lui și nepotul lui merg mai departe.
        self.assertIsNone(doi.poll())
        self.assertTrue(dirijor.proces_viu(nepot_codex))
        self.assertTrue(self.d.agent_ocupat("codex"))
        self.assertEqual("in_lucru", self.d.citeste_stare("2")["faza"])
        # Agentul lui 1 e liber; 1 e la „De decis”, oprită de Andrei, cu „poate avea scrieri” (lucra deja).
        self.assertFalse(self.d.agent_ocupat("claude"))
        self.assertFalse((self.d.marcaj("1").parent / "proces.json").exists())
        stare = self.d.citeste_stare("1")
        self.assertEqual(("neconfirmat", False), (stare["faza"], stare["fara_scrieri"]))
        self.assertTrue(stare["motiv"].startswith("Oprită de Andrei la "), stare["motiv"])
        self.assertEqual(("in_lucru", True), (stare["oprita_de_andrei"]["faza"], stare["oprita_de_andrei"]["de_andrei"]))
        self.assertEqual("oprita", self.d.fel_oprita(stare))
        self.assertTrue(any("a fost oprită de Andrei cât lucra" in x for x in self.d.de_decis()))
        with self.assertRaisesRegex(ValueError, "nu rulează acum"):
            self.d.opreste_lucrarea("1")
        with self.assertRaisesRegex(ValueError, "nu rulează acum"):
            panou.argumente({"actiune": "opreste_lucrarea", "sarcina": "1"})
        # `reia` după oprire: fără control refuză, după control continuă și se publică.
        with self.assertRaisesRegex(RuntimeError, "poate avea scrieri"):
            self.d.reia("1")
        self.assertEqual(["reia", "1", "--forteaza"],
                         panou.argumente({"actiune": "reia_forteaza", "sarcina": "1"}))
        with patch.object(self.d, "adauga"):
            self.d.reia("1", forteaza=True)
        self.assertNotIn("oprita_de_andrei", self.d.citeste_stare("1"))
        os.environ["COGNITO_PROBA"] = "succes"
        self.assertEqual(0, self.d.ruleaza("1"))
        self.assertEqual("publicat", self.d.citeste_stare("1")["faza"])
        # Și a doua lucrare se oprește la fel; abia acum se eliberează codex.
        with patch.object(self.d, "stare"), contextlib.redirect_stdout(io.StringIO()):
            self.d.opreste_lucrarea("2")
        self.assertEqual(1, doi.wait(timeout=30))
        self.asteapta_mort(nepot_codex)
        self.assertFalse(self.d.agent_ocupat("codex"))

    def test_160_oprita_cat_tinea_banda_de_date_e_pazita_inainte_de_eliberare(self):
        sistem = self.dosar / "Sistem"
        (sistem / ".copii").mkdir(parents=True)
        (sistem / "cognito.db").write_text("bună")
        # Verificarea datelor notează dacă banda de date era încă ținută (de jobul oprit) când a rulat.
        (sistem / "registru.py").write_text(
            "import fcntl, pathlib, sys, time\n"
            "d = pathlib.Path(sys.argv[sys.argv.index('--dosar') + 1])\n"
            "f = open(d / 'Echipa/Coada/stare/date.lock', 'a')\n"
            "try:\n"
            "    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)\n"
            "    tinuta = 'liberă'\n"
            "except BlockingIOError:\n"
            "    tinuta = 'ținută'\n"
            "open(d / 'paza.txt', 'a').write(f'{time.time()} {tinuta}\\n')\n"
            "print('OK: baza trece')\n")
        self.sarcina("3", "claude", extra="Scrie în Sistem: da\n")
        os.environ["COGNITO_PROBA"] = "agatat_scrie"
        job = self.jobul("3", "date")
        self.opreste_la_final(job)
        self.asteapta_fisier("pornit-claude")
        self.assertEqual("3-proba", self.d.ocupant_date()["sarcina"])
        # Cine așteaptă banda (altă scriere) o primește abia după paza celei oprite.
        asteapta = subprocess.Popen([sys.executable, "-c", "import fcntl, sys, time\nf = open(sys.argv[1], 'a')\n"
                                     "fcntl.flock(f, fcntl.LOCK_EX)\nprint(time.time(), flush=True)",
                                     str(self.d.stari / "date.lock")], stdout=subprocess.PIPE, text=True)
        self.addCleanup(lambda: (asteapta.kill(), asteapta.wait(), asteapta.stdout.close()))
        time.sleep(0.3)
        self.assertIsNone(asteapta.poll())
        with patch.object(self.d, "stare"), contextlib.redirect_stdout(io.StringIO()):
            self.d.opreste_lucrarea("3")
        self.assertEqual(1, job.wait(timeout=30))
        primita = float(asteapta.stdout.readline())
        moment, tinuta = (self.dosar / "paza.txt").read_text().split()
        self.assertEqual("ținută", tinuta)                     # paza, cu banda încă a celei oprite
        self.assertLess(float(moment), primita)                # și înainte ca banda să treacă la altcineva
        stare = self.d.citeste_stare("3")
        self.assertEqual(("neconfirmat", False), (stare["faza"], stare["fara_scrieri"]))
        self.assertTrue((self.d.stari / "date_ok.json").is_file())
        self.assertFalse((self.d.echipa / "PAUZA").exists())
        asteapta.wait(timeout=10)
        self.assertIsNone(self.d.ocupant_date())

    def test_160_oprita_inainte_sa_lucreze_se_reia_fara_control(self):
        # Jobul așteaptă banda de date, ținută de altă lucrare: oprit acum, n-a apucat nimic.
        self.sarcina("4", "claude", extra="Scrie în Sistem: da\n")
        self.tine_lacat(self.d.stari / "date.lock")
        job = self.jobul("4", "date")
        self.opreste_la_final(job)
        sfarsit = time.monotonic() + 30
        while self.d.pid_lucrare("4") is None:
            self.assertLess(time.monotonic(), sfarsit)
            time.sleep(0.05)
        with patch.object(self.d, "stare"), contextlib.redirect_stdout(io.StringIO()) as iesire:
            self.d.opreste_lucrarea("4")
        self.assertEqual(1, job.wait(timeout=30))
        self.assertIn("Nu apucase să schimbe nimic", iesire.getvalue())
        stare = self.d.citeste_stare("4")
        self.assertEqual(("neconfirmat", True, "reia"), (stare["faza"], stare["fara_scrieri"], self.d.fel_oprita(stare)))
        self.assertTrue(any("înainte să apuce să lucreze" in x for x in self.d.de_decis()))
        with patch.object(self.d, "adauga"):
            self.d.reia("4")                                      # fără --forteaza
        self.assertNotIn("faza", self.d.citeste_stare("4"))

    def test_208_sesiunile_din_coada_nu_mostenesc_legatura_claude_completa(self):
        self.sarcina("6", "codex")
        codex = self.d.sarcina("6")
        for sesiune in (None, "sesiune-1"):
            self.assertFalse(any(x.startswith("mcp_servers.") for x in codex.cli("Lucrează.", sesiune)))

        self.sarcina("7", "claude")
        claude = self.d.sarcina("7")
        for sesiune in (None, "sesiune-1"):
            argv = claude.cli("Lucrează.", sesiune)
            self.assertIn("--strict-mcp-config", argv)
            config = json.loads(argv[argv.index("--mcp-config") + 1])
            self.assertEqual({"cognito"}, set(config["mcpServers"]))
            server = config["mcpServers"]["cognito"]
            self.assertEqual("mcp_cognito.py", Path(server["args"][1]).name)
            self.assertIn("--doar-citire", server["args"])
            permise = argv[argv.index("--allowedTools") + 1].split(",")
            self.assertEqual({"mcp__cognito__stare", "mcp__cognito__sarcina", "mcp__cognito__jurnal"},
                             {n for n in permise if n.startswith("mcp__")})

    def test_160_sigterm_din_afara_nu_e_pus_pe_seama_lui_andrei(self):
        os.environ["COGNITO_PROBA"] = "agatat"
        self.sarcina("5", "codex")
        job = self.jobul("5", "lucru")
        self.opreste_la_final(job)
        self.asteapta_fisier("pornit-codex")
        nepot = int((self.dosar / "nepot-codex.pid").read_text())
        job.send_signal(signal.SIGTERM)
        self.assertEqual(1, job.wait(timeout=30))
        self.asteapta_mort(nepot)
        stare = self.d.citeste_stare("5")
        self.assertIn("venit din afara dirijorului", stare["motiv"])
        self.assertFalse(stare["oprita_de_andrei"]["de_andrei"])
        self.assertFalse(self.d.agent_ocupat("codex"))

    # --- Două benzi (sarcina 44) -----------------------------------------------------------------
    def jobul(self, nr, banda):
        """Un job ca din Pueue, într-un proces separat: `_ruleaza N --banda …`."""
        return subprocess.Popen([sys.executable, str(SCRIPT), "--dosar", str(self.dosar), "_ruleaza", nr,
                                 "--banda", banda], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def ferestre(self):
        return [json.loads(x) for x in (self.dosar / "ferestre").read_text().splitlines()]

    def tine_lacat(self, cale, secunde=60):
        """Alt proces ține lacătul (o sarcină care lucrează), până la sfârșitul probei."""
        proc = subprocess.Popen([sys.executable, "-c", "import fcntl, sys, time\nf = open(sys.argv[1], 'a')\n"
                                 "fcntl.flock(f, fcntl.LOCK_EX)\nprint('ținut', flush=True)\n"
                                 "time.sleep(float(sys.argv[2]))", str(cale), str(secunde)],
                                stdout=subprocess.PIPE, text=True)
        self.addCleanup(lambda: (proc.kill(), proc.wait(), proc.stdout.close()))
        self.assertEqual(proc.stdout.readline().strip(), "ținut")
        return proc

    @staticmethod
    def se_suprapun(a, b):
        return a[1] < b[2] and b[1] < a[2]

    def test_doua_sarcini_de_lucru_in_paralel_pe_agenti_diferiti(self):
        os.environ["COGNITO_PROBA"] = "lent"
        self.sarcina("1", "codex")
        self.sarcina("2", "claude")
        self.sarcina("3", "codex")                      # același agent ca 1: așteaptă după el
        joburi = [self.jobul(nr, "lucru") for nr in ("1", "2", "3")]
        self.assertEqual([j.wait(timeout=60) for j in joburi], [0, 0, 0])
        for nr in ("1", "2", "3"):
            self.assertEqual(self.d.citeste_stare(nr)["faza"], "publicat")
        f = self.ferestre()
        codex = [x for x in f if x[0] == "codex"]
        claude, = [x for x in f if x[0] == "claude"]
        self.assertEqual(len(codex), 2)
        self.assertTrue(any(self.se_suprapun(claude, x) for x in codex), f)     # agenți diferiți: deodată
        self.assertFalse(self.se_suprapun(*codex), f)                           # același agent: pe rând
        self.assertEqual(self.d.citeste_stare("2")["banda"], "lucru")

    def test_doua_scrieri_puse_la_rand(self):
        os.environ["COGNITO_PROBA"] = "lent"
        self.sarcina("1", "codex", extra="Scrie în Sistem: da\n")
        self.sarcina("2", "claude", extra="Scrie în Sistem: da\n")
        joburi = [self.jobul(nr, "date") for nr in ("1", "2")]
        self.assertEqual([j.wait(timeout=60) for j in joburi], [0, 0])
        a, b = self.ferestre()
        self.assertNotEqual(a[0], b[0])
        self.assertFalse(self.se_suprapun(a, b), (a, b))   # agenți diferiți, dar banda de date are una odată
        self.assertEqual({self.d.citeste_stare(nr)["banda"] for nr in ("1", "2")}, {"date"})
        self.assertFalse((self.d.stari / "banda_date.json").exists())

    def test_pasul_de_scriere_al_verificarii_trece_prin_banda_de_date(self):
        pachet = self.pachet_verificare("succes")
        self.d.banda_curenta = "date"                      # jobul de scriere înaintea lucrului: nimic de scris
        self.assertEqual(self.d.ruleaza("1", amana=True), 0)
        self.assertFalse((pachet / "apeluri").exists())
        self.d.banda_curenta = "lucru"
        self.assertEqual(self.d.ruleaza("1", amana=True), 0)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "produs")          # lucrul gata, fără promovare
        self.assertEqual(self.aplicari(pachet), [])
        # Cât ține altă sarcină banda de date, promovarea așteaptă la rând.
        tinut = self.tine_lacat(self.d.stari / "date.lock", 1.5)
        inceput = time.monotonic()
        self.d.banda_curenta = "date"
        self.assertEqual(self.d.ruleaza("1", amana=True), 0)
        self.assertGreater(time.monotonic() - inceput, 1)
        self.assertEqual(tinut.wait(timeout=5), 0)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
        self.assertEqual(len(self.aplicari(pachet)), 1)
        self.assertEqual(len((pachet / "apeluri").read_text().splitlines()), 2)

    def test_adauga_pune_lucrul_in_grupul_agentului_si_scrierea_in_banda_de_date(self):
        self.sarcina("1", "agy", extra="Tip: verificare\nProfil: proba\n")
        self.sarcina("2", "claude", dupa="1")
        self.d.salveaza("3", {"faza": "produs"})
        self.sarcina("3", "claude", extra="Tip: verificare\nProfil: proba\n")
        comenzi, pueue = self.pueue_simulat()
        with patch.object(self.d, "porneste_daemon", return_value={"groups": {}, "tasks": {}}), \
                patch.object(self.d, "pueue", side_effect=pueue), patch.object(self.d, "stare"):
            self.d.adauga(["2", "3"])
        joburi = {c[c.index("--label") + 1]: c for c in comenzi if c[0] == "add"}
        self.assertEqual(list(joburi), ["1-proba", "1-proba · scriere", "2-proba", "3-proba · scriere"])
        grup = {e: c[c.index("--group") + 1] for e, c in joburi.items()}
        self.assertEqual(grup, {"1-proba": "lucru-agy", "1-proba · scriere": "date",
                                "2-proba": "lucru-claude", "3-proba · scriere": "date"})
        id_ = {e: str(101 + comenzi.index(c)) for e, c in joburi.items()}
        self.assertEqual(joburi["1-proba · scriere"][-1].split()[-3:], ["1", "--banda", "date"])
        self.assertEqual(joburi["1-proba · scriere"][joburi["1-proba · scriere"].index("--after") + 1],
                         id_["1-proba"])
        # Sarcina 2 așteaptă publicarea lui 1, adică pasul ei de scriere, nu doar lucrul.
        self.assertEqual(joburi["2-proba"][joburi["2-proba"].index("--after") + 1], id_["1-proba · scriere"])
        self.assertNotIn("--after", joburi["3-proba · scriere"])           # 3 e „produs”: doar scrierea

    def test_prioritatea_sistem_porneste_inainte_in_banda_ei(self):
        self.sarcina("1", "codex")
        self.sarcina("2", "codex")
        self.sarcina("5", "claude", dupa="2", extra="Prioritate: sistem\n")
        self.sarcina("7", "codex", extra="Prioritate: sistem\nScrie în Sistem: da\n")
        (self.d.stari / "automat").touch()
        comenzi, pueue = self.pueue_simulat()
        with patch.object(self.d, "porneste_daemon", return_value={"groups": {}, "tasks": {}}), \
                patch.object(self.d, "pueue", side_effect=pueue), patch.object(self.d, "stare"):
            self.assertEqual(self.d.planifica(), ["5", "7", "1", "2"])
        joburi = {c[c.index("--label") + 1]: c for c in comenzi if c[0] == "add"}
        self.assertEqual(list(joburi), ["2-proba", "5-proba", "7-proba", "1-proba"])
        prioritare = [e for e, c in joburi.items() if "--priority" in c]
        self.assertEqual(prioritare, ["2-proba", "5-proba", "7-proba"])         # și 2, de care depinde 5
        self.assertEqual(joburi["7-proba"][joburi["7-proba"].index("--group") + 1], "date")
        self.assertEqual(joburi["5-proba"][joburi["5-proba"].index("--priority") + 1], "1")
        (self.d.coada / "9-proba.md").write_text("Prioritate: urgentă\n\n# Probă\n")
        with self.assertRaisesRegex(ValueError, "Prioritate"):
            self.d.sarcina("9")

    def test_sarcina_de_date_asteapta_tyto_fara_sa_opreasca_banda_de_lucru(self):
        self.sarcina("1", "claude", extra="Scrie în Sistem: da\n")
        self.sarcina("2", "codex", dupa="1")                    # depinde de cea care așteaptă
        self.sarcina("3", "codex")
        self.sarcina("4", "agy", extra="Tip: verificare\nProfil: proba\n")
        self.d.salveaza("4", {"faza": "produs"})                # gata de promovat: așteaptă și ea
        (self.d.stari / "automat").touch()
        with patch("dirijor.tyto_deschis", return_value=True):
            with patch.object(self.d, "adauga") as adauga:
                self.assertEqual(self.d.planifica(), ["3"])
            adauga.assert_called_once_with(["3"], porneste=False)
            self.assertEqual(self.d.ruleaza("1", amana=True), 75)
            self.assertEqual(self.d.citeste_stare("1")["faza"], "tyto_deschis")
            # Cât o sarcină ține banda de date, banda de lucru merge mai departe.
            self.tine_lacat(self.d.stari / "date.lock")
            self.d.banda_curenta = "lucru"
            inceput = time.monotonic()
            self.assertEqual(self.d.ruleaza("3", amana=True), 0)
            self.assertLess(time.monotonic() - inceput, 10)
        self.assertEqual(self.d.citeste_stare("3")["faza"], "publicat")
        self.assertEqual(len(self.apeluri()), 1)                # doar 3 a chemat un agent
        with patch("dirijor.tyto_deschis", return_value=False), patch.object(self.d, "adauga") as adauga:
            self.assertEqual(self.d.planifica(), ["1", "2", "4"])

    def test_sarcina_de_date_nu_tine_banda_cat_agentul_ei_lucreaza(self):
        self.sarcina("1", "claude", extra="Scrie în Sistem: da\n")
        self.tine_lacat(self.d.stari / "agent-claude.lock")     # Claude lucrează la altă sarcină
        self.d.banda_curenta = "date"
        inceput = time.monotonic()
        self.assertEqual(self.d.ruleaza("1", amana=True), 0)
        self.assertLess(time.monotonic() - inceput, 10)
        self.assertIn("claude lucrează la altă sarcină", self.d.citeste_stare("1")["amanare"])
        self.assertFalse((self.dosar / "apeluri").exists())
        self.assertIsNone(self.d.ocupant_date())                # banda de date eliberată
        (self.d.stari / "automat").touch()
        with patch.object(self.d, "adauga") as adauga:
            self.assertEqual(self.d.planifica(), [])
        adauga.assert_not_called()

    def test_tabloul_arata_banda(self):
        self.d.salveaza("2", {"faza": "in_lucru", "lucrator": "claude", "inceput": time.time(), "banda": "date"})
        self.d.salveaza("3", {"faza": "in_lucru", "lucrator": "codex", "inceput": time.time(), "banda": "lucru"})
        for agent in ("claude", "codex"):
            self.tine_lacat(self.d.stari / f"agent-{agent}.lock")
        (self.d.coada / "2-cod.md").write_text("Lucrător: claude\n\n# Probă\n")
        (self.d.coada / "3-alta.md").write_text("Lucrător: codex\n\n# Probă\n")
        tablou = "\n".join(self.d.tablou_agenti())
        self.assertIn("| Claude | lucrează la „Probă” (`2-cod`), în banda de date", tablou)
        self.assertIn("| GPT/Codex | lucrează la „Probă” (`3-alta`), în banda de lucru", tablou)
        self.assertIn("Banda de date: liberă.", tablou)
        (self.d.stari / "banda_date.json").write_text(json.dumps(
            {"sarcina": "4-verificare", "pas": "promovare", "inceput": time.time()}))
        self.assertIn("Banda de date: liberă.", "\n".join(self.d.tablou_agenti()))   # nimeni nu ține lacătul
        self.tine_lacat(self.d.stari / "date.lock")
        self.assertIn("Banda de date: `4-verificare` · promovare (de la", "\n".join(self.d.tablou_agenti()))

    # --- Fără terminal (sarcina 46) --------------------------------------------------------------
    def scripturi_construire(self, cod_tyto_nou=0):
        """Scripturi false în locul lui construieste.sh și construieste-nou.sh: notează apelul și ora, fac un
        pachet .app în out/ și spun unde, ca scripturile reale cu --fara-instalare. „/Applications” e
        Applications/ din dosarul probei (COGNITO_APLICATII)."""
        jurnal = self.dosar / "construiri"
        if not hasattr(self, "_scripturi"):
            tmp = tempfile.TemporaryDirectory(prefix="cognito-construire-", dir="/tmp")
            self.addCleanup(tmp.cleanup)
            self._scripturi = Path(tmp.name)
        for aplicatie, nume, variabila in (("tyto", "Tyto", "COGNITO_CONSTRUIESTE_TYTO"),
                                           ("tyto-nou", "Cognito", "COGNITO_CONSTRUIESTE_TYTO_NOU")):
            cale = self._scripturi / f"fals-{aplicatie}.sh"
            cod = cod_tyto_nou if aplicatie == "tyto-nou" else 0
            app = shlex.quote(str(self.dosar / "out" / f"{nume}.app"))
            cale.write_text("#!/bin/sh\n"
                            f"echo {aplicatie} >> {shlex.quote(str(jurnal))}\n"
                            f"echo \"{aplicatie} $*\" >> {shlex.quote(str(jurnal))}-argumente\n"
                            "for i in $(seq 1 20); do echo \"linia $i\"; done\n"
                            f"[ {cod} = 0 ] || exit {cod}\n"
                            f"mkdir -p {app}/Contents\n"
                            f"{shlex.quote(sys.executable)} -c 'import time; print(time.time())' "
                            f"> {app}/Contents/construit-la\n"
                            f"echo construit: {app}\n")
            cale.chmod(0o700)
            os.environ[variabila] = str(cale)
            self.addCleanup(os.environ.pop, variabila, None)
        os.environ["COGNITO_APLICATII"] = str(self.dosar / "Applications")
        (self.dosar / "Applications").mkdir(exist_ok=True)
        self.addCleanup(os.environ.pop, "COGNITO_APLICATII", None)
        return jurnal

    def construiri(self):
        jurnal = self.dosar / "construiri"
        return jurnal.read_text().split() if jurnal.exists() else []

    def jurnale_semnalari(self):
        sistem = self.dosar / "Sistem"
        sistem.mkdir(exist_ok=True)
        semnalari, idei = (sistem / n for n in dirijor.JURNALE_SEMNALARI)
        semnalari.write_text('{"id":"12345678-unu","text":"Inițial","la":"2026-12-01T10:00:00Z"}\n'
                             '{"id":"12345678-unu","text":"Completare"}\n'
                             '{"id":"altele-raman"}\n'
                             'linie nevalidă\r\n', encoding="utf-8")
        idei.write_text('{"id":"abcdefgh-doi","text":"Idee"}', encoding="utf-8")
        return sistem, semnalari, idei

    def test_rezolva_valideaza_iduri_si_prefixe_inainte_sa_porneasca(self):
        _, _, idei = self.jurnale_semnalari()
        self.sarcina(extra="Rezolvă: 12345678, abcdefgh-doi\n")
        self.assertEqual(self.d.sarcina("1").rezolva,
                         {"12345678": "12345678-unu", "abcdefgh-doi": "abcdefgh-doi"})
        with idei.open("a", encoding="utf-8") as f:
            f.write('\n{"id":"12345678-trei"}\n')
        for id_, motiv in (("necunoscut", "necunoscut"), ("12345678", "ambiguu")):
            with self.subTest(id=id_):
                self.sarcina(extra=f"Rezolvă: {id_}\n")
                with self.assertRaisesRegex(ValueError, f"Rezolvă: ID {motiv}"):
                    self.d.ruleaza("1")
        self.assertFalse((self.dosar / "apeluri").exists())

    def scripturi_rezolvari(self):
        for nume in ("tyto.py", "apis.py"):
            if not (SISTEM / nume).is_file():
                self.skipTest(FARA_SISTEM)
            shutil.copyfile(SISTEM / nume, self.dosar / "Sistem" / nume)

    def test_rezolva_dupa_instalare_scrie_istoricul_si_numarul(self):
        sistem, semnalari, idei = self.jurnale_semnalari()
        self.scripturi_rezolvari()
        istoric = sistem / dirijor.ISTORIC_SEMNALARI
        self.scripturi_construire(cod_tyto_nou=3)
        with (self.dosar / ".git/info/exclude").open("a") as f:
            f.write("Applications/\nout/\nconstruiri\nconstruiri-argumente\n")
        dirijor.git_depozit(self.dosar, "add", "Sistem")
        dirijor.git_depozit(self.dosar, "commit", "-qm", "Jurnale de probă")
        self.sarcina("1", "codex", extra="Construiește: cognito\nRezolvă: 12345678, abcdefgh-doi\n")
        with patch("dirijor.tyto_deschis", return_value=False):
            self.assertEqual(self.d.ruleaza("1"), 1)
            self.assertFalse(istoric.exists())
            self.assertIn("Inițial", semnalari.read_text())
            self.assertIn("abcdefgh-doi", idei.read_text())
            self.scripturi_construire()
            with patch.object(self.d, "adauga"):
                self.d.reia("1")
            self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(semnalari.read_bytes(), '{"id":"altele-raman"}\nlinie nevalidă\r\n'.encode())
        self.assertEqual(idei.read_bytes(), b"")
        randuri = [json.loads(linie) for linie in istoric.read_text().splitlines()]
        self.assertEqual([r["text"] for r in randuri], ["Inițial", "Completare", "Idee"])
        self.assertEqual([r["rezolvata_de"] for r in randuri], [1, 1, 1])
        self.assertEqual(randuri[0]["semnalata_la"], "2026-12-01T10:00:00Z")
        datetime.fromisoformat(randuri[0]["la"])
        nota = "2 semnalări rezolvate au ieșit din listă la instalare."
        self.assertIn(nota, self.d.cale_raport("1").read_text())
        self.assertIn(nota, self.d.rapoarte()[0]["pentru_andrei"])
        self.assertEqual(self.d.sarcina("1").rezolva["12345678"], "12345678-unu")

    def test_rezolva_fara_construire_asteapta_instalarea_urmatoare(self):
        sistem, semnalari, _ = self.jurnale_semnalari()
        self.scripturi_rezolvari()
        self.scripturi_construire()
        istoric = sistem / dirijor.ISTORIC_SEMNALARI
        self.sarcina("1", "claude", extra="Rezolvă: 12345678\n")
        self.sarcina("2", "claude", dupa="1", extra="Construiește: cognito\n")
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertFalse(istoric.exists())
        self.assertIn("12345678-unu", semnalari.read_text())
        with patch("dirijor.tyto_deschis", return_value=False):
            self.assertEqual(self.d.ruleaza("2"), 0)
        self.assertNotIn("12345678-unu", semnalari.read_text())
        randuri = [json.loads(linie) for linie in istoric.read_text().splitlines()]
        self.assertEqual([(r["rezolvata_de"], r["instalata_de"]) for r in randuri], [(1, 2), (1, 2)])
        self.assertIn("O semnalare rezolvată a ieșit", self.d.citeste_stare("2")["pentru_andrei"])
        self.assertEqual(self.d.rezolvari_pentru_instalare(self.d.sarcina("2")), {})

    def test_rezolva_reluarea_dupa_arhivare_nu_dubleaza_istoricul(self):
        sistem, semnalari, idei = self.jurnale_semnalari()
        self.scripturi_rezolvari()
        istoric = sistem / dirijor.ISTORIC_SEMNALARI
        incarca = dirijor.runpy.run_path

        def simuleaza_intreruperea(cale):
            modul = incarca(cale)
            if Path(cale).name == "apis.py":
                scrie_atomic = modul["scrie_atomic"]

                def scrie(tinta, text):
                    self.assertTrue((sistem / "lexic.json.lock").is_file())
                    if tinta == idei:
                        raise OSError("Arhivare întreruptă")
                    scrie_atomic(tinta, text)

                modul["scrie_atomic"] = scrie
            return modul

        cereri = {"12345678-unu": 1, "abcdefgh-doi": 1}
        with patch("dirijor.runpy.run_path", side_effect=simuleaza_intreruperea):
            with self.assertRaisesRegex(OSError, "Arhivare întreruptă"):
                dirijor.arhiveaza_semnalari(self.dosar, 2, cereri)
        inainte = istoric.read_bytes()
        self.assertNotIn("12345678-unu", semnalari.read_text())
        self.assertIn("abcdefgh-doi", idei.read_text())
        self.assertEqual(dirijor.arhiveaza_semnalari(self.dosar, 2, cereri), 2)
        self.assertEqual(istoric.read_bytes(), inainte)
        self.assertEqual(idei.read_bytes(), b"")
        self.assertFalse((sistem / "lexic.json.lock").exists())

    def test_construiește_dupa_facut_cu_scriptul_dirijorului(self):
        self.scripturi_construire()
        os.environ["COGNITO_PROBA"] = "andrei"
        self.sarcina("1", "claude", extra="Construiește: ambele\n")
        self.assertEqual(self.d.sarcina("1").construieste, ("tyto", "tyto-nou"))
        with patch("dirijor.tyto_deschis", return_value=False):
            self.assertEqual(self.d.ruleaza("1"), 0)
        stare = self.d.citeste_stare("1")
        self.assertEqual(stare["faza"], "publicat")
        self.assertEqual(self.construiri(), ["tyto", "tyto-nou"])
        self.assertEqual(stare["construire"]["gata"], ["tyto", "tyto-nou"])
        self.assertEqual(stare["pentru_andrei"], "Tyto nou arată explicațiile. Nu ai nimic de făcut. "
                                                 "Tyto și Cognito s-au instalat din nou.")
        self.assertIn("linia 20", (self.d.marcaj("1").parent / "construire-tyto-nou.log").read_text())
        # Fără câmp, nimic de construit; câmpul greșit sau pe o verificare e refuzat.
        self.sarcina("2", "claude")
        self.assertEqual(self.d.sarcina("2").construieste, ())
        for extra in ("Construiește: toate\n", "Construiește: tyto\nTip: verificare\nProfil: p\n"):
            self.sarcina("3", "claude", extra=extra)
            with self.assertRaisesRegex(ValueError, "Construiește"):
                self.d.sarcina("3")
        # Scripturile reale, când nu sunt înlocuite: Aplicatia/ și ../Tyto-nou/ față de Cognito.
        os.environ.pop("COGNITO_CONSTRUIESTE_TYTO")
        os.environ.pop("COGNITO_CONSTRUIESTE_TYTO_NOU")
        self.assertEqual(self.d.script_construire("tyto"), (self.dosar / "Aplicatia/construieste.sh").resolve())
        self.assertEqual(self.d.script_construire("tyto-nou"),
                         (self.dosar.parent / "Tyto-nou/construieste-nou.sh").resolve())

    def test_instalarea_asteapta_tyto_inchis_fara_sa_opreasca_restul_cozii(self):
        self.scripturi_construire()
        self.sarcina("1", "claude", extra="Construiește: tyto-nou\n")
        self.sarcina("2", "codex", dupa="1")                    # depinde de instalare
        self.sarcina("3", "codex")
        with patch("dirijor.tyto_deschis", return_value=True):
            self.assertEqual(self.d.ruleaza("1", amana=True), 75)
            stare = self.d.citeste_stare("1")
            self.assertEqual(stare["faza"], "produs")
            self.assertIn("asteapta", stare["construire"])
            self.assertEqual(self.construiri(), [])
            decis = "\n".join(self.d.de_decis())
            self.assertIn("Închide Tyto, Tyto nou și Cognito ca să se poată instala aplicația.", decis)
            punct = next(d for d in self.decizii(None) if d["fel"] == "inchide_tyto")
            self.assertIn("se instalează Cognito din nou", punct["text"])
            (self.d.stari / "automat").touch()
            with patch.object(self.d, "adauga") as adauga:
                self.assertEqual(self.d.planifica(), ["3"])     # restul cozii merge
            self.assertEqual(self.d.ruleaza("3", amana=True), 0)
        with patch("dirijor.tyto_deschis", return_value=False):
            with patch.object(self.d, "adauga"):
                self.assertEqual(self.d.planifica(), ["1", "2"])
            self.assertEqual(self.d.ruleaza("1", amana=True), 0)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
        self.assertEqual(self.construiri(), ["tyto-nou"])
        self.assertEqual([a[0] for a in self.apeluri()].count("-p"), 1)    # agentul nu a fost chemat din nou
        self.assertNotIn("Închide Tyto", "\n".join(self.d.de_decis()))

    def test_construirea_picata_ajunge_la_de_decis_si_se_reia_doar_ea(self):
        self.scripturi_construire(cod_tyto_nou=3)
        self.sarcina("1", "claude", extra="Construiește: ambele\n")
        self.sarcina("2", "claude", dupa="1")
        with patch("dirijor.tyto_deschis", return_value=False):
            self.assertEqual(self.d.ruleaza("1"), 1)
            stare = self.d.citeste_stare("1")
            self.assertEqual((stare["faza"], stare["construire"]["esuata"]), ("neconfirmat", "tyto-nou"))
            self.assertIn("linia 20", stare["motiv"])
            self.assertNotIn("linia 8 ", stare["motiv"] + " ")      # doar ultimele rânduri
            self.assertFalse((self.d.marcaj("1").parent / "rezultat.md").exists())
            decis = "\n".join(self.d.de_decis())
            self.assertIn("Construirea lui Cognito a picat (cod 3)", decis)
            self.assertIn("Se reia doar construirea cu `COGNITO_ROOT=$HOME/Desktop/Medicina/Cognito python3 $HOME/Desktop/Medicina/Atelier/Echipa/dirijor.py reia 1`", decis)
            (self.d.stari / "automat").touch()
            with patch.object(self.d, "adauga") as adauga:
                self.assertEqual(self.d.planifica(), [])           # nici 2, care depinde de ea
            self.scripturi_construire(cod_tyto_nou=0)
            with patch.object(self.d, "adauga") as adauga:
                self.d.reia("1")
            adauga.assert_called_once_with(["1"])
            self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
        self.assertEqual(self.construiri(), ["tyto", "tyto-nou", "tyto-nou"])   # Tyto, gata, nu se reface
        self.assertEqual(len(self.apeluri()), 1)

    # --- Commitul și capturile aplicației (sarcina 58) ---------------------------------------------
    def depozit_aplicatie(self, lucru):
        """Un depozit Git de probă în locul lui Tyto-nou/ (ramura interfata-noua), cu scriptul fals de construire
        în el; `lucru` e codul pe care îl rulează agentul fals (`app` e depozitul)."""
        self.scripturi_construire()
        app = self.dosar / "Tyto-nou"
        app.mkdir()

        def git(*a):
            return subprocess.run(["git", "-C", str(app), *a], check=True, capture_output=True, text=True).stdout
        git("init", "-q", "-b", "interfata-noua")
        git("config", "user.name", "Probă")
        git("config", "user.email", "proba@example.invalid")
        (app / "nou.html").write_text("vechi\n")
        (app / "main.js").write_text("main\n")
        (app / ".gitignore").write_text("construit/\n")
        script = app / "construieste-nou.sh"
        shutil.move(os.environ["COGNITO_CONSTRUIESTE_TYTO_NOU"], script)
        os.environ["COGNITO_CONSTRUIESTE_TYTO_NOU"] = str(script)
        git("add", "-A")
        git("commit", "-q", "-m", "început")
        (self.dosar / "lucru.py").write_text(f"app = Path({str(app)!r})\n{lucru}")
        os.environ["COGNITO_PROBA_LUCRU"] = str(self.dosar / "lucru.py")
        self.addCleanup(os.environ.pop, "COGNITO_PROBA_LUCRU", None)
        os.environ["COGNITO_PROBA"] = "andrei"
        return app, git

    def test_commitul_ia_doar_fisierele_sarcinii(self):
        app, git = self.depozit_aplicatie('(app / "nou.html").write_text("nou\\n")\n'
                                          '(app / "fisa.js").write_text("fișă\\n")\n'
                                          '(app / "construit").mkdir(exist_ok=True)\n'
                                          '(app / "construit/x.txt").write_text("ignorat")\n')
        (app / "main.js").write_text("schimbat de Andrei\n")         # deja modificat, chiar pus în index
        git("add", "main.js")
        (app / "notite.txt").write_text("ale lui Andrei\n")         # deja neurmărit
        self.sarcina("1", "claude", extra="Construiește: tyto-nou\n")
        with patch("dirijor.tyto_deschis", return_value=False):
            self.assertEqual(self.d.ruleaza("1"), 0)
        stare = self.d.citeste_stare("1")
        self.assertEqual(stare["faza"], "publicat")
        self.assertEqual(git("log", "-1", "--format=%s").strip(), "Probă (sarcina 1)")
        self.assertEqual(git("show", "--name-only", "--format=", "HEAD").split(), ["fisa.js", "nou.html"])
        self.assertEqual(git("rev-parse", "--abbrev-ref", "HEAD").strip(), "interfata-noua")
        self.assertEqual(sorted(git("status", "--porcelain").splitlines()), ["?? notite.txt", "M  main.js"])
        self.assertEqual((app / "main.js").read_text(), "schimbat de Andrei\n")
        commit = stare["commit"]["gata"][str(app.resolve())]
        self.assertEqual((commit["fisiere"], commit["ramura"]), (2, "interfata-noua"))
        self.assertEqual(stare["capturi"], [])                       # fără probă Electron în depozit
        self.assertNotIn("Capturile", stare["pentru_andrei"])

    def test_fisier_deja_modificat_ajunge_la_de_decis_fara_commit(self):
        app, git = self.depozit_aplicatie('(app / "nou.html").write_text((app / "nou.html").read_text() + "nou\\n")\n'
                                          '(app / "fisa.js").write_text("fișă\\n")\n')
        (app / "nou.html").write_text("al lui Andrei\n")
        self.sarcina("1", "claude", extra="Construiește: tyto-nou\n")
        self.sarcina("2", "claude", dupa="1")
        inceput = git("rev-parse", "HEAD")
        with patch("dirijor.tyto_deschis", return_value=False):
            self.assertEqual(self.d.ruleaza("1"), 1)
            stare = self.d.citeste_stare("1")
            self.assertEqual((stare["faza"], stare["commit"]["esuat"]["fisiere"]), ("neconfirmat", ["nou.html"]))
            self.assertEqual(git("rev-parse", "HEAD"), inceput)
            self.assertEqual(self.construiri(), ["tyto-nou"])
            decis = "\n".join(self.d.de_decis())
            self.assertIn("commitul în", decis)
            self.assertIn("Fișiere în joc: `nou.html`.", decis)
            self.assertIn("„Fără commit” (`reia 1 --fara-commit`)", decis)
            self.assertNotIn("Se reia doar construirea", decis)
            from dirijor import Panou
            self.d.stare()                                           # tablou.json, din care citește panoul
            self.assertIn({"fel": "commit", "sarcina": "1"},
                          [{k: x[k] for k in ("fel", "sarcina")} for x in json.loads(
                              (self.d.stari / "tablou.json").read_text())["de_decis"]])
            panou = Panou(self.d, "cod", 0)
            self.assertEqual(panou.argumente({"actiune": "fara_commit", "sarcina": "1"}),
                             ["reia", "1", "--fara-commit"])
            self.assertEqual(panou.argumente({"actiune": "reia_forteaza", "sarcina": "1"}),
                             ["reia", "1", "--forteaza"])
            (self.d.stari / "automat").touch()
            with patch.object(self.d, "adauga"):
                self.assertEqual(self.d.planifica(), [])            # nici 2, care depinde de ea
            # Reia simplu: tot în joc, tot fără commit. Apoi un merge în curs: nici „cu tot” nu trece.
            with patch.object(self.d, "adauga"):
                self.d.reia("1")
            self.assertEqual(self.d.ruleaza("1"), 1)
            (Path(git("rev-parse", "--absolute-git-dir").strip()) / "MERGE_HEAD").write_text(inceput)
            with patch.object(self.d, "adauga"):
                self.d.reia("1", forteaza=True)
            self.assertEqual(self.d.ruleaza("1"), 1)
            self.assertIn("un merge", self.d.citeste_stare("1")["motiv"])
            (Path(git("rev-parse", "--absolute-git-dir").strip()) / "MERGE_HEAD").unlink()
            with patch.object(self.d, "adauga"):
                self.d.reia("1", forteaza=True)
            self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
        self.assertEqual(git("show", "--name-only", "--format=", "HEAD").split(), ["fisa.js", "nou.html"])
        self.assertEqual(self.construiri(), ["tyto-nou"])            # construirea nu se reface
        self.assertEqual(len(self.apeluri()), 1)                     # agentul nu e chemat din nou
        with self.assertRaisesRegex(ValueError, "nu așteaptă o decizie despre commit"):
            self.d.reia("1", fara_commit=True)

    # --- Commitul unei sarcini codex, făcut de dirijor (sarcina 66) -------------------------------------
    def depozit_cognito(self, lucru):
        """Dosarul de probă devine depozit Git, ca Cognito; `lucru` e ce scrie Codex-ul fals în el."""
        def git(*a):
            return subprocess.run(["git", "-C", str(self.dosar), *a], check=True, capture_output=True,
                                  text=True).stdout
        git("init", "-q", "-b", "main")
        git("config", "user.name", "Probă")
        git("config", "user.email", "proba@example.invalid")
        (self.dosar / ".gitignore").write_text("apeluri\nbin/\nlucru.py\nEchipa/Coada/stare/\n*.lock\n")   # ca în Cognito
        (self.d.echipa / "Jurnal.md").write_text("# Jurnal\n")
        (self.d.echipa / "cod.py").write_text("cod\n")
        git("add", "-A")
        git("commit", "-q", "-m", "început")
        (self.dosar / "lucru.py").write_text(lucru)
        # Sarcina 184: Codex lucrează în copia lui; `apeluri` (ignorat, ca Lucru/ în Cognito) e legat spre cel real.
        (self.dosar / "apeluri").touch()
        os.environ["COGNITO_PROBA_LUCRU"] = str(self.dosar / "lucru.py")
        self.addCleanup(os.environ.pop, "COGNITO_PROBA_LUCRU", None)
        return git

    def test_397_publica_fisierele_deja_comise(self):
        git = self.depozit_cognito('Path("Echipa/cod.py").write_text("schimbat\\n")\n'
                                   'Path(os.environ["COGNITO_RAPORT"]).write_text("Raportul lucrării.\\n")\n')
        self.sarcina("1", "codex", extra="Schimbă: Echipa/cod.py\n")
        comite_copia = self.d.comite_copia

        def comite_dupa_octopus(s, stare):
            (self.d.echipa / "cod.py").write_text("schimbat\n")
            git("add", "Echipa/cod.py")
            git("commit", "-qm", "Octopus")
            (self.dosar / "notite.txt").write_text("altă lucrare\n")
            git("add", "notite.txt")
            return comite_copia(s, stare)

        with patch.object(self.d, "comite_copia", side_effect=comite_dupa_octopus):
            self.assertEqual(self.d.ruleaza("1"), 0)
        stare = self.d.citeste_stare("1")
        self.assertEqual(stare["faza"], "publicat")
        self.assertIsNone(stare["commit"]["gata"][str(self.dosar.resolve())]["commit"])
        self.assertEqual(git("log", "-1", "--format=%s", "--", "Echipa/cod.py").strip(), "Octopus")
        self.assertEqual(git("diff", "--cached", "--name-only").splitlines(), ["notite.txt"])
        raport = self.d.cale_raport("1").read_text().splitlines()
        self.assertIn("Raportul lucrării.", raport)
        self.assertEqual(raport.count("nimic nou de comis: fișierele erau deja în Git"), 1)

    def test_360_publicarea_pastreaza_fisierele_ignorate_din_lucru(self):
        git = self.depozit_cognito("""
from pathlib import Path
import os

comun = Path(os.environ["COGNITO_PROBA_LUCRU"]).parent
for baza in (Path.cwd(), comun):
    (baza / "Lucru/verdicte").mkdir(parents=True)
    (baza / "Lucru/verdicte/identic.json").write_text("identic")
for nume in ("nou", "conflict", "actualizat"):
    (Path("Lucru/verdicte") / (nume + ".json")).write_text("din copie")
for nume, moment in (("conflict", 200), ("actualizat", 50)):
    copie = Path("Lucru/verdicte") / (nume + ".json")
    tinta = comun / copie
    tinta.write_text("din comun")
    os.utime(copie, (100, 100))
    os.utime(tinta, (moment, moment))
Path("Lucru/legat/din-legatura").write_text("direct în comun")
Path(os.environ["COGNITO_RAPORT"]).write_text("Raportul lucrării.\\n")
""")
        with (self.dosar / ".git/info/exclude").open("a") as f:
            f.write("Lucru/*\n")
        lucru = self.dosar / "Lucru"
        (lucru / "legat").mkdir(parents=True)
        (lucru / ".gitkeep").touch()
        git("add", "-f", "Lucru/.gitkeep")
        git("commit", "-qm", "Păstrează dosarul Lucru în copie")
        self.sarcina("1", "codex")
        self.assertEqual(self.d.ruleaza("1"), 0)
        stare = self.d.citeste_stare("1")
        self.assertTrue(stare["copie"]["stearsa"])
        self.assertFalse(Path(stare["copie"]["cale"]).exists())
        verdicte = lucru / "verdicte"
        self.assertEqual({f.name: f.read_text() for f in verdicte.iterdir()}, {
            "nou.json": "din copie", "identic.json": "identic", "actualizat.json": "din copie",
            "conflict.json": "din comun", "conflict.json.din-copie-1": "din copie",
        })
        self.assertEqual((lucru / "legat/din-legatura").read_text(), "direct în comun")
        for cale in (self.d.cale_raport("1"), self.d.marcaj("1").parent / "rezultat.md"):
            raport = cale.read_text()
            for f in ("nou.json", "actualizat.json", "conflict.json.din-copie-1"):
                self.assertIn(f"`Lucru/verdicte/{f}`", raport)
            self.assertNotIn("identic.json", raport)
            self.assertNotIn("din-legatura", raport)

    def test_360_fara_commit_pastreaza_lucrul_si_lipsa_lui_nu_schimba_raportul(self):
        self.depozit_cognito("")
        with (self.dosar / ".git/info/exclude").open("a") as f:
            f.write("Lucru/*\n")
        self.sarcina("1", "codex")
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertFalse((self.dosar / "Lucru").exists())
        self.assertNotIn("Fișiere păstrate din copie", self.d.cale_raport("1").read_text())

        (self.dosar / "lucru.py").write_text("""
from pathlib import Path

Path("Echipa/cod.py").write_text("schimbare fără acord pentru commit")
Path("Lucru").mkdir()
Path("Lucru/verdict.json").write_text("verdict")
""")
        self.sarcina("2", "codex")
        self.assertEqual(self.d.ruleaza("2"), 1)
        self.assertFalse((self.dosar / "Lucru").exists())
        with patch.object(self.d, "adauga"):
            self.d.reia("2", fara_commit=True)
        self.assertEqual(self.d.ruleaza("2"), 0)
        self.assertEqual((self.dosar / "Lucru/verdict.json").read_text(), "verdict")
        self.assertIn("`Lucru/verdict.json`", self.d.cale_raport("2").read_text())

    def test_362_reia_dupa_control_publica_agentul_terminat_o_singura_data(self):
        self.sarcina("1", "claude")
        with patch.object(self.d, "pas_de_scriere", return_value=0):
            self.assertEqual(self.d.ruleaza("1"), 0)
        st = self.d.citeste_stare("1")
        st.update(faza="neconfirmat", motiv="Oprită după verificare")
        self.d.salveaza("1", st)
        self.d.cale_raport("1").write_text("Raportul agentului\n")
        panou = dirijor.Panou(self.d, "probă", 8747)
        cerere = {"actiune": "reia_forteaza", "sarcina": "1"}
        self.assertEqual(panou.argumente(cerere), ["reia", "1", "--forteaza"])
        with patch.object(self.d, "adauga") as adauga:
            self.d.reia("1", forteaza=True)
        adauga.assert_called_once_with(["1"])
        self.assertEqual(self.d.citeste_stare("1")["faza"], "produs")
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
        self.assertEqual(len(self.apeluri()), 1)

    def test_362_reia_dupa_control_distinge_verdictul_de_lucrul_intrerupt(self):
        for nr, rezultat in (("1", "REZULTAT: nefăcut — lipsesc dovezile"), ("2", "Lucru în curs")):
            with self.subTest(nr=nr):
                self.sarcina(nr, "claude")
                self.d.salveaza(nr, {"faza": "neconfirmat", "rezultat": rezultat, "sesiune": "sesiune-claude"})
                self.d.cale_raport(nr).write_text("Raport\n")
                with patch.object(self.d, "adauga") as adauga:
                    if nr == "1":
                        with self.assertRaisesRegex(ValueError, "lipsesc dovezile"):
                            self.d.reia(nr, forteaza=True)
                        adauga.assert_not_called()
                        self.assertEqual(self.d.citeste_stare(nr)["faza"], "neconfirmat")
                    else:
                        self.d.reia(nr, forteaza=True)
                        adauga.assert_called_once_with([nr])
                        st = self.d.citeste_stare(nr)
                        self.assertNotIn("faza", st)
                        self.assertEqual(st["sesiune"], "sesiune-claude")

    def test_362_copia_cu_head_mutat_poate_publica_raportul_sau_fi_inchisa(self):
        git = self.depozit_cognito(r'Path("Echipa/cod.py").write_text("cod din copie\n")')
        self.sarcina("1", "codex", extra="Schimbă: Echipa/cod.py\n")
        with patch.object(self.d, "pas_de_scriere", return_value=0):
            self.assertEqual(self.d.ruleaza("1"), 0)
        st = self.d.citeste_stare("1")
        copie = st["copie"]["cale"]
        self.d.raport_in_copie("1", st["copie"]).write_text("Raport din copie\n")
        self.git("-C", copie, "commit", "-qam", "HEAD mutat")
        self.assertEqual(self.d.ruleaza("1"), 1)
        self.assertIn("publicarea copiei este imposibilă", "\n".join(self.d.de_decis()))
        panou = dirijor.Panou(self.d, "probă", 8747)
        self.assertEqual(panou.argumente({"actiune": "inchide", "sarcina": "1", "motiv": "Înlocuită"}),
                         ["inchide", "1", "--motiv=Înlocuită"])
        for actiune in ("reia", "reia_forteaza"):
            with self.assertRaises(ValueError):
                panou.argumente({"actiune": actiune, "sarcina": "1"})
        self.assertEqual(panou.argumente({"actiune": "fara_commit", "sarcina": "1"}), ["reia", "1", "--fara-commit"])
        # Aceeași alegere trebuie să fie disponibilă pentru opririle deja înregistrate.
        st = self.d.citeste_stare("1")
        st["commit"]["esuat"].pop("imposibil")
        self.d.salveaza("1", st)
        self.assertEqual(self.d.feluri_de_decis("1"), {"publicare_imposibila"})
        with patch.object(self.d, "adauga"):
            self.d.reia("1", fara_commit=True)
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(self.d.cale_raport("1").read_text(), "Raport din copie\n")
        self.assertEqual(git("show", "main:Echipa/cod.py"), "cod\n")
        self.assertEqual(len(self.apeluri()), 1)

    def test_362_commitul_fara_baza_comuna_poate_publica_raportul(self):
        git = self.depozit_cognito("")
        self.sarcina("1", "claude")
        arbore = git("rev-parse", "HEAD^{tree}").strip()
        oid = git("commit-tree", arbore, "-m", "Istoric separat").strip()
        git("branch", "worktree-s1", oid)
        self.assertEqual(self.d.ruleaza("1"), 1)
        self.assertEqual(self.d.feluri_de_decis("1"), {"publicare_imposibila"})
        self.assertIn("nu au o bază comună", "\n".join(self.d.de_decis()))
        with patch.object(self.d, "adauga"):
            self.d.reia("1", fara_commit=True)
        with patch.object(self.d, "publica_commituri") as integrare:
            self.assertEqual(self.d.ruleaza("1"), 0)
        integrare.assert_not_called()
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")

    def test_354_publicarea_aduce_commitul_copiei_pe_main(self):
        git = self.depozit_cognito("")
        for nr, ramura, diverge, conflict in (("1", "worktree-sarcina-1", False, False),
                                             ("2", "worktree-s2", True, False),
                                             ("3", "worktree-s3", True, True)):
            with self.subTest(ramura=ramura):
                self.sarcina(nr, "claude")
                copie = self.dosar / ".claude/worktrees" / ramura.removeprefix("worktree-")
                git("worktree", "add", "-qb", ramura, str(copie))
                (copie / "Echipa/cod.py").write_text(f"cod {nr}\n")
                self.git("-C", str(copie), "commit", "-qam", f"commit {nr}")
                oid = git("rev-parse", ramura).strip()
                if diverge:
                    cale = self.dosar / ("Echipa/cod.py" if conflict else "octopus")
                    cale.write_text("de la Octopus\n")
                    git("add", "--", str(cale))
                    git("commit", "-qm", "Octopus")
                main = git("rev-parse", "main").strip()
                self.assertEqual(self.d.ruleaza(nr), int(conflict))
                st = self.d.citeste_stare(nr)
                if conflict:
                    self.assertEqual(st["faza"], "neconfirmat")
                    self.assertEqual(self.d.feluri_de_decis(nr), {"publicare_git"})
                    self.assertIn("conflict", st["motiv"])
                    self.assertIn("Echipa/cod.py", "\n".join(self.d.de_decis()))
                    self.assertEqual(git("rev-parse", "main").strip(), main)
                    self.assertIsNone(dirijor.operatie_git(self.dosar))
                    self.assertFalse((self.d.marcaj(nr).parent / "rezultat.md").exists())
                    self.sarcina("4", "claude", dupa=nr)
                    self.assertEqual(self.d.ruleaza("4"), 1)
                    git("merge", "-s", "ours", "--no-ff", "-m", "Conflict rezolvat", oid)
                    with patch.object(self.d, "adauga"):
                        self.d.reia(nr)
                    self.assertEqual(self.d.ruleaza(nr), 0)
                    self.assertEqual(self.d.citeste_stare(nr)["faza"], "publicat")
                else:
                    self.assertEqual(st["faza"], "publicat")
                    integrat = "main^" if st.get("raport_comis") else "main"
                    if diverge:
                        self.assertEqual(git("rev-list", "--parents", "-1", integrat).split()[1:], [main, oid])
                        self.assertEqual(git("log", "-1", "--format=%s", integrat).strip(), f"Probă (sarcina {nr})")
                    else:
                        self.assertEqual(git("rev-parse", integrat).strip(), oid)
                git("merge-base", "--is-ancestor", oid, "main")

    def test_354_publicarea_din_copia_codex_cand_dosarul_comun_e_pe_alta_ramura(self):
        git = self.depozit_cognito("")
        git("switch", "-qc", "alta")
        (self.dosar / "doar-alta").write_text("în afara lucrării\n")
        git("add", "doar-alta")
        git("commit", "-qm", "Alta ramură")
        self.sarcina("1", extra="Schimbă: Echipa/cod.py\n")
        s = self.d.sarcina("1")
        st = {"faza": "produs", "rezultat": "REZULTAT: făcut", "incercari": []}
        copie = self.d.pregateste_copia_lucrarii(s, st)
        (copie / "Echipa/cod.py").write_text("din lucrare\n")
        copie_main = self.dosar / ".claude/worktrees/copie-principala"
        git("worktree", "add", "-q", str(copie_main), "main")
        self.git("-C", str(copie_main), "commit", "-qm", "Octopus", "--allow-empty")
        main = git("rev-parse", "main").strip()
        self.assertEqual(self.d.publica(s, st), 0)
        oid = st["commit"]["gata"][str(self.dosar.resolve())]["commit"]
        self.assertEqual(git("rev-list", "--parents", "-1", "main").split()[1:], [main, oid])
        self.assertEqual(git("show", "main:Echipa/cod.py"), "din lucrare\n")
        self.assertNotIn("doar-alta", git("ls-tree", "--name-only", "main"))

    def test_354_integrarea_nu_schimba_ramura_curenta_cand_main_nu_e_extrasa(self):
        git = self.depozit_cognito("")
        git("switch", "-qc", "alta")
        git("commit", "-qm", "Alta ramură", "--allow-empty")
        alta = git("rev-parse", "HEAD").strip()
        copie = self.dosar / ".claude/worktrees/sarcina-1"
        git("worktree", "add", "-qb", "worktree-sarcina-1", str(copie), "main")
        (copie / "Echipa/cod.py").write_text("din copie\n")
        self.git("-C", str(copie), "commit", "-qam", "Lucrare")
        oid = git("rev-parse", "worktree-sarcina-1").strip()
        dirijor.aduce_commit_git(self.dosar, oid, "main", "Lucrare")
        self.assertEqual(git("branch", "--show-current").strip(), "alta")
        self.assertEqual(git("rev-parse", "HEAD").strip(), alta)
        self.assertEqual(git("rev-parse", "main").strip(), oid)
        self.assertEqual((self.dosar / "Echipa/cod.py").read_text(), "cod\n")

    def test_354_publicarea_aplicatiei_aduce_copia_pe_interfata_noua(self):
        app, git = self.depozit_aplicatie("")
        self.sarcina("1", "claude", extra="Construiește: tyto-nou\n")
        copie = app.parent / "sarcina-1"
        git("worktree", "add", "-qb", "worktree-sarcina-1", str(copie))
        (copie / "nou.html").write_text("din copie\n")
        self.git("-C", str(copie), "commit", "-qam", "commit în copie")
        oid = git("rev-parse", "worktree-sarcina-1").strip()
        git("commit", "-qm", "interfața a avansat", "--allow-empty")
        with patch("dirijor.tyto_deschis", return_value=False):
            self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
        git("merge-base", "--is-ancestor", oid, "interfata-noua")
        self.assertEqual((app / "nou.html").read_text(), "din copie\n")

    def test_354_publicarea_ambelor_aplicatii_pastreaza_ramurile_de_baza(self):
        git = self.depozit_cognito("")
        main = git("rev-parse", "main").strip()
        interfata = self.dosar / "Tyto-nou"
        git("worktree", "add", "-qb", "interfata-noua", str(interfata))
        self.git("-C", str(interfata), "commit", "-qm", "Start interfață", "--allow-empty")
        copie = self.dosar / ".claude/worktrees/sarcina-1"
        git("worktree", "add", "-qb", "worktree-sarcina-1", str(copie), "interfata-noua")
        (copie / "Echipa/cod.py").write_text("din interfața nouă\n")
        self.git("-C", str(copie), "commit", "-qam", "Lucrare pentru interfața nouă")
        oid = git("rev-parse", "worktree-sarcina-1").strip()
        self.sarcina("1", "claude", extra="Construiește: ambele\n")
        s = self.d.sarcina("1")
        with patch.object(self.d, "depozite_aplicatii", side_effect=lambda s: [
                str(self.dosar.resolve()) if s.construieste == ("tyto",) else str(interfata.resolve())]):
            self.assertIsNone(self.d.publica_commituri(s, {}, doar_aplicatii=True))
        self.assertEqual(git("rev-parse", "main").strip(), main)
        git("merge-base", "--is-ancestor", oid, "interfata-noua")

    def test_354_paza_ignora_copiile_straine_din_ambele_depozite(self):
        git = self.depozit_cognito("")
        with tempfile.TemporaryDirectory(prefix="cognito-354-") as tmp:
            cognito = Path(tmp).resolve()
            (cognito / "cod.py").write_text("inițial\n")
            init_git(cognito)
            (self.d.coada / "1-proba.md").write_text(
                f"Lucrător: codex\nDosar: {cognito}\nSchimbă: cod.py\nDoar citire: da\n\n# Probă\n")
            st = {"faza": "produs", "rezultat": "REZULTAT: făcut", "incercari": [],
                  "atelier_inainte": dirijor.instantaneu_dosar_git(self.dosar),
                  "cognito_inainte": dirijor.instantaneu_dosar_git(cognito)}
            for repo, comanda_git in ((self.dosar, git), (cognito, lambda *a: self.git("-C", str(cognito), *a))):
                for rel in (".claude/worktrees/sarcina-2", "Coada/stare/3/copie"):
                    comanda_git("worktree", "add", "--detach", "-q", str(repo / rel))
            (cognito / "cod.py").write_text("din lucrare\n")
            (self.dosar / "străin.txt").write_text("în afara copiei\n")
            s = self.d.sarcina("1")
            self.assertEqual(self.d.fisiere_doar_citire(s, st), (["atelier: străin.txt"], []))
            (self.dosar / "străin.txt").unlink()
            self.assertEqual(self.d.publica(s, st), 0)
            self.assertEqual(st["faza"], "publicat")
            self.assertEqual(self.git("-C", str(cognito), "show", "main:cod.py"), "din lucrare")

    def test_200_schimbari_in_claude_se_publica_sau_opresc_lucrarea(self):
        git = self.depozit_cognito("")
        git("config", "core.excludesFile", str(self.dosar / ".git/info/exclude"))
        with (self.dosar / ".git/info/exclude").open("a") as f:
            f.write(".claude/ignorat.txt\n")
        for nr, nume, permis in (("1", "ales.txt", False), ("2", "ales.txt", True),
                                 ("3", "ignorat.txt", False), ("4", "ignorat.txt", True)):
            with self.subTest(nume=nume, permis=permis):
                cale = self.dosar / ".claude" / nume
                pregatit = ""
                if nr == "4":
                    cale.write_text("starea de la pornire")
                    pregatit = f'assert Path(".claude/{nume}").read_text() == "starea de la pornire"\n'
                (self.dosar / "lucru.py").write_text('Path(".claude").mkdir(exist_ok=True)\n' + pregatit
                                                   + f'Path(".claude/{nume}").write_text("din lucrare")\n')
                self.sarcina(nr, "codex", extra=f"Schimbă: .claude/{nume}\n" if permis else "")
                self.assertEqual(self.d.ruleaza(nr), 0 if permis else 1)
                stare = self.d.citeste_stare(nr)
                if permis:
                    self.assertEqual(stare["faza"], "publicat")
                    self.assertEqual(cale.read_text(), "din lucrare")
                    self.assertEqual(git("show", f"HEAD:.claude/{nume}"), "din lucrare")
                else:
                    self.assertEqual(stare["faza"], "neconfirmat")
                    self.assertIn(f".claude/{nume}", stare["commit"]["esuat"]["fisiere"])
                    self.assertFalse(cale.exists())

    @patch.object(dirijor, "RAPOARTE_SEPARATE", False)   # drumul vechi (raportul în jurnal), sarcina 318
    def test_codex_commitul_il_face_dirijorul(self):
        git = self.depozit_cognito('Path("Echipa/Jurnal.md").write_text("# Jurnal\\n\\n## raport\\n")\n'
                                   'Path("Echipa/nou.md").write_text("nou\\n")\n'
                                   'Path("Echipa/Stare.md").write_text("al dirijorului\\n")\n')
        (self.dosar / "notite.txt").write_text("ale lui Andrei\n")              # deja neurmărit: rămâne afară
        self.sarcina("1", "codex", extra="Schimbă: Echipa/nou.md\n")
        self.assertEqual(self.d.ruleaza("1"), 0)
        stare = self.d.citeste_stare("1")
        self.assertEqual(stare["faza"], "publicat")
        # Sarcina 184: fișierele din „Schimbă:” vin din copie într-un commit, raportul din jurnal în altul; Stare.md
        # scris de agent în copie rămâne acolo.
        self.assertEqual(git("log", "-2", "--format=%s").splitlines(), ["Jurnal: raportul lucrării 1 (Probă)",
                                                                       "Probă (sarcina 1)"])
        self.assertEqual(git("show", "--name-only", "--format=", "HEAD~1").split(), ["Echipa/nou.md"])
        self.assertEqual(git("show", "--name-only", "--format=", "HEAD").split(), ["Echipa/Jurnal.md"])
        self.assertIn("## raport\n", git("show", "HEAD:Echipa/Jurnal.md"))
        self.assertEqual(sorted(git("status", "--porcelain").splitlines()), ["?? Echipa/Coada/1-proba.md", "?? Echipa/Consum.tsv",
                                                                   "?? Echipa/Rapoarte.jsonl",   # sarcina 318
                                                                   "?? notite.txt"])
        self.assertEqual(stare["commit"]["gata"][str(self.dosar.resolve())]["fisiere"], 1)
        self.assertFalse((self.d.marcaj("1").parent / "copie").exists())          # copia se șterge la publicare
        # Un Codex care n-a schimbat nimic: nimic de comis, se publică.
        self.sarcina("2", "codex")
        os.environ.pop("COGNITO_PROBA_LUCRU")
        inceput = git("rev-parse", "HEAD")
        self.assertEqual(self.d.ruleaza("2"), 0)
        self.assertEqual(git("rev-parse", "HEAD"), inceput)

    @patch.object(dirijor, "RAPOARTE_SEPARATE", False)   # drumul vechi (raportul în jurnal), sarcina 318
    def test_codex_cu_fisiere_nepermise_ramane_de_decis(self):
        git = self.depozit_cognito('Path("Echipa/Jurnal.md").write_text("# Jurnal\\n\\n## raport\\n")\n'
                                   'Path("Echipa/cod.py").write_text("schimbat\\n")\n')
        self.sarcina("1", "codex")
        self.sarcina("2", "codex", dupa="1")
        inceput = git("rev-parse", "HEAD")
        self.assertEqual(self.d.ruleaza("1"), 1)
        stare = self.d.citeste_stare("1")
        self.assertEqual((stare["faza"], stare["commit"]["esuat"]["fisiere"]), ("neconfirmat", ["Echipa/cod.py"]))
        self.assertIn("nu le avea în „Schimbă:”", stare["motiv"])
        self.assertEqual(git("rev-parse", "HEAD"), inceput)
        decis = "\n".join(self.d.de_decis())
        self.assertIn("`1-proba` e gata, dar commitul în", decis)
        self.assertIn("Fișiere în joc: `Echipa/cod.py`.", decis)
        self.assertEqual(self.d.ruleaza("2"), 1)                                  # dependentele nu pornesc
        # „Commit cu tot”, după controlul lui Andrei: agentul nu e chemat din nou.
        with patch.object(self.d, "adauga"):
            self.d.reia("1", forteaza=True)
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
        self.assertEqual(git("show", "--name-only", "--format=", "HEAD~1").split(), ["Echipa/cod.py"])
        self.assertEqual(git("show", "--name-only", "--format=", "HEAD").split(), ["Echipa/Jurnal.md"])
        self.assertEqual((self.d.echipa / "cod.py").read_text(), "schimbat\n")
        self.assertEqual(len(self.apeluri()), 1)

    @patch.object(dirijor, "RAPOARTE_SEPARATE", False)   # drumul vechi (raportul în jurnal), sarcina 318
    def test_184_jurnal_cu_rapoartele_necomise_ale_altora_nu_opreste_lucrarea(self):
        # Cazul real 166 (12.12, 18:19): în jurnal stăteau rapoartele necomise ale altor lucrări. Lucrarea se
        # publică, iar commitul ei ia doar intrarea ei; ale altora rămân în jurnal, necomise.
        alta = "## 2026-12-12 18:00 — Codex → Claude (Octopus): sarcina 9\nraportul lui 9\n"
        a_ei = "## 2026-12-12 18:10 — Codex → Claude (Octopus): sarcina 1\nraportul lui 1\n"
        git = self.depozit_cognito(f'Path("Echipa/Jurnal.md").write_text(Path("Echipa/Jurnal.md").read_text() + "\\n" + {a_ei!r})\n')
        (self.d.echipa / "Jurnal.md").write_text("# Jurnal\n\n" + alta)
        self.sarcina("1", "codex")
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
        jurnal = (self.d.echipa / "Jurnal.md").read_text()
        self.assertTrue(jurnal.startswith("# Jurnal\n\n" + alta + "\n## "))
        a_ei = jurnal[len("# Jurnal\n\n" + alta + "\n"):]                 # cu ora îndreptată (sarcina 132)
        self.assertTrue(a_ei.endswith(" — Codex → Claude (Octopus): sarcina 1\nraportul lui 1\n"))
        self.assertEqual(git("show", "HEAD:Echipa/Jurnal.md"), "# Jurnal\n\n" + a_ei)
        self.assertEqual(git("status", "--porcelain", "--", "Echipa/Jurnal.md").strip(), "M Echipa/Jurnal.md")
        self.assertEqual(git("diff", "--cached", "--name-only").strip(), "")     # indexul e la zi cu commitul
        # Când lucrarea 9 se publică, commitul ei își ia raportul, iar jurnalul ajunge întreg în Git.
        (self.d.coada / "9-proba.md").write_text(f"Lucrător: claude\nEfort: high\nDosar: {self.dosar}\n\n# Alta\n")
        self.d.comite_raportul(self.d.sarcina("9"), {})
        self.assertEqual(git("show", "HEAD:Echipa/Jurnal.md"), jurnal)
        self.assertEqual(git("status", "--porcelain", "--", "Echipa/Jurnal.md").strip(), "")

    # --- Lucrările „doar citire” și așteptarea (sarcina 159) ---------------------------------------------
    def test_159_antetul_doar_citire(self):
        (self.dosar / "Sistem").mkdir()
        for valoare in ("Sistem/raport.md", "Harta/", "Materii/Genetica/x.md", "sistem/a.json", ".", "Lucru/../Sistem/x"):
            with self.subTest(schimba=valoare):
                self.sarcina("1", "codex", extra=f"Doar citire: da\nSchimbă: Lucru/raport.md, {valoare}\n")
                with self.assertRaisesRegex(ValueError, "Doar citire|Schimbă"):
                    self.d.sarcina("1")
        for extra in ("Doar citire: poate\n", "Doar citire: da\nScrie în Sistem: da\n",
                      "Doar citire: da\nConstruiește: tyto\n", "Doar citire: da\nTip: verificare\nProfil: p\n"):
            with self.subTest(extra=extra):
                self.sarcina("1", "codex", extra=extra)
                with self.assertRaisesRegex(ValueError, "Doar citire"):
                    self.d.sarcina("1")
        self.sarcina("1", "codex", extra="Doar citire: da\nSchimbă: Lucru/raport.md, Echipa/Imagini/\n")
        s = self.d.sarcina("1")
        self.assertTrue(s.doar_citire)
        self.assertEqual(s.fisiere, ("Lucru/raport.md", "Echipa/Imagini/"))
        self.assertFalse(self.d.scrie_in_date(s))
        # Fără câmp, nimic nu se schimbă: codex în dosarul datelor ține banda de date, ca până acum.
        self.sarcina("1", "codex", extra="Schimbă: Sistem/x.py\n")
        s = self.d.sarcina("1")
        self.assertFalse(s.doar_citire)
        self.assertTrue(self.d.scrie_in_date(s))

    def test_159_codex_doar_citire_ruleaza_cat_banda_de_date_e_tinuta(self):
        (self.dosar / "Sistem").mkdir()
        self.sarcina("1", "codex", extra="Doar citire: da\n")
        self.sarcina("2", "codex")                                  # fără câmp: banda de date, ca până acum
        comenzi, pueue = self.pueue_simulat()
        with patch.object(self.d, "porneste_daemon", return_value={"groups": {}, "tasks": {}}), \
                patch.object(self.d, "pueue", side_effect=pueue), patch.object(self.d, "stare"):
            self.d.adauga(["1", "2"])
        grupuri = {c[c.index("--label") + 1]: c[c.index("--group") + 1] for c in comenzi if c[0] == "add"}
        self.assertEqual(grupuri, {"1-proba": "lucru-codex", "2-proba": "date"})
        # Banda de date e ținută de altă lucrare (ca 152 pe 12.12), iar Tyto e deschis: lucrarea „doar citire” nu
        # așteaptă nici una, nici alta.
        (self.d.stari / "banda_date.json").write_text(json.dumps({"sarcina": "152-verificare", "pas": "sarcina",
                                                                  "inceput": time.time()}))
        with patch("dirijor.tyto_deschis", return_value=True), ThreadPoolExecutor(max_workers=1) as lucrator:
            with dirijor.lacat(self.d.stari / "date.lock"):
                rezultat = lucrator.submit(self.d.ruleaza, "1")
                self.assertEqual(rezultat.result(timeout=20), 0)
        stare = self.d.citeste_stare("1")
        self.assertEqual((stare["faza"], stare["incercari"][-1]["rezultat"]), ("publicat", "produs"))
        self.assertEqual(stare["banda"], "lucru")
        self.assertIn("Dirijorul: lucrarea are „Doar citire: da”", self.apeluri()[0][-1])
        self.assertIn("workspace-write", self.apeluri()[0])         # codex: scrierea nu se poate îngrădi, paza rămâne

    def test_159_doar_citire_care_atinge_datele_ajunge_la_de_decis(self):
        # Proba simulează o sesiune veche, care poate încă scrie în dosarul comun.
        veche = patch.object(self.d, "lucreaza_in_copie", return_value=False)
        veche.start()
        self.addCleanup(veche.stop)
        (self.dosar / "Sistem").mkdir()
        (self.dosar / "Sistem/cognito.db").write_text("bună")
        os.environ["COGNITO_PROBA"] = "scrie_date"
        self.sarcina("1", "codex", extra="Doar citire: da\n")
        self.sarcina("2", "codex", dupa="1", extra="Doar citire: da\n")
        self.assertEqual(self.d.ruleaza("1"), 1)
        stare = self.d.citeste_stare("1")
        self.assertEqual(stare["faza"], "neconfirmat")
        self.assertFalse(stare["fara_scrieri"])
        self.assertIn("Lucrarea „doar citire” a schimbat datele: Sistem/cognito.db (schimbat la", stare["motiv"])
        self.assertIn("Sistem/.copii/cognito-2026-01-01T00-00-00-000000.db", stare["motiv"])
        self.assertFalse((self.d.marcaj("1").parent / "rezultat.md").exists())
        decis = "\n".join(self.d.de_decis())
        self.assertIn("`1-proba` e o lucrare „doar citire”, dar a schimbat datele: `Sistem/cognito.db (schimbat la",
                      decis)
        self.assertIn("`Sistem/.copii/cognito-2026-01-01T00-00-00-000000.db (schimbat la", decis)
        self.assertEqual(self.d.ruleaza("2"), 1)                    # cea dependentă nu pornește
        self.assertEqual(len(self.apeluri()), 1)
        # `reia` simplu refuză (poate avea scrieri); `reia --forteaza` publică fără un nou apel al agentului.
        with patch.object(self.d, "adauga"):
            with self.assertRaisesRegex(RuntimeError, "poate avea scrieri"):
                self.d.reia("1")
            self.d.reia("1", forteaza=True)
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
        self.assertEqual(len(self.apeluri()), 1)

    @patch.object(dirijor, "RAPOARTE_SEPARATE", False)   # drumul vechi (raportul în jurnal), sarcina 318
    def test_159_doar_citire_cu_fisiere_nepermise_in_sistem(self):
        git = self.depozit_cognito('Path("Echipa/Jurnal.md").write_text("# Jurnal\\n\\n## raport\\n")\n'
                                   'Path("Lucru").mkdir(exist_ok=True)\n'
                                   'Path("Lucru/raport.md").write_text("raport\\n")\n'
                                   'Path("Sistem").mkdir(exist_ok=True)\n'
                                   'Path("Sistem/idei.jsonl").write_text("{}\\n")\n')
        self.sarcina("1", "codex", extra="Doar citire: da\nSchimbă: Lucru/raport.md\n")
        inceput = git("rev-parse", "HEAD")
        self.assertEqual(self.d.ruleaza("1"), 1)
        stare = self.d.citeste_stare("1")
        self.assertEqual(stare["doar_citire_picata"], {"date": [], "fisiere": ["Sistem/idei.jsonl"]})
        self.assertIn("fișiere nepermise: Sistem/idei.jsonl", stare["motiv"])
        self.assertEqual(git("rev-parse", "HEAD"), inceput)          # nimic comis
        # Fără scrierea din Sistem/: se publică, iar commitul lui Codex ia jurnalul și raportul.
        (self.dosar / "lucru.py").write_text('Path("Echipa/Jurnal.md").write_text("# Jurnal\\n\\n## raport\\n")\n'
                                             'Path("Lucru").mkdir(exist_ok=True)\n'
                                             'Path("Lucru/raport.md").write_text("raport\\n")\n')
        self.sarcina("2", "codex", extra="Doar citire: da\nSchimbă: Lucru/raport.md\n")
        # Sarcina 184: lucrarea 1 a scris doar în copia ei; în dosarul comun a ajuns doar raportul ei, în jurnal.
        self.assertFalse((self.dosar / "Sistem/idei.jsonl").exists())
        self.assertEqual(git("status", "--porcelain", "--", "Echipa/Jurnal.md", "Lucru"), " M Echipa/Jurnal.md\n")
        self.assertIn("sarcina 1 (titlul l-a pus dirijorul)\n\n## raport\n", (self.d.echipa / "Jurnal.md").read_text())
        self.assertEqual(self.d.ruleaza("2"), 0)
        self.assertEqual(git("show", "--name-only", "--format=", "HEAD~1").split(), ["Lucru/raport.md"])
        self.assertEqual(git("show", "--name-only", "--format=", "HEAD").split(), ["Echipa/Jurnal.md"])

    def test_159_scrierea_din_banda_de_date_nu_se_pune_in_seama_ei(self):
        # Cât lucrează Codex („doar citire”), o scriere din banda de date (alt proces, prin dirijor) schimbă baza
        # și face o copie: nu sunt ale lucrării, deci se publică. Fără banda ținută, aceeași scriere o oprește.
        # Proba simulează o sesiune veche, care poate încă scrie în dosarul comun.
        veche = patch.object(self.d, "lucreaza_in_copie", return_value=False)
        veche.start()
        self.addCleanup(veche.stop)
        (self.dosar / "Sistem").mkdir()
        (self.dosar / "Sistem/cognito.db").write_text("bună")
        scriere = (f"import sys\nsys.path.insert(0, {str(SCRIPT.parent)!r})\nimport dirijor\n"
                   f"d = dirijor.Dirijor(Path({str(self.dosar)!r}))\n"
                   "def scrie_date():\n"
                   "    Path('Sistem/.copii').mkdir(parents=True, exist_ok=True)\n"
                   "    Path('Sistem/.copii/cognito-2026-01-02T00-00-00-000000.db').write_text('copie')\n"
                   "    Path('Sistem/cognito.db').write_text('importată')\n")
        (self.dosar / "lucru.py").write_text(scriere + "with d.banda_date('2-import', 'sarcina'):\n    scrie_date()\n")
        os.environ["COGNITO_PROBA_LUCRU"] = str(self.dosar / "lucru.py")
        self.addCleanup(os.environ.pop, "COGNITO_PROBA_LUCRU", None)
        self.sarcina("1", "codex", extra="Doar citire: da\n")
        self.assertEqual(self.d.ruleaza("1"), 0)
        stare = self.d.citeste_stare("1")
        self.assertEqual(stare["faza"], "publicat")
        self.assertEqual(stare["doar_citire"]["date_atinse"], [])
        self.assertIn("Sistem/cognito.db (scris de 2-import, în banda de date)", stare["doar_citire"]["date_scuzate"])
        istoric = [json.loads(x) for x in (self.d.stari / "banda_date_istoric.jsonl").read_text().splitlines()]
        self.assertEqual([x["sarcina"] for x in istoric][:1], ["2-import"])
        # Aceeași scriere, după ce banda s-a eliberat (deci fără ea): e a lucrării.
        (self.dosar / "lucru.py").write_text(scriere + "import time\ntime.sleep(2.5)\nscrie_date()\n"
                                             "Path('Sistem/cognito.db').write_text('a doua oară')\n")
        self.sarcina("3", "codex", extra="Doar citire: da\n")
        self.assertEqual(self.d.ruleaza("3"), 1)
        self.assertIn("Sistem/cognito.db (schimbat la", self.d.citeste_stare("3")["motiv"])

    def test_159_scrierea_restransa_la_agy_si_claude(self):
        (self.dosar / "Sistem").mkdir()
        self.sarcina("1", "agy", extra="Doar citire: da\n")
        self.sarcina("2", "claude", extra="Doar citire: da\n")
        self.sarcina("3", "agy")
        for nr in ("1", "2", "3"):
            self.assertEqual(self.d.ruleaza(nr), 0)
            self.assertEqual(self.d.citeste_stare(nr)["faza"], "publicat")
        agy, claude, agy_vechi = self.apeluri()
        protejate = [str((self.dosar / x).resolve()) for x in ("Sistem", "Harta", "Materii")]
        reguli = json.loads(agy[agy.index("--settings") + 1])["permissions"]["deny"]
        self.assertEqual(reguli, [f"write_file({p}/**)" for p in protejate])
        self.assertNotIn("--settings", agy_vechi)                    # fără câmp, agy pornește ca până acum
        setari = json.loads(claude[claude.index("--settings") + 1])
        self.assertEqual(setari["sandbox"]["filesystem"]["denyWrite"], protejate)
        self.assertEqual(setari["permissions"]["deny"], [f"Edit(/{p}/**)" for p in protejate])

    def test_159_asteptarea_in_consum_si_motivul(self):
        tsv = self.d.echipa / "Consum.tsv"
        vechi = "2026-01-01 17:00\t0-vechi\tcodex\thigh\t900\t6\t1\t2\t3\t4\tprodus\tabc\t1\t900\tgpt\t0"
        tsv.write_text(dirijor.COLOANE_V5 + "\n" + vechi + "\n")
        # Agentul codex lucrează la altă lucrare (alt proces îi ține lacătul) cât sarcina 1 vrea să pornească.
        (self.d.stari / "agent-codex.json").write_text(json.dumps({"sarcina": "150-lunga"}))
        self.tine_lacat(self.d.stari / "agent-codex.lock", 1.2)
        self.sarcina("1", "codex")
        self.assertEqual(self.d.ruleaza("1"), 0)
        # O lucrare care scrie în date așteaptă banda ținută de 152.
        (self.d.stari / "banda_date.json").write_text(json.dumps({"sarcina": "152-verificare", "pas": "sarcina",
                                                                  "inceput": time.time()}))
        self.tine_lacat(self.d.stari / "date.lock", 1.2)
        self.sarcina("2", "claude", extra="Scrie în Sistem: da\n")
        self.assertEqual(self.d.ruleaza("2"), 0)
        randuri = self.randuri_consum()
        self.assertEqual(self.consum()[0], dirijor.COLOANE)
        self.assertEqual((randuri[0]["sarcina"], randuri[0]["tokeni"], randuri[0]["ocoliri_rtk"],
                          randuri[0]["asteptare_min"], randuri[0]["motiv_asteptare"]), ("0-vechi", "900", "0", "", ""))
        unu, doi = randuri[1], randuri[2]
        self.assertGreater(float(unu["asteptare_min"]), 0.015)
        self.assertRegex(unu["motiv_asteptare"], r"^agentul codex lucrează la 150-lunga \(\d+ s\)$")
        self.assertGreater(float(doi["asteptare_min"]), 0.015)
        self.assertRegex(doi["motiv_asteptare"], r"^banda de date, ținută de 152-verificare \(sarcina\) \(\d+ s\)$")
        self.assertFalse(list(self.d.stari.glob("*/asteptare.json")))          # evidența s-a închis la pornire
        # O lucrare fără nicio așteptare: 0 și fără motiv.
        self.sarcina("3", "claude")
        self.assertEqual(self.d.ruleaza("3"), 0)
        self.assertEqual((self.randuri_consum()[-1]["asteptare_min"], self.randuri_consum()[-1]["motiv_asteptare"]),
                         ("0.0", ""))

    def test_200_planul_noteaza_numai_blocajul_constatat(self):
        self.sarcina("1", "codex", extra="Scrie în Sistem: da\n")
        with patch.object(self.d, "scoate_joburi_moarte"), patch.object(self.d, "adauga"), \
                patch.object(self.d, "agent_ocupat", return_value=True), \
                patch.object(self.d, "ocupantul_agentului", return_value="9-alta"):
            for tyto, motiv in ((False, "agentul codex lucrează la 9-alta"),
                                (None, "Nu pot verifica dacă Tyto, Tyto nou și Cognito sunt închise"),
                                (True, "Tyto, Tyto nou sau Cognito este deschis")):
                with self.subTest(tyto=tyto), patch.object(dirijor, "tyto_deschis", return_value=tyto), \
                        patch.object(dirijor.TYTO_DETALIU, "text", "", create=True):
                    self.assertEqual(self.d.planifica(automat=False), [])
                    self.assertEqual(self.d.citeste_asteptarea("1")["curent"][0], motiv)

    def test_159_asteptarea_in_stare(self):
        self.sarcina("1", "codex")
        self.sarcina("2", "codex", dupa="1")
        acum = time.time()
        self.d.noteaza_asteptarea("1", "dependențe: 157", acum - 1500)
        self.d.noteaza_asteptarea("1", "banda de date, ținută de 152-verificare", acum - 1200)
        self.d.noteaza_asteptarea("2", "agentul codex lucrează la 1-proba", acum - 90)
        self.d.salveaza("9", {"faza": "publicat"})
        self.d.noteaza_asteptarea("9", "rămasă")                    # lucrare publicată: evidența se șterge
        comenzi, pueue = self.pueue_simulat()
        with patch.object(self.d, "pueue", side_effect=pueue):
            pagina = self.d.stare().read_text()
        sectiune = pagina.split("**Lucrări care așteaptă să pornească**")[1].strip().split("\n\n")[0].splitlines()
        self.assertEqual(sectiune, [
            "- `1-proba` așteaptă de 25 min: banda de date, ținută de 152-verificare (de 20 min); "
            "înainte: dependențe: 157 (5 min).",
            "- `2-proba` așteaptă de 1 min: agentul codex lucrează la 1-proba."])
        tablou = json.loads((self.d.stari / "tablou.json").read_text())
        self.assertEqual([a["sarcina"] for a in tablou["asteptari"]], ["1", "2"])
        self.assertEqual(self.d.dependente_panou("2"), [{"sarcina": "1", "titlu": "Probă"}])
        self.assertFalse((self.d.stari / "9/asteptare.json").exists())
        # Planificarea notează de ce nu pornesc: dependența nepublicată.
        (self.d.stari / "automat").touch()
        self.d.renunta_la_asteptare("2")
        with patch.object(self.d, "adauga"), patch.object(self.d, "scoate_joburi_moarte"):
            self.d.planifica()
        self.assertEqual(self.d.citeste_asteptarea("2")["curent"][0], "dependențe: 1")

    def test_campul_schimba(self):
        for valoare in ("../x", "/etc/passwd", "~/x", "Echipa/../../x", "a/./b"):
            self.sarcina("1", "codex", extra=f"Schimbă: {valoare}\n")
            with self.assertRaisesRegex(ValueError, "Schimbă"):
                self.d.sarcina("1")
        self.sarcina("1", "codex", extra="Schimbă: Echipa/a.md, Aplicatia/x/\n")
        self.assertEqual(self.d.sarcina("1").fisiere, ("Echipa/a.md", "Aplicatia/x/"))

    def test_fara_commit_din_panou_publica_sarcina(self):
        app, git = self.depozit_aplicatie('(app / "nou.html").write_text("nou\\n")\n')
        (app / "nou.html").write_text("al lui Andrei\n")
        self.sarcina("1", "claude", extra="Construiește: tyto-nou\n")
        inceput = git("rev-parse", "HEAD")
        with patch("dirijor.tyto_deschis", return_value=False):
            self.assertEqual(self.d.ruleaza("1"), 1)
            with patch.object(self.d, "adauga"):
                self.d.reia("1", fara_commit=True)
            self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
        self.assertEqual(git("rev-parse", "HEAD"), inceput)
        self.assertEqual((app / "nou.html").read_text(), "nou\n")

    def test_proba_electron_face_capturi_pe_copie_si_cand_pica_ajunge_la_de_decis(self):
        """Sarcina 58, schimbată de sarcina 69: după instalare, proba Electron spune dacă aplicația pornește; dacă
        pică, sarcina se oprește la „De decis” (fel „pornire”), cu ce a văzut. `reia` repetă doar proba,
        `reia --forteaza` publică totuși."""
        app, git = self.depozit_aplicatie('(app / "nou.html").write_text(str(time.time()))\n')
        (app / PROBA_ELECTRON_NUME).write_text("// proba\n")
        git("add", "-A")
        git("commit", "-q", "-m", "proba")
        sistem = self.dosar / "Sistem"
        sistem.mkdir()
        for nume in ("lexic.json", "registru_apis.json", "date.json"):
            (sistem / nume).write_text(f'{{"{nume}": 1}}')
        (sistem / "cognito.db").write_text("baza")
        inainte = {f.name: f.read_text() for f in sistem.iterdir()}
        electron = self.dosar / "electron-fals"
        self.executabil(electron, """import os, sys
from pathlib import Path
proba, copie, tinta = sys.argv[1:]
assert proba == "test_electron_nou.cjs" and Path(proba).is_file()
assert sorted(p.name for p in Path(copie, "Sistem").iterdir()) == ["date.json", "lexic.json", "registru_apis.json"]
Path(copie, "Sistem", "lexic.json").write_text("schimbat în copie")
Path(os.environ["COGNITO_PROBA_COPIE"]).write_text(copie)
if os.environ.get("COGNITO_PROBA_ELECTRON_PICA"):
    print("ok pornire\\nFAIL fișa nu se deschide")
    sys.exit(1)
Path(tinta, "1-start.png").write_bytes(b"png")
""")
        os.environ.update(COGNITO_ELECTRON=str(electron), COGNITO_PROBA_COPIE=str(self.dosar / "copie"),
                          COGNITO_PROBA_ELECTRON_PICA="1")
        for variabila in ("COGNITO_ELECTRON", "COGNITO_PROBA_COPIE", "COGNITO_PROBA_ELECTRON_PICA"):
            self.addCleanup(os.environ.pop, variabila, None)
        self.sarcina("1", "claude", extra="Construiește: tyto-nou\n")
        self.sarcina("2", "claude", extra="Construiește: tyto-nou\n")
        with patch("dirijor.tyto_deschis", return_value=False):
            self.assertEqual(self.d.ruleaza("1"), 1)
            stare = self.d.citeste_stare("1")
            self.assertEqual((stare["faza"], stare["fara_scrieri"]), ("neconfirmat", True))
            self.assertFalse(stare["capturi"][0]["ok"])
            self.assertIn("FAIL fișa nu se deschide", stare["capturi"][0]["motiv"])
            self.assertEqual(git("log", "-1", "--format=%s").strip(), "Probă (sarcina 1)")   # commitul, făcut
            decizii = [d for d in self.de_decis_tablou() if d["sarcina"] == "1"]
            self.assertEqual(["pornire"], [d["fel"] for d in decizii])
            self.assertIn("FAIL fișa nu se deschide", decizii[0]["text"])
            self.assertIn("capturi-Tyto-nou.log", decizii[0]["text"])
            with patch.object(self.d, "adauga"):
                self.assertNotIn("1", self.d.planifica(automat=False))   # nu se repune singură la rând
            # „Reia”: doar proba, din nou (agentul, construirea și commitul nu se repetă); pică iar.
            with patch.object(self.d, "adauga"):
                self.d.reia("1")
            self.assertEqual(self.d.ruleaza("1"), 1)
            self.assertEqual(len(self.apeluri()), 1)
            self.assertEqual(self.construiri(), ["tyto-nou"])
            # „Publică totuși”: Andrei a văzut și acceptă.
            with patch.object(self.d, "adauga"):
                self.d.reia("1", forteaza=True)
            self.assertEqual(self.d.ruleaza("1"), 0)
            stare = self.d.citeste_stare("1")
            self.assertEqual(stare["faza"], "publicat")
            self.assertIn("Proba cu capturi de ecran n-a mers", stare["pentru_andrei"])
            self.assertEqual(self.construiri(), ["tyto-nou"])
            os.environ.pop("COGNITO_PROBA_ELECTRON_PICA")
            self.assertEqual(self.d.ruleaza("2"), 0)
        stare = self.d.citeste_stare("2")
        self.assertTrue(stare["capturi"][0]["ok"])
        self.assertEqual((self.d.echipa / "Imagini/sarcina2/1-start.png").read_bytes(), b"png")
        self.assertIn("Capturile de ecran ale aplicației sunt în Echipa/Imagini.", stare["pentru_andrei"])
        self.assertFalse(Path((self.dosar / "copie").read_text()).exists())     # copia se șterge
        self.assertEqual({f.name: f.read_text() for f in sistem.iterdir()}, inainte)   # datele, neatinse

    def test_veghea_se_reporneste_singura_pe_codul_nou(self):
        cod = self.dosar / "cod/Echipa/dirijor.py"
        cod.parent.mkdir(parents=True)
        shutil.copy(SCRIPT, cod)
        for nume in ("estimari.py", "impartire.py"):
            shutil.copyfile(SCRIPT.with_name(nume), cod.with_name(nume))
        os.utime(cod, (time.time() - 10, time.time() - 10))
        (self.d.stari / "automat").touch()
        iesire = (self.dosar / "veghe.txt").open("w")
        self.addCleanup(iesire.close)
        proc = subprocess.Popen([sys.executable, str(cod), "--dosar", str(self.dosar), "_veghe"], stdout=iesire,
                                stderr=subprocess.STDOUT, env={**os.environ, "COGNITO_VEGHE": "1",
                                                               "COGNITO_VEGHE_PAS": "0.2"})
        self.addCleanup(lambda: (proc.poll() is None and proc.kill(), proc.wait()))
        info = self.d.stari / "veghe.json"

        def asteapta(conditie, secunde=20):
            termen = time.monotonic() + secunde
            while not conditie():
                self.assertIsNone(proc.poll(), (self.dosar / "veghe.txt").read_text())
                self.assertLess(time.monotonic(), termen, (self.dosar / "veghe.txt").read_text())
                time.sleep(0.1)
            return json.loads(info.read_text())

        prima = asteapta(lambda: info.exists())
        self.assertEqual((prima["pid"], prima["cod"]), (proc.pid, cod.stat().st_mtime_ns))
        cod.write_text(cod.read_text() + "\n# schimbare\n")
        a_doua = asteapta(lambda: json.loads(info.read_text())["cod"] != prima["cod"])
        self.assertEqual((a_doua["pid"], a_doua["cod"]), (proc.pid, cod.stat().st_mtime_ns))   # același job
        # O versiune care nu se compilează nu oprește veghea: rămâne pe codul bun.
        bun = cod.read_text()
        cod.write_text(bun + "\ndef (:\n")
        time.sleep(4)
        self.assertEqual(json.loads(info.read_text())["cod"], a_doua["cod"])
        self.assertIsNone(proc.poll())
        self.assertIn("nu se compilează", (self.dosar / "veghe.txt").read_text())
        cod.write_text(bun + "\n# reparat\n")
        asteapta(lambda: json.loads(info.read_text())["cod"] == cod.stat().st_mtime_ns)
        (self.d.stari / "automat").unlink()
        self.assertEqual(proc.wait(timeout=10), 0)
        self.assertEqual((self.dosar / "veghe.txt").read_text().count("repornesc pe codul nou"), 2)

    def pueue_veghe(self, start):
        """Pueue simulat cu o veghe care rulează de la `start` (sau fără veghe)."""
        tasks = {} if start is None else {"55": {"id": 55, "label": "veghe", "status": {
            "Running": {"enqueued_at": start, "start": start}}}}
        comenzi = []

        def pueue(*args):
            comenzi.append(args)
            if args[0] == "kill":
                for i in args[1:]:
                    tasks[i]["status"] = {"Done": {"result": "Killed"}}
            if args[:2] == ("status", "--json"):
                return json.dumps({"groups": {"veghe": {"status": "Running"}}, "tasks": tasks})
            return "56" if args[0] == "add" else ""
        return comenzi, pueue

    def test_callbackul_inlocuieste_veghea_pornita_pe_codul_vechi(self):
        (self.d.stari / "automat").touch()
        vechi = "2026-12-11T16:05:07.353060123+02:00"           # înaintea ultimei schimbări a lui dirijor.py
        nou = datetime.now().astimezone().isoformat()
        for start, asteptat in ((vechi, [("kill", "55"), "add"]), (nou, []), (None, ["add"])):
            with self.subTest(start=start):
                comenzi, pueue = self.pueue_veghe(start)
                with patch.object(self.d, "pueue", side_effect=pueue), \
                        patch.object(self.d, "porneste_daemon", side_effect=lambda: json.loads(pueue("status", "--json"))):
                    self.d.asigura_veghe()
                facute = [c if c[0] == "kill" else c[0] for c in comenzi if c[0] in ("kill", "add")]
                self.assertEqual(facute, asteptat)
                if "add" in asteptat:
                    add = next(c for c in comenzi if c[0] == "add")
                    self.assertEqual((add[add.index("--label") + 1], add[-1].split()[-1]), ("veghe", "_veghe"))
        # O veghe veche care s-a repornit singură pe codul de pe disc (veghe.json) rămâne.
        (self.d.stari / "veghe.json").write_text(json.dumps({"pid": os.getpid(), "cod": SCRIPT.stat().st_mtime_ns}))
        comenzi, pueue = self.pueue_veghe(vechi)
        with patch.object(self.d, "pueue", side_effect=pueue), \
                patch.object(self.d, "porneste_daemon", side_effect=lambda: json.loads(pueue("status", "--json"))):
            self.d.asigura_veghe()
        self.assertFalse([c for c in comenzi if c[0] in ("kill", "add")])
        # Fără pornire automată, nimic.
        (self.d.stari / "automat").unlink()
        comenzi, pueue = self.pueue_veghe(None)
        with patch.object(self.d, "pueue", side_effect=pueue):
            self.d.asigura_veghe()
        self.assertEqual(comenzi, [])

    def test_callbackul_planifica_tine_veghea_la_zi_si_curata_copiile(self):
        import dirijor
        chemate = []
        with patch.object(sys, "argv", ["dirijor.py", "--dosar", str(self.dosar), "_stare"]), \
                patch.object(dirijor.Dirijor, "stare", return_value=self.dosar), \
                patch.object(dirijor.Dirijor, "planifica", lambda d: chemate.append("planifica")), \
                patch.object(dirijor.Dirijor, "asigura_veghe", lambda d: chemate.append("veghe") or 1 / 0), \
                patch.object(dirijor.Dirijor, "curata_copii", lambda d: chemate.append("copii")):
            with self.assertRaises(ZeroDivisionError):
                dirijor.main()                                  # doar erorile neașteptate trec mai departe
        self.assertEqual(chemate, ["planifica", "veghe"])
        chemate.clear()
        with patch.object(sys, "argv", ["dirijor.py", "--dosar", str(self.dosar), "_stare"]), \
                patch.object(dirijor.Dirijor, "stare", return_value=self.dosar), \
                patch.object(dirijor.Dirijor, "planifica", lambda d: chemate.append("planifica")), \
                patch.object(dirijor.Dirijor, "asigura_veghe",
                             lambda d: chemate.append("veghe") or (_ for _ in ()).throw(RuntimeError("Pueue"))), \
                patch.object(dirijor.Dirijor, "curata_copii", lambda d: chemate.append("copii")):
            self.assertEqual(dirijor.main(), 0)
        self.assertEqual(chemate, ["planifica", "veghe", "copii"])     # o eroare nu oprește pasul următor

    def git(self, *args, cwd=None):
        r = subprocess.run(["git", "-C", str(cwd or self.dosar), "-c", "commit.gpgsign=false", *args],
                           text=True, capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def copie(self, nr, *, adusa=True):
        cale = self.dosar / f".claude/worktrees/sarcina-{nr}"
        self.git("worktree", "add", "-q", "-b", f"worktree-sarcina-{nr}", str(cale))
        (cale / f"cod-{nr}.txt").write_text(nr)
        self.git("add", "-A", cwd=cale)
        self.git("commit", "-qm", f"sarcina {nr}", cwd=cale)
        if adusa:
            self.git("merge", "-q", "--ff-only", f"worktree-sarcina-{nr}")
        return cale

    def ramuri(self):
        return self.git("branch", "--format=%(refname:short)").split()

    def test_copiile_de_lucru_publicate_se_curata_singure(self):
        with patch.dict(os.environ, {"GIT_AUTHOR_NAME": "p", "GIT_AUTHOR_EMAIL": "p@p", "GIT_COMMITTER_NAME": "p",
                                     "GIT_COMMITTER_EMAIL": "p@p"}):
            (self.dosar / ".gitignore").write_text("Echipa/Coada/stare/\nbin/\napeluri\n.claude/\n")
            self.git("init", "-q", "-b", "main")
            (self.dosar / "README").write_text("x")
            self.git("add", "-A")
            self.git("commit", "-qm", "început")
            mort = subprocess.Popen(["true"])
            mort.wait()
            copii = {nr: self.copie(nr, adusa=nr != "2") for nr in ("1", "2", "3", "4", "5", "6", "7")}
            (copii["1"] / "README").unlink()                    # doar fișiere șterse: se recuperează din Git
            (copii["3"] / "neadus.txt").write_text("lucru")      # lucru care nu e în Git
            self.git("worktree", "lock", "--reason", f"claude session sarcina-4 (pid {mort.pid} start x)",
                     str(copii["4"]))
            self.git("worktree", "lock", "--reason", f"claude session sarcina-5 (pid {os.getpid()} start x)",
                     str(copii["5"]))
            for nr in ("1", "2", "3", "4", "5", "6", "7"):
                self.sarcina(nr, "claude")
                if nr != "6":                                    # 6 nu e publicată
                    self.d.salveaza(nr, {"faza": "publicat"} if nr != "7" else {})
            ramase = self.d.curata_copii()
            self.assertEqual(sorted(ramase), ["2", "3"])
            for nr, exista in (("1", False), ("2", True), ("3", True), ("4", False), ("5", True), ("6", True)):
                self.assertEqual(copii[nr].exists(), exista, nr)
                self.assertEqual(f"worktree-sarcina-{nr}" in self.ramuri(), exista, nr)
            self.assertIn("nu e în `main`", ramase["2"]["motiv"])
            self.assertIn("neadus.txt", ramase["3"]["motiv"])
            decis = "\n".join(self.d.de_decis())
            self.assertIn("Copia de lucru a lui `2-proba` (`.claude/worktrees/sarcina-2`) n-a fost ștearsă", decis)
            self.assertIn("`3-proba`", decis)
            # O sarcină de cod publicată din coadă își curăță singură copia.
            self.assertTrue(copii["7"].exists())
            self.assertEqual(self.d.ruleaza("7"), 0)
            self.assertFalse(copii["7"].exists())
            self.assertNotIn("worktree-sarcina-7", self.ramuri())
            # După ce lucrul copiei 3 e dus, la următoarea trecere dispare și ea, și din „De decis”.
            (copii["3"] / "neadus.txt").unlink()
            self.assertEqual(sorted(self.d.curata_copii()), ["2"])
            self.assertFalse(copii["3"].exists())
            self.assertNotIn("`3-proba`", "\n".join(self.d.de_decis()))

    def test_131_copiile_cu_nume_si_ramurile_ramase_se_curata(self):
        with patch.dict(os.environ, {"GIT_AUTHOR_NAME": "p", "GIT_AUTHOR_EMAIL": "p@p", "GIT_COMMITTER_NAME": "p",
                                     "GIT_COMMITTER_EMAIL": "p@p"}):
            (self.dosar / ".gitignore").write_text("Echipa/Coada/stare/\nbin/\napeluri\n.claude/\nLucru/rtk/\n")
            self.git("init", "-q", "-b", "main")
            (self.dosar / "README").write_text("x")
            self.git("add", "-A")
            self.git("commit", "-qm", "început")
            # Ca `sarcina-62-rtk`: un nume după număr, cu lucrul adus pe main.
            cale = self.dosar / ".claude/worktrees/sarcina-8-rtk"
            self.git("worktree", "add", "-q", "-b", "worktree-sarcina-8-rtk", str(cale))
            (cale / "cod-8.txt").write_text("8")
            self.git("add", "-A", cwd=cale)
            self.git("commit", "-qm", "sarcina 8", cwd=cale)
            self.git("merge", "-q", "--ff-only", "worktree-sarcina-8-rtk")
            (cale / "Lucru/rtk").mkdir(parents=True)              # evidența RTK a sesiunii din copie: nu e lucru
            (cale / "Lucru/rtk/evidenta.db").write_text("rtk")
            # Ramuri rămase fără copie: una adusă (9), una cu lucru neadus (10), una nepublicată (11).
            self.git("branch", "worktree-sarcina-9-date")
            self.git("checkout", "-q", "-b", "sarcina-10")
            (self.dosar / "neadus.txt").write_text("lucru")
            self.git("add", "neadus.txt")
            self.git("commit", "-qm", "sarcina 10")
            self.git("checkout", "-q", "main")
            self.git("branch", "worktree-sarcina-11")
            # O copie fără folder („prunable”), a unei sarcini publicate.
            fara = self.dosar / ".claude/worktrees/sarcina-12-panou"
            self.git("worktree", "add", "-q", "-b", "worktree-sarcina-12-panou", str(fara))
            shutil.rmtree(fara)
            for nr in ("8", "9", "10", "11", "12"):
                self.sarcina(nr, "claude")
                if nr != "11":
                    self.d.salveaza(nr, {"faza": "publicat"})
            ramase = self.d.curata_copii()
            self.assertFalse(cale.exists())
            self.assertEqual(sorted(self.ramuri()), ["main", "sarcina-10", "worktree-sarcina-11"])
            self.assertNotIn("sarcina-12", self.git("worktree", "list", "--porcelain"))
            self.assertEqual(sorted(ramase), ["10"])
            self.assertEqual(ramase["10"]["ramura"], "sarcina-10")
            self.assertIn("neadus.txt", ramase["10"]["motiv"])
            self.d._tablou = {}
            self.assertIn("Ramura `sarcina-10` a lui `10-proba` (fără copie de lucru) n-a fost ștearsă",
                          "\n".join(self.d.de_decis()))

    def test_copiile_aduse_prin_cherry_pick_sau_copiere_se_curata(self):
        with patch.dict(os.environ, {"GIT_AUTHOR_NAME": "p", "GIT_AUTHOR_EMAIL": "p@p", "GIT_COMMITTER_NAME": "p",
                                     "GIT_COMMITTER_EMAIL": "p@p"}):
            (self.dosar / ".gitignore").write_text("Echipa/Coada/stare/\nbin/\napeluri\n.claude/\nLucru/rtk/\n")
            self.git("init", "-q", "-b", "main")
            (self.dosar / "README").write_text("x")
            (self.dosar / "vechi.txt").write_text("de șters")
            self.git("add", "-A")
            self.git("commit", "-qm", "început")
            copii = {nr: self.copie(nr, adusa=False) for nr in ("1", "2", "3")}
            for nr in ("2", "3"):                               # 2 și 3 mai schimbă și șterg câte un fișier
                (copii[nr] / "README").write_text(f"README {nr}")
                (copii[nr] / "vechi.txt").unlink()
                self.git("add", "-A", cwd=copii[nr])
                self.git("commit", "-qm", f"sarcina {nr}, partea a doua", cwd=copii[nr])
            # main se mișcă între timp, așa că nicio ramură nu mai poate intra prin fast-forward.
            (self.dosar / "altceva.txt").write_text("între timp")
            self.git("add", "-A")
            self.git("commit", "-qm", "între timp")
            # 1: cherry-pick. 2: fișierele copiate pe main într-un singur commit. 3: copiate, dar README diferă.
            self.git("cherry-pick", "worktree-sarcina-1")
            for nr in ("3", "2"):
                (self.dosar / f"cod-{nr}.txt").write_text(nr)
                (self.dosar / "README").write_text("README 2" if nr == "2" else "README altul")
                (self.dosar / "vechi.txt").unlink(missing_ok=True)
                self.git("add", "-A")
                self.git("commit", "-qm", f"sarcina {nr}, copiată")
            for nr in ("1", "2", "3"):
                self.sarcina(nr, "claude")
                self.d.salveaza(nr, {"faza": "publicat"})
            ramase = self.d.curata_copii()
            self.assertEqual(sorted(ramase), ["3"])
            for nr, exista in (("1", False), ("2", False), ("3", True)):
                self.assertEqual(copii[nr].exists(), exista, nr)
                self.assertEqual(f"worktree-sarcina-{nr}" in self.ramuri(), exista, nr)
            self.assertIn("nu e în `main`: 1 fișier diferă (de exemplu `README`)", ramase["3"]["motiv"])
            self.assertNotIn("`1-proba`", "\n".join(self.d.de_decis()))
            self.assertIn("`3-proba`", "\n".join(self.d.de_decis()))

    def test_randul_pentru_andrei_si_ultimele_lucrari(self):
        comun = (ECHIPA_SURSA / "Coada/_comun.md").read_text(encoding="utf-8")
        self.assertIn("PENTRU ANDREI:", comun)
        self.assertLess(comun.index("PENTRU ANDREI:"), comun.index("**Ultima linie"))
        os.environ["COGNITO_PROBA"] = "andrei"
        for nr in ("1", "2", "3", "4", "5", "6"):
            (self.d.coada / f"{nr}-proba.md").write_text(
                f"Lucrător: claude\nDosar: {self.dosar}\n\n# Sarcina {nr}: lucrarea `{nr}` pentru Andrei\n")
            self.assertEqual(self.d.ruleaza(nr), 0)
            time.sleep(0.01)
        os.environ["COGNITO_PROBA"] = "succes"
        (self.d.coada / "7-proba.md").write_text("Lucrător: claude\n\n# Fără rând\n")
        self.assertEqual(self.d.ruleaza("7"), 0)
        self.assertEqual(self.d.citeste_stare("7")["pentru_andrei"], "(fără rând pentru Andrei)")
        self.d.salveaza("8", {"faza": "in_lucru", "lucrator": "codex", "inceput": time.time(), "banda": "lucru"})
        self.tine_lacat(self.d.stari / "agent-codex.lock")
        (self.d.coada / "8-proba.md").write_text("Lucrător: codex\n\n# Sarcina 8: panoul `nou` de control\n")
        comenzi, pueue = self.pueue_simulat(tasks={"3": {"id": 3, "label": "8-proba", "status": {"Running": {}}}})
        with patch.object(self.d, "pueue", side_effect=pueue):
            pagina = self.d.stare().read_text()
        sectiune = pagina.split("**Ultimele lucrări, pe scurt**")[1].strip().split("\n\n")[0].splitlines()
        self.assertEqual(len(sectiune), 5)
        self.assertRegex(sectiune[0], r"^- \d\d:\d\d · Claude · Fără rând: \(fără rând pentru Andrei\)$")
        self.assertIn("· Claude · Lucrarea 6 pentru Andrei: Tyto nou arată explicațiile. Nu ai nimic de făcut.",
                      sectiune[1])
        self.assertIn("| GPT/Codex | lucrează la „Panoul nou de control” (`8-proba`)", pagina)
        tablou = json.loads((self.d.stari / "tablou.json").read_text())
        self.assertEqual({"actualizat", "pauza", "de_decis", "de_facut_andrei", "gata_azi", "agenti", "banda_date",
                          "ultimele_lucrari", "coada", "incercari", "asteptari", "spatiu_stari", "octopus"}, set(tablou))
        codex = next(a for a in tablou["agenti"] if a["agent"] == "codex")
        self.assertEqual((codex["acum"]["stare"], codex["acum"]["sarcina"], codex["acum"]["titlu"]),
                         ("lucreaza", "8", "Panoul nou de control"))
        self.assertIn("cota", codex)
        self.assertEqual([x["sarcina"] for x in tablou["ultimele_lucrari"]], ["7", "6", "5", "4", "3"])
        self.assertEqual(tablou["ultimele_lucrari"][1]["pentru_andrei"],
                         "Tyto nou arată explicațiile. Nu ai nimic de făcut.")
        self.assertEqual([j["eticheta"] for j in tablou["coada"]["joburi"]], ["8-proba"])
        self.assertEqual(tablou["de_decis"], [])
        # Ce așteaptă controlul lui Octopus ajunge și în tablou.
        self.d.salveaza("9", {"faza": "neconfirmat", "motiv": "x", "fara_scrieri": True})
        with patch.object(self.d, "pueue", side_effect=pueue):
            self.d.stare()
        tablou = json.loads((self.d.stari / "tablou.json").read_text())
        self.assertEqual([(x["fel"], x["sarcina"]) for x in tablou["de_decis"]], [("reia", "9")])
        self.assertEqual(tablou["de_facut_andrei"], [])

    def test_393_gata_azi_sunt_randurile_lucrarilor_publicate_in_ora_bucurestiului(self):
        acum = datetime(2026, 12, 14, 0, 5, tzinfo=dirijor.FUS)
        stari = {nr: {"faza": "publicat", "publicat_la": acum.timestamp() - sec, "pentru_andrei": rand}
                 for nr, sec, rand in [("1", 301, "De ieri."), ("2", 200, "Mai veche."),
                                       ("3", 100, "Nimic nou."), ("4", 90, "Mai nouă."),
                                       ("5", 80, "(fără rând pentru Andrei)"), ("6", 50, "Închisă.")]}
        stari["6"]["inchisa"] = True
        self.d._tablou = {}
        self.d.ultimele_lucrari(stari, acum.timestamp())
        self.assertEqual(self.d._tablou["gata_azi"], ["Mai nouă.", "Mai veche."])

    def test_393_instalarea_merge_la_andrei_si_commitul_la_octopus(self):
        self.sarcina("1", extra="Construiește: cognito")
        self.sarcina("2")
        self.d.salveaza("1", {"faza": "produs", "construire": {"asteapta": time.time()}})
        self.d.salveaza("2", {"faza": "neconfirmat", "commit": {"esuat": {
            "depozit": str(self.dosar), "codex": True, "motiv": "istoricul a avansat"}}})
        self.d._tablou = {}
        with patch.object(dirijor, "tyto_deschis", return_value=True), patch.object(dirijor, "anunta", return_value=True) as anunta:
            stare = "\n".join(self.d.de_decis())
            puncte = {d["fel"]: d for d in self.d._tablou["de_decis"]}
        andrei, octopus = stare.split("**De decis de Octopus**")
        self.assertIn("**De făcut de Andrei**", andrei)
        self.assertIn("Închide Tyto, Tyto nou și Cognito", andrei)
        self.assertNotIn("commit", andrei)
        self.assertIn("Reia commitul", octopus)
        self.assertIsNone(puncte["commit"]["pentru_andrei"])
        self.assertTrue(puncte["commit"]["id_decizie"])
        anunta.assert_called_once_with("Cognito: de făcut de tine", puncte["inchide_tyto"]["pentru_andrei"])

    def test_393_octopus_poate_trimite_un_punct_si_absenta_se_masoara_de_la_ultima_actiune(self):
        from mcp_cognito import Cognito, EroareUnealta

        self.sarcina("1")
        self.d.salveaza("1", {"faza": "neconfirmat", "motiv": "oprită la jumătate"})
        backend = Cognito(self.d.radacina)
        inceput = time.time()
        o_zi = dirijor.OCTOPUS_ASTEPTARE
        liberi = patch.object(Dirijor, "urmareste_agentii_liberi", return_value=[])
        liberi.start()
        self.addCleanup(liberi.stop)

        def verifica(acum):
            with patch.object(dirijor.time, "time", return_value=acum):
                punct, = self.decizii(None)
                return punct

        punct = verifica(inceput)
        self.assertIsNone(verifica(inceput + o_zi - 1)["pentru_andrei"])
        self.d.ia_octopus("octopus", acum=inceput + 600)
        self.assertIsNone(verifica(inceput + o_zi)["pentru_andrei"])
        self.assertIn("Cere în chat", verifica(inceput + 600 + o_zi)["pentru_andrei"])
        mesaj = {"catre": "andrei", "subiect": "Pentru Andrei " + punct["id_decizie"],
                 "text": "Alege în chat ce explicație păstrăm."}
        context = {"octopus": True, "sesiune": "octopus"}
        with patch.object(dirijor.time, "time", return_value=inceput + 601 + o_zi):
            with self.assertRaisesRegex(EroareUnealta, "Identitatea octopus"):
                backend.jurnal_scrie({**mesaj, "de": "octopus"}, {})
            with self.assertRaisesRegex(EroareUnealta, "pe un rând"):
                backend.jurnal_scrie({**mesaj, "text": "Primul rând.\nAl doilea rând."}, context)
            self.assertIsNone(verifica(inceput + 601 + o_zi)["pentru_andrei"])
            self.assertTrue(backend.jurnal_scrie(mesaj, context)["ok"])
        self.assertEqual(verifica(inceput + 602 + o_zi)["pentru_andrei"], mesaj["text"])
        self.d.salveaza("1", {"faza": "publicat"})
        self.assertEqual(self.decizii(None), [])
        self.d.salveaza("1", {"faza": "neconfirmat", "motiv": "altă oprire"})
        ulterior = verifica(inceput + 603 + o_zi)
        self.assertNotEqual(ulterior["id_decizie"], punct["id_decizie"])
        self.assertIsNone(ulterior["pentru_andrei"])

    def test_132_incercarile_lui_andrei_in_stare_si_in_tablou(self):
        sistem = self.dosar / "Sistem"
        sistem.mkdir()
        acum = datetime.now()
        zi = lambda n: (acum - dirijor.timedelta(days=n)).strftime("%Y-%m-%dT%H:%M:%S")
        (sistem / "incercari.jsonl").write_text("".join(json.dumps(x) + "\n" for x in (
            {"id": "a", "data": zi(0)}, {"id": "b", "data": zi(0)}, {"id": "c", "data": zi(6)},
            {"id": "d", "data": zi(7)}, {"id": "e", "data": zi(30)})) + "stricat\n")
        con = sqlite3.connect(sistem / "cognito.db")
        con.execute("CREATE TABLE incercari (id TEXT PRIMARY KEY, data TEXT NOT NULL)")
        # „a” e în ambele surse (o singură dată); „f” e doar în bază.
        con.executemany("INSERT INTO incercari VALUES (?, ?)", [("a", zi(0)), ("f", zi(0)), ("g", zi(3))])
        con.commit()
        con.close()
        self.assertEqual(self.d.incercari_andrei(acum), {"azi": 3, "sapte_zile": 5})
        with patch.object(self.d, "pueue", side_effect=RuntimeError("fără pueue")):
            pagina = self.d.stare().read_text()
        self.assertIn("- Încercări: 3 azi · 5 în 7 zile.", pagina)
        self.assertLess(pagina.index("Registru (SQLite"), pagina.index("- Încercări:"))
        tablou = json.loads((self.d.stari / "tablou.json").read_text())
        self.assertEqual(tablou["incercari"], {"azi": 3, "sapte_zile": 5})
        # Fără nicio sursă: rândul lipsește, iar tabloul are null.
        shutil.rmtree(sistem)
        with patch.object(self.d, "pueue", side_effect=RuntimeError("fără pueue")):
            self.assertNotIn("Încercări:", self.d.stare().read_text())
        self.assertIsNone(json.loads((self.d.stari / "tablou.json").read_text())["incercari"])

    @patch.object(dirijor, "RAPOARTE_SEPARATE", False)   # drumul vechi (raportul în jurnal), sarcina 318
    def test_132_ora_gresita_din_jurnal_se_indreapta_la_publicare(self):
        jurnal = self.d.echipa / "Jurnal.md"
        jurnal.write_text("# Jurnal\n\n## 2026-12-01 10:00 — Claude → Claude (Octopus): sarcina 1\n\nvechi\n\n"
                          "## 2026-12-01 11:00 — Claude → toți: sarcina 10\n\naltceva\n")
        (self.dosar / "lucru.py").write_text(
            "from datetime import datetime\n"
            "nr = Path.cwd().joinpath('nr').read_text().strip()\n"
            "from zoneinfo import ZoneInfo\n"
            "ora = ('2020-01-01 03:10' if nr == '1' else\n"
            "       datetime.now(ZoneInfo('Europe/Bucharest')).strftime('%Y-%m-%d %H:%M'))\n"
            "with open('Echipa/Jurnal.md', 'a') as f:\n"
            "    f.write(f'\\n## {ora} — Claude → Claude (Octopus): sarcina {nr}\\n\\nraport\\n')\n")
        os.environ["COGNITO_PROBA_LUCRU"] = str(self.dosar / "lucru.py")
        self.addCleanup(os.environ.pop, "COGNITO_PROBA_LUCRU", None)
        os.environ["COGNITO_PROBA"] = "andrei"
        for nr in ("1", "2"):
            (self.dosar / "nr").write_text(nr)
            self.sarcina(nr, worker="claude")
            self.assertEqual(self.d.ruleaza(nr), 0)
        text = jurnal.read_text()
        st = self.d.citeste_stare("1")
        inc = st["incercari"][-1]
        sfarsit = dirijor.ora_locala(inc["inceput"] + inc["durata"]).strftime("%Y-%m-%d %H:%M")
        # Doar ultima intrare a sarcinii 1 se schimbă; cea veche și cea a sarcinii 10 rămân.
        self.assertNotIn("2020-01-01 03:10", text)
        self.assertIn(f"## {sfarsit} — Claude → Claude (Octopus): sarcina 1\n", text)
        self.assertIn("## 2026-12-01 10:00 — Claude → Claude (Octopus): sarcina 1\n", text)
        self.assertIn("## 2026-12-01 11:00 — Claude → toți: sarcina 10\n", text)
        rezultat = (self.d.stari / "1/rezultat.md").read_text()
        self.assertIn(f"ora din titlul intrării din jurnal (2020-01-01 03:10) nu era în timpul încercării", rezultat)
        self.assertIn(f"am înlocuit-o cu {sfarsit}.", rezultat)
        self.assertLess(rezultat.index("Dirijorul:"), rezultat.index("PENTRU ANDREI:"))
        self.assertEqual(dirijor.verdict_lucrator(rezultat), (True, ""))
        self.assertEqual(st["pentru_andrei"], "Tyto nou arată explicațiile. Nu ai nimic de făcut.")
        self.assertIn("am înlocuit-o", st["ora_jurnal"])
        # Ora bună rămâne neatinsă, fără notă.
        self.assertEqual(self.d.citeste_stare("2")["ora_jurnal"], "")
        self.assertNotIn("Dirijorul:", (self.d.stari / "2/rezultat.md").read_text())
        self.assertEqual(text.count("sarcina 2\n"), 1)

    def test_132_sarcina_inchisa_de_andrei_la_ultimele_lucrari(self):
        self.sarcina("3")
        (self.d.coada / "3-proba.md").write_text("Lucrător: codex\n\n# Sarcina 3: lotul `vechi` de probă\n")
        self.d.inchide("3", "după firul 1")
        self.assertEqual(self.d.citeste_stare("3")["titlu"], "Lotul vechi de probă")
        (self.d.coada / "3-proba.md").unlink()                # fișierul pleacă din coadă; numele rămâne
        self.d.salveaza("4", {"faza": "publicat", "inchisa": "x", "publicat_la": time.time() + 1})
        with patch.object(self.d, "pueue", side_effect=RuntimeError("fără pueue")):
            pagina = self.d.stare().read_text()
        sectiune = pagina.split("**Ultimele lucrări, pe scurt**")[1].strip().split("\n\n")[0].splitlines()
        self.assertRegex(sectiune[0], r"^- \d\d:\d\d · închisă de Andrei · Sarcina 4: ")
        self.assertRegex(sectiune[1], r"^- \d\d:\d\d · închisă de Andrei · Lotul vechi de probă: ")
        self.assertNotIn("· ? ·", pagina)
        tablou = json.loads((self.d.stari / "tablou.json").read_text())
        self.assertEqual([(x["nume_agent"], x["titlu"], x["agent"]) for x in tablou["ultimele_lucrari"]],
                         [("închisă de Andrei", "Sarcina 4", None), ("închisă de Andrei", "Lotul vechi de probă", None)])

    def test_132_numele_sarcinii_inchise_din_git(self):
        git = lambda *a: subprocess.run(["git", "-C", str(self.dosar), *a], check=True, capture_output=True)
        git("init", "-q")
        git("config", "user.email", "proba@exemplu.ro")
        git("config", "user.name", "Proba")
        (self.d.coada / "115-banescu.md").write_text("# Sarcina 115: Bănescu `intră` în registru\n")
        git("add", "-A")
        git("commit", "-qm", "a")
        (self.d.coada / "115-banescu.md").unlink()
        git("add", "-A")
        git("commit", "-qm", "b")
        self.assertEqual(self.d.titlu_din_git("115"), "Bănescu intră în registru")
        self.assertIsNone(self.d.titlu_din_git("116"))

    def test_132_jurnalele_mari_se_scurteaza_dupa_7_zile(self):
        acum = time.time()
        vechi, nou, neterminat = "a" * 32, "b" * 32, "c" * 32
        stari = {"1": ({"faza": "publicat", "publicat_la": acum - 8 * 86400, "incercari": [{"id": vechi}]}, vechi),
                 "2": ({"faza": "publicat", "publicat_la": acum - 86400, "incercari": [{"id": nou}]}, nou),
                 "3": ({"faza": "in_lucru", "incercari": [{"id": neterminat}]}, neterminat)}
        continut = "".join(f"rândul {i}\n" for i in range(1, 1001)).encode()
        for nr, (st, log) in stari.items():
            self.d.salveaza(nr, st)
            (self.d.stari / nr / f"{log}.log").write_bytes(continut)
            (self.d.stari / nr / "rezultat.md").write_text("gata\n")
            (self.d.stari / nr / "schema-etapa1.json").write_text("{}")
        (self.d.stari / "1/construire-tyto.log").write_text("construire\n")
        (self.d.stari / "copii.json").write_text("[]")
        (self.d.stari / "pueue.log").write_text("x\n" * 500)
        stare_inainte = (self.d.stari / "1/stare.json").read_text()
        self.assertTrue(self.d.curata_stari(acum=acum))
        self.assertEqual(sorted(p.name for p in (self.d.stari / "1").iterdir()),
                         sorted([f"{vechi}.coada.log", f"{vechi}.log.gz", "construire-tyto.coada.log",
                                 "construire-tyto.log.gz", "rezultat.md", "schema-etapa1.json", "stare.json"]))
        self.assertEqual(gzip.decompress((self.d.stari / "1" / f"{vechi}.log.gz").read_bytes()), continut)
        coada = (self.d.stari / "1" / f"{vechi}.coada.log").read_text().splitlines()
        self.assertEqual((len(coada), coada[0], coada[-1]), (200, "rândul 801", "rândul 1000"))
        self.assertEqual((self.d.stari / "1/stare.json").read_text(), stare_inainte)
        self.assertEqual((self.d.stari / "1/rezultat.md").read_text(), "gata\n")
        for nr, (_, log) in stari.items():
            if nr != "1":
                self.assertEqual((self.d.stari / nr / f"{log}.log").read_bytes(), continut)
        self.assertEqual((self.d.stari / "copii.json").read_text(), "[]")
        self.assertEqual(len((self.d.stari / "pueue.log").read_text().splitlines()), 500)
        curatenie = self.d.stari / "curatenie.json"
        mtime = curatenie.stat().st_mtime_ns
        self.assertFalse(self.d.curata_stari(acum=acum + 3599))
        self.assertEqual(curatenie.stat().st_mtime_ns, mtime)
        self.assertFalse(self.d.curata_stari(acum=acum + 3600))
        self.assertEqual(self.d.curatenie_stare()["ultima"], {"la": acum, "loguri": 2, "baze": 0})
        # Ultimele rânduri: fără „\n” final, fișier gol, rânduri mai lungi decât blocul de citire.
        f = self.dosar / "t.log"
        f.write_bytes(b"x" * 100000 + b"\nb\nc")
        self.assertEqual(dirijor.ultimele_randuri(f, 2), b"b\nc")
        self.assertEqual(dirijor.ultimele_randuri(f, 5), b"x" * 100000 + b"\nb\nc")
        f.write_bytes(b"")
        self.assertEqual(dirijor.ultimele_randuri(f, 5), b"")

    def test_132_publicarea_scurteaza_jurnalele_vechi(self):
        log = "d" * 32
        self.d.salveaza("9", {"faza": "publicat", "publicat_la": time.time() - 30 * 86400, "incercari": [{"id": log}]})
        (self.d.stari / "9" / f"{log}.log").write_text("".join(f"{i}\n" for i in range(300)))
        self.sarcina()
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertFalse((self.d.stari / "9" / f"{log}.log").exists())
        self.assertEqual(len((self.d.stari / "9" / f"{log}.coada.log").read_text().splitlines()), 200)
        # Jurnalul sarcinii abia publicate rămâne întreg.
        self.assertTrue((self.d.stari / "1" / self.d.citeste_stare("1")["log"]).is_file())

    def test_320_curatenia_pastreaza_copiile_nepublicate_si_importurile_pendinte(self):
        acum = time.time()
        fisiere = ("copie.db", "copie.db-wal", "copie.db-shm")
        for nr, faza, vechime, importat in (("1", "publicat", 25, True),
                                           ("2", "in_lucru", 200, True),
                                           ("3", "publicat", 200, False),
                                           ("4", "publicat", 23, True)):
            stare = {"faza": faza, "publicat_la": acum - vechime * 3600}
            if importat:
                stare["import_copie"] = {"commit": "publicat"}
            self.d.salveaza(nr, stare)
            dosar = self.d.stari / nr
            for nume in (*fisiere, "raport.md", "rezultat.md", "rulare.log"):
                (dosar / nume).write_text(nume)
        pendinte = self.dosar / "Sistem/.copii/import-proba/in_curs"
        pendinte.parent.mkdir(parents=True)
        pendinte.touch()
        self.assertFalse(self.d.curata_stari(acum))
        pendinte.unlink()
        marcaj = self.d.stari / "import_recuperare.json"
        marcaj.write_text("{}")
        self.assertFalse(self.d.curata_stari(acum))
        self.assertTrue((self.d.stari / "3/rulare.log").is_file())
        marcaj.unlink()
        legatura = self.d.stari / "1/straina.db"
        legatura.symlink_to(self.d.stari / "2/copie.db")
        self.assertTrue(self.d.curata_stari(acum))
        self.assertTrue(legatura.is_symlink())
        for nr in ("1", "2", "3", "4"):
            dosar = self.d.stari / nr
            for nume in fisiere:
                self.assertEqual((dosar / nume).is_file(), nr != "1")
            self.assertEqual((dosar / "raport.md").read_text(), "raport.md")
            self.assertEqual((dosar / "rezultat.md").read_text(), "rezultat.md")
        self.assertEqual(self.d.curatenie_stare()["ultima"], {"la": acum, "loguri": 1, "baze": 3})
        self.assertFalse(self.d.curata_stari(acum + 3600))
        self.d.stare()
        stare = (self.d.echipa / "Stare.md").read_text()
        self.assertIn("Coada/stare ocupă", stare)
        self.assertIn("fișiere de bază șterse: 3", stare)
        tablou = json.loads((self.d.stari / "tablou.json").read_text())
        self.assertEqual(tablou["spatiu_stari"]["ultima"]["baze"], 3)

    def test_320_pornirea_si_recuperarea_in_veghe_fara_planificare(self):
        for automat in (False, True):
            with self.subTest(automat=automat):
                marcaj = self.d.stari / "automat"
                if automat:
                    marcaj.touch()
                status = {"groups": {"default": {"status": "Paused"}}, "tasks": {}}
                auto_inainte = marcaj.stat().st_mtime_ns if automat else None
                with patch.object(self.d, "stare_daemon", side_effect=RuntimeError("Connection refused")), \
                        patch.object(self.d, "porneste_daemon", return_value=status) as daemon, \
                        patch.object(self.d, "pregateste_grupuri") as benzi, \
                        patch.object(self.d, "pueue") as pueue, \
                        patch.object(self.d, "planifica") as plan, \
                        patch.object(self.d, "asigura_panou") as panou, \
                        patch.object(self.d, "stare"), \
                        patch("dirijor.time.sleep", side_effect=KeyboardInterrupt):
                    # Prima trecere pornește serviciile și se oprește în pauza dinaintea planificării periodice.
                    with self.assertRaises(KeyboardInterrupt):
                        self.d.porneste(fara_planificare=True)
                    daemon.assert_called_once()
                    benzi.assert_called_once_with(status)
                    pueue.assert_called_once_with("start", "--group", "default")
                    plan.assert_not_called()
                    panou.assert_called_once()
                    pueue.reset_mock()
                    self.d.config.touch()
                    self.assertIs(self.d.asigura_daemon_veghe(), status)
                    self.assertTrue((self.d.stari / "coada-repornita.txt").is_file())
                    pueue.assert_called_once_with("start", "--group", "default")
                    pueue.reset_mock()
                    (self.d.stari / "panou-oprit").touch()
                    self.d.asigura_daemon_veghe()
                    pueue.assert_not_called()
                    (self.d.stari / "panou-oprit").unlink()
                self.assertEqual(marcaj.exists(), automat)
                if automat:
                    self.assertEqual(marcaj.stat().st_mtime_ns, auto_inainte)

    def test_320_calea_pueue_optionala_este_comuna_clientilor(self):
        alternativa = (self.dosar / "Application Support/Cognito").resolve()
        stare = {"groups": {}, "tasks": {}}
        with patch.dict(os.environ, {"COGNITO_STARE": str(alternativa)}), \
                patch.object(self.d, "stare_daemon", return_value=stare):
            self.assertEqual(self.d.porneste_daemon(), stare)
        self.assertIn(json.dumps(str(alternativa / "p.sock")), self.d.config.read_text())
        self.assertEqual(Dirijor(self.dosar).director_pueue(), alternativa / "pueue")
        director = alternativa / "pueue"
        director.mkdir()
        (director / "state.json").write_text(json.dumps(stare))
        with patch.object(self.d, "pueue", side_effect=RuntimeError("Connection refused")):
            self.assertEqual(self.d.citeste_pueue()[0], stare)

    def test_randul_pentru_andrei_la_verificare_e_compus_din_cifre(self):
        self.pachet_verificare("succes")
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(self.d.citeste_stare("1")["pentru_andrei"],
                         "Din 1 grilă verificată, 1 a intrat singură în banca ta de întrebări. Nu ai nimic de arbitrat.")
        st = {"promovare": {"promovate": ["a"] * 7, "arbitraj": {"b": [], "c": []}}, "sablon_verdicte": {
            str(i): 0 for i in range(9)}}
        self.assertEqual(self.d.rand_pentru_andrei("x", st), "Din 9 grile verificate, 7 au intrat singure în banca "
                                                            "ta de întrebări. 2 te așteaptă să le arbitrezi.")

    # --- Paze și modelul pe sarcină (sarcina 46b) -------------------------------------------------
    def setari_sesiunii(self, argv):
        return json.loads(argv[argv.index("--settings") + 1])

    def test_claude_fara_scrieri_declarate_nu_poate_scrie_in_sistem(self):
        (self.dosar / "Sistem").mkdir()
        sistem = str((self.dosar / "Sistem").resolve())
        self.sarcina("1", "claude")
        self.sarcina("2", "claude", extra="Scrie în Sistem: da\n")
        self.sarcina("3", "codex")
        for nr in ("1", "2", "3"):
            self.assertEqual(self.d.ruleaza(nr), 0)
        fara, cu, codex = self.apeluri()
        setari = self.setari_sesiunii(fara)
        # Bash: sandboxul refuză scrierea în Sistem/ (denyWrite bate allowWrite, care are folderul de deasupra).
        self.assertEqual(setari["sandbox"]["filesystem"]["denyWrite"], [sistem])
        self.assertIn(str(self.dosar.parent), setari["sandbox"]["filesystem"]["allowWrite"])
        # Edit și Write: regula de refuz, cu cale absolută (//…), bate --allowedTools.
        self.assertEqual(setari["permissions"]["deny"], [f"Edit(/{sistem}/**)"])
        self.assertTrue(setari["permissions"]["deny"][0].startswith("Edit(//"))
        # Citirea rămâne: nimic nu interzice Read și nici citirea din sandbox.
        self.assertNotIn("denyRead", setari["sandbox"]["filesystem"])
        self.assertIn("Read", fara[fara.index("--allowedTools") + 1].split(","))
        # Cu „Scrie în Sistem: da”, sesiunea poate scrie (și ține banda de date, ca până acum).
        setari = self.setari_sesiunii(cu)
        self.assertNotIn("denyWrite", setari["sandbox"]["filesystem"])
        self.assertNotIn("permissions", setari)
        # Codex nu poate exclude un subfolder din workspace-write: rămâne paza de după sarcină.
        self.assertNotIn("--settings", codex)
        # Dosarul sarcinii are alt Sistem/ decât Cognito: le interzice pe amândouă.
        alt = self.dosar / "alt"
        (alt / "Sistem").mkdir(parents=True)
        (self.d.coada / "4-proba.md").write_text(f"Lucrător: claude\nDosar: {alt}\n\n# Probă\n")
        self.assertEqual(self.d.scrieri_interzise(self.d.sarcina("4")), (sistem, str((alt / "Sistem").resolve())))

    def test_paza_de_dupa_ramane_pentru_ce_scapa_de_sandbox(self):
        # Un lucrător simulat care scrie totuși în date (codex, sau un sandbox ocolit): paza de după îl prinde.
        sistem = self.dosar / "Sistem"
        (sistem / ".copii").mkdir(parents=True)
        (sistem / "cognito.db").write_text("bună")
        (sistem / "registru.py").write_text("import sys\nsys.exit('EROARE: 1 probleme:\\n  baza schimbată')\n")
        os.environ["COGNITO_PROBA"] = "scrie_date"
        self.sarcina("1", "claude")
        comenzi, pueue = self.pueue_simulat()
        with patch.object(self.d, "pueue", side_effect=pueue), patch.object(self.d, "stare"):
            self.assertEqual(self.d.ruleaza("1", amana=True), 0)
        self.assertIn("denyWrite", self.setari_sesiunii(self.apeluri()[0])["sandbox"]["filesystem"])
        self.assertTrue((self.d.echipa / "PAUZA").exists())
        self.assertIn(("pause", "--all"), comenzi)

    def test_instalarea_tine_banda_de_date_doar_cat_inlocuieste_aplicatia(self):
        self.scripturi_construire()
        self.sarcina("1", "claude", extra="Construiește: tyto-nou\n")
        tinta = self.dosar / "Applications/Cognito.app"
        tinta.mkdir(parents=True)
        (tinta / "veche").write_text("versiunea veche")
        cere_lacatul = threading.Event()
        banda = self.d.banda_date

        @contextlib.contextmanager
        def instalarea(*args, **kwargs):
            cere_lacatul.set()
            with banda(*args, **kwargs):
                yield

        with patch("dirijor.tyto_deschis", return_value=False), patch.object(self.d, "banda_date", instalarea), \
                ThreadPoolExecutor(max_workers=1) as lucrator:
            with dirijor.lacat(self.d.stari / "date.lock"):
                rezultat = lucrator.submit(self.d.ruleaza, "1")
                self.assertTrue(cere_lacatul.wait(20))
                self.assertTrue((self.dosar / "out/Cognito.app/Contents/construit-la").is_file())
                self.assertTrue((tinta / "veche").is_file())
                self.assertFalse(rezultat.done())
            self.assertEqual(rezultat.result(timeout=20), 0)
        self.assertFalse((tinta / "veche").exists())                  # aplicația veche, înlocuită
        self.assertEqual((self.dosar / "construiri-argumente").read_text().split(), ["tyto-nou", "--fara-instalare"])
        log = (self.d.marcaj("1").parent / "construire-tyto-nou.log").read_text()
        self.assertIn(f"instalat: {tinta}", log)
        stare = self.d.citeste_stare("1")
        self.assertEqual((stare["faza"], stare["construire"]["gata"]), ("publicat", ["tyto-nou"]))
        self.assertIsNone(self.d.ocupant_date())                      # banda de date eliberată

    def test_tyto_deschis_intre_construire_si_inlocuire_amana_instalarea(self):
        self.scripturi_construire()
        self.sarcina("1", "claude", extra="Construiește: tyto-nou\n")
        tinta = self.dosar / "Applications/Cognito.app"
        # Liber la pornire, deschis când vine rândul înlocuirii (Andrei l-a deschis cât se construia).
        with patch("dirijor.tyto_deschis", side_effect=[False, True]):
            self.assertEqual(self.d.ruleaza("1", amana=True), 75)
        stare = self.d.citeste_stare("1")
        self.assertEqual(stare["faza"], "produs")
        self.assertIn("asteapta", stare["construire"])
        self.assertFalse(tinta.exists())
        self.assertIsNone(self.d.ocupant_date())
        with patch("dirijor.tyto_deschis", return_value=False):
            self.assertEqual(self.d.ruleaza("1", amana=True), 0)
        self.assertTrue((tinta / "Contents/construit-la").is_file())
        self.assertEqual(self.construiri(), ["tyto-nou", "tyto-nou"])
        self.assertEqual(len(self.apeluri()), 1)                      # agentul nu a fost chemat din nou

    def test_69_cat_se_construieste_panoul_nu_mai_cere_inchide_tyto(self):
        """Sarcina 69 (defectul 12): după ce Andrei a închis Tyto, „Închide Tyto” dispare din „De decis” cât
        rulează construirea, nu abia după instalare."""
        self.scripturi_construire()
        original = os.environ["COGNITO_CONSTRUIESTE_TYTO_NOU"]
        martor = self.dosar / "stare-in-construire.json"
        invelis = self.dosar / "construieste-cu-martor.sh"
        invelis.write_text(f"#!/bin/sh\ncp {shlex.quote(str(self.d.marcaj('1')))} {shlex.quote(str(martor))}\n"
                           f"exec {shlex.quote(original)} \"$@\"\n")
        invelis.chmod(0o700)
        os.environ["COGNITO_CONSTRUIESTE_TYTO_NOU"] = str(invelis)
        self.sarcina("1", "claude", extra="Construiește: tyto-nou\n")
        with patch("dirijor.tyto_deschis", return_value=True):
            self.assertEqual(self.d.ruleaza("1", amana=True), 75)
        with patch("dirijor.tyto_deschis", return_value=True):
            self.assertIn("inchide_tyto", [d["fel"] for d in self.de_decis_tablou()])
        with patch("dirijor.tyto_deschis", return_value=False):
            self.assertEqual(self.d.ruleaza("1", amana=True), 0)
        in_construire = json.loads(martor.read_text())
        self.assertNotIn("asteapta", in_construire["construire"])
        self.assertFalse(self.d.asteapta_construirea(in_construire))

    def de_decis_tablou(self):
        self.d._tablou = {}
        try:
            self.d.de_decis()
            return self.d._tablou["de_decis"]
        finally:
            del self.d._tablou

    def test_69_agentul_oprit_sau_prabusit_nu_apare_ca_lucrand(self):
        """Sarcina 69 (defectul 12): „lucrează la…” doar cât procesul ține lacătul agentului și jobul lui nu e pe
        pauză în Pueue (după `opreste`)."""
        self.d.salveaza("2", {"faza": "in_lucru", "lucrator": "agy", "inceput": time.time()})
        (self.d.coada / "2-lunga.md").write_text("Lucrător: agy\n\n# Probă\n")

        def agy(pueue=None):
            self.d._tablou = {}
            randuri = "\n".join(self.d.tablou_agenti(pueue))
            agenti = self.d.__dict__.pop("_tablou")["agenti"]
            return randuri, next(a for a in agenti if a["agent"] == "agy")["acum"]
        # Prăbușită: faza a rămas „in_lucru”, dar nimeni nu ține lacătul.
        randuri, acum = agy()
        self.assertEqual(("oprit", "prabusit", "2"), (acum["stare"], acum["motiv"], acum["sarcina"]))
        self.assertIn("| Gemini/agy | oprit la „Probă” (`2-lunga`): procesul nu mai rulează", randuri)
        self.assertNotIn("lucrează la", randuri)
        # Lucrează: lacătul e ținut, jobul rulează.
        self.tine_lacat(self.d.stari / "agent-agy.lock")
        merge = {"groups": {}, "tasks": {"7": {"id": 7, "label": "2-lunga", "status": {"Running": {}}}}}
        randuri, acum = agy(merge)
        self.assertEqual("lucreaza", acum["stare"])
        # După `opreste` (pueue pause --all): procesul trăiește, dar stă pe loc.
        pe_pauza = {"groups": {}, "tasks": {"7": {"id": 7, "label": "2-lunga", "status": "Paused"},
                                            "8": {"id": 8, "label": "3-alta", "status": "Running"}}}
        randuri, acum = agy(pe_pauza)
        self.assertEqual(("oprit", "pauza"), (acum["stare"], acum["motiv"]))
        self.assertIn("| Gemini/agy | oprit la „Probă” (`2-lunga`): coada e pe pauză", randuri)
        pagina = (SCRIPT.parent / "panou.html").read_text(encoding="utf-8")
        self.assertIn('x.stare === "oprit"', pagina)

    def test_120_panoul_la_doua_joburi_si_la_o_sarcina_moarta(self):
        """Sarcina 120 (defectul nou 2): după `opreste`, jobul de scriere stă „Queued”, dar agentul e pe pauză;
        dintre două „in_lucru” ale aceluiași agent, se arată cea care își ține lacătul de lucru."""
        acum = time.time()
        for nr, nume in (("1", "moarta"), ("2", "vie")):
            self.d.salveaza(nr, {"faza": "in_lucru", "lucrator": "agy", "inceput": acum})
            (self.d.coada / f"{nr}-{nume}.md").write_text(f"Lucrător: agy\n\n# Sarcina {nume}\n")
        self.tine_lacat(self.d.stari / "agent-agy.lock")
        self.tine_lacat(self.d.marcaj("2").parent / "lucru.lock")

        def agy(pueue=None):
            self.d._tablou = {}
            self.d.tablou_agenti(pueue)
            agenti = self.d.__dict__.pop("_tablou")["agenti"]
            return next(a for a in agenti if a["agent"] == "agy")["acum"]
        merge = {"groups": {}, "tasks": {"7": {"id": 7, "label": "2-vie", "status": {"Running": {}}}}}
        self.assertEqual(("lucreaza", "2"), (agy(merge)["stare"], agy(merge)["sarcina"]))
        pe_pauza = {"groups": {}, "tasks": {
            "7": {"id": 7, "label": "2-vie", "status": "Paused"},
            "8": {"id": 8, "label": "2-vie" + dirijor.SUFIX_SCRIERE, "status": "Queued"}}}
        self.assertEqual(("oprit", "pauza", "2"), tuple(agy(pe_pauza)[k] for k in ("stare", "motiv", "sarcina")))

    def test_120_reia_scoate_eroarea_reziduala(self):
        # Sarcina 120 (defectul nou 4): reluarea commitului, a construirii, a probei de pornire sau a unei
        # promovări oprite nu lasă în urmă o eroare veche, care ar schimba felul unei opriri ulterioare.
        self.sarcina("1", "claude")
        vechi = {"faza": "in_lucru", "text": "veche", "ora": 1}
        for oprire, forteaza in (({"commit": {"esuat": {"motiv": "x"}}}, False),
                                 ({"construire": {"esuata": True}}, False),
                                 ({"pornire_esuata": True}, False),
                                 ({"promovare": {"promovate": []}, "fara_scrieri": False}, True)):
            self.d.salveaza("1", {"faza": "neconfirmat", "rezultat": "gata", "lucrator": "claude",
                                  "eroare": vechi, **oprire})
            with patch.object(self.d, "adauga"):
                self.d.reia("1", forteaza=forteaza)
            st = self.d.citeste_stare("1")
            self.assertEqual(st["faza"], "produs")
            self.assertNotIn("eroare", st, oprire)

    def test_120_instalarea_reluata_tinuta_de_tyto_apare_la_de_decis(self):
        # Sarcina 120 (defectul nou 4): după o construire eșuată și `reia`, sarcina e „produs” fără `asteapta`;
        # `planifica` o ține cât Tyto e deschis, deci „De decis” cere închiderea lui.
        self.sarcina("1", "claude", extra="Construiește: tyto-nou\n")
        self.d.salveaza("1", {"faza": "produs", "rezultat": "gata", "lucrator": "claude",
                              "construire": {"gata": []}})
        (self.d.stari / "automat").write_text("")
        with patch("dirijor.tyto_deschis", return_value=True):
            self.assertEqual(self.d.planifica(automat=False), [])
            self.assertIn(("inchide_tyto", "1"), [(d["fel"], d["sarcina"]) for d in self.de_decis_tablou()])
        with patch("dirijor.tyto_deschis", return_value=False):
            self.assertNotIn("inchide_tyto", [d["fel"] for d in self.de_decis_tablou()])
        pagina = (SCRIPT.parent / "panou.html").read_text(encoding="utf-8")
        self.assertIn('d.fel === "eroare" && d.fara_scrieri', pagina)

    def test_scriptul_care_nu_spune_ce_a_construit_nu_instaleaza(self):
        self.scripturi_construire()
        fals = self.dosar / "fara-rand.sh"
        fals.write_text("#!/bin/sh\necho gata\n")
        fals.chmod(0o700)
        os.environ["COGNITO_CONSTRUIESTE_TYTO"] = str(fals)
        self.sarcina("1", "claude", extra="Construiește: tyto\n")
        with patch("dirijor.tyto_deschis", return_value=False):
            self.assertEqual(self.d.ruleaza("1"), 1)
        stare = self.d.citeste_stare("1")
        self.assertEqual((stare["faza"], stare["construire"]["esuata"]), ("neconfirmat", "tyto"))
        self.assertIn("nu a spus ce a construit", stare["motiv"])
        self.assertEqual(list((self.dosar / "Applications").iterdir()), [])

    def test_modelul_ales_pe_sarcina(self):
        self.sarcina("1", "claude", extra="Model: sonnet\n")
        self.sarcina("2", "claude")
        self.sarcina("3", "codex", extra="Model: gpt-5.5\n")
        self.sarcina("4", "codex")
        for nr in ("1", "2", "3", "4"):
            self.assertEqual(self.d.ruleaza(nr), 0)
        sonnet, implicit, codex_m, codex = self.apeluri()
        self.assertEqual(sonnet[sonnet.index("--model") + 1], "sonnet")
        self.assertNotIn("--model", implicit)                         # fără câmp: modelul implicit al CLI-ului
        self.assertEqual(codex_m[codex_m.index("-m") + 1], "gpt-5.5")
        self.assertNotIn("-m", codex)
        # Consum.tsv: modelul raportat de CLI (claude), altfel cel cerut, altfel „implicit”.
        self.assertEqual([r["model"] for r in self.randuri_consum()],
                         ["claude-sonnet-5-5", "claude-opus-5-5", "gpt-5.5", "implicit"])
        self.assertEqual(self.consum()[0].split("\t")[-4:], ["model", "ocoliri_rtk", "asteptare_min", "motiv_asteptare"])
        # tablou.json: modelul ultimei sarcini a fiecărui agent și al ultimelor lucrări.
        comenzi, pueue = self.pueue_simulat()
        with patch.object(self.d, "pueue", side_effect=pueue):
            self.d.stare()
        tablou = json.loads((self.d.stari / "tablou.json").read_text())
        modele = {x["sarcina"]: x["model"] for x in tablou["ultimele_lucrari"]}
        self.assertEqual(modele, {"1": "claude-sonnet-5-5", "2": "claude-opus-5-5", "3": "gpt-5.5", "4": "implicit"})
        agenti = {a["agent"]: a for a in tablou["agenti"]}
        self.assertEqual(agenti["codex"]["ultima"]["model"], "implicit")
        # O sarcină în lucru arată modelul cerut, până răspunde CLI-ul.
        self.d.salveaza("5", {"faza": "in_lucru", "lucrator": "claude", "inceput": time.time(), "model": "sonnet"})
        self.tine_lacat(self.d.stari / "agent-claude.lock")
        (self.d.coada / "5-proba.md").write_text("Lucrător: claude\n\n# Probă\n")
        with patch.object(self.d, "pueue", side_effect=pueue):
            self.d.stare()
        agenti = {a["agent"]: a for a in json.loads((self.d.stari / "tablou.json").read_text())["agenti"]}
        self.assertEqual(agenti["claude"]["acum"]["model"], "sonnet")
        # La reluarea după limită, modelul merge și el.
        argv = self.d.sarcina("1").cli("", "sesiune-claude")
        self.assertEqual(argv[argv.index("--model") + 1], "sonnet")
        self.assertIn("--resume", argv)
        # Refuzat: alt agent, verificare sau producție (nu intră aici), nume cu spații.
        for extra in ("Model: sonnet\nLucrător: agy\n", "Model: sonnet\nTip: verificare\nProfil: p\n",
                      "Model: claude sonnet\n"):
            (self.d.coada / "6-proba.md").write_text(extra + "\n# Probă\n")
            with self.assertRaisesRegex(ValueError, "Model"):
                self.d.sarcina("6")

    # --- Sarcina 153: modelul după felul lucrării, consumul pe model, agentul liber ------------------------------
    def tabel_modele(self, alegeri, agent_liber=None):
        doc = {"alegeri": alegeri, **({"agent_liber": agent_liber} if agent_liber else {})}
        (self.d.echipa / "modele.json").write_text(json.dumps(doc), encoding="utf-8")

    def sarcina_fel(self, nr, antet):
        (self.d.coada / f"{nr}-proba.md").write_text(f"Dosar: {self.dosar}\n{antet}\n# Probă\n", encoding="utf-8")
        return self.d.sarcina(nr)

    def test_354_codex_are_model_explicit_la_productie_si_verificare(self):
        shutil.copy(Path(dirijor.__file__).with_name("modele.json"), self.d.echipa / "modele.json")
        for tip, antet in (("verificare", ""), ("productie", "Sursa: src\nPagini: 1-2\n")):
            s = self.sarcina_fel("1", f"Lucrător: codex\nTip: {tip}\nProfil: p\n{antet}")
            self.assertEqual(s.model_din, "tabel")
            self.assertTrue(s.model)
            for sesiune in (None, "sesiune-codex"):
                argv, _ = s.cli_verificare(self.dosar, "Probă", [], self.dosar / "schema.json", sesiune)
                self.assertEqual(argv[argv.index("-m") + 1], s.model)

    def test_354_eligibili_foloseste_cotele_comparabile_si_verifica_ambele_ferestre(self):
        acum = 1797248861.0740962
        sesiune_claude = {"ramas": 73, "reset": 1797250800}
        saptamana_claude = {"ramas": 60, "reset": 1797753600}
        saptamana_codex = {"ramas": 82, "reset": 1797705860}
        codex = dirijor.cota("CodexBar", saptamana=saptamana_codex, citita=acum - 223)
        claude = dirijor.cota("CodexBar", sesiune=sesiune_claude, saptamana=saptamana_claude, citita=acum - 215)
        self.sarcina_fel("349", "Eligibili: codex, claude\nFel: cod\n")
        self.sarcina_fel("350", "Eligibili: claude, codex\nFel: raport\n")
        tablou = {"actualizat": acum, "coada": {"verificata": True},
                  "agenti": [{"agent": "codex", "cote": codex}, {"agent": "claude", "cote": claude}]}

        def estimeaza(rulari, profil, la, minute_trecute=0):
            limite = ((0.289, 8.171), (6.0, 17.0), (0.0, 3.0)) if profil.lucrator == "codex" else (
                (1.772, 13.141), (1.0, 6.0), (0.0, 1.0))
            return {k: {"interval": v, "mediana": sum(v) / 2}
                    for k, v in zip(("minute", "sesiune", "saptamana"), limite)}

        with patch.object(self.d, "tablou_salvat", return_value=tablou), \
                patch.object(dirijor.estimari, "estimeaza", side_effect=estimeaza):
            for numai_saptamana, sesiune, ales in (
                    (True, None, "codex"),
                    (False, None, "claude"),
                    (False, {"ramas": 50, "reset": acum + 600}, "codex"),
                    (False, {"ramas": 10, "reset": acum + 600}, "claude")):
                with self.subTest(numai_saptamana=numai_saptamana, sesiune=sesiune):
                    codex.update(doar_saptamanala=numai_saptamana, sesiune=sesiune)
                    self.assertEqual(self.d.atribuie_automat(acum), ["349", "350"])
                    for nr in ("349", "350"):
                        self.assertEqual(self.d.citeste_stare(nr)["atribuire"]["agent"], ales)
                        self.d.salveaza(nr, {})

    def test_354_cota_codex_din_jurnal_identifica_fereastra_dupa_durata(self):
        cale = self.dosar / "sessions"
        cale.mkdir()
        acum = time.time()
        (cale / "sesiune.jsonl").write_text(json.dumps({
            "timestamp": dirijor.ora_locala(acum).isoformat(),
            "payload": {"rate_limits": {"limit_id": "codex", "secondary": None,
                                        "primary": {"used_percent": 18, "window_minutes": 10080,
                                                    "resets_at": acum + 86400}}},
        }))
        with patch.dict(os.environ, {"CODEX_HOME": str(self.dosar)}):
            cota = dirijor.cota_codex()
        self.assertTrue(cota["doar_saptamanala"])
        self.assertIsNone(cota["sesiune"])
        self.assertEqual(cota["saptamana"]["ramas"], 82)

    def test_153_felul_alege_modelul_din_tabel_iar_antetul_bate_tabelul(self):
        self.tabel_modele({"claude": {"explicatii": {"model": "sonnet", "efort": "low"}},
                           "codex": {"cod": {"model": "gpt-a", "efort": "xhigh"}},
                           "agy": {"verificare": {"efort": "high"}}})
        s = self.sarcina_fel("1", "Lucrător: claude\nFel: explicatii\n")
        self.assertEqual((s.model, s.efort, s.model_din, s.efort_din, s.fel), ("sonnet", "low", "tabel", "tabel",
                                                                             "explicatii"))
        s = self.sarcina_fel("2", "Lucrător: claude\nFel: explicatii\nModel: opus\nEfort: high\n")
        self.assertEqual((s.model, s.efort, s.model_din, s.efort_din), ("opus", "high", "antet", "antet"))
        s = self.sarcina_fel("3", "Lucrător: claude\nFel: explicatii\nModel: implicit\n")
        self.assertEqual((s.model, s.efort, s.model_din, s.efort_din), ("", "low", "antet", "tabel"))
        # Fără Fel: ca înainte (efort mediu, modelul implicit al CLI-ului); la fel, fără rând în tabel.
        for antet in ("Lucrător: claude\n", "Lucrător: codex\nFel: explicatii\n"):
            s = self.sarcina_fel("4", antet)
            self.assertEqual((s.model, s.efort, s.model_din, s.efort_din), ("", "medium", "implicit", "implicit"))
        # Tipul ține loc de fel; comparația nu ia nimic din tabel.
        s = self.sarcina_fel("5", "Tip: verificare\nProfil: p\n")
        self.assertEqual((s.lucrator, s.efort, s.efort_din, s.model, s.fel), ("agy", "high", "tabel", "", "verificare"))
        # Fel necunoscut sau dat lângă Tip: refuzat, cu felurile posibile.
        with self.assertRaisesRegex(ValueError, "„cântec” nu e un fel de lucrare cunoscut.*cod, verificare-cod, "
                                                "explicatii, import, raport"):
            self.sarcina_fel("6", "Lucrător: claude\nFel: cântec\n")
        with self.assertRaisesRegex(ValueError, "Fel se dă doar la o sarcină fără Tip"):
            self.sarcina_fel("6", "Tip: verificare\nProfil: p\nFel: cod\n")
        # Tabelul greșit oprește doar sarcinile care îl citesc, cu mesaj clar.
        self.tabel_modele({"agy": {"cod": {"model": "gemini"}}})
        with self.assertRaisesRegex(ValueError, "modele.json, agy/cod: modelul se alege doar la claude sau codex"):
            self.sarcina_fel("6", "Lucrător: agy\nFel: cod\n")
        self.assertEqual(self.sarcina_fel("6", "Lucrător: agy\n").efort, "medium")
        self.tabel_modele({"claude": {"cod": {"efort": "enorm"}}})
        with self.assertRaisesRegex(ValueError, "efortul trebuie să fie low, medium, high, xhigh"):
            self.sarcina_fel("6", "Lucrător: claude\nFel: cod\n")
        # Un tabel cu „implicit” peste tot nu schimbă nimic față de rularea fără tabel (valorile de pornire).
        # Sarcina 157: proba nu mai citește alegerile din producție (Echipa/modele.json le schimbă Andrei).
        self.tabel_modele({lucrator: {fel: ({"model": "implicit"} if lucrator != "agy" else {}) | {"efort": "medium"}
                                      for fel in dirijor.FELURI + dirijor.FELURI_TIP}
                           for lucrator in ("claude", "codex", "agy")},
                          agent_liber={"minute": 5, "sesiune": 15, "saptamana": 10})
        for fel in dirijor.FELURI:
            for lucrator in ("claude", "codex", "agy"):
                s = self.sarcina_fel("7", f"Lucrător: {lucrator}\nFel: {fel}\n")
                self.assertEqual((s.model, s.efort), ("", "medium"))
        self.assertEqual(self.d.praguri_liber(), {"minute": 5, "sesiune": 15, "saptamana": 10})

    def test_157_tabelul_din_productie_se_citeste_oricare_ar_fi_alegerile(self):
        """Echipa/modele.json din depozit e valid pentru fiecare lucrător și fel, fără să cerem anumite valori."""
        shutil.copy(Path(dirijor.__file__).with_name("modele.json"), self.d.echipa / "modele.json")
        for fel in dirijor.FELURI:
            for lucrator in ("claude", "codex", "agy"):
                s = self.sarcina_fel("7", f"Lucrător: {lucrator}\nFel: {fel}\n")
                self.assertIn(s.efort, dirijor.EFORTURI)
                self.assertTrue(lucrator != "agy" or s.model == "", (lucrator, fel, s.model))
        praguri = self.d.praguri_liber()
        self.assertEqual(set(dirijor.PRAGURI_LIBER), set(praguri))

    def test_153_rularea_foloseste_tabelul_si_starea_arata_de_unde(self):
        self.tabel_modele({"claude": {"explicatii": {"model": "sonnet", "efort": "low"}},
                           "codex": {"cod": {"model": "gpt-a", "efort": "low"}}})
        self.sarcina_fel("1", "Lucrător: claude\nFel: explicatii\n")
        self.sarcina_fel("2", "Lucrător: claude\n")
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(self.d.ruleaza("2"), 0)
        sonnet, implicit = self.apeluri()
        self.assertEqual((sonnet[sonnet.index("--model") + 1], sonnet[sonnet.index("--effort") + 1]), ("sonnet", "low"))
        self.assertNotIn("--model", implicit)
        self.assertEqual(implicit[implicit.index("--effort") + 1], "medium")
        st = self.d.citeste_stare("1")
        self.assertEqual((st["fel"], st["model_din"], st["efort_din"]), ("explicatii", "tabel", "tabel"))
        self.assertEqual(self.d.citeste_stare("2")["model_din"], "implicit")
        # O sarcină începută păstrează alegerea din tabel, chiar dacă tabelul se schimbă înainte de reluare.
        self.sarcina_fel("3", "Lucrător: codex\nFel: cod\n")
        self.d.salveaza("3", {"lucrator": "codex", "efort": "low", "model": "gpt-a", "fel": "cod",
                              "model_din": "tabel", "efort_din": "tabel", "incercari": [
                                  {"id": "veche", "inceput": time.time() - 60, "durata": 5, "rezultat": "limita",
                                   "tokeni": 2}]})
        self.tabel_modele({"codex": {"cod": {"model": "gpt-b", "efort": "high"}}})
        self.assertEqual(self.d.ruleaza("3"), 0)
        codex = self.apeluri()[-1]
        self.assertIn('model_reasoning_effort="low"', codex)
        self.assertEqual(codex[codex.index("-m") + 1], "gpt-a")
        # Stare.md și tablou.json: modelul și de unde vine.
        comenzi, pueue = self.pueue_simulat()
        self.d.salveaza("4", {"faza": "in_lucru", "lucrator": "claude", "inceput": time.time(), "model": "sonnet",
                              "fel": "explicatii", "model_din": "tabel"})
        self.tine_lacat(self.d.stari / "agent-claude.lock")
        (self.d.coada / "4-proba.md").write_text("Lucrător: claude\n\n# Probă\n")
        with patch.object(self.d, "pueue", side_effect=pueue), patch.object(self.d, "urmareste_agentii_liberi",
                                                                            return_value=[]):
            self.d.stare()
        text = (self.d.echipa / "Stare.md").read_text()
        self.assertIn("model sonnet (din tabel, fel explicatii)", text)
        self.assertIn("model gpt-a (din tabel, fel cod)", text)
        agenti = {a["agent"]: a for a in json.loads((self.d.stari / "tablou.json").read_text())["agenti"]}
        self.assertEqual((agenti["claude"]["acum"]["model_din"], agenti["claude"]["acum"]["fel"]),
                         ("tabel", "explicatii"))
        self.assertEqual((agenti["codex"]["ultima"]["model"], agenti["codex"]["ultima"]["model_din"]), ("gpt-a", "tabel"))
        self.assertIn("**Consum pe model, 7 zile**", text)

    def test_153_consum_modele_pe_un_consum_de_proba(self):
        tsv = self.d.echipa / "Consum.tsv"
        coloane = dirijor.COLOANE.split("\t")

        def rand(data, lucrator, model, tokeni, minute, cache):
            v = {"data": data, "sarcina": "1-proba", "lucrator": lucrator, "efort": "high", "tokeni": tokeni,
                 "minute": minute, "cache": cache, "rezultat": "produs", "incercare": f"{data}-{lucrator}-{model}",
                 "model": model}
            return "\t".join(str(v.get(c, "?")) for c in coloane)
        tsv.write_text("\n".join([dirijor.COLOANE,
                                  rand("2026-12-12 10:00", "claude", "claude-sonnet-5-5", 1000, 10, 600),
                                  rand("2026-12-12 14:00", "claude", "claude-sonnet-5-5", 500, 5, "?"),
                                  rand("2026-12-12 12:00", "claude", "claude-opus-5-5", 3000, 20, 1000),
                                  rand("2026-12-12 13:00", "claude", "claude-opus-5-5", 100, 5, 0),
                                  rand("2026-12-12 13:02", "claude", "claude-haiku-5-5", 100, 5, 0),
                                  rand("2026-12-12 10:00", "codex", "?", "?", 3, "?"),
                                  rand("2026-12-01 10:00", "codex", "vechi", 9, 1, 0)]) + "\n")

        def ts(ora):
            return datetime.fromisoformat(f"2026-12-12 {ora}").replace(tzinfo=dirijor.FUS).timestamp()

        def citire(agent, ora, sesiune, saptamana, reset=None):
            return json.dumps({"agent": agent, "citita": ts(ora), "sesiune": {"ramas": sesiune, "reset": reset},
                               "saptamana": {"ramas": saptamana, "reset": None}})
        (self.d.stari / "cote.jsonl").write_text("\n".join([
            citire("claude", "09:55", 90, 60), citire("claude", "10:15", 85, 59),
            citire("claude", "11:50", 80, 58), citire("claude", "12:25", 70, 56),
            citire("claude", "12:55", 70, 56), citire("claude", "13:15", 60, 55),       # 13:00 și 13:02 se suprapun
            citire("codex", "09:50", 20, 80, reset=ts("10:05")), citire("codex", "10:10", 100, 79)]) + "\n")
        grupuri = {(g["lucrator"], g["model"]): g for g in self.d.consum_pe_modele(
            acum=datetime(2026, 12, 12, 18, 0))}
        self.assertNotIn(("codex", "vechi"), grupuri)                            # în afara celor 7 zile
        sonnet = grupuri[("claude", "claude-sonnet-5-5")]
        self.assertEqual((sonnet["rulari"], sonnet["tokeni"], sonnet["fara_cache"], sonnet["fara_cache_necunoscut"],
                          sonnet["minute"], sonnet["masurate"]), (2, 1500, 400, 1, 15.0, 1))
        self.assertEqual(sonnet["cota"], {"sesiune": 5.0, "saptamana": 1.0})
        opus = grupuri[("claude", "claude-opus-5-5")]
        self.assertEqual((opus["rulari"], opus["masurate"], opus["cota"]), (2, 1, {"sesiune": 10.0, "saptamana": 2.0}))
        self.assertEqual(grupuri[("claude", "claude-haiku-5-5")]["masurate"], 0)
        codex = grupuri[("codex", "necunoscut")]
        # Fereastra de 5 ore s-a golit între citiri: doar cea săptămânală se compară.
        self.assertEqual((codex["fara_tokeni"], codex["masurate_fereastra"], codex["cota"]["saptamana"]),
                         (1, {"sesiune": 0, "saptamana": 1}, 1.0))
        text = self.d.text_consum_modele(list(grupuri.values()))
        self.assertIn("- claude · claude-sonnet-5-5: 2 rulări, 2 k tokeni, 400 în afara cache-ului (1 fără cache "
                      "cunoscut), 15 min; cota: 5 h −5.0% (−5.0%/rulare, 1 măsurată) · săpt. −1.0% (−1.0%/rulare, 1 "
                      "măsurată); la 1 nu se știe.", text)
        self.assertIn("claude · claude-haiku-5-5: 1 rulare, 100 tokeni, 100 în afara cache-ului, 5 min; cota: nu se "
                      "știe (nicio citire a cotei înainte și după).", text)
        self.assertIn("claude/claude-opus-5-5 2× 3 k (2 k fără cache), 25 min, 5 h −10.0%/rulare, săpt. −2.0%/rulare",
                      self.d.rand_consum_modele(list(grupuri.values())))
        # Comanda: rândurile de azi, din dosarul dat.
        azi = datetime.now().strftime("%Y-%m-%d %H:%M")
        tsv.write_text(dirijor.COLOANE + "\n" + rand(azi, "claude", "claude-sonnet-5-5", 1000, 10, 600) + "\n")
        r = subprocess.run([sys.executable, str(SCRIPT), "--dosar", str(self.dosar), "consum-modele"],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("- claude · claude-sonnet-5-5: 1 rulare, 1 k tokeni, 400 în afara cache-ului, 10 min; cota: nu "
                      "se știe", r.stdout)

    def test_153_istoricul_cotelor(self):
        cote = {"claude": dirijor.cota("CodexBar", sesiune={"ramas": 80.0, "reset": None}, citita=1000),
                "codex": dirijor.cota("CodexBar", lipsa="nu răspunde"),
                "ollama": dirijor.cota("local", lipsa="model local, fără cotă")}
        self.d.noteaza_cotele(cote, 1000)
        self.d.noteaza_cotele(cote, 1100)                                    # aceeași citire: nu se repetă
        cote["claude"] = dirijor.cota("CodexBar", sesiune={"ramas": 70.0, "reset": None}, citita=1200)
        self.d.noteaza_cotele(cote, 1200)
        citiri = self.d.citiri_cote()
        self.assertEqual(list(citiri), ["claude"])
        self.assertEqual([x["sesiune"]["ramas"] for x in citiri["claude"]], [80.0, 70.0])
        cote["claude"]["citita"] = 1000 + 15 * 86400                          # cele mai vechi de 14 zile se șterg
        self.d.noteaza_cotele(cote, cote["claude"]["citita"])
        self.assertEqual([x["citita"] for x in self.d.citiri_cote()["claude"]], [1000 + 15 * 86400])

    def test_153_agentul_liber_apare_la_octopus_si_dispare(self):
        cote = {"claude": dirijor.cota("CodexBar", sesiune={"ramas": 80.0, "reset": None},
                                       saptamana={"ramas": 60.0, "reset": None}),
                "codex": dirijor.cota("CodexBar", sesiune={"ramas": 40.0, "reset": None},
                                      saptamana={"ramas": 90.0, "reset": None}),      # 5 h sub prag
                "agy": dirijor.cota("CodexBar", saptamana={"ramas": 35.0, "reset": None}),   # doar săptămâna
                "ollama": dirijor.cota("local", lipsa="model local, fără cotă")}
        trimise = []
        with patch.object(self.d, "date_agenti", return_value={"cote": cote}), \
                patch("dirijor.anunta", side_effect=lambda titlu, text: trimise.append(text) or True):
            self.assertEqual(self.d.urmareste_agentii_liberi(acum=1000), [])
            self.assertEqual(self.d.urmareste_agentii_liberi(acum=1299), [])
            self.assertEqual([x["agent"] for x in self.d.urmareste_agentii_liberi(acum=1300)], ["claude", "agy"])
            self.assertEqual(len(self.d.urmareste_agentii_liberi(acum=1400)), 2)
            # Claude primește de lucru: punctul lui dispare; agy rămâne.
            self.d.salveaza("1", {"faza": "in_lucru", "lucrator": "claude", "inceput": 1450})
            self.assertEqual([x["agent"] for x in self.d.urmareste_agentii_liberi(acum=1500)], ["agy"])
            # Liber din nou: o perioadă nouă, afișată după alte 5 minute.
            self.d.salveaza("1", {"faza": "publicat", "lucrator": "claude"})
            self.assertEqual([x["agent"] for x in self.d.urmareste_agentii_liberi(acum=1600)], ["agy"])
            self.assertEqual([x["agent"] for x in self.d.urmareste_agentii_liberi(acum=1900)], ["claude", "agy"])
            # La limită nu e liber.
            self.d.noteaza_limita("agy", time.time() + 3600, "1")
            self.assertEqual([x["agent"] for x in self.d.urmareste_agentii_liberi(acum=2000)], ["claude"])
            # Pragurile din modele.json.
            self.tabel_modele({}, {"minute": 5, "sesiune": 90, "saptamana": 30})
            self.assertEqual(self.d.urmareste_agentii_liberi(acum=2100), [])
            self.tabel_modele({})
            # Punctul apare pentru Octopus, fără notificare pentru Andrei.
            self.assertEqual([(d["fel"], d["agent"]) for d in self.decizii(None) if d["fel"] == "agent_liber"],
                             [("agent_liber", "claude")])
            self.assertEqual(trimise, [])
            self.assertEqual(self.d._tablou["de_facut_andrei"], [])
            punct = next(d for d in self.d._tablou["de_decis"] if d["fel"] == "agent_liber")
            self.assertIn("Claude e liber de la", punct["text"])
            self.assertEqual(punct["cota"], "5 h: 80% · săpt.: 60%")

    # --- Sarcina 68: revizia lui Gemini, defectele 4, 5, 7, 8 și 9 ---------------------------------------------
    def pueue_oprit(self):
        """Pueue simulat după `opreste`: toate grupurile și veghea pe pauză; `start --all` le pornește."""
        grupuri = {g: {"status": "Paused", "parallel_tasks": 1}
                   for g in ("default", "veghe", dirijor.BANDA_DATE, *dirijor.GRUPURI_BANDA_LUCRU)}
        acum = datetime.now().astimezone().isoformat()           # pornită pe codul de acum
        tasks = {"55": {"id": 55, "label": "veghe", "status": {"Paused": {"enqueued_at": acum, "start": acum}}}}
        comenzi = []

        def pueue(*args):
            comenzi.append(args)
            if args[:2] == ("start", "--all"):
                for g in grupuri.values():
                    g["status"] = "Running"
                for j in tasks.values():
                    if "Paused" in j["status"]:
                        j["status"] = {"Running": j["status"]["Paused"]}
            if args[:3] == ("start", "--group", "veghe"):
                grupuri["veghe"]["status"] = "Running"
                tasks["55"]["status"] = {"Running": {"start": acum}}
            if args[:2] == ("status", "--json"):
                return json.dumps({"groups": grupuri, "tasks": tasks})
            return "56" if args[0] == "add" else ""
        return comenzi, pueue, grupuri, tasks

    def test_68_porneste_dupa_opreste_fara_sarcini_porneste_benzile_si_veghea(self):
        """Defectul 4: `opreste`, apoi `porneste` fără nicio sarcină gata lăsa benzile și veghea pe pauză."""
        comenzi, pueue, grupuri, tasks = self.pueue_oprit()
        status = lambda: json.loads(pueue("status", "--json"))
        with patch.object(self.d, "pueue", side_effect=pueue), patch.object(self.d, "porneste_daemon", side_effect=status), \
                patch.object(self.d, "verifica_datele", return_value=(None, "")), patch.object(self.d, "stare"):
            self.d.porneste()
        self.assertIn(("start", "--all"), comenzi)
        self.assertTrue(all(g["status"] == "Running" for g in grupuri.values()))
        self.assertIn("Running", tasks["55"]["status"])
        self.assertEqual(self.decizii(status()), [])
        # Coada oprită arată ca oprită (nimic de decis); pornită, dar cu benzile pe pauză, ajunge la „De decis”.
        for g in grupuri.values():
            g["status"] = "Paused"
        tasks["55"]["status"] = {"Paused": {}}
        decizii = self.decizii(status())
        self.assertEqual([x["fel"] for x in decizii], ["coada_blocata"])
        self.assertIn("stă pe loc", decizii[0]["text"])
        (self.d.stari / "automat").unlink()
        self.assertEqual(self.decizii(status()), [])
        (self.d.stari / "automat").touch()
        # Veghea pusă singură pe pauză (grupul ei) e pornită de asigura_veghe, nu lăsată așa.
        grupuri["veghe"]["status"] = "Paused"
        tasks["55"]["status"] = {"Paused": {}}
        comenzi.clear()
        with patch.object(self.d, "pueue", side_effect=pueue), patch.object(self.d, "porneste_daemon", side_effect=status):
            self.d.asigura_veghe()
        self.assertIn(("start", "--group", "veghe"), comenzi)

    def decizii(self, status):
        """„De decis” calculat cu starea Pueue dată (cum o citește `stare`)."""
        self.d._tablou = {}
        self.d.de_decis(pueue=status)
        return self.d._tablou["de_decis"]

    def test_68_veghea_lipsa_apare_la_de_decis_si_in_tablou(self):
        """Defectul 7: veghea moartă nu apărea nicăieri."""
        (self.d.stari / "automat").touch()
        grupuri = {g: {"status": "Running"} for g in ("veghe", dirijor.BANDA_DATE, *dirijor.GRUPURI_BANDA_LUCRU)}
        mort = {"55": {"id": 55, "label": "veghe", "status": {"Done": {"result": {"Failed": 1}}}}}
        viu = {"55": {"id": 55, "label": "veghe", "status": {"Running": {"start": "x"}}}}
        decizii = self.decizii({"groups": grupuri, "tasks": mort})
        self.assertEqual([(x["fel"], x["sarcina"]) for x in decizii], [("coada_blocata", None)])
        self.assertIn("veghea", decizii[0]["text"])
        self.assertIn("Repornește coada", decizii[0]["text"])
        self.assertEqual(self.decizii({"groups": grupuri, "tasks": viu}), [])
        # Starea Pueue citită (tablou.json) spune panoului de ce stă coada.
        with patch.object(self.d, "pueue", return_value=json.dumps({"groups": grupuri, "tasks": mort})):
            self.d.stare()
        tablou = json.loads((self.d.stari / "tablou.json").read_text())
        self.assertTrue(tablou["coada"]["blocata"])
        self.assertEqual([x["fel"] for x in tablou["de_decis"]], ["coada_blocata"])
        self.assertIn("Coada e pornită, dar stă pe loc", (self.d.echipa / "Stare.md").read_text())
        # Fără Pueue (sandbox, daemon oprit) nu se dă alarma: starea nu se știe.
        self.assertEqual(self.decizii(None), [])

    def test_68_veghea_nu_moare_cand_dirijor_lipseste_sau_la_o_eroare(self):
        """Defectul 7: dirijor.py lipsă o clipă (checkout, rebase) sau o eroare neprevăzută omorau veghea."""
        cod = self.dosar / "dirijor_copie.py"
        cod.write_text("X = 1\n")
        os.utime(cod, (time.time() - 60, time.time() - 60))
        (self.d.stari / "automat").touch()
        treceri = []

        def planifica():
            treceri.append(1)
            if len(treceri) == 1:
                cod.write_text("def (:\n")                       # o versiune care nu se compilează: refuzată
                os.utime(cod, (time.time() - 30, time.time() - 30))
            elif len(treceri) == 2:
                cod.unlink()                                    # apoi dirijor.py dispare cât doarme veghea
            elif len(treceri) == 3:
                raise KeyError("stare stricată")                 # o eroare pe care veghea nu o aștepta
            else:
                (self.d.stari / "automat").unlink()
            return []
        with patch.object(dirijor, "SCRIPT", cod), patch.object(dirijor, "VEGHE", 0.3), \
                patch.object(dirijor, "PAS_VEGHE", 0.05), patch.object(self.d, "planifica", side_effect=planifica):
            self.d.veghe()                                      # se întoarce când `automat` dispare
        self.assertEqual(len(treceri), 4)
        # semnatura_panou nu cade nici ea când un fișier dispare între exists() și stat().
        with patch.object(dirijor, "FISIERE_PANOU", (cod,)):
            self.assertEqual(Dirijor.semnatura_panou(), (None,))

    def test_68_veghea_nu_trece_pe_cod_care_nu_se_importa(self):
        """Defectul 7: codul nou se compila, dar pica la import după os.execv, iar veghea murea."""
        cod = self.dosar / "dirijor_nou.py"
        for sursa, bun in (("import modul_care_nu_exista_68\n", False), ("X = 1\n", True)):
            with self.subTest(bun=bun):
                cod.write_text(sursa)
                os.utime(cod, (time.time() - 60, time.time() - 60))
                with patch.object(dirijor, "SCRIPT", cod), patch.object(dirijor, "FISIERE_PANOU", (cod,)):
                    self.assertEqual(self.d.cod_nou_pe_disc(0) is not None, bun)
                    self.assertEqual(Dirijor.cod_panou_bun(), bun)        # panoul, la fel

    def test_68_programul_lipsa_opreste_sarcina_la_de_decis(self):
        """Defectul 5: lipsa programului unui agent repornea sarcina la nesfârșit, fără „De decis”."""
        self.sarcina("1", "agy")
        self.sarcina("2", "agy", dupa="1")
        (self.d.stari / "automat").touch()
        with patch("dirijor.shutil.which", return_value=None):
            self.assertEqual(self.d.ruleaza("1", amana=True), 127)
        stare = self.d.citeste_stare("1")
        self.assertEqual((stare["faza"], stare["fara_scrieri"]), ("neconfirmat", True))
        with patch.object(self.d, "adauga") as adauga:
            self.assertEqual(self.d.planifica(), [])           # nu se mai repune în coadă
            adauga.assert_not_called()
        self.d._tablou = {}
        decis = "\n".join(self.d.de_decis())
        self.assertIn("Programul agentului agy", decis)
        self.assertEqual([(x["fel"], x["sarcina"]) for x in self.d._tablou["de_decis"]], [("eroare", "1")])
        # După instalare, „Reia” o pornește din nou.
        with patch.object(self.d, "adauga") as adauga:
            self.d.reia("1", forteaza=True)
        adauga.assert_called_once_with(["1"])
        self.assertEqual(self.d.ruleaza("1"), 0)

    def test_68_eroarea_permanenta_din_coada_opreste_sarcina(self):
        """Defectul 5: o eroare de configurare (lucrătorul schimbat după pornire, rezultatul diferit de marcaj)
        ieșea din job fără fază oprită, iar callbackul o repunea la rând la nesfârșit."""
        self.sarcina("2", "codex")
        self.d.salveaza("2", {"faza": "limita", "reluare": 0, "lucrator": "claude", "efort": "high",
                              "incercari": [{"rezultat": "limita"}]})
        (self.d.stari / "automat").touch()
        with self.assertRaisesRegex(ValueError, "Lucrătorul și efortul s-au schimbat"):
            self.d.ruleaza("2", amana=True)
        stare = self.d.citeste_stare("2")
        self.assertEqual((stare["faza"], stare["fara_scrieri"]), ("neconfirmat", False))
        self.assertIn("Lucrătorul și efortul s-au schimbat", stare["motiv"])
        with patch.object(self.d, "adauga") as adauga:
            self.assertEqual(self.d.planifica(), [])
        # Pauza nu e o eroare a sarcinii: o lasă cum era.
        self.sarcina("4", "claude")
        (self.d.echipa / "PAUZA").write_text("pauză\n")
        with self.assertRaisesRegex(RuntimeError, "pauză"):
            self.d.ruleaza("4", amana=True)
        (self.d.echipa / "PAUZA").unlink()
        self.assertEqual(self.d.citeste_stare("4"), {})
        # O publicare care pică (rezultat diferit de marcaj) se oprește; după control, se publică din „produs”.
        self.sarcina("3", "claude")
        self.d.salveaza("3", {"faza": "produs", "rezultat": "Gata\nREZULTAT: făcut", "incercari": [],
                              "lucrator": "claude", "efort": "high", "terminat": time.time()})
        strain = self.d.marcaj("3").parent / "rezultat.md"
        strain.write_text("altceva\n")
        with self.assertRaisesRegex(RuntimeError, "diferă de marcaj"):
            self.d.ruleaza("3", amana=True)
        self.assertEqual(self.d.citeste_stare("3")["faza"], "neconfirmat")
        with patch.object(self.d, "adauga") as adauga:
            self.assertEqual(self.d.planifica(), ["4"])          # doar 4 (neatinsă de pauză), nu 2 sau 3
        self.d._tablou = {}
        self.d.de_decis()
        self.assertEqual({(x["fel"], x["sarcina"]) for x in self.d._tablou["de_decis"]}, {("eroare", "2"), ("eroare", "3")})
        strain.unlink()
        with patch.object(self.d, "adauga"):
            self.d.reia("3", forteaza=True)
        self.assertEqual(self.d.citeste_stare("3")["faza"], "produs")
        self.assertEqual(self.d.ruleaza("3"), 0)
        self.assertEqual(self.d.citeste_stare("3")["faza"], "publicat")
        self.assertNotIn("eroare", self.d.citeste_stare("3"))

    def depozit_cu_copie(self, nr="2"):
        os.environ.update({"GIT_AUTHOR_NAME": "p", "GIT_AUTHOR_EMAIL": "p@p", "GIT_COMMITTER_NAME": "p",
                           "GIT_COMMITTER_EMAIL": "p@p"})
        (self.dosar / ".gitignore").write_text("Echipa/Coada/stare/\nbin/\napeluri\n.claude/\n")
        self.git("init", "-q", "-b", "main")
        (self.dosar / "README").write_text("x")
        self.git("add", "-A")
        self.git("commit", "-qm", "început")
        copie = self.copie(nr, adusa=False)
        self.sarcina(nr, "claude")
        self.d.salveaza(nr, {"faza": "publicat"})
        return copie

    def test_68_curatarea_copiilor_pastreaza_lista_la_eroare_git(self):
        """Defectul 8: o eroare Git (sau o copie sărită) ștergea din „De decis” copiile neaduse."""
        with patch.dict(os.environ):
            copie = self.depozit_cu_copie("2")
            self.assertEqual(sorted(self.d.curata_copii()), ["2"])
            lista = self.d.stari / "copii.json"
            inainte = json.loads(lista.read_text())
            esec = subprocess.CompletedProcess([], 128, "", "fatal: not a git repository")
            real = self.d.git
            with patch.object(self.d, "git", side_effect=lambda *a, **k: esec if a[0] == "worktree" else real(*a, **k)):
                self.d.curata_copii()
            self.assertEqual(json.loads(lista.read_text()), inainte)
            # O copie sărită (sesiunea ei încă rulează sau .git nu se poate scrie) își păstrează motivul vechi.
            with patch.object(self.d, "motiv_copie", return_value=None):
                self.d.curata_copii()
            self.assertEqual(json.loads(lista.read_text()), inainte)
            self.assertTrue(copie.exists())
            self.assertIn("`2-proba`", "\n".join(self.d.de_decis()))

    def test_68_curatarea_copiilor_compara_cu_main(self):
        """Defectul 8: folderul principal pe altă ramură (care are munca copiei) ștergea copia nedusă pe main."""
        with patch.dict(os.environ):
            copie = self.depozit_cu_copie("2")
            self.git("checkout", "-q", "-b", "alta")
            self.git("merge", "-q", "--ff-only", "worktree-sarcina-2")
            ramase = self.d.curata_copii()
            self.assertEqual(sorted(ramase), ["2"])
            self.assertIn("nu e în `main`", ramase["2"]["motiv"])
            self.assertTrue(copie.exists())
            self.assertIn("worktree-sarcina-2", self.ramuri())
            # Adusă pe main: se curăță, chiar dacă folderul principal stă pe altă ramură.
            self.git("checkout", "-q", "main")
            self.git("merge", "-q", "--ff-only", "worktree-sarcina-2")
            self.git("checkout", "-q", "alta")
            self.assertEqual(self.d.curata_copii(), {})
            self.assertFalse(copie.exists())

    def test_68_tyto_deschis_si_antetul_gresit_apar_la_de_decis(self):
        """Defectul 9: sarcinile oprite de Tyto deschis și fișierele din Coada/ cu antet greșit nu apăreau."""
        self.sarcina("1", "claude", extra="Scrie în Sistem: da\n")
        (self.d.coada / "2-verificare.md").write_text("Tip: verificare\nLucrător: claude\nEfort: high\nProfil: p\n\n# Probă\n")
        self.d.salveaza("2", {"faza": "produs", "pachet": str(self.dosar), "lucrator": "claude", "efort": "high"})
        self.sarcina("3", "claude")                              # pornește și cu Tyto deschis
        self.sarcina("10", "claude", dupa="3", extra="Scrie în Sistem: da\n")   # o ține întâi 3, nu Tyto
        (self.d.coada / "5-rau.md").write_text("Scrie în Sistem: poate\n\n# Sarcina 5: antet greșit\n")
        self.sarcina("6", "claude", dupa="5")                    # blocată de 5: nu apare separat
        self.sarcina("7", "claude", dupa="99")                   # 99 nu există
        self.sarcina("8", "claude", dupa="9")
        self.sarcina("9", "claude", dupa="8")                    # dependență circulară
        (self.d.stari / "automat").touch()
        with patch("dirijor.tyto_deschis", return_value=True):
            self.d._tablou = {}
            decis = "\n".join(self.d.de_decis())
        perechi = [(x["fel"], x["sarcina"]) for x in self.d._tablou["de_decis"]]
        self.assertEqual(perechi, [("antet", "5"), ("antet", "7"), ("antet", "8"), ("antet", "9"),
                                   ("tyto_scrie", "1"), ("tyto_scrie", "2")])
        self.assertIn("Închide Tyto, Tyto nou și Cognito", decis)
        self.assertIn("Scrie în Sistem trebuie să fie da sau nu", decis)
        self.assertIn("sarcina 99, care nu există", decis)
        self.assertIn("circulară", decis)
        # Cu Tyto închis, scrierile pornesc: nu mai e nimic de închis.
        with patch("dirijor.tyto_deschis", return_value=False):
            self.d._tablou = {}
            self.d.de_decis()
        self.assertEqual([x["fel"] for x in self.d._tablou["de_decis"]], ["antet"] * 4)


PRODUCATOR = r"""
import json, os, sys
from pathlib import Path

def emit(**event):
    print(json.dumps(event), flush=True)

mod = os.environ["COGNITO_PROBA"]
worker = Path(sys.argv[0]).name
args = sys.argv[1:]
if worker == "codex":
    assert args[args.index("--sandbox") + 1] == "read-only"
    schema = json.loads(Path(args[args.index("--output-schema") + 1]).read_text())
    prompt, sesiune = sys.stdin.read(), None
    imagini = [args[i + 1] for i, x in enumerate(args) if x == "-i"]
else:
    intrare = json.loads(sys.stdin.read())
if worker == "agy":
    assert args[0] == "-p=" and args[args.index("--mode") + 1] == "plan"
    assert args[args.index("--model") + 1] == "gemini-4-neon-high"
    assert "write_file(**)" in args[args.index("--settings") + 1]
    schema = json.loads(Path(args[args.index("--json-schema") + 1]).read_text())
    prompt, imagini = intrare["message"]["content"], []
    sesiune = args[args.index("--conversation") + 1] if "--conversation" in args else None
elif worker == "claude":
    assert args[args.index("--tools") + 1] == ""
    schema = json.loads(args[args.index("--json-schema") + 1])
    blocuri = intrare["message"]["content"]
    prompt, imagini = blocuri[0]["text"], [b for b in blocuri if b["type"] == "image"]
    sesiune = args[args.index("--resume") + 1] if "--resume" in args else None
apeluri = Path("apeluri")
with apeluri.open("a") as f:
    f.write(json.dumps({"args": args, "sesiune": sesiune, "imagini": len(imagini)}) + "\n")
n = len(apeluri.read_text().splitlines())
Path(f"prompt-{n}.txt").write_text(prompt)
cerute = schema["required"] if worker != "codex" else [
    k for k, v in schema["properties"].items() if "anyOf" not in v]
sectiuni = [{"id": "src:c1", "sursa": "src", "titlu": "Capitolul 1", "pagina_de": 1, "pagina_la": 2},
            {"id": "src:c1:s1", "sursa": "src", "parinte": "src:c1", "titlu": "1. Prima", "pagina_de": 1,
             "pagina_la": 1}]
lot = {"surse": "Sursa, p. 1", "elemente": [{"element": "genă", "tip": "termen", "sens": "Unitate.",
                                             "sursa": "Sursa, p. 1"}]}
var = [{"text": f"V{i}", "corecta": i == 1, "justificare": "J", "pagina": 1} for i in range(1, 6)]
grile = [{"id": "g1", "rang": "C", "cerinte": ["src:c1:1"], "enunt": "E?", "pas_decisiv": "slab",
          "variante": var, "generat_de": "altcineva"}]
cerinte = [{"id": "src:c1:1", "sectiune": "src:c1:s1", "pagina": 1, "text": "T", "tip": "aplicare"}]
date = {"itemi": [{"id": "d1", "modul": "1", "tip": "valoare", "intrebare": "Î?", "raspuns": "R",
                   "variante": ["a", "b", "c"], "leg": "t:gena", "context": "C", "sursa": "Sursa, p. 1"}]}
if "elimina" in schema["properties"]:
    assert sesiune and "## Pachetul" not in prompt and "EROARE" not in prompt
    assert "Grila g1: pas_decisiv slab." in prompt and "Avertisment de redactare" in prompt
    assert "- elementul 1 („genă”): tip greșit" in prompt
    doc = {"grile": [{**grile[0], "pas_decisiv": "corectat"}]}
elif sesiune:
    assert prompt.startswith("Răspunsul anterior") and "## Pachetul" not in prompt
    doc = {"materie": "Genetică", "sectiuni": sectiuni, "lot": lot, "cerinte": cerinte, "grile": grile, "date": date}
elif "materie" in cerute:
    assert "## Pachetul" in prompt and "TEXTUL PACHETULUI" in prompt
    assert "## Instrucțiunea pachetului" in prompt and "Notă: păstrează ce scrie cartea." in prompt
    assert "pagini/p-001.png" in prompt
    doc = {"materie": "Genetică", "sectiuni": sectiuni, "lot": lot}
    if "grile" in cerute:
        doc.update(cerinte=cerinte, grile=grile, date=date)
elif "grile" in cerute:
    assert '"src:c1:s1"' in prompt and "partea 2 din 3" in prompt
    doc = {"cerinte": cerinte, "grile": grile}
else:
    assert '"g1"' in prompt and "partea 3 din 3" in prompt
    doc = {"date": date}
text = json.dumps(doc)
if mod == "sqlite":
    if "lot" in doc:
        doc["lot"]["elemente"] = []
    if "date" in doc:
        doc["date"]["itemi"] = []
    text = json.dumps(doc)
if mod == "json_rau" and n == 1:
    text, doc = "nu e JSON", None
uz = {"input_tokens": 100, "cache_read_tokens": 50, "output_tokens": 20, "thinking_tokens": 5}
if worker == "agy":
    emit(event="step_update", step_update={"step_index": 1, "state": "DONE", "usage": uz})
    emit(event="result", result={"conversation_id": f"sesiune-{n}", "status": "SUCCESS", "response": text,
                                 "structured_output": doc, "usage": uz})
elif worker == "codex":
    emit(type="thread.started", thread_id=f"sesiune-{n}")
    emit(type="item.completed", item={"type": "agent_message", "text": text})
    emit(type="turn.completed", usage={"input_tokens": 100, "output_tokens": 20})
else:
    emit(type="assistant", session_id=f"sesiune-{n}", message={"id": f"m{n}", "usage": {"input_tokens": 100,
                                                                                         "output_tokens": 20}})
    emit(type="result", subtype="success", is_error=False, session_id=f"sesiune-{n}", result=text,
         structured_output=doc, usage={"input_tokens": 100, "output_tokens": 20})
"""

PREGATESTE = r"""
import sqlite3
import sys
from pathlib import Path
a = sys.argv[1:]
assert a[a.index("--sursa") + 1] == "src" and a[a.index("--capitol") + 1] == "1-2"
dosar = Path(a[a.index("--dosar") + 1])
pachet = dosar / "Lucru/src-p1-2"
if pachet.exists():
    sys.exit(f"EROARE: Pachetul există deja în {pachet}.")
(pachet / "pagini").mkdir(parents=True)
(pachet / "pagini/p-001.png").write_bytes(b"\x89PNG proba")
(pachet / "pachet.md").write_text("# TEXTUL PACHETULUI\n\n- [p. 1 (PDF 3)](pagini/p-001.png)\n")
(pachet / "instructiune.md").write_text("1. Citește pachet.md.\n")
print("Lucru/src-p1-2 · ~10 tokeni text (caractere / 4) · 1 imagini")
"""

IMPORTA = r"""
import json, os, sys
from pathlib import Path
a = sys.argv[1:]
d = json.loads(Path(a[-1]).read_text())
assert all(g["generat_de"] == os.environ["PRODUCATOR_ASTEPTAT"] for g in d["grile"])
assert d["profil"] == {"id": "src-c1-profil", "nume": "Capitolul 1",
                       "continut": [{"sursa": "src", "sectiune": "src:c1"}]}, d["profil"]
mod = os.environ["COGNITO_PROBA"]
rau = mod == "proba_mereu_rea" or (mod == "proba_rea" and d["grile"][0]["pas_decisiv"] != "corectat")
if "--proba" in a:
    with open(os.environ["PROBE"], "a") as f:
        f.write("proba\n")
    print("Avertisment de redactare: grila g1: variantele corecte sunt lungi")
    if rau:
        print("EROARE: elementul 1 („genă”): tip greșit")
        print("EROARE: Grila g1: pas_decisiv slab.", file=sys.stderr)
        sys.exit(1)
    print("Probă reușită. Nu am scris în dosar. Grile 1.")
else:
    with open(os.environ["PROBE"], "a") as f:
        f.write("aplicat\n")
    print("Import aplicat. Grile 1.")
"""


class ProbeRTK(unittest.TestCase):
    """Sarcina 62: evidența RTK a sesiunilor claude, cu lucrătorii simulați din ProbeDirijor."""
    setUp = ProbeDirijor.setUp
    executabil = ProbeDirijor.executabil
    apeluri = ProbeDirijor.apeluri
    sarcina = ProbeDirijor.sarcina
    apeluri = ProbeDirijor.apeluri
    consum = ProbeDirijor.consum
    randuri_consum = ProbeDirijor.randuri_consum

    def test_rtk_evidenta_in_lucru_si_ocolirile_in_consum(self):
        """Sarcina 62: sesiunea claude primește RTK_DB_PATH în Lucru/rtk/ (și voie de scriere acolo);
        ocolirile `rtk bypass` / `rtk proxy` din comenzile agentului ajung în Consum.tsv."""
        lucru = self.dosar / "lucru_rtk.py"
        lucru.write_text(
            "Path('rtk_db').write_text(os.environ.get('RTK_DB_PATH', 'lipsa'))\n"
            "if worker == 'claude':\n"
            "    emit(type='assistant', session_id='s', message={'id': 'm0', 'content': [\n"
            "        {'type': 'tool_use', 'name': 'Bash', 'input': {'command': 'rtk bypass grep -n x a && rtk proxy ls'}},\n"
            "        {'type': 'tool_use', 'name': 'Bash', 'input': {'command': 'git status'}},\n"
            "        {'type': 'text', 'text': 'rtk bypass nu se numără în text'}]})\n"
            "    emit(type='assistant', session_id='s', message={'id': 'm1', 'content': [\n"
            "        {'type': 'tool_use', 'name': 'Bash', 'input': {'command': 'rtk  bypass  cat f'}}]})\n")
        with patch.dict(os.environ, {"COGNITO_PROBA_LUCRU": str(lucru)}):
            # Sarcina 69: proba rulată dintr-o sesiune claude moștenește RTK_DB_PATH; codex nu trebuie să-l vadă.
            os.environ.pop("RTK_DB_PATH", None)
            self.sarcina("1", "claude")
            self.assertEqual(self.d.ruleaza("1"), 0)
            self.assertEqual(self.d.ruleaza("1"), 0)
            baza = (self.dosar / dirijor.RTK_BAZA).resolve()
            self.assertEqual((self.dosar / "rtk_db").read_text(), str(baza))
            self.assertTrue(baza.parent.is_dir())
            claude = self.apeluri()[0]
            setari = json.loads(claude[claude.index("--settings") + 1])
            self.assertIn(str(baza.parent), setari["sandbox"]["filesystem"]["allowWrite"])
            # Evidența RTK nu face din sarcină una „cu scrieri”.
            self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
            self.assertEqual(self.randuri_consum()[-1]["ocoliri_rtk"], "3")
            # codex nu primește baza RTK, iar coloana rămâne necunoscută.
            self.sarcina("2", "codex")
            self.assertEqual(self.d.ruleaza("2"), 0)
            self.assertEqual((self.dosar / "rtk_db").read_text(), "lipsa")
            self.assertEqual(self.randuri_consum()[-1]["ocoliri_rtk"], "?")

    def test_ocolirile_rtk_numarate_din_log(self):
        log = self.dosar / "proba.log"
        evenimente = [
            {"type": "system", "subtype": "init", "session_id": "s"},
            {"type": "assistant", "session_id": "s", "message": {"id": "a", "content": [
                {"type": "tool_use", "name": "Bash", "input": {"command": "rtk bypass grep x"}}]}},
            {"type": "assistant", "session_id": "s", "message": {"id": "b", "content": [
                {"type": "tool_use", "name": "Bash", "input": {"command": "rtk proxy git log; rtk bypass ls"}},
                {"type": "tool_use", "name": "Read", "input": {"file_path": "rtk bypass"}}]}},
            {"type": "user", "session_id": "s", "message": {"content": [
                {"type": "tool_result", "content": "rtk bypass în ieșire nu contează"}]}},
            {"type": "result", "subtype": "success", "result": "gata", "session_id": "s",
             "usage": {"input_tokens": 1, "output_tokens": 1}}]
        log.write_text("\n".join(json.dumps(e) for e in evenimente) + "\n")
        self.assertEqual(dirijor.citeste_log(log, "claude")["ocoliri_rtk"], 3)
        self.assertIsNone(dirijor.citeste_log(log, "codex")["ocoliri_rtk"])

    def test_randul_rtk_in_tablou_si_stare(self):
        baza = self.dosar / dirijor.RTK_BAZA
        with patch.object(dirijor.shutil, "which", return_value="/usr/bin/rtk"):
            # Fără bază: rândul lipsește.
            randuri = "\n".join(self.d.tablou_agenti())
            self.assertNotIn("RTK", randuri)
            # Baza goală: tot lipsește.
            baza.parent.mkdir(parents=True)
            con = sqlite3.connect(baza)
            con.execute("PRAGMA journal_mode=WAL")          # ca baza reală a lui RTK
            con.execute("CREATE TABLE commands (id INTEGER PRIMARY KEY, timestamp TEXT, original_cmd TEXT, "
                        "rtk_cmd TEXT, input_tokens INTEGER, output_tokens INTEGER, saved_tokens INTEGER, "
                        "savings_pct REAL)")
            con.commit()
            self.d._tablou = {}
            self.assertNotIn("RTK", "\n".join(self.d.tablou_agenti()))
            self.assertNotIn("rtk", self.d._tablou)
            con.executemany("INSERT INTO commands (timestamp, original_cmd, rtk_cmd, input_tokens, output_tokens, "
                            "saved_tokens, savings_pct) VALUES ('t', 'git status', 'rtk git status', ?, ?, ?, 0)",
                            [(30000, 6000, 24000), (10000, 6000, 4000)])
            con.commit()
            con.close()
            self.d._tablou = {}
            randuri = "\n".join(self.d.tablou_agenti())
            self.assertIn("RTK în coadă: 2 comenzi, 40 k tokeni la intrare, 28 k scutiți (70%).", randuri)
            self.assertEqual(self.d._tablou["rtk"], {"comenzi": 2, "intrare": 40000, "scutiti": 28000})
        # Fără `rtk` instalat: rândul nu apare, chiar cu baza plină.
        with patch.object(dirijor.shutil, "which", return_value=None):
            self.d._tablou = {}
            self.assertNotIn("RTK", "\n".join(self.d.tablou_agenti()))
            self.assertNotIn("rtk", self.d._tablou)


class ProbeProductie(unittest.TestCase):
    executabil = ProbeDirijor.executabil
    sarcina = ProbeDirijor.sarcina
    consum = ProbeDirijor.consum
    randuri_consum = ProbeDirijor.randuri_consum

    def setUp(self):
        ProbeDirijor.setUp(self)
        for worker in ("claude", "agy"):
            self.executabil(self.dosar / "bin" / worker, PRODUCATOR)
        sistem = self.dosar / "Sistem"
        sistem.mkdir()
        (sistem / "pregateste.py").write_text(PREGATESTE)
        (sistem / "importa.py").write_text(IMPORTA)
        self.probe = self.dosar / "probe.txt"
        env = patch.dict(os.environ, {"PROBE": str(self.probe), "PRODUCATOR_ASTEPTAT": "Gemini"})
        env.start()
        self.addCleanup(env.stop)

    def productie(self, worker="agy", parti="Părți: una\n"):
        os.environ["PRODUCATOR_ASTEPTAT"] = {"agy": "Gemini", "claude": "Claude", "codex": "GPT (Codex)"}[worker]
        (self.d.coada / "1-productie.md").write_text(
            f"Tip: productie\nLucrător: {worker}\nEfort: high\nDosar: {self.dosar}\nSursa: src\nPagini: 1-2\n"
            f"Profil: src-c1-profil\n{parti}\n# Producția capitolului 1\n\nNotă: păstrează ce scrie cartea.\n")
        return self.dosar / "Lucru/src-p1-2"

    def apeluri_pachet(self, pachet):
        return [json.loads(x) for x in (pachet / "apeluri").read_text().splitlines()]

    def test_un_apel_proba_si_aplicare(self):
        pachet = self.productie()
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
        self.assertEqual(len(self.apeluri_pachet(pachet)), 1)
        self.assertEqual(self.probe.read_text(), "proba\naplicat\n")
        capitol = json.loads((pachet / "capitol.json").read_text())
        self.assertEqual(capitol["grile"][0]["generat_de"], "Gemini")
        rezultat = (self.d.marcaj("1").parent / "rezultat.md").read_text()
        self.assertIn("Import aplicat. Grile 1.", rezultat)
        self.assertIn("Avertismente de redactare (1)", rezultat)
        self.assertIn("apeluri la model 1; tokeni 170: intrare nouă 100, cache 50, ieșire 15, raționament 5", rezultat)
        self.assertEqual([r["rezultat"] for r in self.randuri_consum()], ["produs"])
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(self.probe.read_text(), "proba\naplicat\n")
        # Rândul pentru Andrei, compus de dirijor din cifre (sarcina 46).
        self.assertEqual(self.d.citeste_stare("1")["pentru_andrei"],
                         "A intrat în bancă o grilă nouă, încă neverificată; urmează verificarea ei. Nu ai nimic de făcut.")

    def test_302_codex_produce_cu_scanuri_si_claude_verifica(self):
        self.executabil(self.dosar / "bin/codex", PRODUCATOR)
        pachet = self.productie("codex")
        self.assertEqual(0, self.d.ruleaza("1"))
        self.assertEqual(1, self.apeluri_pachet(pachet)[0]["imagini"])
        self.assertEqual("proba\naplicat\n", self.probe.read_text())
        self.assertEqual("GPT (Codex)", json.loads((pachet / "capitol.json").read_text())["grile"][0]["generat_de"])
        self.executabil(self.dosar / "bin/claude", LUCRATOR)
        control = ProbeDirijor.pachet_verificare(self, "succes", worker="claude", nr="2", id_="g1",
                                                antet="Depinde de: 1\nVerifică: 1\nDate: sqlite\n")
        verificare = self.d.sarcina("2")
        self.assertEqual("codex", self.d.producator(verificare))
        self.assertEqual("agy", self.d.verificator_liber(verificare))
        with patch("dirijor.tyto_deschis", return_value=True):
            self.assertEqual(0, self.d.ruleaza("2"))
        (argv, lot), = ProbeDirijor.aplicari(self, control)
        self.assertIn("--de=Claude Opus", argv)
        self.assertIn("g1", lot)
        self.assertEqual("publicat", self.d.citeste_stare("2")["faza"])

    @unittest.skipUnless((SISTEM / "registru.py").is_file(), FARA_SISTEM)
    def test_302_productia_sqlite_aplica_fara_sa_rescrie_json(self):
        sistem = self.dosar / "Sistem"
        registru = Path(shutil.copy(SISTEM / "registru.py", sistem))
        baza_cli = (sys.executable, "-B", str(registru), "--dosar", str(self.dosar))
        subprocess.run([*baza_cli, "init"], check=True, capture_output=True)
        sursa = sistem / "sursa-proba.json"
        sursa.write_text(json.dumps({
            "surse": [{"id": "src", "fisier": "src.pdf", "autor": "Autor", "titlu": "Manual", "fel": "facultate"}],
            "sectiuni": [{"id": "src:c1", "sursa": "src", "titlu": "Capitolul 1",
                          "pagina_de": 1, "pagina_la": 2}]}))
        subprocess.run([*baza_cli, "importa", str(sursa)], check=True, capture_output=True)
        jsonuri = [sistem / n for n in ("registru_apis.json", "date.json", "lexic.json")]
        for cale in jsonuri:
            cale.write_text("{}\n")
        inainte = [(cale.read_bytes(), cale.stat().st_mtime_ns) for cale in jsonuri]
        self.productie("claude")
        f = self.d.coada / "1-productie.md"
        f.write_text("Date: sqlite\n" + f.read_text())
        with patch.dict(os.environ, {"COGNITO_PROBA": "sqlite"}), patch("dirijor.tyto_deschis", return_value=True):
            self.assertEqual(0, self.d.ruleaza("1"))
        self.assertEqual("publicat", self.d.citeste_stare("1")["faza"])
        self.assertEqual("proba\n", self.probe.read_text())
        item = subprocess.run([*baza_cli, "item", "arata", "g1"], check=True, capture_output=True, text=True)
        self.assertEqual("Claude", json.loads(item.stdout)["generat_de"])
        self.assertEqual(inainte, [(cale.read_bytes(), cale.stat().st_mtime_ns) for cale in jsonuri])

    def test_trei_parti_cu_claude_si_scanuri_atasate(self):
        pachet = self.productie("claude", "Părți: feluri\n")
        self.assertEqual(self.d.ruleaza("1"), 0)
        apeluri = self.apeluri_pachet(pachet)
        self.assertEqual([a["imagini"] for a in apeluri], [1, 1, 1])
        self.assertEqual([r["rezultat"] for r in self.randuri_consum()], ["parte_gata", "parte_gata", "produs"])
        capitol = json.loads((pachet / "capitol.json").read_text())
        self.assertEqual(set(capitol), {"materie", "sectiuni", "lot", "cerinte", "grile", "date", "profil"})
        self.assertEqual(capitol["grile"][0]["generat_de"], "Claude")

    def test_eroarea_probei_retrimisa_doar_cu_lista(self):
        os.environ["COGNITO_PROBA"] = "proba_rea"
        pachet = self.productie()
        self.assertEqual(self.d.ruleaza("1"), 0)
        apeluri = self.apeluri_pachet(pachet)
        self.assertEqual([a["sesiune"] for a in apeluri], [None, "sesiune-1"])
        self.assertLess(len((pachet / "prompt-2.txt").read_text()), 1200)
        self.assertEqual(json.loads((pachet / "capitol.json").read_text())["grile"][0]["pas_decisiv"], "corectat")
        self.assertEqual(self.probe.read_text(), "proba\nproba\naplicat\n")
        self.assertEqual([r["rezultat"] for r in self.randuri_consum()], ["reluare_productie", "produs"])

    def test_proba_refuzata_de_trei_ori_nu_aplica(self):
        os.environ["COGNITO_PROBA"] = "proba_mereu_rea"
        pachet = self.productie()
        self.assertEqual(self.d.ruleaza("1"), 1)
        stare = self.d.citeste_stare("1")
        self.assertEqual(stare["faza"], "neconfirmat")
        self.assertTrue(stare["fara_scrieri"])
        self.assertIn("după 2 corecturi", stare["motiv"])
        self.assertEqual(len(self.apeluri_pachet(pachet)), 3)
        self.assertNotIn("aplicat", self.probe.read_text())
        # Reluarea pornește din nou, cu același pachet.
        os.environ["COGNITO_PROBA"] = "succes"
        with patch.object(self.d, "adauga"):
            self.d.reia("1")
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(len(self.apeluri_pachet(pachet)), 4)
        self.assertTrue(self.probe.read_text().endswith("aplicat\n"))

    def test_json_nevalid_retrimis_o_data(self):
        os.environ["COGNITO_PROBA"] = "json_rau"
        pachet = self.productie()
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(len(self.apeluri_pachet(pachet)), 2)
        self.assertIn("nu este JSON valid", (pachet / "prompt-2.txt").read_text())

    def test_tyto_deschis_amana_aplicarea_fara_apel_nou(self):
        pachet = self.productie()
        with patch.object(self.d, "aplica_productia", wraps=self.d.aplica_productia) as aplica, \
                patch("dirijor.tyto_deschis", side_effect=[True]):
            self.assertEqual(self.d.ruleaza("1"), 75)
            aplica.assert_not_called()
        self.assertEqual(self.d.citeste_stare("1")["faza"], "produs")
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(len(self.apeluri_pachet(pachet)), 1)
        self.assertEqual(self.probe.read_text(), "proba\naplicat\n")

    def test_aplicarea_intrerupta_nu_se_publica(self):
        # Sarcina 67 (defectul 2), la producție: aplicarea întreruptă ajunge la „De decis”, nu la „publicat”.
        self.productie()
        with patch.object(self.d, "aplica_productia", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.d.ruleaza("1")
        self.assertEqual(self.d.citeste_stare("1")["faza"], "produs")
        self.assertEqual(self.d.ruleaza("1"), 1)
        stare = self.d.citeste_stare("1")
        self.assertEqual((stare["faza"], stare["fara_scrieri"]), ("neconfirmat", False))
        self.assertIn("importa.py --recupereaza", stare["motiv"])
        self.assertIn("`1-productie` e oprită și poate avea scrieri", "\n".join(self.d.de_decis()))
        with patch.object(self.d, "adauga"):
            self.d.reia("1", forteaza=True)
        self.assertEqual(self.d.ruleaza("1"), 0)
        stare = self.d.citeste_stare("1")
        self.assertEqual(stare["faza"], "publicat")
        self.assertNotIn("aplicat", self.probe.read_text())                # fără o nouă aplicare
        self.assertEqual(stare["pentru_andrei"], "Capitolul nou n-a putut fi confirmat în bancă și trebuie controlat.")

    def test_antetul_productiei(self):
        f = self.d.coada / "1-productie.md"
        for antet in ("Lucrător: codex\nEfort: minimal\nSursa: src\nPagini: 1-2\nProfil: p\n",
                      "Lucrător: agy\nPagini: 1-2\nProfil: p\n",
                      "Lucrător: agy\nSursa: src\nPagini: 1-2\nProfil: p\nPărți: toate\n"):
            f.write_text("Tip: productie\n" + antet + "\n# Probă\n")
            with self.assertRaises(ValueError):
                self.d.sarcina("1")
        f.write_text("Tip: productie\nLucrător: agy\nSursa: src\nPagini: 1-2\nProfil: p\n\n# Probă\n")
        self.assertEqual(self.d.sarcina("1").impartire, "feluri")

    def test_consumul_agy_reluat_e_suma_pasilor(self):
        from dirijor import citeste_log
        log = self.dosar / "reluat.log"
        uz = lambda i, c, o, r: {"input_tokens": i, "cache_read_tokens": c, "output_tokens": o, "thinking_tokens": r}
        log.write_text("\n".join(json.dumps(e) for e in (
            {"event": "step_update", "step_update": {"step_index": 21, "state": "DONE", "usage": uz(6, 150, 10, 4)}},
            {"event": "result", "result": {"conversation_id": "c", "status": "SUCCESS", "response": "{}",
                                           "usage": uz(300, 200, 20, 8)}})) + "\n")
        citit = citeste_log(log, "agy")
        self.assertEqual((citit["intrare_fara_cache"], citit["cache"], citit["iesire"], citit["rationament"]),
                         (6, 150, 6, 4))

    def test_aplica_corectie(self):
        doc = {"materie": "M", "sectiuni": [{"id": "s"}], "grile": [{"id": "a", "x": 1}, {"id": "b"}],
               "lot": {"surse": "S", "elemente": [{"element": "e1", "sens": "vechi"}, {"element": "e2"}]},
               "date": {"itemi": [{"id": "d1"}, {"id": "d2"}]}}
        cor = {"grile": [{"id": "a", "x": 2}, {"id": "c"}], "elimina": ["b", "e2", "d2"],
               "lot": {"elemente": [{"element": "e1", "sens": "nou"}]}}
        rez = aplica_corectie(doc, cor)
        self.assertEqual(rez["grile"], [{"id": "a", "x": 2}, {"id": "c"}])
        self.assertEqual(rez["lot"], {"surse": "S", "elemente": [{"element": "e1", "sens": "nou"}]})
        self.assertEqual(rez["date"]["itemi"], [{"id": "d1"}])
        self.assertEqual(rez["sectiuni"], [{"id": "s"}])
        self.assertNotIn("surse", rez)


CLI_FALS = """import json, sys
with open(sys.argv[1], "a") as f:
    f.write(json.dumps(sys.argv[2:]) + "\\n")
print("făcut: " + " ".join(sys.argv[2:]))
"""


class ProbePanou(unittest.TestCase):
    """Sarcina 47: panoul de control (datele din tablou.json, acțiunile fixe, codul de acces), cotele, anunțul."""

    def setUp(self):
        import dirijor
        self.m = dirijor
        self.dosar = Path(tempfile.mkdtemp(prefix="cognito-panou-", dir="/tmp"))
        self.addCleanup(shutil.rmtree, self.dosar, True)
        self.d = Dirijor(self.dosar)
        (self.d.coada / "ciorne").mkdir(parents=True)
        self.d.stari.mkdir()
        cli = self.dosar / "cli_fals.py"
        cli.write_text(CLI_FALS, encoding="utf-8")
        self.comenzi = self.dosar / "comenzi"
        self.d.cli = [sys.executable, str(cli), str(self.comenzi)]
        self.tablou = {
            "actualizat": "2026-12-11T21:00:00+02:00", "pauza": False,
            "de_decis": [{"fel": "oprita", "sarcina": "7", "titlu": "Oprită", "text": "`7-x` e oprită"},
                         {"fel": "reia", "sarcina": "8", "titlu": "Fără scrieri", "text": "`8-x` a eșuat"},
                         {"fel": "inchide_tyto", "sarcina": "9", "titlu": "Instalare", "text": "Închide Tyto"}],
            "agenti": [{"agent": "claude", "nume": "Claude", "acum": {"stare": "liber"},
                        "cote": {"sesiune": {"ramas": 63.0, "reset": 1797016800}, "saptamana": None,
                                 "sursa": "CodexBar", "citita": 1797016000, "lipsa": None}}],
            "coada": {"stare": "Running", "automat": True, "joburi": []},
            "spatiu_stari": {"octeti": 1048576, "ultima": None, "text": "Coada/stare ocupă 1.0 MiB."},
            "ultimele_lucrari": [{"sarcina": "6", "pentru_andrei": "Gata, nimic de făcut."}],
        }
        (self.d.stari / "tablou.json").write_text(json.dumps(self.tablou, ensure_ascii=False), encoding="utf-8")
        # Sarcina 69: acțiunile se judecă pe starea de acum a sarcinilor, nu pe tablou.json.
        self.d.salveaza("7", {"faza": "neconfirmat", "motiv": "oprită la jumătate"})
        self.d.salveaza("8", {"faza": "neconfirmat", "motiv": "x", "fara_scrieri": True})
        self.d.salveaza("9", {"faza": "produs", "construire": {"asteapta": 1797016000}})
        (self.d.coada / "ciorne/12-o-ciorna.md").write_text(
            f"Lucrător: codex\nEfort: high\nDosar: {self.dosar}\n\n# Sarcina 12: O ciornă\n", encoding="utf-8")
        self.panou = self.m.Panou(self.d, "cod-secret", 0)
        reimprospatare = patch.object(self.m.Panou, "reimprospateaza")
        reimprospatare.start()
        self.addCleanup(reimprospatare.stop)
        # Fără port (sandboxul poate refuza ascultarea): cererile trec prin aceeași clasă de server, pe socketpair.
        self.panou.port = 8747
        self.server = self.m.ServerPanou(("127.0.0.1", 8747), self.panou, leaga=False)
        self.addCleanup(self.server.server_close)

    def cere(self, metoda, cale, corp=None, antete=None):
        import http.client
        import socket
        import threading
        client, server = socket.socketpair()
        fir = threading.Thread(target=self.server.finish_request, args=(server, ("127.0.0.1", 50000)))
        fir.start()
        corp = b"" if corp is None else json.dumps(corp).encode()
        antete = {"Host": f"127.0.0.1:{self.panou.port}", "Content-Type": "application/json",
                  "Content-Length": str(len(corp)), **(antete or {})}
        client.sendall(f"{metoda} {cale} HTTP/1.1\r\n".encode() + "".join(
            f"{k}: {v}\r\n" for k, v in antete.items()).encode() + b"\r\n" + corp)
        r = http.client.HTTPResponse(client)
        r.begin()
        text = r.read().decode("utf-8")
        fir.join(10)
        server.close()
        client.close()
        return r.status, text

    def actiune(self, corp, cod="cod-secret", **antete):
        if cod is not None:
            antete["X-Cod-Panou"] = cod
        antete.setdefault("Origin", f"http://127.0.0.1:{self.panou.port}")      # ca browserul, la orice POST
        if antete["Origin"] is None:
            del antete["Origin"]
        status, text = self.cere("POST", "/actiune", corp, antete)
        return status, json.loads(text)

    def rulate(self):
        if not self.comenzi.exists():
            return []
        return [json.loads(x) for x in self.comenzi.read_text(encoding="utf-8").splitlines()]

    def test_datele_vin_din_tablou(self):
        status, text = self.cere("GET", "/date")
        self.assertEqual(200, status)
        date = json.loads(text)
        for cheie, valoare in self.tablou.items():
            self.assertEqual(valoare, date[cheie])
        self.assertEqual([{"sarcina": "12", "nume": "12-o-ciorna", "titlu": "O ciornă"}], date["ciorne"])
        status, pagina = self.cere("GET", "/")
        self.assertEqual(200, status)
        self.assertIn('const COD = "cod-secret"', pagina)
        self.assertIn('id="spatiu-stari"', pagina)
        self.assertIn('date.spatiu_stari?.text', pagina)
        self.assertNotIn("__NONCE__", pagina)
        # Altă gazdă (DNS rebinding) nu primește nici pagina, nici datele.
        self.assertEqual(403, self.cere("GET", "/date", antete={"Host": "rau.example:80"})[0])
        self.assertEqual(404, self.cere("GET", "/fonturi/../../dirijor.py")[0])

    def test_fiecare_buton_porneste_doar_comanda_lui(self):
        asteptate = [
            ({"actiune": "porneste"}, ["porneste"]),
            ({"actiune": "opreste"}, ["opreste"]),
            ({"actiune": "ciorna", "sarcina": "12"}, ["ciorna", "12"]),
            ({"actiune": "reia", "sarcina": "8"}, ["reia", "8"]),
            ({"actiune": "reia_forteaza", "sarcina": "7"}, ["reia", "7", "--forteaza"]),
            ({"actiune": "inchide", "sarcina": "7", "motiv": "  am făcut-o\nîn chat; rm -rf /  "},
             ["inchide", "7", "--motiv=am făcut-o în chat; rm -rf /"]),
        ]
        for i, (corp, argumente) in enumerate(asteptate, 1):
            with self.subTest(corp=corp):
                status, raspuns = self.actiune(corp)
                self.assertEqual((200, True), (status, raspuns["ok"]), raspuns)
                self.assertEqual(i, len(self.rulate()))
                self.assertEqual(argumente, self.rulate()[-1])
        refuzate = [
            {"actiune": "sterge"},                                     # acțiune necunoscută
            {"actiune": "porneste; rm -rf /"},
            {"actiune": "reia", "sarcina": "9"},                       # 9 așteaptă Tyto închis, nu o reluare
            {"actiune": "reia", "sarcina": "7"},                       # 7 are scrieri: doar „reia --forteaza”
            {"actiune": "reia_forteaza", "sarcina": "8"},
            {"actiune": "reia", "sarcina": "8 --forteaza"},
            {"actiune": "inchide", "sarcina": "7"},                    # fără motiv
            {"actiune": "inchide", "sarcina": "7", "motiv": "x" * 301},
            {"actiune": "inchide", "sarcina": "5", "motiv": "nu e la decizie"},
            {"actiune": "ciorna", "sarcina": "13"},                    # nu există
            {"actiune": "ciorna", "sarcina": "../12"},
            ["porneste"],
        ]
        for corp in refuzate:
            with self.subTest(corp=corp):
                self.assertEqual(400, self.actiune(corp)[0])
        self.assertEqual(len(asteptate), len(self.rulate()))

    def test_68_butoanele_punctelor_noi(self):
        """Sarcina 68: „Reia”/„Închide” la o eroare de configurare, „Închide” la un fișier care nu pornește;
        nimic altceva. Pagina are textul fiecărui fel nou și arată coada blocată în antet."""
        self.d.salveaza("3", {"faza": "neconfirmat", "motiv": "x", "fara_scrieri": True,
                              "eroare": {"faza": None, "text": "CLI lipsă"}})
        (self.d.coada / "4-stricata.md").write_text("Lucrător: nimeni\n\n# Stricată\n", encoding="utf-8")
        self.tablou["de_decis"] = [{"fel": "eroare", "sarcina": "3", "text": "x"},
                                   {"fel": "antet", "sarcina": "4", "text": "x"},
                                   {"fel": "tyto_scrie", "sarcina": "5", "text": "x"},
                                   {"fel": "coada_blocata", "sarcina": None, "text": "x"}]
        (self.d.stari / "tablou.json").write_text(json.dumps(self.tablou, ensure_ascii=False), encoding="utf-8")
        p = self.panou
        self.assertEqual(p.argumente({"actiune": "reia_forteaza", "sarcina": "3"}), ["reia", "3", "--forteaza"])
        self.assertEqual(p.argumente({"actiune": "inchide", "sarcina": "3", "motiv": "m"}), ["inchide", "3", "--motiv=m"])
        self.assertEqual(p.argumente({"actiune": "inchide", "sarcina": "4", "motiv": "m"}), ["inchide", "4", "--motiv=m"])
        self.assertEqual(p.argumente({"actiune": "porneste"}), ["porneste"])
        for corp in ({"actiune": "reia", "sarcina": "3"}, {"actiune": "reia_forteaza", "sarcina": "4"},
                     {"actiune": "inchide", "sarcina": "5", "motiv": "m"}, {"actiune": "reia", "sarcina": "5"}):
            with self.subTest(corp=corp), self.assertRaises(ValueError):
                p.argumente(corp)
        pagina = self.m.PAGINA_PANOU.read_text(encoding="utf-8")
        for fel in ("coada_blocata", "eroare", "antet", "tyto_scrie"):
            self.assertRegex(pagina, rf"\n  {fel}: d => \(\{{ text: ")
        self.assertIn('["Repornește coada", "porneste", true]', pagina)
        self.assertIn("c.blocata", pagina)

    def test_69_cererile_panoului(self):
        """Sarcina 69 (defectul 11): decizia se judecă pe starea de acum, nu pe un tablou vechi; motivul care
        începe cu „-” ajunge întreg la `inchide`; o acțiune care nu e text e refuzată curat."""
        p = self.panou
        # Tabloul (vechi de până la 30 s) încă arată 8 la „Reia”, dar între timp a fost reluată din Terminal.
        self.d.salveaza("8", {"faza": "in_lucru", "lucrator": "codex"})
        with self.assertRaisesRegex(ValueError, "nu așteaptă această decizie"):
            p.argumente({"actiune": "reia", "sarcina": "8"})
        self.assertEqual(400, self.actiune({"actiune": "inchide", "sarcina": "8", "motiv": "m"})[0])
        # Invers: decizia nouă, încă neajunsă în tablou, e judecată tot pe starea de acum.
        self.d.salveaza("10", {"faza": "neconfirmat", "motiv": "x", "fara_scrieri": True})
        self.assertEqual(["reia", "10"], p.argumente({"actiune": "reia", "sarcina": "10"}))
        # Motivul cu „-” în față nu mai e luat drept opțiune.
        for motiv in ("-x", "--forteaza", "- făcută în chat"):
            with self.subTest(motiv=motiv):
                argumente = p.argumente({"actiune": "inchide", "sarcina": "7", "motiv": motiv})
                a = self.m.parser_cli().parse_args(["--dosar", str(self.dosar), *argumente])
                self.assertEqual(("inchide", ["7"], motiv, False), (a.comanda, a.numere, a.motiv, a.forteaza))
        # „actiune” care nu e text: 400, nu o excepție în firul serverului.
        for actiune in ([], {}, None, 1, ["porneste"]):
            with self.subTest(actiune=actiune):
                with self.assertRaises(ValueError):
                    p.argumente({"actiune": actiune})
                status, raspuns = self.actiune({"actiune": actiune})
                self.assertEqual(400, status)
                self.assertIn("eroare", raspuns)
        self.assertEqual([], self.rulate())

    def test_160_opreste_lucrarea_si_arhiveaza_jurnalul(self):
        p = self.panou
        self.assertEqual(["roteste-jurnalul", "--proba"], p.argumente({"actiune": "roteste_jurnalul"}))
        self.assertEqual(["roteste-jurnalul", "--proba"], p.argumente({"actiune": "roteste_jurnalul", "proba": True}))
        self.assertEqual(["roteste-jurnalul"], p.argumente({"actiune": "roteste_jurnalul", "proba": False}))
        for proba in ("false", 0, None, [], {}):
            with self.subTest(proba=proba), self.assertRaises(ValueError):
                p.argumente({"actiune": "roteste_jurnalul", "proba": proba})
        with self.assertRaisesRegex(ValueError, "nu rulează acum"):
            p.argumente({"actiune": "opreste_lucrarea", "sarcina": "7"})
        for nr in ("../7", "7; rm -rf ~", None, 7, "veghe"):
            with self.subTest(nr=nr), self.assertRaises(ValueError):
                p.argumente({"actiune": "opreste_lucrarea", "sarcina": nr})
        with patch.object(self.d, "pid_lucrare", return_value=4242):
            self.assertEqual(["opreste-lucrarea", "7"], p.argumente({"actiune": "opreste_lucrarea", "sarcina": "7"}))
            # Aceleași paze ca la celelalte acțiuni: codul paginii și originea.
            self.assertEqual(403, self.actiune({"actiune": "opreste_lucrarea", "sarcina": "7"}, cod="gresit")[0])
            self.assertEqual(403, self.actiune({"actiune": "opreste_lucrarea", "sarcina": "7"},
                                               Origin="http://rau.example")[0])
            self.assertEqual([], self.rulate())
            status, r = self.actiune({"actiune": "opreste_lucrarea", "sarcina": "7"})
            self.assertEqual((200, True), (status, r["ok"]), r)
        self.assertEqual(403, self.actiune({"actiune": "roteste_jurnalul", "proba": False}, cod=None)[0])
        self.assertEqual(200, self.actiune({"actiune": "roteste_jurnalul"})[0])
        self.assertEqual([["opreste-lucrarea", "7"], ["roteste-jurnalul", "--proba"]], self.rulate())
        # Comenzile pe care le dă panoul sunt cele pe care le înțelege dirijorul.
        a = self.m.parser_cli().parse_args(["--dosar", str(self.dosar), "opreste-lucrarea", "7"])
        self.assertEqual(("opreste-lucrarea", ["7"]), (a.comanda, a.numere))

    def test_cererea_fara_cod_e_refuzata(self):
        cazuri = [
            dict(cod=None),
            dict(cod=""),
            dict(cod="cod-gresit"),
            dict(Origin="http://rau.example"),                          # altă pagină, chiar cu codul
            dict(Origin=None),                                          # sarcina 69: fără Origin, refuzată
            dict(Origin="null"),
            {"Sec-Fetch-Site": "cross-site"},
            {"Host": "rau.example:8747"},
        ]
        for caz in cazuri:
            with self.subTest(caz=caz):
                status, raspuns = self.actiune({"actiune": "porneste"}, **caz)
                self.assertEqual(403, status)
                self.assertIn("eroare", raspuns)
        # Fără JSON (formularele simple ale altei pagini) nu trece nici cu codul.
        self.assertEqual(415, self.cere("POST", "/actiune", {"actiune": "porneste"},
                                        {"X-Cod-Panou": "cod-secret", "Content-Type": "text/plain",
                                         "Origin": f"http://127.0.0.1:{self.panou.port}"})[0])
        self.assertEqual([], self.rulate())
        self.assertEqual(200, self.actiune({"actiune": "porneste"}, Origin=f"http://127.0.0.1:{self.panou.port}")[0])

    def test_ciorna_trece_in_coada(self):
        with patch.object(self.d, "stare"):
            self.d.ciorna("12")
            self.assertTrue((self.d.coada / "12-o-ciorna.md").is_file())
            self.assertFalse((self.d.coada / "ciorne/12-o-ciorna.md").exists())
            with self.assertRaisesRegex(ValueError, "Nu găsesc ciorna"):
                self.d.ciorna("12")
            (self.d.coada / "ciorne/14-stricata.md").write_text("Lucrător: nimeni\n\n# Stricată\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "a rămas în ciorne"):
                self.d.ciorna("14")
            self.assertTrue((self.d.coada / "ciorne/14-stricata.md").is_file())

    def test_anuntul_pleaca_o_singura_data(self):
        trimise = []
        with patch.object(self.m, "anunta", side_effect=lambda titlu, text: trimise.append(text) or True):
            a = {"fel": "aproba", "sarcina": "7", "pentru_andrei": "**Aprobă** în chat"}
            b = {"fel": "inchide_tyto", "sarcina": "9", "pentru_andrei": "Închide `Tyto`"}
            self.d.anunta_decizii([a])
            self.d.anunta_decizii([a, b])
            self.d.anunta_decizii([a, b])
            self.assertEqual(["Aprobă în chat", "Închide Tyto"], trimise)
            self.d.anunta_decizii([b])
            self.d.anunta_decizii([a, b])                               # a ieșit și a revenit: se anunță din nou
            self.assertEqual(["Aprobă în chat", "Închide Tyto", "Aprobă în chat"], trimise)

    def test_cotele_din_codexbar_si_rezerva(self):
        cb = self.dosar / "codexbar"
        cb.write_text(f"#!{sys.executable}\n" + r"""import json, sys
assert sys.argv[1:] == ["usage", "--format", "json"], sys.argv
print(json.dumps([
  {"provider": "claude", "usage": {"primary": {"usedPercent": 37, "windowMinutes": 300,
      "resetsAt": "2099-12-11T19:20:00Z"}, "secondary": {"usedPercent": 80.5, "windowMinutes": 10080,
      "resetsAt": "2099-12-15T10:00:00Z"}, "tertiary": None, "updatedAt": "2026-12-11T19:00:00Z"}},
  {"provider": "codex", "error": {"message": "Network error", "kind": "provider"}},
  {"provider": "antigravity", "usage": {"primary": None, "secondary": None}, "diagnostic": "offline"}]))
sys.exit(1)
""", encoding="utf-8")
        cb.chmod(0o700)
        rezerva_codex = self.m.cota("jurnalele Codex", sesiune={"ramas": 50.0, "reset": None})
        with patch.dict(os.environ, {"COGNITO_CODEXBAR": str(cb)}), \
                patch.object(self.m, "cota_codex", return_value=rezerva_codex), \
                patch.object(self.m, "cota_agy", return_value=None):
            cote = self.m.cote_agenti(self.d.stari)
        claude = cote["claude"]
        self.assertEqual(("CodexBar", 63.0, 19.5), (claude["sursa"], claude["sesiune"]["ramas"],
                                                    claude["saptamana"]["ramas"]))
        self.assertEqual(datetime.fromisoformat("2099-12-11T19:20:00+00:00").timestamp(), claude["sesiune"]["reset"])
        self.assertRegex(self.m.cota_text(claude), r"^5 h: 63% \(reset .+\) · săpt\.: 20% \(reset .+\)$")
        self.assertIs(rezerva_codex, cote["codex"])                    # CodexBar fără date: sursa veche
        self.assertIn("offline", cote["agy"]["lipsa"])                 # nicio sursă: motivul, pe înțeles
        self.assertIsNone(self.m.cota_text(cote["agy"]))
        self.assertEqual("local", cote["ollama"]["sursa"])
        with patch.dict(os.environ, {"COGNITO_CODEXBAR": ""}), patch.object(self.m, "cota_agy", return_value=None):
            fara = self.m.cote_agenti(self.d.stari)
        self.assertIn("CodexBar nu e instalat", fara["claude"]["lipsa"])


LUCRATOR_COMPARATIE = r"""
import fcntl, json, os, sys
from pathlib import Path

worker, args = Path(sys.argv[0]).name, sys.argv[1:]
intrare = sys.stdin.read()
if worker == "claude":
    schema = json.loads(args[args.index("--json-schema") + 1])
    prompt = json.loads(intrare)["message"]["content"][0]["text"]
    sesiune = args[args.index("--resume") + 1] if "--resume" in args else None
elif worker == "agy":
    schema = json.loads(Path(args[args.index("--json-schema") + 1]).read_text())
    prompt = json.loads(intrare)["message"]["content"]
    sesiune = args[args.index("--conversation") + 1] if "--conversation" in args else None
else:
    schema = json.loads(Path(args[args.index("--output-schema") + 1]).read_text())
    sesiune = args[-2] if "resume" in args else None
    prompt = args[-1] if sesiune else intrare
# Lacătul agentului îl ține dirijorul cât lucrez: altă încercare de a-l lua trebuie să eșueze.
with open(Path(os.environ["COGNITO_LACATE"]) / f"agent-{worker}.lock", "a") as f:
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        ocupat = False
    except BlockingIOError:
        ocupat = True
jurnal = Path(os.environ["COGNITO_JURNAL"])
with jurnal.open("a") as f:
    f.write(json.dumps({"worker": worker, "args": args, "cwd": os.getcwd(), "fisiere": sorted(os.listdir()),
                        "prompt": prompt, "ocupat": ocupat, "sesiune": sesiune}) + "\n")
apeluri = sum(1 for x in jurnal.read_text().splitlines() if json.loads(x)["worker"] == worker)
mod = os.environ.get(f"MOD_{worker}", "")
chei = json.loads(os.environ.get(f"CHEI_{worker}", "{}"))
doc = {k: {"cheia_din_sursa": chei.get(k, "AC")} for k in schema["properties"]}
text = json.dumps(doc)
if mod == "json_rau" and apeluri == 1:
    text, doc = "nu e JSON", None
if mod == "limita":
    print(json.dumps({"type": "thread.started", "thread_id": "s-codex"}))
    print(json.dumps({"type": "turn.failed", "error": {"message": "Usage limit; try again at 23:59"}}))
    sys.exit(1)
if worker == "claude":
    print(json.dumps({"type": "system", "subtype": "init", "session_id": "s-claude",
                      "model": args[args.index("--model") + 1] if "--model" in args else "claude-opus-5-5"}))
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "session_id": "s-claude",
                      "result": text, "structured_output": doc,
                      "usage": {"input_tokens": 100, "cache_read_input_tokens": 50, "output_tokens": 20}}))
elif worker == "agy":
    uz = {"input_tokens": 30, "cache_read_tokens": 20, "output_tokens": 10, "thinking_tokens": 3}
    print(json.dumps({"event": "result", "result": {"conversation_id": "s-agy", "status": "SUCCESS",
                      "response": text, "structured_output": doc, "usage": uz}}))
else:
    print(json.dumps({"type": "thread.started", "thread_id": "s-codex"}))
    print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": text}}))
    print(json.dumps({"type": "turn.completed", "usage": {"input_tokens": 70, "cached_input_tokens": 30,
                      "output_tokens": 15, "reasoning_output_tokens": 5}}))
"""

PACHET_COMPARATIE = r"""import json, sys
from pathlib import Path
with open(sys.argv[0] + ".apeluri", "a") as f:
    f.write(json.dumps(sys.argv[1:]) + "\n")
assert sys.argv[1] == "comparatie", sys.argv
a = sys.argv
dest, ref = Path(a[a.index("--destinatie") + 1]), Path(a[a.index("--referinta") + 1])
dest.mkdir(parents=True)
(dest / "pachet.md").write_text("Grilele g1 și g2.\n\n![Scanul paginii 69](p069.png)\n")
(dest / "p069.png").write_bytes(b"\x89PNG proba")
(dest / "verdicte.json").write_text(json.dumps({i: {"amprenta": "a" + i, "cheia_din_sursa": None, "verdict": None,
                                                    "motiv": None, "pagina": None} for i in ("g1", "g2")}))
ref.write_text(json.dumps({"g1": {"cheie": "AC", "amprenta": "ag1", "generat_de": "Gemini", "verificat_de": "Claude Opus",
                                  "pagini": ["s, p. 69"]},
                           "g2": {"cheie": "AC", "amprenta": "ag2", "generat_de": "Gemini", "verificat_de": "GPT",
                                  "pagini": ["s, p. 70"]}}))
print(dest)
"""


class ProbeComparatie(unittest.TestCase):
    """Sarcina 56: comparația verificatorilor, cu lucrători simulați."""

    def setUp(self):
        self.dosar = Path(tempfile.mkdtemp(prefix="cognito-comparatie-", dir="/tmp"))
        self.addCleanup(shutil.rmtree, self.dosar, True)
        subprocess.run(["git", "init", "-q", str(self.dosar)], check=True)
        self.d = Dirijor(self.dosar)
        self.d.coada.mkdir(parents=True)
        self.d.stari.mkdir()
        binare = self.dosar / "bin"
        binare.mkdir()
        for worker in ("codex", "claude", "agy"):
            (binare / worker).write_text(f"#!{sys.executable}\n" + LUCRATOR_COMPARATIE)
            (binare / worker).chmod(0o700)
        sistem = self.dosar / "Sistem"
        sistem.mkdir()
        (sistem / "pachet_verificare.py").write_text(PACHET_COMPARATIE)
        # Datele: nu trebuie atinse (nici conținutul, nici ora).
        for nume in ("cognito.db", "registru_apis.json", "date.json", "lexic.json"):
            (sistem / nume).write_text(f"date {nume}")
        self.date = {f: (f.read_bytes(), f.stat().st_mtime_ns) for f in sistem.iterdir()}
        self.jurnal = self.dosar / "jurnal.jsonl"
        env = patch.dict(os.environ, {"PATH": f"{binare}:{os.environ['PATH']}", "COGNITO_JURNAL": str(self.jurnal),
                                      "COGNITO_LACATE": str(self.d.stari)})
        env.start()
        self.addCleanup(env.stop)

    def sarcina(self, configuratii="agy/high, claude/medium/sonnet, codex/high", extra=""):
        (self.d.coada / "1-comparatie.md").write_text(
            f"Tip: comparatie\nProfil: proba-profil\nConfigurații: {configuratii}\nDosar: {self.dosar}\n{extra}"
            "\n# Sarcina 1: comparația verificatorilor\n")

    def apeluri(self):
        return [json.loads(x) for x in self.jurnal.read_text().splitlines()] if self.jurnal.exists() else []

    def tabel(self):
        return (self.dosar / "Lucru/comparatii/1-comparatie.md").read_text()

    def test_120_comparatia_schimbata_dupa_pornire_se_reia_fara_scrieri(self):
        # Sarcina 120 (defectul nou 4): comparația nu scrie în date, deci oprirea ei la eroare e „fără scrieri”,
        # iar reluarea pornește de la capăt, fără rezultatele vechilor setări.
        self.sarcina("codex/high, claude/medium/sonnet")
        self.d.salveaza("1", {"faza": "in_lucru", "incercari": [{"durata": 1}],
                              "comparatie": {"setari": ["vechi"], "rezultate": {"agy/high": {}}}})
        with self.assertRaisesRegex(ValueError, "s-au schimbat după pornire"):
            self.d.ruleaza("1", amana=True)
        st = self.d.citeste_stare("1")
        self.assertEqual((st["faza"], st["fara_scrieri"]), ("neconfirmat", True))
        self.d._tablou = {}
        self.d.de_decis()
        eroare = next(d for d in self.d.__dict__.pop("_tablou")["de_decis"] if d["fel"] == "eroare")
        self.assertTrue(eroare["fara_scrieri"])
        with patch.object(self.d, "adauga"):
            self.d.reia("1", forteaza=True)
        with patch.dict(os.environ, {"CHEI_codex": json.dumps({"g2": "AB"})}):
            self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertNotIn("agy/high", self.d.citeste_stare("1")["comparatie"]["rezultate"])

    def test_comparatia_nu_scrie_in_date_sare_agentul_la_limita_si_scoate_tabelul(self):
        self.sarcina()
        self.d.noteaza_limita("agy", time.time() + 3600, "alta")
        with patch.dict(os.environ, {"CHEI_codex": json.dumps({"g2": "AB"})}):
            self.assertEqual(self.d.ruleaza("1"), 0)
        st = self.d.citeste_stare("1")
        self.assertEqual(st["faza"], "publicat")
        # Datele n-au fost atinse; pachetul s-a cerut doar cu `comparatie` (nicio dezvăluire, nicio aplicare).
        self.assertEqual({f: (f.read_bytes(), f.stat().st_mtime_ns) for f in self.date}, self.date)
        self.assertEqual(sorted(x.name for x in (self.dosar / "Sistem").iterdir()),
                         sorted(["pachet_verificare.py", "pachet_verificare.py.apeluri", "cognito.db",
                                 "registru_apis.json", "date.json", "lexic.json"]))
        (cerere,) = [json.loads(x) for x in (self.dosar / "Sistem/pachet_verificare.py.apeluri").read_text().splitlines()]
        self.assertEqual(cerere[0], "comparatie")
        self.assertIn("--profil=proba-profil", cerere)
        # agy era la limită: sărit, fără apel; claude și codex, câte un apel, fiecare în dosarul lui.
        apeluri = self.apeluri()
        self.assertEqual([a["worker"] for a in apeluri], ["claude", "codex"])
        self.assertNotEqual(apeluri[0]["cwd"], apeluri[1]["cwd"])
        for a in apeluri:
            self.assertEqual(a["fisiere"], ["p069.png", "pachet.md"])     # fără verdicte, chei sau rezultate
            self.assertIn("Etapa 1", a["prompt"])
            self.assertNotIn("## Propunerea", a["prompt"])
            self.assertTrue(a["ocupat"], "lacătul agentului trebuie ținut cât lucrează")
            self.assertFalse(Path(a["cwd"]).exists())                     # dosarul temporar s-a șters
        claude = apeluri[0]["args"]
        self.assertEqual(claude[claude.index("--model") + 1], "sonnet")
        self.assertEqual(claude[claude.index("--effort") + 1], "medium")
        self.assertNotIn("-m", apeluri[1]["args"])
        # Tabelul: în Lucru/comparatii/ și în rezultat.
        tabel = self.tabel()
        self.assertEqual(tabel.rstrip(), (self.d.marcaj("1").parent / "rezultat.md").read_text().rstrip())
        self.assertIn("| claude/medium/sonnet | 2/2 | 100 | 50 | 20 | — | 170 | 1 |", tabel)
        self.assertIn("| codex/high | 1/2 | 40 | 30 | 10 | 5 | 85 | 1 |", tabel)
        self.assertIn("| agy/high | — |", tabel)
        self.assertIn("sărită: la limită până la", tabel)
        self.assertIn("## Grilele la care configurațiile diferă (1)", tabel)
        self.assertIn("verificată de Claude Opus (1), GPT (1); grilele au fost produse de Gemini (2)", tabel)
        self.assertIn("| `g2` | s, p. 70 | AC | AC | AB ✗ |", tabel)
        self.assertNotIn("`g1`", tabel)
        chei = json.loads((self.dosar / "Lucru/comparatii/1-comparatie.json").read_text())
        self.assertEqual(chei["configuratii"]["codex/high"]["chei"], {"g1": "AC", "g2": "AB"})
        # Referința stă în dosarul de stare, nu în pachet.
        self.assertTrue((self.d.marcaj("1").parent / "referinta.json").is_file())
        self.assertFalse(any(x.name == "referinta.json" for x in (self.dosar / "Lucru").rglob("*")))
        # Consumul, cu agentul fiecărei încercări.
        randuri = list(csv.DictReader((self.d.echipa / "Consum.tsv").read_text().splitlines(), delimiter="\t"))
        self.assertEqual([(r["lucrator"], r["efort"], r["model"]) for r in randuri],
                         [("claude", "medium", "sonnet"), ("codex", "high", "implicit")])
        self.assertIn("Claude (sonnet), efort mediu, a nimerit 2 din 2", st["pentru_andrei"])
        self.assertIn("Gemini, efort mare n-a putut lucra acum", st["pentru_andrei"])
        self.assertNotIn("comparatie", st["pentru_andrei"])
        self.d.stare()                                                    # Stare.md se scrie și cu comparația

    def test_agentul_ajuns_la_limita_in_timpul_rularii_e_sarit_fara_asteptare(self):
        self.sarcina("codex/high, claude/high")
        with patch.dict(os.environ, {"MOD_codex": "limita"}):
            self.assertEqual(self.d.ruleaza("1"), 0)
        st = self.d.citeste_stare("1")
        self.assertEqual(st["faza"], "publicat")
        self.assertEqual([a["worker"] for a in self.apeluri()], ["codex", "claude"])
        self.assertIsNotNone(self.d.la_limita("codex"))
        self.assertEqual(st["comparatie"]["rezultate"]["codex/high"]["stare"], "sărită")
        self.assertIn("| codex/high | — |", self.tabel())
        self.assertIn("| claude/high | 2/2 |", self.tabel())

    def test_json_nevalid_retrimis_o_data_pe_aceeasi_sesiune(self):
        self.sarcina("claude/high, codex/medium")
        with patch.dict(os.environ, {"MOD_claude": "json_rau"}):
            self.assertEqual(self.d.ruleaza("1"), 0)
        apeluri = self.apeluri()
        self.assertEqual([a["worker"] for a in apeluri], ["claude", "claude", "codex"])
        self.assertEqual(apeluri[1]["sesiune"], "s-claude")
        self.assertTrue(apeluri[1]["prompt"].startswith("Răspunsul anterior"))
        rand = self.d.citeste_stare("1")["comparatie"]["rezultate"]["claude/high"]
        self.assertEqual((rand["stare"], rand["apeluri_cli"]), ("făcută", 2))

    def test_reluarea_nu_repeta_configuratiile_terminate(self):
        self.sarcina("claude/high, codex/high")
        with patch.object(self.d, "publica", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.d.ruleaza("1")
        self.assertEqual(len(self.apeluri()), 2)
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(len(self.apeluri()), 2)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")

    def test_antetul_si_banda(self):
        import dirijor
        self.sarcina()
        s = self.d.sarcina("1")
        self.assertEqual(s.configuratii, (("agy", "high", ""), ("claude", "medium", "sonnet"), ("codex", "high", "")))
        self.assertEqual((s.lucrator, s.efort, s.text_liber, s.pas_de_scriere), ("agy", "high", False, False))
        self.assertEqual(self.d.grup_lucru(s), dirijor.GRUP_COMPARATIE)
        self.sarcina(extra="Lucrător: codex\nEfort: low")
        self.assertEqual((self.d.sarcina("1").lucrator, self.d.sarcina("1").efort), ("codex", "high"))
        for configuratii, extra in (("agy/high/gemini-x, claude/high", ""), ("claude/high", ""),
                                    ("claude/enorm, codex/high", ""), ("claude/high, claude/high", ""),
                                    ("claude/high, codex/high", "Lucrător: agy"),
                                    ("claude/high, codex/high", "Construiește: tyto")):
            with self.subTest(configuratii=configuratii, extra=extra):
                self.sarcina(configuratii, extra)
                with self.assertRaises(ValueError):
                    self.d.sarcina("1")
        (self.d.coada / "1-comparatie.md").write_text("Tip: verificare\nProfil: p\nConfigurații: claude/high, "
                                                      "codex/high\n\n# Probă\n")
        with self.assertRaises(ValueError):
            self.d.sarcina("1")

    def test_ciorna_capitolului_xiii_se_citeste(self):
        # Sarcina 62: ciorna de probă se scrie aici, nu se caută în coada reală (ciorna 59 a fost pornită).
        (self.d.coada / "ciorne").mkdir(exist_ok=True)
        (self.d.coada / "ciorne" / "59-comparatie-c13.md").write_text(
            "Tip: comparatie\nProfil: pascanu2005-c13-profil\n"
            "Configurații: agy/high, claude/medium, codex/high\nDosar: ~/Desktop/Medicina/Cognito\n\n"
            "# Sarcina 59: comparația verificatorilor pe capitolul XIII (Pașcanu)\n", encoding="utf-8")
        with patch.object(self.d, "planifica", return_value=[]), patch.object(self.d, "stare"):
            self.d.ciorna("59")
        s = self.d.sarcina("59")
        self.assertEqual(s.tip, "comparatie")
        self.assertEqual(s.profil, "pascanu2005-c13-profil")
        self.assertEqual(len(s.configuratii), 3)
        self.assertEqual(s.depinde, [])


class ProbeJurnal(unittest.TestCase):
    """Sarcina 154: rotirea jurnalului, pe o copie în /tmp. 29.11.2026 e duminică, 30.11.2026 e luni."""
    CAP = ("# Jurnalul echipei Cognito\n\nReguli.\n\n---\n\n## Rezumatul discuțiilor închise\n\n"
           "- Ceva vechi, din 2026-11-01.\n\n")
    INTRARI = [
        "## 2026-11-29 23:59 — A → B: duminică seara\nText duminică.\n\n",
        "## 2026-11-30 00:00 — B → A: luni la miezul nopții\nText luni.\n\n",
        "## 2026-11-29 — A → toți: duminică, fără oră\nFără oră.\n\n",
        "## 30.11.2026 12:05 — C → A: forma cu puncte\nPuncte.\n\n",
        "## 01.12.2026 — C → B: decembrie, fără oră\nDecembrie.\n\n",
        "## 2026-11-28 23:40 EET — GPT → A: cu fus\nFus.\n\n",
        "## Fără dată — X → Y: nu se mută\nNiciodată.\n\n",
        "## 2026-12-07 09:00 — A → B: recentă\nRecentă.\n",
    ]

    def setUp(self):
        self.dosar = Path(tempfile.mkdtemp(prefix="cognito-jurnal-", dir="/tmp"))
        self.addCleanup(shutil.rmtree, self.dosar, ignore_errors=True)
        self.d = Dirijor(self.dosar)
        self.d.coada.mkdir(parents=True)
        self.d.stari.mkdir()
        self.jurnal = self.d.echipa / "Jurnal.md"
        self.arhiva = self.d.echipa / "Jurnal_arhiva"
        self.jurnal.write_text(self.CAP + "".join(self.INTRARI), encoding="utf-8")
        urmarire = patch.object(dirijor, "JURNAL_URMARIRE", 0)
        urmarire.start()
        self.addCleanup(urmarire.stop)
        # Sarcina 160: jurnalul de probă e scris chiar acum; refuzul „schimbat în ultimele 2 minute” are proba lui.
        liniste = patch.object(dirijor, "JURNAL_LINISTE", 0)
        liniste.start()
        self.addCleanup(liniste.stop)

    def intrari(self, cale):
        """Intrările exacte ale jurnalului sau ale unei arhive (verificată întreagă)."""
        if cale.parent == self.arhiva:
            return dirijor.citeste_arhiva(cale.read_bytes())[1]
        return dirijor.bucati_jurnal(cale.read_bytes().decode("utf-8"))[1]

    def toate(self):
        """Intrările din jurnal și din toate arhivele (ca multiset, octet cu octet)."""
        c = dirijor.Counter(self.intrari(self.jurnal))
        if self.arhiva.is_dir():
            for p in sorted(self.arhiva.glob("*.md")):
                c += dirijor.Counter(self.intrari(p))
        return c

    def titluri(self, cale):
        return [x.split("\n", 1)[0] for x in self.intrari(cale)]

    def chei(self, c):
        """Multisetul cheilor (fără rândurile noi de la sfârșit: un agent care scrie după ultima intrare îi
        adaugă unul) și fără rândul identificatorului, pus de `adauga-mesaj` (sarcina 336)."""
        return dirijor.Counter(dirijor.cheie_intrare(dirijor.fara_id(x)) for x in c.elements())

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.dosar), *args], capture_output=True, text=True, check=True,
                              env={**os.environ, "GIT_AUTHOR_NAME": "Proba", "GIT_AUTHOR_EMAIL": "p@p",
                                   "GIT_COMMITTER_NAME": "Proba", "GIT_COMMITTER_EMAIL": "p@p"}).stdout

    def depozit(self):
        self.git("init", "-q", "-b", "main")
        (self.dosar / ".gitignore").write_text("Echipa/Coada/stare/\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "început")
        env = patch.dict(os.environ, {"GIT_AUTHOR_NAME": "Proba", "GIT_AUTHOR_EMAIL": "p@p",
                                      "GIT_COMMITTER_NAME": "Proba", "GIT_COMMITTER_EMAIL": "p@p"})
        env.start()
        self.addCleanup(env.stop)

    def test_154_titluri_in_toate_formele(self):
        m = dirijor.moment_titlu
        self.assertEqual(datetime(2026, 12, 12, 14, 46), m("## 2026-12-12 14:46 — A → B: x"))
        self.assertEqual(datetime(2026, 12, 12, 15, 6), m("## 12.12.2026 15:06 — A → B: x"))
        self.assertEqual(datetime(2026, 12, 11, 23, 40), m("## 2026-12-11 23:40 EET — GPT → A: x"))
        self.assertEqual(datetime(2026, 12, 12, 14, 46), m("## [2026-12-12 14:46] — A → B: x"))
        # Fără oră: sfârșitul zilei.
        self.assertEqual(datetime(2026, 12, 9, 23, 59, 59, 999999), m("## 2026-12-09 — GPT → Claude"))
        self.assertEqual(datetime(2026, 12, 12, 23, 59, 59, 999999), m("## 12.12.2026 — Claude → Octopus: x"))
        for fara in ("## Rezumatul discuțiilor închise", "## 2026-13-01 — x", "## 31.02.2026 — x",
                     "## 2026-12-121 — x", "## Fără dată — 2026-11-01"):
            self.assertIsNone(m(fara), fara)
        # Capul și Rezumatul nu se mută, oricât de vechi ar fi „acum”.
        r = self.d.roteste_jurnalul(datetime(2030, 1, 1))
        self.assertEqual("rotit", r["rezultat"])
        cap, ramase = dirijor.bucati_jurnal(self.jurnal.read_text(encoding="utf-8"))
        self.assertEqual(self.CAP.split("## Rezumat")[0], cap)
        self.assertEqual(["## Rezumatul discuțiilor închise", "## Fără dată — X → Y: nu se mută"],
                         [x.split("\n", 1)[0] for x in ramase])

    def test_154_duminica_si_luni_de_o_parte_si_de_alta_a_pragului(self):
        inainte = self.toate()
        # Pragul (acum − 7 zile) cade duminică la 23:59:30: duminică 23:59 trece, luni 00:00 rămâne.
        r = self.d.roteste_jurnalul(datetime(2026, 12, 6, 23, 59, 30))
        self.assertEqual(("rotit", 2, 0, ["2026-11"]), (r["rezultat"], r["mutate"], r["dubluri"], r["luni"]))
        self.assertEqual(["## 2026-11-28 23:40 EET — GPT → A: cu fus", "## 2026-11-29 23:59 — A → B: duminică seara"],
                         self.titluri(self.arhiva / "2026-11.md"))
        ramase = self.titluri(self.jurnal)
        self.assertIn("## 2026-11-30 00:00 — B → A: luni la miezul nopții", ramase)
        self.assertIn("## 2026-11-29 — A → toți: duminică, fără oră", ramase)     # sfârșitul zilei: încă nu
        self.assertEqual(inainte, self.toate())
        # Un minut mai târziu: intră și luni 00:00, și duminica fără oră; decembrie are arhiva lui.
        r = self.d.roteste_jurnalul(datetime(2026, 12, 9, 0, 0, 30))
        self.assertEqual(("rotit", 4, ["2026-11", "2026-12"]), (r["rezultat"], r["mutate"], r["luni"]))
        self.assertEqual(["## 2026-11-28 23:40 EET — GPT → A: cu fus", "## 2026-11-29 23:59 — A → B: duminică seara",
                          "## 2026-11-29 — A → toți: duminică, fără oră",
                          "## 2026-11-30 00:00 — B → A: luni la miezul nopții",
                          "## 30.11.2026 12:05 — C → A: forma cu puncte"], self.titluri(self.arhiva / "2026-11.md"))
        self.assertEqual(["## 01.12.2026 — C → B: decembrie, fără oră"], self.titluri(self.arhiva / "2026-12.md"))
        self.assertEqual(["## Rezumatul discuțiilor închise", "## Fără dată — X → Y: nu se mută",
                          "## 2026-12-07 09:00 — A → B: recentă"], self.titluri(self.jurnal))
        self.assertEqual(inainte, self.toate())
        self.assertTrue(self.jurnal.read_text(encoding="utf-8").startswith(self.CAP))
        # Repetată: nimic dublat, nimic mutat.
        arhive = {p.name: p.read_bytes() for p in self.arhiva.iterdir()}
        jurnal = self.jurnal.read_bytes()
        self.assertEqual("nimic", self.d.roteste_jurnalul(datetime(2026, 12, 9, 0, 0, 30))["rezultat"])
        self.assertEqual(arhive, {p.name: p.read_bytes() for p in self.arhiva.iterdir()})
        self.assertEqual(jurnal, self.jurnal.read_bytes())
        # Arhiva nu lasă fișiere temporare.
        self.assertEqual([], [p.name for p in self.d.echipa.rglob(".*.tmp")])

    def test_154_un_agent_scrie_in_timpul_rotirii(self):
        noua = "## 2026-12-12 10:00 — Agent → Octopus: scrisă în timpul rotirii\nNu se pierde.\n"
        original = self.jurnal.read_bytes()
        scrie_arhiva = self.d.scrie_arhiva

        def si_agentul(cale, continut):
            scrie_arhiva(cale, continut)
            if cale.name == "2026-11.md":
                with self.jurnal.open("a", encoding="utf-8") as f:      # agentul își adaugă raportul
                    f.write("\n" + noua)
        with patch.object(self.d, "scrie_arhiva", side_effect=si_agentul):
            r = self.d.roteste_jurnalul(datetime(2026, 12, 9, 0, 0, 30))
        self.assertEqual("renuntat", r["rezultat"], r)
        self.assertEqual(original + ("\n" + noua).encode(), self.jurnal.read_bytes())
        self.assertFalse(self.arhiva.exists())                      # fără nicio urmă
        self.assertNotIn("esuat", self.d.stare_jurnal())
        # La trecerea următoare merge; intrarea agentului (recentă) rămâne în jurnal.
        r = self.d.roteste_jurnalul(datetime(2026, 12, 9, 0, 0, 30))
        self.assertEqual(("rotit", 6), (r["rezultat"], r["mutate"]))
        self.assertEqual("## 2026-12-12 10:00 — Agent → Octopus: scrisă în timpul rotirii", self.titluri(self.jurnal)[-1])

    def test_154_agentul_scrie_in_fisierul_vechi_chiar_la_inlocuire(self):
        """Un agent a deschis jurnalul înainte de înlocuire și scrie după ea: scrierea lui se pune înapoi (157:
        rotirea merge mai departe, intrarea agentului ajunge la sfârșitul jurnalului nou)."""
        agent = self.jurnal.open("a", encoding="utf-8")
        self.addCleanup(agent.close)
        inainte = self.toate()
        noua = "## 2026-12-12 10:01 — Agent → toți: în fișierul vechi\nTot aici.\n"

        def scrie_atunci(_):
            agent.write("\n" + noua)
            agent.flush()
        with patch.object(dirijor, "JURNAL_URMARIRE", 0.01), patch.object(dirijor.time, "sleep", scrie_atunci):
            r = self.d.roteste_jurnalul(datetime(2026, 12, 9, 0, 0, 30))
        self.assertEqual(("rotit", ["## 2026-12-12 10:01 — Agent → toți: în fișierul vechi"]),
                         (r["rezultat"], r["recuperate"]), r)
        self.assertEqual(noua, self.intrari(self.jurnal)[-1])
        self.assertEqual(self.chei(inainte + dirijor.Counter([noua])), self.chei(self.toate()))

    def test_154_oprire_intre_arhiva_si_jurnal_apoi_din_nou(self):
        inainte = self.toate()
        original = self.jurnal.read_bytes()
        # Procesul moare după ce a scris arhiva, înainte să scoată ceva din jurnal.
        with patch.object(self.d, "ocupat_pentru_jurnal", side_effect=[None, KeyboardInterrupt()]):
            with self.assertRaises(KeyboardInterrupt):
                self.d.roteste_jurnalul(datetime(2026, 12, 9, 0, 0, 30))
        self.assertEqual(original, self.jurnal.read_bytes())          # jurnalul neatins
        self.assertEqual(5, len(self.titluri(self.arhiva / "2026-11.md")))   # intrările sunt în ambele
        arhive = {p.name: p.read_bytes() for p in self.arhiva.iterdir()}
        r = self.d.roteste_jurnalul(datetime(2026, 12, 9, 0, 0, 30))
        self.assertEqual(("rotit", 6, 6, []), (r["rezultat"], r["mutate"], r["dubluri"], r["luni"]))
        self.assertEqual(arhive, {p.name: p.read_bytes() for p in self.arhiva.iterdir()})   # nimic dublat
        self.assertEqual(3, len(self.titluri(self.jurnal)))
        self.assertEqual(inainte, self.toate())                       # nimic pierdut

    def test_154_numaratoarea_care_nu_iese_nu_publica_nimic(self):
        self.depozit()
        head = self.git("rev-parse", "HEAD")
        original = self.jurnal.read_bytes()
        # Un defect care pierde o intrare din plan: oprită înainte de orice scriere.
        pierde = dirijor.text_arhiva
        with patch.object(dirijor, "text_arhiva", side_effect=lambda cap, ix: pierde(cap, ix[:-1])):
            r = self.d.roteste_jurnalul(datetime(2026, 12, 9, 0, 0, 30))
        self.assertEqual("esuat", r["rezultat"], r)
        self.assertIn("n-am scris nimic", r["motiv"])
        self.assertEqual(original, self.jurnal.read_bytes())
        self.assertFalse(self.arhiva.exists())
        self.assertEqual(head, self.git("rev-parse", "HEAD"))
        decizii = self.d.de_decis()
        self.assertTrue(any("Rotirea jurnalului s-a oprit" in x for x in decizii), decizii)
        self.assertIsNone(self.d.roteste_la_veghe(datetime(2026, 12, 9, 1, 0)))   # veghea nu reia singură
        self.assertEqual(original, self.jurnal.read_bytes())
        # Un defect la scriere (arhiva de pe disc pierde o intrare): arhiva veche e pusă înapoi, nimic publicat.
        self.arhiva.mkdir()
        veche = dirijor.text_arhiva(dirijor.cap_arhiva("2026-11"),
                                    ["## 2026-11-01 08:00 — A → B: deja arhivată\nVeche.\n"]).encode()
        (self.arhiva / "2026-11.md").write_bytes(veche)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "arhivă veche")
        head = self.git("rev-parse", "HEAD")
        scrie_arhiva = self.d.scrie_arhiva
        with patch.object(self.d, "scrie_arhiva", side_effect=lambda cale, b: scrie_arhiva(
                cale, b.replace(b"## 2026-11-01 08:00", b"### 2026-11-01 08:00"))):
            r = self.d.roteste_jurnalul(datetime(2026, 12, 9, 0, 0, 30))
        self.assertEqual("esuat", r["rezultat"], r)
        self.assertEqual(veche, (self.arhiva / "2026-11.md").read_bytes())
        self.assertFalse((self.arhiva / "2026-12.md").exists())
        self.assertEqual(original, self.jurnal.read_bytes())
        self.assertEqual(head, self.git("rev-parse", "HEAD"))
        self.assertEqual("", self.git("status", "--porcelain", "--", "Echipa"))
        # După control, de mână: merge și scoate punctul din „De decis”.
        r = self.d.roteste_jurnalul(datetime(2026, 12, 9, 0, 0, 30))
        self.assertEqual(("rotit", "făcut"), (r["rezultat"], r["commit"]))
        self.assertNotIn("esuat", self.d.stare_jurnal())
        self.assertFalse(any("Rotirea jurnalului" in x for x in self.d.de_decis()))

    def test_160_veghea_nu_roteste_niciodata_dar_face_commitul_ramas(self):
        # Sarcina 160 (decizia lui Andrei, 12.12, 18:14): rotirea e doar la cerere; veghea nu rotește nici înainte,
        # nici după o rotire de mână reușită. Face doar commitul rămas al unei rotiri de mână.
        self.depozit()
        original = self.jurnal.read_bytes()
        self.assertIsNone(self.d.roteste_la_veghe(datetime(2026, 12, 9, 0, 0, 30)))
        self.assertEqual(original, self.jurnal.read_bytes())
        self.assertEqual("nimic", self.d.roteste_jurnalul(datetime(2026, 11, 1))["rezultat"])   # de mână, reușită
        self.assertIsNone(self.d.roteste_la_veghe(datetime(2026, 12, 9, 0, 0, 30)))
        self.assertEqual(original, self.jurnal.read_bytes())                 # tot nimic de la veghe
        (self.dosar / "altceva.md").write_text("schimbare a altcuiva, necomisă\n")
        # O sarcină rulează (lacătul agentului ținut): rotirea la cerere renunță, fără nicio urmă.
        with dirijor.lacat(self.d.stari / "agent-codex.lock"):
            r = self.d.roteste_jurnalul(datetime(2026, 12, 9, 0, 0, 30))
        self.assertEqual("renuntat", r["rezultat"])
        self.assertIn("codex", r["motiv"])
        self.assertIn("nu s-a rotit acum", self.d.text_rotire(r))
        self.assertEqual("", self.git("status", "--porcelain", "--", "Echipa"))
        # Depozitul în mijlocul unui merge: rotirea de mână se face, commitul rămâne pentru veghe.
        merge = self.dosar / ".git/MERGE_HEAD"
        merge.write_text(self.git("rev-parse", "HEAD"))
        r = self.d.roteste_jurnalul(datetime(2026, 12, 9, 0, 0, 30))
        self.assertEqual("rotit", r["rezultat"])
        self.assertIn("amânat", r["commit"])
        self.assertEqual(6, self.d.stare_jurnal()["commit_restant"])
        merge.unlink()
        self.jurnal.write_text(self.jurnal.read_text(encoding="utf-8")
                               + "\n## 2026-11-15 10:00 — A → B: scrisă târziu\nX.\n", encoding="utf-8")
        self.git("add", "Echipa/Jurnal.md")
        self.assertIsNone(self.d.roteste_la_veghe(datetime(2026, 12, 9, 18, 0)))
        self.assertNotIn("commit_restant", self.d.stare_jurnal())
        self.assertEqual(["Echipa/Jurnal.md", "Echipa/Jurnal_arhiva/2026-11.md", "Echipa/Jurnal_arhiva/2026-12.md"],
                         sorted(self.git("show", "--name-only", "--format=", "HEAD").split()))
        self.assertEqual("Rotirea jurnalului: 6 intrări mai vechi de 7 zile, mutate în Echipa/Jurnal_arhiva/",
                         self.git("log", "-1", "--format=%s").strip())
        self.assertIn("altceva.md", self.git("status", "--porcelain"))          # al altcuiva: necomis
        # A doua zi, și peste o lună: veghea nu mută intrarea scrisă târziu; doar cererea o mută.
        for zi in (datetime(2026, 12, 10, 0, 1), datetime(2027, 1, 20)):
            jurnal = self.jurnal.read_bytes()
            self.assertIsNone(self.d.roteste_la_veghe(zi))
            self.assertEqual(jurnal, self.jurnal.read_bytes())
        r = self.d.roteste_jurnalul(datetime(2026, 12, 10, 0, 1))
        self.assertEqual(("rotit", 1, "făcut"), (r["rezultat"], r["mutate"], r["commit"]))
        self.assertEqual("", self.git("status", "--porcelain", "--", "Echipa"))

    def test_160_rotirea_la_cerere_refuza_cu_jurnalul_schimbat_acum_un_minut(self):
        original = self.jurnal.read_bytes()
        acum = time.time()
        os.utime(self.jurnal, (acum - 60, acum - 60))
        with patch.object(dirijor, "JURNAL_LINISTE", 120):
            r = self.d.roteste_jurnalul(datetime(2026, 12, 9, 0, 0, 30))
            self.assertEqual("renuntat", r["rezultat"], r)
            self.assertIn("Jurnal.md s-a schimbat acum 60 s", r["motiv"])
            self.assertEqual(original, self.jurnal.read_bytes())
            self.assertFalse(self.arhiva.exists())
            # Proba arată totuși ce s-ar muta (nu scrie nimic).
            self.assertEqual(("proba", 6), (lambda x: (x["rezultat"], x["mutate"]))(
                self.d.roteste_jurnalul(datetime(2026, 12, 9, 0, 0, 30), proba=True)))
            # Din Terminal (și deci din panou și MCP): refuzul iese cu cod 1 și motivul spus.
            c = subprocess.run([sys.executable, str(SCRIPT), "--dosar", str(self.dosar), "roteste-jurnalul",
                                "--acum", "2026-12-09 00:00:30"], capture_output=True, text=True)
            self.assertEqual(1, c.returncode, c.stdout + c.stderr)
            self.assertIn("nu s-a rotit acum: Jurnal.md s-a schimbat acum", c.stdout)
            self.assertEqual(original, self.jurnal.read_bytes())
            # După 2 minute de liniște, merge.
            os.utime(self.jurnal, (acum - 121, acum - 121))
            self.assertEqual("rotit", self.d.roteste_jurnalul(datetime(2026, 12, 9, 0, 0, 30))["rezultat"])

    def test_154_arhiva_nu_e_scrierea_unei_sarcini(self):
        self.assertTrue("Echipa/Jurnal_arhiva/2026-11.md".startswith(dirijor.FARA_AMPRENTA))
        self.assertTrue("Echipa/Jurnal_arhiva/2026-11.md".startswith(dirijor.NESOCOTITE_CODEX))
        self.assertFalse("Echipa/Jurnal.md".startswith(dirijor.FARA_AMPRENTA))

    def test_154_comanda_proba_nu_scrie_nimic(self):
        original = self.jurnal.read_bytes()
        r = subprocess.run([sys.executable, str(SCRIPT), "--dosar", str(self.dosar), "roteste-jurnalul",
                            "--proba", "--acum", "2026-12-09 00:00:30"], capture_output=True, text=True)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("s-ar muta 6 intrări", r.stdout)
        self.assertIn("## 2026-11-30 00:00 — B → A: luni la miezul nopții", r.stdout)
        self.assertEqual(original, self.jurnal.read_bytes())
        self.assertFalse(self.arhiva.exists())
        self.assertFalse((self.d.stari / "jurnal.lock").exists())
        r = subprocess.run([sys.executable, str(SCRIPT), "--dosar", str(self.dosar), "roteste-jurnalul",
                            "--acum", "2026-12-09 00:00:30"], capture_output=True, text=True,
                           env={**os.environ, "COGNITO_JURNAL_URMARIRE": "0", "COGNITO_JURNAL_LINISTE": "0"})
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("rotit: 6 intrări scoase din jurnal", r.stdout)

    # --- Sarcina 157 ---------------------------------------------------------------------------------
    ACUM = datetime(2026, 12, 9, 0, 0, 30)
    NOUA = "## 2026-12-08 22:00 — Agent → Octopus: raportul scris la rotire\nNu se pierde.\n"

    def vechi(self):
        """Jurnalele vechi păstrate (Coada/stare/jurnal-vechi/*.md)."""
        return sorted((self.d.stari / dirijor.JURNAL_VECHI).glob("*.md"))

    def schimb_cu(self, inainte=None, dupa=None):
        """Patch pe schimbul atomic: `inainte` rulează după ultima verificare, chiar înainte de schimb; `dupa`,
        imediat după."""
        real = dirijor.schimba_nume

        def schimba(a, b):
            if inainte:
                inainte()
            real(a, b)
            if dupa:
                dupa()
        return patch.object(dirijor, "schimba_nume", side_effect=schimba)

    def test_157_scriitorul_cu_jurnalul_vechi_deschis_scrie_oricat_de_tarziu(self):
        """Agentul ține fișierul vechi deschis (O_APPEND) și scrie după ce rotirea s-a încheiat: intrarea lui stă
        în jurnalul vechi păstrat și intră în Jurnal.md la trecerea următoare a veghei (care nu rotește), apoi și a
        doua scriere întârziată. Descriptorul rămâne recuperabil și după o nouă rotire."""
        inainte = self.toate()
        agent = open(self.jurnal, "ab", buffering=0)
        self.addCleanup(agent.close)
        r = self.d.roteste_jurnalul(self.ACUM)
        self.assertEqual(("rotit", []), (r["rezultat"], r["recuperate"]), r)
        self.assertEqual(1, len(self.vechi()))
        self.assertEqual(os.fstat(agent.fileno()).st_ino, self.vechi()[0].stat().st_ino)   # același fișier
        agent.write(("\n" + self.NOUA).encode())                     # după ultima urmărire, oricât de târziu
        self.assertNotIn(self.NOUA, self.jurnal.read_text(encoding="utf-8"))
        self.assertIsNone(self.d.roteste_la_veghe(self.ACUM))
        self.assertEqual(self.NOUA, self.intrari(self.jurnal)[-1])
        self.assertEqual(self.chei(inainte + dirijor.Counter([self.NOUA])), self.chei(self.toate()))
        # A doua trecere nu mai adaugă nimic; o a doua scriere întârziată se pune și ea înapoi.
        jurnal = self.jurnal.read_bytes()
        self.d.roteste_la_veghe(self.ACUM)
        self.assertEqual(jurnal, self.jurnal.read_bytes())
        a_doua = "## 2026-12-08 22:05 — Agent → Octopus: încă una\nTot în fișierul vechi.\n"
        agent.write(("\n" + a_doua).encode())
        self.d.roteste_la_veghe(self.ACUM)
        self.assertEqual([self.NOUA.rstrip("\n"), a_doua], [dirijor.cheie_intrare(self.intrari(self.jurnal)[-2]),
                                                           self.intrari(self.jurnal)[-1]])
        # Octopus a îndreptat între timp intrarea recuperată: nu se mai adaugă vechea formă.
        self.jurnal.write_text(self.jurnal.read_text(encoding="utf-8").replace("Nu se pierde.", "Îndreptat."),
                               encoding="utf-8")
        agent.write(b"\n")                                               # fișierul vechi se schimbă iar
        self.d.roteste_la_veghe(self.ACUM)
        self.assertNotIn("Nu se pierde.", self.jurnal.read_text(encoding="utf-8"))
        # Descriptorul poate rămâne deschis după o nouă rotire, chiar dacă nimeni nu mai scrie timp de 10 zile.
        self.assertEqual(1, len(self.vechi()))
        with patch.object(dirijor.time, "time", return_value=time.time() + 10 * 24 * 3600):
            self.d.roteste_la_veghe(self.ACUM)
        self.assertEqual(1, len(self.vechi()))
        ultima = "## 2026-12-08 22:10 — Agent → Octopus: chiar înaintea rotirii următoare\nRecuperată întâi.\n"
        agent.write(("\n" + ultima).encode())
        self.jurnal.write_text(self.jurnal.read_text(encoding="utf-8")
                               + "\n## 2026-11-20 10:00 — A → B: veche\nV.\n", encoding="utf-8")
        r = self.d.roteste_jurnalul(datetime(2026, 12, 20))
        self.assertEqual("rotit", r["rezultat"], r)
        self.assertEqual([ultima.split("\n", 1)[0]], r["recuperate"])
        self.assertEqual(2, len(self.vechi()))
        self.assertIn(dirijor.cheie_intrare(ultima), self.chei(self.toate()))
        dupa = ultima.replace("chiar înaintea rotirii următoare", "pe primul descriptor după a doua rotire")
        agent.write(("\n" + dupa).encode())
        self.d.roteste_la_veghe(self.ACUM)
        self.assertEqual(1, self.chei(self.toate())[dirijor.cheie_intrare(dupa)])

    def test_157_scrierea_prin_inlocuire_chiar_inainte_de_schimb(self):
        """Ca unealta Edit a lui Claude: citește, scrie un fișier nou și îl pune la cale, între ultima verificare
        și schimb. Fișierul agentului ajunge la jurnalul vechi, cu tot cu intrarea, care se pune înapoi."""
        inainte = self.toate()

        def agentul():
            continut = self.jurnal.read_bytes() + ("\n" + self.NOUA).encode()
            tmp = self.jurnal.with_name("Jurnal.md.agent")
            tmp.write_bytes(continut)
            os.replace(tmp, self.jurnal)
        with self.schimb_cu(inainte=agentul):
            r = self.d.roteste_jurnalul(self.ACUM)
        self.assertEqual(("rotit", 6), (r["rezultat"], r["mutate"]), r)
        self.assertEqual([self.NOUA.split("\n")[0]], r["recuperate"])
        self.assertEqual(self.NOUA, self.intrari(self.jurnal)[-1])
        self.assertEqual(self.chei(inainte + dirijor.Counter([self.NOUA])), self.chei(self.toate()))

    def test_208_scrierea_pe_inode_initial_dupa_inlocuire_si_sigkill(self):
        inainte = self.toate()
        with self.jurnal.open("ab", buffering=0) as vechi:
            program = r"""
import os
from pathlib import Path
import signal
import sys
import dirijor

jurnal = Path(sys.argv[1]) / "Echipa/Jurnal.md"
noua = sys.argv[2]
schimba = dirijor.schimba_nume
def intrerupt(a, b):
    tmp = jurnal.with_suffix(".nou")
    tmp.write_bytes(jurnal.read_bytes() + ("\n" + noua).encode())
    tmp.replace(jurnal)
    schimba(a, b)
    os.kill(os.getpid(), signal.SIGKILL)

dirijor.schimba_nume = intrerupt
dirijor.JURNAL_LINISTE = 0
dirijor.Dirijor(Path(sys.argv[1])).roteste_jurnalul(dirijor.datetime(2026, 12, 9))
"""
            a_doua = self.NOUA.replace("raportul scris la rotire", "scris pe descriptor după SIGKILL")
            r = subprocess.run([sys.executable, "-B", "-c", program, str(self.dosar), self.NOUA],
                               cwd=Path(dirijor.SCRIPT).parent, capture_output=True, timeout=30)
            self.assertEqual(-signal.SIGKILL, r.returncode, r.stderr)
            vechi.write(("\n" + a_doua).encode())
            os.fsync(vechi.fileno())
        self.d.roteste_la_veghe(self.ACUM)
        self.d.roteste_la_veghe(self.ACUM)
        self.assertEqual(self.chei(inainte + dirijor.Counter([self.NOUA, a_doua])), self.chei(self.toate()))

    def test_208_raportul_asteapta_rotirea_in_alt_proces(self):
        inainte = self.toate()
        program = r"""
from pathlib import Path
import sys
import dirijor

print("gata", flush=True)
dirijor.Dirijor(Path(sys.argv[1])).adauga_raport(sys.argv[2])
"""
        procese = []

        def scrie_in_timpul_rotirii():
            r = subprocess.Popen([sys.executable, "-B", "-c", program, str(self.dosar), self.NOUA],
                                 cwd=Path(dirijor.SCRIPT).parent, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, text=True)
            procese.append(r)
            self.addCleanup(r.__exit__, None, None, None)
            self.assertEqual("gata", r.stdout.readline().strip())
            with self.assertRaises(subprocess.TimeoutExpired):
                r.wait(timeout=0.1)

        with self.schimb_cu(inainte=scrie_in_timpul_rotirii):
            self.assertEqual("rotit", self.d.roteste_jurnalul(self.ACUM)["rezultat"])
        _, eroare = procese[0].communicate(timeout=10)
        self.assertEqual(0, procese[0].returncode, eroare)
        self.assertEqual(self.chei(inainte + dirijor.Counter([self.NOUA])), self.chei(self.toate()))

    def test_208_adaugarea_intrerupta_se_reia_o_singura_data(self):
        inainte = self.toate()
        program = r"""
import base64
import os
from pathlib import Path
import signal
import sys
import dirijor

class DirijorIntrerupt(dirijor.Dirijor):
    def _reia_adaugarea_in_jurnal(self):
        stare = self.stari / dirijor.JURNAL_ADAUGARE
        if stare.exists():
            b = base64.b64decode(dirijor.obiect(stare.read_text())["text"])
            with (self.echipa / "Jurnal.md").open("ab", buffering=0) as f:
                f.write(b[:int(sys.argv[3])])
                os.fsync(f.fileno())
                os.kill(os.getpid(), signal.SIGKILL)

DirijorIntrerupt(Path(sys.argv[1])).adauga_raport(sys.argv[2])
"""
        for octeti in (0, 9, 100000):
            with self.subTest(octeti=octeti):
                raport = self.NOUA.replace("raportul scris la rotire", f"oprire după {octeti} octeți")
                r = subprocess.run([sys.executable, "-B", "-c", program, str(self.dosar), raport, str(octeti)],
                                   cwd=Path(dirijor.SCRIPT).parent, capture_output=True, timeout=30)
                self.assertEqual(-signal.SIGKILL, r.returncode, r.stderr)
                self.d.roteste_la_veghe(self.ACUM)
                self.d.roteste_la_veghe(self.ACUM)
                self.assertFalse((self.d.stari / dirijor.JURNAL_ADAUGARE).exists())
                inainte[raport] += 1
                self.assertEqual(self.chei(inainte), self.chei(self.toate()))

    def test_208_rotirea_automata_necesita_optiunea_si_ruleaza_o_data_pe_zi(self):
        with patch.dict(os.environ, {"COGNITO_JURNAL_AUTOMAT": "1"}):
            self.d.roteste_la_veghe(self.ACUM)
            self.assertEqual(self.ACUM.date().isoformat(), self.d.stare_jurnal()["zi"])
            self.assertEqual(5, len(self.intrari(self.arhiva / "2026-11.md")))
            noua = self.NOUA.replace("2026-12-08", "2026-11-25")
            self.d.adauga_raport(noua)
            self.d.roteste_la_veghe(self.ACUM)
            scrisa = self.intrari(self.jurnal)[-1]
            self.assertEqual(noua, dirijor.fara_id(scrisa))           # sarcina 336: plus rândul identificatorului
            self.d.roteste_la_veghe(self.ACUM + dirijor.timedelta(days=1))
            self.assertIn(scrisa, self.intrari(self.arhiva / "2026-11.md"))

    def test_208_subtitlul_datat_ramane_in_intrarea_recenta(self):
        recenta = self.INTRARI[-1] + "\n## 2026-11-12 — Subtitlu din corp\nTextul rămâne aici.\n"
        self.jurnal.write_text(self.CAP + "".join(self.INTRARI[:-1]) + recenta, encoding="utf-8")
        self.assertEqual("rotit", self.d.roteste_jurnalul(self.ACUM)["rezultat"])
        self.assertEqual(recenta, self.intrari(self.jurnal)[-1])

    def test_208_lf_final_distinge_intrari_in_arhiva(self):
        fara_lf = "## 2026-11-20 18:00 — A → B: text distinct\nText."
        self.arhiva.mkdir()
        (self.arhiva / "2026-11.md").write_text(
            dirijor.text_arhiva(dirijor.cap_arhiva("2026-11"), [fara_lf + "\n"]), encoding="utf-8")
        self.jurnal.write_text(self.CAP + fara_lf, encoding="utf-8")
        inainte = self.toate()
        self.assertEqual("rotit", self.d.roteste_jurnalul(self.ACUM)["rezultat"])
        self.assertEqual(inainte, self.toate())

    def test_157_scrierea_pe_loc_deschisa_inainte_de_schimb_terminata_dupa(self):
        """Ca fs.writeFileSync / std::fs::write: deschide calea cu trunchiere înainte de schimb și scrie tot textul
        după. Totul ajunge în fișierul vechi; intrarea nouă se pune înapoi, nimic din jurnal nu lipsește."""
        inainte = self.toate()
        original = self.jurnal.read_bytes()
        stare = {}

        def deschide():
            stare["f"] = open(self.jurnal, "wb", buffering=0)

        def termina():
            stare["f"].write(original + ("\n" + self.NOUA).encode())
            stare["f"].close()
        with self.schimb_cu(inainte=deschide, dupa=termina):
            r = self.d.roteste_jurnalul(self.ACUM)
        self.assertEqual("rotit", r["rezultat"], r)
        self.assertEqual(self.NOUA, self.intrari(self.jurnal)[-1])
        self.assertEqual(self.chei(inainte + dirijor.Counter([self.NOUA])), self.chei(self.toate()))

    def test_157_scrierea_cu_textul_vechi_dupa_schimb_si_rotirea_urmatoare(self):
        """Un agent care a citit jurnalul înainte de schimb și îl rescrie după (text vechi + intrarea lui): nu se
        pierde nimic, iar rotirea următoare scoate copiile deja arhivate, fără să le dubleze."""
        inainte = self.toate()
        original = self.jurnal.read_bytes()

        def agentul():
            scrie = self.jurnal.with_name("Jurnal.md.agent")
            scrie.write_bytes(original + ("\n" + self.NOUA).encode())
            os.replace(scrie, self.jurnal)
        with self.schimb_cu(dupa=agentul):
            r = self.d.roteste_jurnalul(self.ACUM)
        self.assertEqual("rotit", r["rezultat"], r)
        arhive = {p.name: p.read_bytes() for p in self.arhiva.iterdir()}
        r = self.d.roteste_jurnalul(self.ACUM)
        self.assertEqual(("rotit", 6, 6, []), (r["rezultat"], r["mutate"], r["dubluri"], r["luni"]), r)
        self.assertEqual(arhive, {p.name: p.read_bytes() for p in self.arhiva.iterdir()})
        self.assertEqual(self.chei(inainte + dirijor.Counter([self.NOUA])), self.chei(self.toate()))

    def test_157_fiecare_intrare_octet_cu_octet(self):
        """Spații și rânduri goale la final, sfârșit fără rând nou, titluri datate în blocuri de cod, subtitluri
        (datate sau nu) în corp, rânduri cu „\\r\\n”: totul ajunge în arhivă exact, în intrarea lui."""
        intrari = [
            "## 2026-11-20 10:00 — A → B: spații la final   \nText cu spații.  \n\n\n",
            "## 2026-11-21 10:00 — A → B: cu cod\nÎnainte.\n```md\n## 2026-12-08 12:00 — exemplu → în cod\n```\n"
            "~~~~\n## 01.11.2026 — tot cod\n~~~~\nSfârșit.\n## 06.01.2030 — subtitlu de nivel doi\nRămâne aici.\n"
            "### Subtitlu de nivel trei\n\n## Detalii fără dată\nTot aici.\n\n",
            "## 2026-11-22 10:00 — A → B: Windows\r\nRând cu CR.\r\n\r\n",
            "## 2026-11-23 10:00 — A → B: un gard fără pereche\n```\nNu deschide nimic.\n\n",
            "## 2026-12-08 23:00 — A → B: recentă, rămâne\nRecentă.\n\n",
            "## 2026-11-24 10:00 — A → B: ultima, fără rând nou la final\nFără LF.",
        ]
        self.jurnal.write_bytes((self.CAP + "".join(intrari)).encode("utf-8"))
        cap, citite = dirijor.bucati_jurnal(self.jurnal.read_bytes().decode("utf-8"))
        self.assertEqual(intrari, citite[1:])
        inainte = self.toate()
        r = self.d.roteste_jurnalul(self.ACUM)
        self.assertEqual(("rotit", 5), (r["rezultat"], r["mutate"]), r)
        self.assertEqual([intrari[i] for i in (0, 1, 2, 3, 5)], self.intrari(self.arhiva / "2026-11.md"))
        self.assertEqual(self.CAP.split("## Rezumat")[0], dirijor.bucati_jurnal(self.jurnal.read_text(
            encoding="utf-8"))[0])
        self.assertEqual(intrari[4], self.intrari(self.jurnal)[-1])
        self.assertEqual(inainte, self.toate())                          # octet cu octet, fără cheie
        self.assertEqual("nimic", self.d.roteste_jurnalul(self.ACUM)["rezultat"])

    def test_157_titlurile_istorice_si_pragul_duminica_luni(self):
        """Formele de titlu din jurnalul adevărat, una lângă alta, fiecare intrarea ei; pragul pe minute."""
        forme = ["## 2026-12-09 — GPT → Claude\nA.\n\n",
                 "## 2026-12-10 — GPT (Codex) → Claude (Octopus) — auditul verificării\nB.\n\n",
                 "## 2026-12-10 22:19 — Gemini (Antigravity) → toți: protocoale\nC.\n\n",
                 "## 11.12.2026 19:36 — Gemini → Andrei și Octopus: a doua părere\nD.\n\n",
                 "## 2026-12-11 23:40 EET — GPT → Andrei și Octopus: revizia MCP\nE.\n\n",
                 "## 12.12.2026 — Claude (lucrător) → Claude (Octopus): sarcina 128\nF.\n\n",
                 "## [2026-12-12 14:46] — Claude → Claude (Octopus): sarcina 86\nG.\n\n",
                 "## 2026-12-13 23:59 — A → B: duminică\nH.\n\n",
                 "## 2026-12-14 00:00 — A → B: luni\nI.\n"]
        self.jurnal.write_text(self.CAP + "".join(forme), encoding="utf-8")
        self.assertEqual(forme, dirijor.bucati_jurnal(self.jurnal.read_text(encoding="utf-8"))[1][1:])
        # 21.12 00:00 − 7 zile = 14.12 00:00: duminică 23:59 pleacă, luni 00:00 rămâne.
        r = self.d.roteste_jurnalul(datetime(2026, 12, 21, 0, 0))
        self.assertEqual(("rotit", 8), (r["rezultat"], r["mutate"]), r)
        # În arhivă, în ordinea orei: „2026-12-10” fără oră e la sfârșitul zilei, după 22:19 (la fel 12.12, după 14:46).
        self.assertEqual([forme[i] for i in (0, 2, 1, 3, 4, 6, 5, 7)], self.intrari(self.arhiva / "2026-12.md"))
        self.assertEqual(forme[8], self.intrari(self.jurnal)[-1])
        r = self.d.roteste_jurnalul(datetime(2026, 12, 21, 0, 1))
        self.assertEqual(("rotit", 1), (r["rezultat"], r["mutate"]), r)
        self.assertEqual([forme[i] for i in (0, 2, 1, 3, 4, 6, 5, 7, 8)], self.intrari(self.arhiva / "2026-12.md"))

    def test_157_arhiva_trunchiata_schimbata_sau_veche_e_refuzata(self):
        self.d.roteste_jurnalul(datetime(2026, 12, 6, 23, 59, 30))             # 2026-11.md, cu două intrări
        buna = (self.arhiva / "2026-11.md").read_bytes()
        stricari = {"trunchiată la final": buna[:-1], "trunchiată la jumătate": buna[:len(buna) // 2],
                    "fără ultima intrare": buna[:buna.rindex(b"<!-- intrare:")],
                    "un octet schimbat": buna.replace(b"Text duminic", b"Text Duminic"),
                    "formatul din 154": buna.split(b"<!-- intrare:")[0] + "## 2026-11-29 23:59 — A → B: x\n".encode(),
                    "UTF-8 nevalid": buna[:-1] + b"\xff"}
        jurnal = self.jurnal.read_bytes()
        for fel, stricata in stricari.items():
            with self.subTest(fel):
                (self.arhiva / "2026-11.md").write_bytes(stricata)
                r = self.d.roteste_jurnalul(self.ACUM)
                self.assertEqual("esuat", r["rezultat"], r)
                self.assertIn("2026-11.md e stricată", r["motiv"])
                self.assertEqual(stricata, (self.arhiva / "2026-11.md").read_bytes())
                self.assertEqual(jurnal, self.jurnal.read_bytes())
                self.assertFalse((self.arhiva / "2026-12.md").exists())
                self.assertTrue(any("Rotirea jurnalului s-a oprit" in x for x in self.d.de_decis()))
        (self.arhiva / "2026-11.md").write_bytes(buna)
        self.assertEqual("rotit", self.d.roteste_jurnalul(self.ACUM)["rezultat"])

    def test_157_intrarile_care_difera_prin_text_raman_distincte(self):
        x = "## 2026-11-20 18:00 — A → B: intrare distinctă\nText."
        self.arhiva.mkdir()
        (self.arhiva / "2026-11.md").write_text(dirijor.text_arhiva(dirijor.cap_arhiva("2026-11"), [x + "\n"]),
                                                 encoding="utf-8")
        self.jurnal.write_text(self.CAP + x + "  \n\n" + x + " \n\n" + x + "\n\n", encoding="utf-8")
        r = self.d.roteste_jurnalul(self.ACUM)
        # A treia diferă de cea arhivată doar prin rândul gol de la sfârșit: e aceeași, nu se dublează.
        self.assertEqual(("rotit", 3, 1), (r["rezultat"], r["mutate"], r["dubluri"]), r)
        self.assertEqual(sorted([x + "\n", x + "  \n\n", x + " \n\n"]),
                         sorted(self.intrari(self.arhiva / "2026-11.md")))

    def test_157_oprit_inainte_de_schimb_si_dupa_schimb_apoi_reluat(self):
        inainte = self.toate()
        original = self.jurnal.read_bytes()

        class Oprire(BaseException):
            pass

        def opreste():
            raise Oprire()
        # Oprit după ce a scris arhiva și jurnalul nou, chiar înainte de schimb.
        with self.schimb_cu(inainte=opreste), self.assertRaises(Oprire):
            self.d.roteste_jurnalul(self.ACUM)
        self.assertEqual(original, self.jurnal.read_bytes())
        self.assertEqual(1, len(self.vechi()))                            # jurnalul nou, nefolosit
        r = self.d.roteste_jurnalul(self.ACUM)
        self.assertEqual(("rotit", 6, 6, [], []), (r["rezultat"], r["mutate"], r["dubluri"], r["luni"],
                                                   r["recuperate"]), r)
        self.assertEqual(1, len(self.vechi()))                            # doar cel al rotirii reușite
        self.assertEqual(inainte, self.toate())
        # Oprit chiar după schimb (înainte de urmărire și de verificarea finală), apoi din nou: nimic de făcut.
        self.setUp()
        inainte = self.toate()
        with self.schimb_cu(dupa=opreste), self.assertRaises(Oprire):
            self.d.roteste_jurnalul(self.ACUM)
        self.assertEqual(inainte, self.toate())
        r = self.d.roteste_jurnalul(self.ACUM)
        self.assertEqual(("nimic", []), (r["rezultat"], r["recuperate"]), r)
        self.assertEqual(inainte, self.toate())
        self.assertEqual([], [p.name for p in self.d.echipa.rglob(".*.tmp")])

    def test_157_fara_schimb_atomic_nu_atinge_jurnalul(self):
        original = self.jurnal.read_bytes()
        with patch.object(dirijor, "schimba_nume", side_effect=OSError(45, "Operation not supported")):
            r = self.d.roteste_jurnalul(self.ACUM)
        self.assertEqual("esuat", r["rezultat"], r)
        self.assertIn("atomic", r["motiv"])
        self.assertEqual(original, self.jurnal.read_bytes())
        self.assertFalse(self.arhiva.exists())
        self.assertEqual([], self.vechi())

    def test_157_capul_schimbat_in_jurnalul_vechi_ajunge_la_de_decis(self):
        agent = open(self.jurnal, "r+b", buffering=0)
        self.addCleanup(agent.close)
        self.assertEqual("rotit", self.d.roteste_jurnalul(self.ACUM)["rezultat"])
        agent.write(b"# Jurnalul echipei COGNITO")
        self.d.roteste_la_veghe(self.ACUM)
        self.assertIn("capul jurnalului", self.d.stare_jurnal()["esuat"]["motiv"])
        self.assertTrue(any("capul jurnalului" in x for x in self.d.de_decis()))
        with patch.object(dirijor.time, "time", return_value=time.time() + 10 * 24 * 3600):
            self.d.roteste_la_veghe(self.ACUM)
        self.assertEqual(1, len(self.vechi()))                            # păstrat până îl vede cineva
        # Sarcina 160: nici rotirea reușită următoare nu-l șterge (e marcat de păstrat).
        self.jurnal.write_text(self.jurnal.read_text(encoding="utf-8")
                               + "\n## 2026-11-20 10:00 — A → B: veche\nV.\n", encoding="utf-8")
        r = self.d.roteste_jurnalul(self.ACUM)
        self.assertEqual(("rotit", 0), (r["rezultat"], r.get("sterse", 0)), r)
        self.assertEqual(2, len(self.vechi()))

    def test_157_jurnalul_vechi_nepus_inapoi_apare_la_de_decis(self):
        agent = open(self.jurnal, "ab", buffering=0)
        self.addCleanup(agent.close)
        self.d.roteste_jurnalul(self.ACUM)
        agent.write(("\n" + self.NOUA).encode())
        self.assertEqual([], self.d.jurnale_vechi_neprivite())
        self.assertEqual(1, len(self.d.jurnale_vechi_neprivite(dupa=0)))
        self.d.roteste_jurnalul(self.ACUM)                                # „nimic de mutat”, dar îl pune înapoi
        self.assertEqual([], self.d.jurnale_vechi_neprivite(dupa=0))
        self.assertEqual(self.NOUA, self.intrari(self.jurnal)[-1])

    def test_157_corectarea_orei_din_titlu_asteapta_rotirea(self):
        """indreapta_ora_jurnal rescrie jurnalul: ține același lacăt ca rotirea."""
        intrat = threading.Event()
        rezultat = {}
        with dirijor.lacat(self.d.stari / "jurnal.lock"):
            t = threading.Thread(target=lambda: (intrat.set(), rezultat.setdefault(
                "nota", self.d.indreapta_ora_jurnal("1", {"incercari": []}))))
            t.start()
            intrat.wait(5)
            time.sleep(0.1)
            self.assertTrue(t.is_alive())
        t.join(5)
        self.assertFalse(t.is_alive())


class ProbeNotaAgentului(unittest.TestCase):
    def test_255_comanda_raportului_din_nota_merge_si_rulata_de_mana(self):
        """Comanda `adauga-raport` din nota agentului își poartă COGNITO_ROOT: merge și dintr-un shell fără mediul
        dirijorului, iar raportul ajunge în jurnalul atelierului, nu în Echipa veche."""
        tmp = tempfile.TemporaryDirectory(prefix="cognito-255-", dir="/tmp")
        self.addCleanup(tmp.cleanup)
        radacina = Path(tmp.name).resolve()
        atelier, cognito = radacina / "Atelier Probă", radacina / "Cognito Probă"   # cu spațiu: citarea contează
        echipa, veche = atelier / "Echipa", cognito / "Echipa"
        (echipa / "Coada").mkdir(parents=True)
        (veche / "Coada").mkdir(parents=True)
        (atelier / dirijor.MARCAJ_ATELIER).write_text("Atelierul Cognito (probă).\n")
        for nume in ("dirijor.py", "estimari.py", "impartire.py", "modele.json"):
            shutil.copyfile(ECHIPA_SURSA / nume, echipa / nume)
        (echipa / "Jurnal.md").write_text("# Jurnalul atelierului\n")
        (veche / "Jurnal.md").write_text("# Jurnalul vechi\n")
        jurnal_vechi = (veche / "Jurnal.md").read_bytes()
        with patch.object(dirijor, "SCRIPT", echipa / "dirijor.py"), \
             patch.object(dirijor, "COGNITO_CONFIGURAT", str(cognito)), patch.object(dirijor, "COGNITO", cognito):
            nota = dirijor.Dirijor(cognito).nota_atelier()
        comanda = re.search(r"`([^`]*adauga-raport)`", nota)[1]
        self.assertTrue(comanda.startswith(f"COGNITO_ROOT={shlex.quote(str(cognito))} "), comanda)
        mediu = {k: v for k, v in os.environ.items() if k not in (dirijor.VAR_COGNITO, dirijor.VAR_ECHIPA)}
        mediu["PYTHONDONTWRITEBYTECODE"] = "1"
        raport = "## 2026-12-13 14:00 — Claude → Claude (Octopus): sarcina 255\n\nProbă 255, de mână.\n"
        r = subprocess.run(["/bin/sh", "-c", comanda], input=raport, text=True, capture_output=True,
                           cwd=radacina, env=mediu, timeout=60)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("Probă 255, de mână.", (echipa / "Jurnal.md").read_text())
        self.assertEqual(jurnal_vechi, (veche / "Jurnal.md").read_bytes())


class ProbeOra(unittest.TestCase):
    """Sarcina 236: ora scrisă și afișată de dirijor e ora României și într-un proces în UTC (VM-ul lui Octopus),
    iar ora care se repetă la trecerea la ora de iarnă nu strică îndreptarea titlurilor din jurnal."""
    COD = r'''
import sys, tempfile
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, sys.argv[1])
import dirijor as d
U = lambda *a: datetime(*a, tzinfo=timezone.utc).timestamp()
def titlu(t, inceput, durata):
    e = Path(tempfile.mkdtemp(prefix="cognito-ora-", dir="/tmp"))
    (e / "Jurnal.md").write_text(f"# J\n\n## {t} — Claude → Claude (Octopus): sarcina 7\n\nraport\n")
    d.Dirijor._indreapta_ora_jurnal(SimpleNamespace(echipa=e), "7", {"incercari": [{"inceput": inceput, "durata": durata}]})
    return (e / "Jurnal.md").read_text().splitlines()[2][3:19]
print(d.ora_scurta(U(2026, 12, 12, 16, 50), U(2026, 12, 12, 17, 0)))
print(d.ora_scurta(U(2027, 7, 1, 21, 30), U(2027, 7, 1, 21, 40)))
# Sarcina 246: fusul se simulează (iarnă, vară, cele două treceri), nu se ia din ziua în care rulează proba.
for m in (U(2026, 12, 12, 16, 50), U(2027, 7, 1, 12, 0), U(2027, 3, 28, 0, 59), U(2027, 3, 28, 1, 0),
          U(2027, 10, 31, 0, 59), U(2027, 10, 31, 1, 0)):
    d.time = SimpleNamespace(time=lambda m=m: m, monotonic=__import__("time").monotonic, sleep=__import__("time").sleep)
    print(d.ora_sursa()[-5:] + "/" + d.ora_sursa(m)[-5:])
import time as _t; d.time = _t
print(titlu("2026-12-12 18:50", U(2026, 12, 12, 16, 40), 900))
print(titlu("2026-12-12 16:50", U(2026, 12, 12, 16, 40), 900))
print(titlu("2027-10-31 03:45", U(2027, 10, 31, 0, 40), 2400))
print(titlu("2027-03-28 04:05", U(2027, 3, 28, 0, 50), 1200))
# Sarcina 246: 03:05 nu există pe 28.03.2027 (03:00 sare la 04:00): titlul se îndreaptă la sfârșitul încercării.
print(titlu("2027-03-28 03:05", U(2027, 3, 28, 0, 55), 1200))
# Sarcina 246: reluarea după limită, în ora repetată toamna, în fusul procesului (al CLI-ului).
toamna = {"Europe/Bucharest": (U(2027, 10, 31, 0, 50), "03:10"), "UTC": (U(2027, 10, 31, 0, 50), "01:10"),
          "America/New_York": (U(2027, 11, 7, 5, 50), "01:10")}[sys.argv[2]]
print(round((d.reluare_la("Try again at " + toamna[1], toamna[0]) - toamna[0]) / 60))
'''

    def test_236_ora_romaniei_in_orice_fus(self):
        for fus in ("UTC", "Europe/Bucharest", "America/New_York"):
            with self.subTest(fus=fus):
                r = subprocess.run([sys.executable, "-c", self.COD, str(SCRIPT.parent), fus], capture_output=True,
                                   text=True, env={**os.environ, "TZ": fus}, timeout=60)
                self.assertEqual(0, r.returncode, r.stderr)
                linii = r.stdout.split()
                self.assertEqual(["18:50", "00:30"], linii[:2])
                self.assertEqual(["+0200/+0200", "+0300/+0300", "+0200/+0200", "+0300/+0300", "+0300/+0300",
                                  "+0200/+0200"], linii[2:8])
                self.assertEqual(["2026-12-12", "18:50", "2026-12-12", "18:55", "2027-10-31", "03:45",
                                  "2027-03-28", "04:05", "2027-03-28", "04:15"], linii[8:18])
                # Prima 03:10 după 03:50 (ora de vară) e 03:10 ora de iarnă, peste 20 de minute (nu peste o zi).
                self.assertEqual({"Europe/Bucharest": "20", "UTC": "20", "America/New_York": "20"}[fus], linii[18])



class ProbeComunicare(unittest.TestCase):
    """Sarcina 318: rapoartele în raport.md și Rapoarte.jsonl, mesajele prin lacăt, „nimic nou”, un singur Octopus."""
    setUp = ProbeDirijor.setUp
    executabil = ProbeDirijor.executabil
    apeluri = ProbeDirijor.apeluri

    def lucrare(self, nr, titlu="Probă", nume="proba", cod='Path(os.environ["COGNITO_RAPORT"]).write_text("Raportul meu.\\n")\n'):
        (self.dosar / "lucru.py").write_text(cod)
        os.environ["COGNITO_PROBA_LUCRU"] = str(self.dosar / "lucru.py")
        self.addCleanup(os.environ.pop, "COGNITO_PROBA_LUCRU", None)
        (self.d.coada / f"{nr}-{nume}.md").write_text(
            f"Lucrător: claude\nEfort: high\nDosar: {self.dosar}\n\n# Sarcina {nr}: {titlu}\n")

    def test_318_raportul_merge_in_raport_md_si_in_rapoarte(self):
        jurnal = self.d.echipa / "Jurnal.md"
        jurnal.write_text("# Jurnal\n\n## 2026-12-13 10:00 — codex → octopus: ceva\n\nx\n")
        inainte = jurnal.read_bytes()
        os.environ["COGNITO_PROBA"] = "andrei"
        self.addCleanup(os.environ.__setitem__, "COGNITO_PROBA", "succes")
        self.lucrare("1", "Lucrarea simulată")
        self.assertEqual(self.d.ruleaza("1"), 0)
        st = self.d.citeste_stare("1")
        self.assertEqual((st["faza"], st["raport_nou"]), ("publicat", True))
        self.assertEqual((self.d.stari / "1/raport.md").read_text(), "Raportul meu.\n")
        self.assertEqual(jurnal.read_bytes(), inainte)                            # jurnalul nu se schimbă
        randuri = [json.loads(x) for x in (self.d.echipa / "Rapoarte.jsonl").read_text().splitlines()]
        self.assertEqual(len(randuri), 1)
        r = randuri[0]
        self.assertEqual({"sarcina", "agent", "model", "ora", "titlu", "pentru_andrei", "cale", "id", "la"}, set(r))
        self.assertEqual((r["sarcina"], r["agent"], r["titlu"], r["cale"]),
                         ("1", "claude", "Lucrarea simulată", "Echipa/Coada/stare/1/raport.md"))
        self.assertEqual(r["pentru_andrei"], "Tyto nou arată explicațiile. Nu ai nimic de făcut.")
        self.assertRegex(r["ora"], r"^\d{4}-\d\d-\d\d \d\d:\d\d$")
        pagina = self.d.stare().read_text()
        self.assertIn("· Claude · Lucrarea simulată: Tyto nou arată explicațiile.", pagina)
        tablou = json.loads((self.d.stari / "tablou.json").read_text())
        self.assertEqual(tablou["ultimele_lucrari"][0]["raport"], "Echipa/Coada/stare/1/raport.md")
        # O a doua publicare (de pildă după o oprire) nu dublează rândul.
        self.d.inregistreaza_raportul(self.d.sarcina("1"), st)
        self.assertEqual(len((self.d.echipa / "Rapoarte.jsonl").read_text().splitlines()), 1)

    def test_318_fara_raport_md_raportul_e_raspunsul_final(self):
        self.lucrare("1", cod="pass\n")
        self.assertEqual(self.d.ruleaza("1"), 0)
        text = (self.d.stari / "1/raport.md").read_text()
        self.assertIn("Rezultat Claude", text)

    def test_318_scrierea_directa_in_jurnal_opreste_lucrarea(self):
        jurnal = self.d.echipa / "Jurnal.md"
        jurnal.write_text("# Jurnal\n")
        self.lucrare("1", cod=f'open({str(jurnal)!r}, "a").write("\\n## 2026-12-13 10:00 — Claude → Octopus: sarcina 1\\n\\nraport\\n")\n'
                     'Path(os.environ["COGNITO_RAPORT"]).write_text("r\\n")\n')
        self.assertEqual(self.d.ruleaza("1"), 1)
        st = self.d.citeste_stare("1")
        self.assertEqual(st["faza"], "neconfirmat")
        self.assertIn("a scris direct în Echipa/Jurnal.md", st["motiv"])
        self.assertFalse((self.d.echipa / "Rapoarte.jsonl").exists())
        # Un mesaj trimis prin lacăt (adauga-mesaj) care numește lucrarea nu o oprește.
        self.lucrare("2", cod='import subprocess, sys\n'
                     f'subprocess.run([sys.executable, {str(dirijor.SCRIPT)!r}, "--dosar", {str(self.dosar)!r}, "adauga-mesaj"],'
                     ' input="## 2026-12-13 10:05 — claude-code → octopus: sarcina 2, o întrebare\\n\\nx\\n", text=True, check=True)\n'
                     'Path(os.environ["COGNITO_RAPORT"]).write_text("r\\n")\n')
        self.assertEqual(self.d.ruleaza("2"), 0)
        self.assertIn("sarcina 2, o întrebare", jurnal.read_text())
        # După controlul lui Andrei, `reia --forteaza` publică prima lucrare fără un nou apel al agentului.
        apeluri = len(self.apeluri())
        with patch.object(self.d, "adauga"):
            self.d.reia("1", forteaza=True)
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
        self.assertEqual(len(self.apeluri()), apeluri)

    def test_318_nimic_nou_nu_apare_si_capitolul_se_aduna_la_import(self):
        os.environ["COGNITO_PROBA"] = "nimic"
        self.addCleanup(os.environ.__setitem__, "COGNITO_PROBA", "succes")
        for nr, nume in (("1", "banescu-c5-explicatii-scriere"), ("2", "banescu-c5-explicatii-verificare")):
            self.lucrare(nr, f"Bănescu c5 — {nume}", nume)
            self.assertEqual(self.d.ruleaza(nr), 0)
        self.assertNotIn("nimic nou", self.d.stare().read_text())
        self.lucrare("3", "Bănescu c5 — explicații, import", "banescu-c5-explicatii-import",
                     cod='Path(os.environ["COGNITO_RAPORT"]).write_text("Am importat 39 de grile cu explicații.\\n")\n')
        self.assertEqual(self.d.ruleaza("3"), 0)
        pagina = self.d.stare().read_text()
        self.assertNotIn("nimic nou", pagina)
        self.assertIn("· dirijorul · Bănescu, capitolul 5: Bănescu, capitolul 5: 39 de grile cu explicații, "
                      "în aplicație", pagina)
        capitol = [json.loads(x) for x in (self.d.echipa / "Rapoarte.jsonl").read_text().splitlines()][-1]
        self.assertEqual((capitol["fel"], capitol["capitol"], capitol["sarcini"]), ("capitol", "banescu-c5", ["1", "2", "3"]))

    def test_318_comite_raportul_si_rapoartele(self):
        def git(*args):
            return subprocess.run(["git", "-C", str(self.dosar), *args], check=True, capture_output=True,
                                  text=True).stdout
        (self.d.echipa / "Jurnal.md").write_text("# Jurnal\n")
        git("add", "-A")
        git("commit", "-qm", "jurnal")
        self.lucrare("1")
        self.assertEqual(self.d.ruleaza("1"), 0)
        self.assertEqual(git("log", "-1", "--format=%s").strip(), "Raportul lucrării 1 (Probă)")
        self.assertEqual(sorted(git("show", "--name-only", "--format=", "HEAD").split()),
                         ["Echipa/Coada/stare/1/raport.md", "Echipa/Rapoarte.jsonl"])

    def test_318_mesaj_prin_unealta_titlu_limita_si_scrieri_simultane(self):
        jurnal = self.d.echipa / "Jurnal.md"
        jurnal.write_text("# Jurnal\n\nCap.\n")
        acum = datetime(2026, 12, 13, 22, 5, tzinfo=dirijor.FUS)
        r = self.d.scrie_mesaj("codex", "Octopus", "o întrebare", "Rândul unu.\nRândul doi.", acum=acum)
        self.assertEqual((r["titlu"], r["intrare"]), ("2026-12-13 22:05 — codex → octopus: o întrebare", 1))
        self.assertTrue(jurnal.read_text().endswith(
            "\n\n## 2026-12-13 22:05 — codex → octopus: o întrebare\n<!-- id: 1 -->\n\nRândul unu.\nRândul doi.\n"))
        inainte = jurnal.read_bytes()
        for text, motiv in (("\n".join(f"r{i}" for i in range(9)), "9 rânduri"),
                            ("## 2026-12-13 22:00 — codex → octopus: titlu de mână\nx", "Corpul nu are titluri"),
                            ("x", "Destinatar necunoscut")):
            with self.subTest(motiv=motiv), self.assertRaisesRegex(ValueError, motiv.split()[0]):
                self.d.scrie_mesaj("codex", "nimeni" if motiv.startswith("Dest") else "toți", "s", text)
        self.assertEqual(jurnal.read_bytes(), inainte)
        with self.assertRaisesRegex(ValueError, "Expeditor"):
            self.d.scrie_mesaj("gpt", "toți", "s", "x")
        # Opt rânduri trec; „toți” rămâne cu diacritice în titlu.
        self.d.scrie_mesaj("agy", "toți, codex", "opt", "\n".join(f"r{i}" for i in range(8)))
        self.assertIn("— agy → toți, codex: opt\n", jurnal.read_text())
        # Două procese scriu deodată, de câte 20 de ori: nicio intrare pierdută sau amestecată.
        cod = ("import sys; sys.path.insert(0, sys.argv[1]); import dirijor; from pathlib import Path\n"
               "d = dirijor.Dirijor(Path(sys.argv[2]))\n"
               "for i in range(20): d.scrie_mesaj(sys.argv[3], 'toți', f'{sys.argv[3]} {i}', f'text {i}')\n")
        procese = [subprocess.Popen([sys.executable, "-c", cod, str(ECHIPA_SURSA), str(self.dosar), cine])
                   for cine in ("codex", "agy")]
        self.assertEqual([p.wait(60) for p in procese], [0, 0])
        intrari = dirijor.intrari_simple(jurnal.read_text())
        for cine in ("codex", "agy"):
            self.assertEqual(sorted(i for i in range(20) if any(x.split("\n")[0].endswith(f": {cine} {i}") and
                                                                x.endswith(f"text {i}") for x in intrari)),
                             list(range(20)))
        # Sarcina 336: fiecare intrare are identificatorul ei, dat o singură dată, în ordinea scrierii.
        self.assertEqual([dirijor.id_intrare(x) for x in dirijor.bucati_jurnal(jurnal.read_text())[1]],
                         list(range(1, 43)))
        self.assertEqual(self.d.stare_jurnal()["contor"], 42)

    def numere(self):
        return [n for n, _ in self.d.intrari_numerotate()]

    def test_336_readit_dupa_rotire_cu_identificatorul_stabil(self):
        """Proba lui Codex din 319: citește 3, rotește doar intrarea 1, scrie un mesaj nou, citește de la 3."""
        jurnal = self.d.echipa / "Jurnal.md"
        vechi = ("## 2026-12-01 10:00 — octopus → codex: veche\n\nveche\n\n")                # 1, de rotit
        jurnal.write_text("# Jurnal\n\n" + vechi +
                          "## 2026-12-13 10:05 — octopus → agy: altcuiva\n\nx\n\n"             # 2
                          "## 2026-12-13 10:10 — octopus → codex: citită\n\ny\n")              # 3
        inainte = jurnal.read_bytes()
        r = self.d.jurnal_pentru("codex", 2)
        self.assertEqual(([x["intrare"] for x in r["intrari"]], r["urmatorul_de_la"]), ([3], 3))
        self.assertEqual(jurnal.read_bytes(), inainte)                       # citirea nu scrie nimic
        self.assertFalse((self.d.stari / "jurnal.json").exists())

        def roteste(acum):
            os.utime(jurnal, (time.time() - 3600, time.time() - 3600))
            with patch.object(dirijor, "JURNAL_URMARIRE", 0):
                return self.d.roteste_jurnalul(acum)
        rotire = roteste(datetime(2026, 12, 13, 12, 0))
        self.assertEqual((rotire["rezultat"], rotire["mutate"]), ("rotit", 1), rotire)
        # Intrarea veche a plecat în arhivă octet cu octet; cele rămase își păstrează numerele.
        self.assertEqual(dirijor.citeste_arhiva((self.d.echipa / "Jurnal_arhiva/2026-12.md").read_bytes())[1], [vechi])
        self.assertEqual(self.numere(), [2, 3])
        ora = datetime(2026, 12, 13, 11, 0, tzinfo=dirijor.FUS)
        self.assertEqual(self.d.scrie_mesaj("agy", "codex", "nou", "z", acum=ora)["intrare"], 4)
        r = self.d.jurnal_pentru("codex", 3)
        self.assertEqual(([x["intrare"] for x in r["intrari"]], r["urmatorul_de_la"]), ([4], 4))
        self.assertEqual(r["intrari"][0]["text"].split("\n")[1:], ["", "z"])        # fără rândul identificatorului
        self.assertEqual([x["intrare"] for x in self.d.jurnal_pentru("codex", 0)["intrari"]], [3, 4])
        cli = subprocess.run([sys.executable, str(dirijor.SCRIPT), "--dosar", str(self.dosar), "jurnal",
                              "--pentru", "codex", "--de-la", "3"], capture_output=True, text=True)
        self.assertEqual(cli.returncode, 0, cli.stderr)
        self.assertIn("<!-- intrarea 4 -->", cli.stdout)
        self.assertNotIn("citită", cli.stdout)
        self.assertIn("Data viitoare: --de-la 4.", cli.stderr)
        # A doua rotire mută și mesajul nou: identificatorul lui pleacă odată cu el în arhivă.
        rotire = roteste(datetime(2026, 12, 25, 12, 0))
        self.assertEqual((rotire["rezultat"], rotire["mutate"]), ("rotit", 3), rotire)
        self.assertIn("<!-- id: 4 -->", (self.d.echipa / "Jurnal_arhiva/2026-12.md").read_text())
        self.assertEqual(self.d.scrie_mesaj("octopus", "codex", "după", "w")["intrare"], 5)
        self.assertEqual([x["intrare"] for x in self.d.jurnal_pentru("codex", 4)["intrari"]], [5])

    def test_336_numerotarea_intrarilor_vechi_o_singura_data(self):
        jurnal = self.d.echipa / "Jurnal.md"
        # Numărul vechi al uneltei `jurnal`: al câtelea rând „## ” e titlul (și cele din cap sau din cod se numără).
        jurnal.write_text("# Jurnal\n\n## Reguli fără săgeată\n\nx\n\n"
                          "## 2026-12-13 10:00 — codex → octopus: unu\n\n```\n## în cod\n```\n\n"
                          "## 2026-12-13 10:01 — octopus → codex: doi\n\ny\n")
        self.assertEqual(self.numere(), [2, 4])
        self.assertEqual([x["intrare"] for x in self.d.jurnal_pentru("codex", 2)["intrari"]], [4])
        self.assertFalse((self.d.stari / "jurnal.json").exists())               # citirea n-a scris nimic
        # Prima scriere sub lacăt le salvează așa (în jurnal.json, textul rămâne), apoi continuă după cel mai mare.
        inainte = jurnal.read_text()
        self.assertEqual(self.d.scrie_mesaj("agy", "toți", "trei", "z")["intrare"], 5)
        self.assertTrue(jurnal.read_text().startswith(inainte))
        self.assertEqual(self.numere(), [2, 4, 5])
        stare = self.d.stare_jurnal()
        self.assertEqual((stare["contor"], sorted(sum(stare["fara_id"].values(), []))), (5, [2, 4]))
        # O intrare scrisă direct (fără identificator) primește următorul număr, la fel la citire și la scriere.
        with jurnal.open("a") as f:
            f.write("\n## 2026-12-13 10:03 — codex → octopus: direct\n\nw\n")
        self.assertEqual(self.numere(), [2, 4, 5, 6])
        self.assertEqual(self.d.scrie_mesaj("octopus", "codex", "patru", "v")["intrare"], 7)
        self.assertEqual(self.numere(), [2, 4, 5, 6, 7])
        # Două intrări identice, scrise direct, primesc numere diferite, în ordine.
        dubla = "## 2026-12-13 10:04 — codex → octopus: la fel\n\nt\n"
        with jurnal.open("a") as f:
            f.write("\n" + dubla + "\n" + dubla)
        self.assertEqual(self.d.scrie_mesaj("agy", "toți", "după dublă", "u")["intrare"], 10)
        self.assertEqual(self.numere(), [2, 4, 5, 6, 7, 8, 9, 10])
        # Un identificator scris de mână în `adauga-mesaj` se înlocuiește cu cel din contor.
        self.assertEqual(self.d.adauga_mesaj("## 2026-12-13 10:05 — agy → toți: fals\n<!-- id: 1 -->\n\nu\n"), 11)
        self.assertIn("agy → toți: fals\n<!-- id: 11 -->\n\nu\n", jurnal.read_text())
        # O scriere directă care numește o lucrare rămâne scriere directă și după ce primește numărul.
        with jurnal.open("a") as f:
            f.write("\n## 2026-12-13 10:06 — octopus → codex: sarcina 5 veche\n\nx\n")
        stare = {"jurnal_la_pornire": self.d.amprente_intrarilor("5")}
        with jurnal.open("a") as f:
            f.write("\n## 2026-12-13 10:07 — codex → octopus: sarcina 5 direct\n\ny\n")
        self.assertEqual(self.d.scrie_mesaj("agy", "toți", "altceva", "z")["intrare"], 14)
        self.assertEqual(self.d.scrieri_directe_in_jurnal(SimpleNamespace(nr="5"), stare),
                         ["## 2026-12-13 10:07 — codex → octopus: sarcina 5 direct"])
        # O rotire care salvează o stare citită înaintea unei scrieri nu coboară contorul și nu pierde harta.
        harta = self.d.stare_jurnal()["fara_id"]
        self.d.salveaza_stare_jurnal({"zi": "2026-12-13", "contor": 3})
        self.assertEqual(self.d.stare_jurnal(), {"zi": "2026-12-13", "contor": 14, "fara_id": harta})
        self.assertEqual(self.d.scrie_mesaj("agy", "toți", "nouă", "t")["intrare"], 15)

    def test_318_readit_intoarce_doar_intrarile_noi_pentru_destinatar(self):
        jurnal = self.d.echipa / "Jurnal.md"
        jurnal.write_text("# Jurnal\n\n"
                          "## 2026-12-13 10:00 — Claude (Octopus) → Codex: veche\n\nveche\n\n"      # 1
                          "## 2026-12-13 10:05 — Codex → Claude (Octopus): răspunsul meu\n\nx\n\n"  # 2
                          "## 2026-12-13 10:10 — octopus → codex: nouă\n\nnouă\n\n"                  # 3
                          "## 2026-12-13 10:11 — agy → octopus: nu e pentru codex\n\ny\n\n"          # 4
                          "## 2026-12-13 10:12 — Octopus → toți: pentru toți\n\nz\n\n"               # 5
                          "## 2026-12-13 10:13 — codex → toți: a mea\n\nw\n")                        # 6
        r = self.d.jurnal_pentru("codex", 2)
        self.assertEqual([x["intrare"] for x in r["intrari"]], [3, 5])
        self.assertEqual(r["intrari"][0]["text"], "## 2026-12-13 10:10 — octopus → codex: nouă\n\nnouă")
        self.assertEqual(r["urmatorul_de_la"], 6)
        self.assertEqual([x["intrare"] for x in self.d.jurnal_pentru("codex", "mea")["intrari"]], [])
        self.assertEqual([x["intrare"] for x in self.d.jurnal_pentru("octopus", "mea")["intrari"]], [6])
        self.assertEqual([x["intrare"] for x in self.d.jurnal_pentru("octopus", 0)["intrari"]], [2, 4, 6])
        self.assertEqual([x["intrare"] for x in self.d.jurnal_pentru("codex", 0)["intrari"]], [1, 3, 5])
        cli = subprocess.run([sys.executable, str(dirijor.SCRIPT), "--dosar", str(self.dosar), "jurnal",
                              "--pentru", "codex", "--de-la", "2"], capture_output=True, text=True)
        self.assertEqual(cli.returncode, 0, cli.stderr)
        self.assertIn("nouă", cli.stdout)
        self.assertIn("pentru toți", cli.stdout)
        self.assertNotIn("nu e pentru codex", cli.stdout)
        self.assertNotIn("veche", cli.stdout)

    def test_318_capul_jurnalului_primeste_randurile(self):
        jurnal = self.d.echipa / "Jurnal.md"
        jurnal.write_text("# J\n\nText.\n\n**Reguli**\n- **Titlul.** x\n- **„readit”** = vechi.\n- **Alta.**\n\n"
                          "## 2026-12-13 10:00 — A → B: x\n\ny\n")
        self.assertTrue(self.d.pune_capul_jurnalului())
        text = jurnal.read_text()
        self.assertIn(dirijor.CAP_JURNAL_RAPOARTE + "\n" + dirijor.CAP_JURNAL_READIT + "\n- **Alta.**", text)
        self.assertNotIn("= vechi", text)
        self.assertTrue(text.endswith("## 2026-12-13 10:00 — A → B: x\n\ny\n"))
        self.assertFalse(self.d.pune_capul_jurnalului())

    depozit_cognito = ProbeDirijor.depozit_cognito

    def test_318_codex_in_copie_scrie_raportul_in_copie(self):
        git = self.depozit_cognito('assert Path(os.environ["COGNITO_RAPORT"]).parent.resolve().is_relative_to(Path.cwd().resolve())\n'
                                   'Path(os.environ["COGNITO_RAPORT"]).write_text("raport din copie\\n")\n'
                                   'Path("Echipa/nou.md").write_text("nou\\n")\n')
        inainte = (self.d.echipa / "Jurnal.md").read_bytes()
        (self.d.coada / "1-proba.md").write_text(
            f"Lucrător: codex\nEfort: high\nDosar: {self.dosar}\nSchimbă: Echipa/nou.md\n\n# Probă\n")
        self.assertEqual(self.d.ruleaza("1"), 0, self.d.citeste_stare("1").get("motiv"))
        self.assertEqual(self.d.citeste_stare("1")["faza"], "publicat")
        self.assertEqual((self.d.stari / "1/raport.md").read_text(), "raport din copie\n")
        self.assertEqual((self.d.echipa / "Jurnal.md").read_bytes(), inainte)
        self.assertEqual(git("log", "-2", "--format=%s").splitlines(), ["Raportul lucrării 1 (Probă)", "Probă (sarcina 1)"])
        self.assertEqual(sorted(git("show", "--name-only", "--format=", "HEAD").split()),
                         ["Echipa/Coada/stare/1/raport.md", "Echipa/Rapoarte.jsonl"])

    def test_318_rotirea_cu_un_scriitor_concurent_prin_unealta_nu_pierde_nimic(self):
        jurnal = self.d.echipa / "Jurnal.md"
        vechi = "".join(f"## 2026-11-{z:02d} 10:00 — codex → octopus: vechi {z}\n\nv{z}\n\n" for z in range(1, 21))
        jurnal.write_text("# Jurnal\n\nCap.\n\n" + vechi, encoding="utf-8")
        os.utime(jurnal, (time.time() - 3600, time.time() - 3600))          # scris demult, nu chiar acum
        acum = datetime(2026, 12, 13, 12, 0)
        cod = ("import sys, time; sys.path.insert(0, sys.argv[1]); import dirijor; from pathlib import Path\n"
               "d = dirijor.Dirijor(Path(sys.argv[2]))\n"
               "for i in range(40):\n    d.scrie_mesaj('agy', 'toți', f'nou {i}', f'text {i}'); time.sleep(0.005)\n")
        scriitor = subprocess.Popen([sys.executable, "-c", cod, str(ECHIPA_SURSA), str(self.dosar)])
        rezultate = []
        with patch.object(dirijor, "JURNAL_URMARIRE", 0):
            while scriitor.poll() is None:
                rezultate.append(self.d.roteste_jurnalul(acum, proba=True)["rezultat"])
                r = self.d.roteste_jurnalul(acum)
                rezultate.append(r["rezultat"])
                if r["rezultat"] == "renuntat":
                    self.assertIn("folosit de alt proces", r["motiv"])     # lacătul ținut de scriitor, nu liniștea
        self.assertEqual(scriitor.wait(60), 0)
        self.assertIn("rotit", rezultate)
        self.assertNotIn("esuat", rezultate)
        toate = dirijor.intrari_simple(jurnal.read_text())
        for f in (self.d.echipa / "Jurnal_arhiva").glob("*.md"):
            toate += dirijor.intrari_simple(f.read_text())
        titluri = [x.split("\n")[0] for x in toate]
        for z in range(1, 21):
            self.assertEqual(sum(t.endswith(f": vechi {z}") for t in titluri), 1, z)
        for i in range(40):
            self.assertEqual(sum(t.endswith(f": nou {i}") for t in titluri), 1, i)

    def test_318_un_singur_octopus(self):
        acum = 1_800_000_000
        self.assertEqual(self.d.ia_octopus("a", "claude-ai", acum=acum)[0], True)
        ok, alt = self.d.ia_octopus("b", "claude-ai", acum=acum + 60)
        self.assertEqual((ok, alt["sesiune"]), (False, "a"))
        self.assertTrue(self.d.ia_octopus("a", acum=acum + 120)[0])                   # o acțiune îl ține viu
        self.assertFalse(self.d.ia_octopus("b", acum=acum + 120 + 29 * 60)[0])
        self.assertTrue(self.d.ia_octopus("b", acum=acum + 120 + 30 * 60)[0])          # expiră la 30 de minute
        ok, date = self.d.ia_octopus("a", preia=True, acum=acum + 120 + 31 * 60)
        self.assertEqual((ok, date["sesiune"], date["preluat_de_la"]["sesiune"]), (True, "a", "b"))

if __name__ == "__main__":
    unittest.main()
