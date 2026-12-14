#!/usr/bin/env python3
"""Proba MCP Cognito (sarcina 55): serverul pornit ca proces, pe o copie (--dosar) în /tmp."""
import json
import os
from contextlib import nullcontext
from datetime import datetime
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from test_sprijin import ECHIPA_PROBA, init_git

SERVER = ECHIPA_PROBA / "mcp_cognito.py"
TABLOU = {
    "actualizat": "2026-12-11T21:00:00+02:00", "pauza": False,
    "de_decis": [{"fel": "reia", "sarcina": "8", "titlu": "Fără scrieri", "text": "`8-x` a eșuat"}],
    "agenti": [{"agent": "claude", "nume": "Claude", "acum": {"stare": "liber"}}],
    "coada": {"stare": "Running", "automat": False, "joburi": []},
    "ultimele_lucrari": [{"sarcina": "6", "pentru_andrei": "Gata, nimic de făcut."}],
}


class ProbeMcp(unittest.TestCase):
    def setUp(self):
        self.dosar = Path(tempfile.mkdtemp(prefix="cognito-mcp-", dir="/tmp")).resolve()
        self.addCleanup(shutil.rmtree, self.dosar, True)
        self.coada = self.dosar / "Echipa/Coada"
        (self.coada / "ciorne").mkdir(parents=True)
        (self.coada / "stare/8").mkdir(parents=True)
        (self.coada / "_comun.md").write_text("Reguli de probă.\n", encoding="utf-8")
        (self.coada / "stare/tablou.json").write_text(json.dumps(TABLOU, ensure_ascii=False), encoding="utf-8")
        (self.coada / "8-x.md").write_text(f"Lucrător: claude\nEfort: high\nDosar: {self.dosar}\n\n# Sarcina 8: X\n\nText.\n",
                                           encoding="utf-8")
        (self.coada / "stare/8/stare.json").write_text(json.dumps(
            {"faza": "esuat", "lucrator": "claude", "inceput": 1797000000.0, "pentru_andrei": "A eșuat; reia-o.",
             "incercari": [{"id": "a", "rezultat": "esec", "tokeni": 12}]}), encoding="utf-8")
        (self.coada / "ciorne/12-o-ciorna.md").write_text(
            f"Lucrător: codex\nEfort: high\nDosar: {self.dosar}\n\n# Sarcina 12: O ciornă\n", encoding="utf-8")
        (self.dosar / "Echipa/Jurnal.md").write_text(
            "# Jurnal\n\n## 2026-12-10 — A → B: unu\nText unu.\n\n## 2026-12-11 — B → A: doi\nText doi.\n",
            encoding="utf-8")
        init_git(self.dosar)
        # Programele din afară, înlocuite: fără Pueue, fără ccusage, fără notificări, fără CodexBar.
        binare = self.dosar / "bin"
        binare.mkdir()
        for nume, sursa in (("pueue", "import sys; print('pueue lipsește în probă', file=sys.stderr); sys.exit(1)"),
                            ("pueued", "import sys; sys.exit(1)"), ("agy", "import sys; sys.exit(1)"),
                            ("ccusage", "print('{}')"), ("osascript", "pass"), ("pgrep", "raise SystemExit(1)")):
            (binare / nume).write_text(f"#!{sys.executable}\n{sursa}\n")
            (binare / nume).chmod(0o700)
        env = dict(os.environ, PATH=f"{binare}:{os.environ['PATH']}", COGNITO_FARA_ANUNT="1",
                   COGNITO_FARA_PANOU="1", COGNITO_CODEXBAR="")
        env.pop("COGNITO_MCP_DOAR_CITIRE", None)
        self.env = env
        # În această probă montăm clasa autorizată folosită de punte pe un flux stdio de test.
        program = ("import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); "
                   "from mcp_cognito import Cognito, serveste_stdio; "
                   "serveste_stdio(Cognito(Path(sys.argv[2]), doar_citire=False))")
        self.proces = subprocess.Popen([sys.executable, "-B", "-c", program, str(SERVER.parent), str(self.dosar)],
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                       env=env, cwd=self.dosar)
        self.addCleanup(self.opreste)
        self.id = 0

    def inlocuieste(self, *argumente, **mediu):
        """Sarcina 160: serverul pornit din nou, pe aceeași copie, cu alte opțiuni sau alt mediu."""
        self.opreste()
        self.proces = subprocess.Popen([sys.executable, str(SERVER), "--dosar", str(self.dosar), *argumente],
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                       env={**self.env, **mediu}, cwd=self.dosar)

    def opreste(self):
        if self.proces.poll() is None:
            self.proces.stdin.close()
            try:
                self.proces.wait(timeout=60)
            except subprocess.TimeoutExpired:
                self.proces.kill()
                self.proces.wait()
        self.proces.stdout.close()
        self.proces.stderr.close()

    def trimite(self, mesaj):
        self.proces.stdin.write((json.dumps(mesaj) + "\n").encode())
        self.proces.stdin.flush()

    def cere(self, metoda, params=None):
        self.id += 1
        self.trimite({"jsonrpc": "2.0", "id": self.id, "method": metoda, **({"params": params} if params else {})})
        linie = self.proces.stdout.readline()
        self.assertTrue(linie, self.proces.stderr.read().decode() if self.proces.poll() is not None else "fără răspuns")
        raspuns = json.loads(linie)
        self.assertEqual(self.id, raspuns["id"])
        return raspuns

    def unealta(self, _unealta, **argumente):
        r = self.cere("tools/call", {"name": _unealta, "arguments": argumente})["result"]
        text = r["content"][0]["text"]
        return r["isError"], (json.loads(text) if not r["isError"] else text)

    def initializeaza(self, versiune="2025-06-18"):
        r = self.cere("initialize", {"protocolVersion": versiune, "capabilities": {},
                                     "clientInfo": {"name": "proba", "version": "0"}})["result"]
        self.trimite({"jsonrpc": "2.0", "method": "notifications/initialized"})
        return r

    def test_322_tabloul_raportul_si_statisticile_vin_din_baza(self):
        import atelier_db
        from mcp_cognito import Cognito

        stari = self.coada / "stare"
        echipa = self.coada.parent
        (echipa / "Rapoarte.jsonl").write_text(json.dumps({
            "sarcina": "8", "agent": "claude", "id": "r8", "pentru_andrei": "Probă",
            "cale": "Echipa/Coada/stare/8/raport.md",
        }) + "\n")
        raport = stari / "8/raport.md"
        raport.write_text("Raport din baza atelierului.")
        atelier_db.importa(stari, echipa / "Consum.tsv")
        baza = atelier_db.Baza(stari / "atelier.db")
        baza.salveaza("8", {"faza": "publicat", "lucrator": "claude", "incercari": [
            {"id": "a", "rezultat": "produs", "tokeni": 12, "durata": 60},
        ]})
        tablou = {**TABLOU, "de_decis": [], "actualizat": "2026-12-11T21:00:00+02:00"}
        baza.tablou(tablou)
        # Fișierele vechi rămân pe disc, cu date intenționat diferite.
        raport.write_text("Marcaj vechi.")
        (stari / "tablou.json").write_text("{}")
        (echipa / "Rapoarte.jsonl").write_text("")
        (self.coada / "8-x.md").write_text("# Sarcina 8: X\n")
        with patch.dict(os.environ, {"COGNITO_ATELIER_DB": "1"}):
            cognito = Cognito(self.dosar)

        date = cognito.stare()
        self.assertEqual(date["actualizat"], tablou["actualizat"])
        self.assertEqual(date["statistici"]["tokeni"]["pe_rezultat"], 12)
        with patch.object(cognito.panou, "reimprospateaza"):
            self.assertEqual(cognito.panou.date()["statistici"], date["statistici"])
        lucrare = cognito.sarcina("8")
        self.assertEqual(lucrare["stare"]["faza"], "publicat")
        self.assertIn("Lucrător: claude", lucrare["antet"])
        self.assertEqual(lucrare["raport"]["text"], "Raport din baza atelierului.")
        self.assertEqual((stari / "tablou.json").read_text(), "{}")

    def test_initialize_si_lista(self):
        # Claude Code sondează întâi cu server/discover: refuzul „metodă necunoscută” îl trimite la initialize.
        r = self.cere("server/discover")
        self.assertEqual(-32601, r["error"]["code"])
        r = self.initializeaza()
        self.assertEqual("2025-06-18", r["protocolVersion"])
        self.assertIn("tools", r["capabilities"])
        self.assertEqual("2025-11-25", self.initializeaza("1999-01-01")["protocolVersion"])
        self.assertEqual({}, self.cere("ping")["result"])
        unelte = {u["name"]: u for u in self.cere("tools/list")["result"]["tools"]}
        citiri = {"stare", "sarcina", "jurnal"}
        actiuni = {"porneste_coada", "opreste_coada", "porneste_ciorna", "reia", "reia_dupa_control", "inchide",
                   "sarcina_noua", "confirma_agent", "aproba", "opreste_sarcina", "roteste_jurnalul", "preia_octopus"}
        # Sarcina 318: jurnal_scrie scrie (nu e citire), dar nu schimbă coada (nu e ACȚIUNE).
        self.assertEqual(citiri | actiuni | {"jurnal_scrie"}, set(unelte))
        for nume, u in unelte.items():
            self.assertEqual(nume in citiri, u["annotations"]["readOnlyHint"], nume)
            self.assertEqual(nume in actiuni, u["description"].startswith("ACȚIUNE"), nume)
            self.assertFalse(u["inputSchema"]["additionalProperties"])
        schema = unelte["reia"]["inputSchema"]
        self.assertEqual(schema["required"], ["sarcina"])
        for camp in ("fara_commit", "forteaza"):
            self.assertEqual(schema["properties"][camp]["type"], "boolean")
        self.assertEqual(-32602, self.cere("tools/call", {"name": "bash", "arguments": {}})["error"]["code"])
        self.assertEqual(-32601, self.cere("resources/list")["error"]["code"])
        self.trimite({"jsonrpc": "2.0", "id": 99, "method": "tools/call"})      # fără nume: eroare, nu cădere
        self.assertIn("error", json.loads(self.proces.stdout.readline()))
        self.proces.stdin.write(b"nu e json\n")
        self.proces.stdin.flush()
        self.assertEqual(-32700, json.loads(self.proces.stdout.readline())["error"]["code"])

    def test_208_stdio_are_doar_citiri_si_fara_setari(self):
        for mediu in ({}, {"COGNITO_MCP_DOAR_CITIRE": "0"}):
            with self.subTest(mediu=mediu):
                self.inlocuieste(**mediu)
                self.initializeaza()
                unelte = self.cere("tools/list")["result"]["tools"]
                self.assertEqual({"stare", "sarcina", "jurnal", "jurnal_scrie"}, {u["name"] for u in unelte})
                self.assertTrue(self.unealta("opreste_coada")[0])

    def test_208_stare_nu_scrie_nici_cu_reimprospatare(self):
        self.inlocuieste("--doar-citire")
        self.initializeaza()
        tablou = self.coada / "stare/tablou.json"
        vechi = time.time() - 3600
        os.utime(tablou, (vechi, vechi))
        continut, modificat = tablou.read_bytes(), tablou.stat().st_mtime_ns
        for optiuni in ({}, {"reimprospateaza": True}, {"reimprospateaza": False}):
            with self.subTest(optiuni=optiuni):
                eroare, stare = self.unealta("stare", **optiuni)
                self.assertFalse(eroare, stare)
                self.assertGreaterEqual(stare["vechime_secunde"], 3600)
                self.assertIn("Tabloul salvat e vechi", stare["nota"])
                self.assertEqual((continut, modificat), (tablou.read_bytes(), tablou.stat().st_mtime_ns))
                self.assertFalse((self.dosar / "Echipa/Stare.md").exists())
        tablou.unlink()
        self.assertTrue(self.unealta("stare", reimprospateaza=True)[0])
        self.assertFalse(tablou.exists())

    def test_citiri(self):
        self.initializeaza()
        eroare, stare = self.unealta("stare")
        self.assertFalse(eroare, stare)
        self.assertEqual("8", stare["de_decis"][0]["sarcina"])
        self.assertEqual(["12"], [c["sarcina"] for c in stare["ciorne"]])
        self.assertLess(stare["vechime_secunde"], 30)
        eroare, s = self.unealta("sarcina", numar="8")
        self.assertFalse(eroare, s)
        self.assertEqual(["Lucrător: claude", "Efort: high", f"Dosar: {self.dosar}"], s["antet"])
        self.assertEqual(("coada", "Sarcina 8: X", True), (s["loc"], s["titlu"], s["citibila"]))
        self.assertEqual("A eșuat; reia-o.", s["pentru_andrei"])
        self.assertEqual("esuat", s["stare"]["faza"])
        self.assertTrue(s["stare"]["inceput"].startswith("2026-"))
        self.assertEqual(1, s["stare"]["incercari"]["numar"])
        self.assertEqual("reia", s["de_decis"][0]["fel"])
        self.assertEqual("ciorne", self.unealta("sarcina", numar="12")[1]["loc"])
        self.assertTrue(self.unealta("sarcina", numar="../8")[0])
        self.assertTrue(self.unealta("sarcina", numar="77")[0])
        eroare, j = self.unealta("jurnal", n=1)
        self.assertEqual((2, [{"intrare": 2, "titlu": "2026-12-11 — B → A: doi"}]), (j["din"], j["intrari"]))
        self.assertIn("Nicio intrare arhivată", j["arhiva"])
        # Sarcina 154: rândul despre arhivă; intrările numerotate rămân cele din jurnalul curent.
        (self.dosar / "Echipa/Jurnal_arhiva").mkdir()
        (self.dosar / "Echipa/Jurnal_arhiva/2026-11.md").write_text(
            "# Arhiva\n\n## 2026-11-01 — A → B: veche\nX.\n\n## 2026-11-02 — B → A: veche\nY.\n", encoding="utf-8")
        eroare, j = self.unealta("jurnal", n=1)
        self.assertEqual(2, j["din"])
        self.assertEqual("2 intrări mai vechi în Echipa/Jurnal_arhiva/ (un fișier lunar, AAAA-LL.md)", j["arhiva"])
        self.assertIn("Text unu.", self.unealta("jurnal", intrare=1)[1]["text"])
        self.assertTrue(self.unealta("jurnal", intrare=3)[0])
        self.assertTrue(self.unealta("jurnal", n="5")[0])
        self.assertTrue(self.unealta("stare", comanda="rm -rf /")[0])            # argument necunoscut: refuzat

    def test_302_problemele_antetului_si_ciorna_codex(self):
        from mcp_cognito import Cognito
        panou = Cognito(self.dosar)
        (self.dosar / "Sistem").mkdir()
        (self.dosar / "Sistem/cognito.db").touch()
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript("""
            CREATE TABLE sectiuni(id, sursa, parinte, titlu, pagina_de, pagina_la);
            CREATE TABLE profiluri(id);
            CREATE TABLE profil_continut(profil, sursa, sectiune, pagina_de, pagina_la);
            CREATE TABLE cerinte(id, sectiune);
            CREATE TABLE itemi(id, familie, tip);
            CREATE TABLE surse(id, titlu, autor);
            INSERT INTO surse VALUES ('src', 'Manual', 'Autor');
            INSERT INTO sectiuni VALUES ('src:c1', 'src', NULL, 'Capitolul 1', 1, 10),
                                        ('src:c2', 'src', NULL, 'Capitolul 2', 11, 20);
            INSERT INTO profiluri VALUES ('profil-c1');
            INSERT INTO profil_continut VALUES ('profil-c1', 'src', 'src:c1', NULL, NULL);
            INSERT INTO cerinte VALUES ('cerinta', 'src:c1');
            INSERT INTO itemi VALUES ('src-c1-g01', 'cerinta', 'grila');
        """)
        productie = "Tip: productie\nSursa: src\n"
        antete = {
            "101": (productie + "Pagini: 11-20\nProfil: profil-c1", "de_ce_nu", "profilul e al capitolului Capitolul 1"),
            "102": (productie + "Pagini: 7-14\nProfil: nou", "de_ce_nu", "nu cad într-un capitol"),
            "103": ("Bază separată: da\nScrie în Sistem: da\nSchimbă: Sistem/x",
                    "de_ce_nu", "o lucrare pe copie de date cere doar date; fișierele merg într-o lucrare separată"),
            "104": ("Date separate: registru_apis.json\nScrie în Sistem: da\nSursa: src",
                    "asteapta", "așteaptă producția"),
            "105": ("Dosar: lipseste", "de_ce_nu", "Dosarul sarcinii lipsește"),
            "106": (productie + "Pagini: 1-10\nProfil: nou\n\n# Probă\nID-urile au forma `src-c1-grila-NN`.",
                    "avertismente", "-gNN"),
        }
        def scrie(nr, antet, dosar=self.dosar):
            (self.coada / f"{nr}-proba.md").write_text(
                f"Lucrător: claude\nDosar: {dosar}\n{antet}\n\n# Probă\n")
        for nr, (antet, _, _) in antete.items():
            scrie(nr, antet)
        scrie("107", productie + "Pagini: 1-10\nProfil: nou")
        (self.coada / "ciorne/307-banescu-c5-productie.md").write_text(
            f"{productie}Pagini: 1-10\nProfil: nou\nLucrător: codex\nDosar: {self.dosar}\n\n# Ciornă\n")
        panou.d.salveaza("107", {"faza": "produs"})
        def baza(cale, *, uri):
            self.assertTrue(uri)
            self.assertTrue(cale.endswith("?mode=ro"))
            return db
        with patch("dirijor.sqlite3.connect", side_effect=baza), patch("dirijor.closing", nullcontext):
            for nr, (_, camp, mesaj) in antete.items():
                with self.subTest(nr=nr):
                    raport = panou.sarcina(nr)
                    fragment = raport.get(camp) or ""
                    self.assertIn(mesaj, " ".join(fragment) if isinstance(fragment, list) else fragment)
                    self.assertEqual(camp != "de_ce_nu", raport["citibila"])
            probleme = dict(panou.d.probleme_coada(panou.d.stari_sarcini()))
            self.assertTrue({"101", "102", "103", "105"} <= probleme.keys())
            self.assertNotIn("106", probleme)
            self.assertNotIn("104", panou.d.gata_de_pornire()[0])
            with patch.object(panou.d, "porneste_daemon") as daemon:
                with self.assertRaisesRegex(ValueError, "profilul e al capitolului"):
                    panou.d.adauga(["101"])
                self.assertEqual([], panou.d.adauga(["104"]))
                daemon.assert_not_called()
            self.assertTrue(panou.sarcina("307")["citibila"])
            panou.d.salveaza("107", {"faza": "publicat"})
            self.assertIn("104", panou.d.gata_de_pornire()[0])
        fara_git = self.dosar.parent / "dosar-absent-git"
        with tempfile.TemporaryDirectory(dir=self.dosar.parent, prefix=fara_git.name) as separat:
            scrie("108", "", separat)
            self.assertIn("depozit Git", panou.sarcina("108").get("de_ce_nu", ""))

    def test_actiuni_pe_copie(self):
        self.initializeaza()
        eroare, r = self.unealta("porneste_ciorna", sarcina="12")
        self.assertFalse(eroare, r)
        self.assertIn("Ciorna 12 a intrat în coadă", r["text"])
        self.assertTrue((self.coada / "12-o-ciorna.md").is_file())
        self.assertFalse((self.coada / "ciorne/12-o-ciorna.md").exists())
        # Lista fixă a panoului: doar deciziile din tablou, motivul obligatoriu, fără argumente în plus.
        eroare, text = self.unealta("reia", sarcina="12")
        self.assertTrue(eroare)
        self.assertIn("nu așteaptă această decizie", text)
        self.assertTrue(self.unealta("inchide", sarcina="8", motiv="   ")[0])
        self.assertTrue(self.unealta("porneste_ciorna", sarcina="12; rm -rf ~")[0])
        self.assertTrue(self.unealta("porneste_coada", sarcina="8")[0])
        self.assertTrue(self.unealta("porneste_ciorna", sarcina="99")[0])

    def test_160_doar_citire_nu_ofera_si_refuza_actiunile(self):
        jurnal = (self.dosar / "Echipa/Jurnal.md").read_bytes()
        tablou = (self.coada / "stare/tablou.json").read_bytes()
        stare8 = (self.coada / "stare/8/stare.json").read_bytes()
        cereri = {
            "porneste_coada": {}, "opreste_coada": {}, "porneste_ciorna": {"sarcina": "12"},
            "confirma_agent": {"sarcina": "12", "agent": "codex"},
            "reia": {"sarcina": "8"}, "reia_dupa_control": {"sarcina": "8"},
            "inchide": {"sarcina": "8", "motiv": "m"}, "aproba": {"sarcina": "8", "motiv": "m"},
            "opreste_sarcina": {"sarcina": "8"}, "roteste_jurnalul": {"proba": False}, "roteste_jurnalul ": {},
            "sarcina_noua": {"numar": "58", "nume": "x", "antet": {"Lucrător": "claude"}, "titlu": "X", "text": "Y"},
            "reia  ": {},                                    # și fără argumente: refuzul, nu verificarea lor
        }
        for argumente, mediu in ((["--doar-citire"], {}), ([], {"COGNITO_MCP_DOAR_CITIRE": "1"})):
            with self.subTest(argumente=argumente, mediu=mediu):
                self.inlocuieste(*argumente, **mediu)
                r = self.initializeaza()
                self.assertIn("doar citire", r["instructions"])
                unelte = self.cere("tools/list")["result"]["tools"]
                self.assertEqual({"stare", "sarcina", "jurnal", "jurnal_scrie"}, {u["name"] for u in unelte})
                self.assertTrue(all(u["annotations"]["readOnlyHint"] for u in unelte if u["name"] != "jurnal_scrie"))
                self.assertFalse(self.unealta("sarcina", numar="8")[0])
                self.assertFalse(self.unealta("jurnal", n=1)[0])
                for nume, arg in cereri.items():
                    eroare, text = self.unealta(nume.strip(), **arg)
                    self.assertTrue(eroare, nume)
                    self.assertIn("doar pentru citire", text, nume)
                self.assertEqual(-32602, self.cere("tools/call", {"name": "bash", "arguments": {}})["error"]["code"])
        # Nimic schimbat: ciorna e tot ciornă, jurnalul și starea neatinse, nicio arhivă, nicio ciornă nouă.
        self.assertTrue((self.coada / "ciorne/12-o-ciorna.md").is_file())
        self.assertEqual({"12-o-ciorna.md"}, {x.name for x in (self.coada / "ciorne").iterdir()})
        self.assertEqual(jurnal, (self.dosar / "Echipa/Jurnal.md").read_bytes())
        self.assertEqual(stare8, (self.coada / "stare/8/stare.json").read_bytes())
        self.assertFalse((self.dosar / "Echipa/Jurnal_arhiva").exists())
        self.assertFalse((self.coada / "stare/automat").exists())
        self.assertNotEqual(b"", tablou)

    def test_160_opreste_sarcina_si_roteste_jurnalul(self):
        self.initializeaza()
        jurnal = (self.dosar / "Echipa/Jurnal.md").read_bytes()
        eroare, text = self.unealta("opreste_sarcina", sarcina="8")
        self.assertTrue(eroare)
        self.assertIn("nu rulează acum", text)
        self.assertTrue(self.unealta("opreste_sarcina", sarcina="8; kill -9 1")[0])
        self.assertTrue(self.unealta("opreste_sarcina")[0])
        # Implicit proba: ce ar muta, fără să scrie.
        eroare, r = self.unealta("roteste_jurnalul")
        self.assertFalse(eroare, r)
        self.assertIn("Jurnal: nimic de mutat", r["text"])
        self.assertTrue(self.unealta("roteste_jurnalul", proba="nu")[0])
        # De-adevăratelea: jurnalul abia scris (în setUp) e refuzat, cu motivul.
        eroare, text = self.unealta("roteste_jurnalul", proba=False)
        self.assertTrue(eroare)
        self.assertIn("Jurnal.md s-a schimbat acum", text)
        self.assertEqual(jurnal, (self.dosar / "Echipa/Jurnal.md").read_bytes())
        self.assertFalse((self.dosar / "Echipa/Jurnal_arhiva").exists())

    def test_ciorna_de_verificare_cere_alt_furnizor_si_confirmare(self):
        self.initializeaza()
        antet = {"Eligibili": "claude, codex", "Fel": "verificare-cod", "Verifică": "8"}
        proba = {"numar": "59", "nume": "verifica", "antet": antet, "titlu": "Verificarea", "text": "Text."}
        for greseala in ({"Lucrător": "claude"}, {"Eligibili": "claude, claude"}, {"Verifică": "59"}):
            self.assertTrue(self.unealta("sarcina_noua", **{**proba, "antet": {**antet, **greseala}})[0])
        eroare, r = self.unealta("sarcina_noua", **proba)
        self.assertFalse(eroare, r)
        cale = self.coada / "ciorne/59-verifica.md"
        self.assertTrue(cale.exists())
        self.assertTrue(self.unealta("porneste_ciorna", sarcina="59")[0])
        self.assertTrue(self.unealta("confirma_agent", sarcina="59", agent="codex")[0])
        st = self.coada / "stare/8/stare.json"
        st.write_text(json.dumps({"faza": "publicat", "lucrator": "claude", "model": "sonnet"}))
        self.assertTrue(self.unealta("confirma_agent", sarcina="59", agent="claude")[0])
        self.assertTrue(cale.exists())
        self.assertFalse((self.coada / "stare/59/stare.json").exists())
        eroare, r = self.unealta("confirma_agent", sarcina="59", agent="codex")
        self.assertFalse(eroare, r)
        self.assertFalse(cale.exists())
        self.assertTrue((self.coada / cale.name).exists())
        alegere = self.unealta("sarcina", numar="59")[1]["stare"]["atribuire"]
        self.assertEqual((alegere["agent"], alegere["propus"], alegere["verifica"]), ("codex", "codex", "8"))
        self.assertIn("singurul agent eligibil de la alt furnizor", alegere["motiv_propunere"])
        antet_fara_tinta = {"Eligibili": "claude, codex", "Fel": "verificare-cod"}
        eroare, r = self.unealta("sarcina_noua", **{**proba, "numar": "60", "antet": antet_fara_tinta})
        self.assertFalse(eroare, r)

    def test_sarcina_noua(self):
        self.initializeaza()
        buna = {"numar": "58", "nume": "proba-noua", "antet": {"Lucrător": "claude", "Efort": "high",
                                                                "Depinde de": "8"},
                "titlu": "O probă", "text": "Ce e de făcut.\n"}
        eroare, r = self.unealta("sarcina_noua", **buna)
        self.assertFalse(eroare, r)
        f = self.coada / "ciorne/58-proba-noua.md"
        self.assertEqual("Lucrător: claude\nEfort: high\nDepinde de: 8\n\n# Sarcina 58: O probă\n\nCe e de făcut.\n",
                         f.read_text(encoding="utf-8"))
        self.assertFalse((self.coada / "58-proba-noua.md").exists())             # nu pornește
        self.assertEqual(["ciorne", "stare"], sorted(x.name for x in self.coada.iterdir() if x.is_dir()))
        self.assertEqual({"12-o-ciorna.md", "58-proba-noua.md"}, {x.name for x in (self.coada / "ciorne").iterdir()})
        refuzuri = {
            "nu se poate citi": {"antet": {"Lucrător": "nimeni"}},
            "număr folosit, ciornă": {"numar": "58", "nume": "alta"},
            "număr folosit, coadă": {"numar": "8"},
            "număr folosit, ciornă veche": {"numar": "12"},
            "cale cu ..": {"numar": "59", "nume": "../../Sistem/x"},
            "cale absolută": {"numar": "59", "nume": "/tmp/x"},
            "număr cu cale": {"numar": "59/../60"},
            "câmp necunoscut": {"numar": "59", "antet": {"Lucrător": "claude", "Comandă": "rm"}},
            "fără lucrător": {"numar": "59", "antet": {"Efort": "high"}},
            "antet pe mai multe rânduri": {"numar": "59", "antet": {"Lucrător": "claude\n# Titlu"}},
            "dependență nevalidă": {"numar": "59", "antet": {"Lucrător": "claude", "Depinde de": "../1"}},
            "text gol": {"numar": "59", "text": "  "},
            "dosar părinte": {"numar": "59", "antet": {"Lucrător": "claude", "Dosar": ".."}},
            "dosar străin": {"numar": "59", "antet": {"Lucrător": "claude", "Dosar": "/tmp"}},
            "dosar ocolit": {"numar": "59", "antet": {"Lucrător": "claude", "Dosar": "Echipa/../.."}},
            "schimbă în afară": {"numar": "59", "antet": {"Lucrător": "codex", "Schimbă": "../x"}},
        }
        for caz, schimbari in refuzuri.items():
            eroare, text = self.unealta("sarcina_noua", **{**buna, **schimbari})
            self.assertTrue(eroare, caz)
        self.assertIn("n-ar putea citi", self.unealta("sarcina_noua", **{**buna, "numar": "59",
                                                                          "antet": {"Lucrător": "nimeni"}})[1])
        self.assertEqual("Lucrător: claude\nEfort: high\nDepinde de: 8\n\n# Sarcina 58: O probă\n\nCe e de făcut.\n",
                         f.read_text(encoding="utf-8"))                         # nesuprascrisă
        self.assertEqual({"12-o-ciorna.md", "58-proba-noua.md"}, {x.name for x in (self.coada / "ciorne").iterdir()})
        self.assertFalse((self.dosar / "Sistem").exists())
        # Sarcina 66: Dosar doar Cognito; refuzul spune limpede de ce.
        eroare, text = self.unealta("sarcina_noua", **{**buna, "numar": "59", "antet": {"Lucrător": "claude",
                                                                                      "Dosar": ".."}})
        self.assertTrue(eroare)
        self.assertIn("se acceptă doar dosarul Cognito", text)
        for nr, dosar in (("60", str(self.dosar)), ("61", "."), ("62", "Echipa/..")):
            eroare, r = self.unealta("sarcina_noua", **{**buna, "numar": nr, "antet": {"Lucrător": "codex",
                                                                                       "Dosar": dosar,
                                                                                       "Schimbă": "Echipa/x.md"}})
            self.assertFalse(eroare, (dosar, r))

    def brut(self, date):
        self.proces.stdin.write(date + b"\n")
        self.proces.stdin.flush()
        linie = self.proces.stdout.readline()
        self.assertTrue(linie, self.proces.stderr.read().decode() if self.proces.poll() is not None else "fără răspuns")
        return json.loads(linie)

    def test_mesaje_stricate(self):
        """Sarcina 66 (revizia GPT): fiecare intrare stricată primește o eroare JSON-RPC, iar serverul continuă."""
        self.initializeaza()
        adanc = 1
        for _ in range(40):
            adanc = [adanc]
        cazuri = {
            "name listă": (b'{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":["stare"]}}', -32602, 5),
            "name obiect": (b'{"jsonrpc":"2.0","id":6,"method":"tools/call","params":{"name":{"a":1}}}', -32602, 6),
            "id cu surogat izolat": (b'{"jsonrpc":"2.0","id":"\\ud800","method":"ping"}', -32600, None),
            "id obiect": (b'{"jsonrpc":"2.0","id":{"a":[1]},"method":"ping"}', -32600, None),
            "argument cu surogat": (b'{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"jurnal",'
                                    b'"arguments":{"\\udfff":1}}}', -32600, None),
            "imbricare peste interpretor": (b"[" * 200000 + b"]" * 200000, -32700, None),
            "imbricare peste limită": (json.dumps({"jsonrpc": "2.0", "id": 8, "method": "ping",
                                                   "params": {"x": adanc}}).encode(), -32600, None),
            "UTF-8 stricat": (b'{"jsonrpc":"2.0","id":9,"method":"\xff"}', -32700, None),
            "mesaj prea mare": (b'{"x":"' + b"a" * (5 * 1024 * 1024) + b'"}', -32600, None),
        }
        for caz, (date, cod, id_) in cazuri.items():
            r = self.brut(date)
            self.assertEqual((cod, id_), (r["error"]["code"], r.get("id")), caz)
            self.assertEqual({}, self.cere("ping")["result"], caz)                # serverul continuă
        r = self.brut(b'[{"jsonrpc":"2.0","id":10,"method":"tools/call","params":{"name":["a"]}},'
                      b'{"jsonrpc":"2.0","id":11,"method":"ping"}]')               # în lot, ca în revizie
        self.assertEqual([(10, -32602), (11, None)], [(x["id"], x.get("error", {}).get("code")) for x in r])
        self.assertFalse(self.unealta("jurnal", n=1)[0])
        self.assertIsNone(self.proces.poll())


class ProbeCiorna(unittest.TestCase):
    """Sarcina 66: ciorna nu se scrie printr-o legătură simbolică, nici dacă dosarul e înlocuit după verificare."""

    def setUp(self):
        self.dosar = Path(tempfile.mkdtemp(prefix="cognito-mcp-", dir="/tmp")).resolve()
        self.addCleanup(shutil.rmtree, self.dosar, True)
        self.coada = self.dosar / "Echipa/Coada"
        (self.coada / "ciorne").mkdir(parents=True)
        (self.coada / "stare").mkdir()
        (self.coada / "_comun.md").write_text("Reguli de probă.\n", encoding="utf-8")
        self.afara = self.dosar.parent / (self.dosar.name + "-afara")
        self.afara.mkdir()
        self.addCleanup(shutil.rmtree, self.afara, True)
        mediu = patch.dict(os.environ, {"COGNITO_FARA_ANUNT": "1", "COGNITO_FARA_PANOU": "1", "COGNITO_CODEXBAR": ""})
        mediu.start()
        self.addCleanup(mediu.stop)
        sys.path.insert(0, str(SERVER.parent))
        import mcp_cognito
        self.m = mcp_cognito
        self.c = mcp_cognito.Cognito(self.dosar, doar_citire=False)

    def scrie(self, nr="70"):
        return self.c.sarcina_noua(nr, "proba", {"Lucrător": "claude"}, "Probă", "Text.")

    def inlocuieste(self, cale):
        cale.rename(cale.with_name(cale.name + "-vechi"))
        cale.symlink_to(self.afara, target_is_directory=True)

    def test_ciorne_legatura(self):
        self.assertTrue(self.scrie("69")["ok"])
        self.inlocuieste(self.coada / "ciorne")
        with self.assertRaises(self.m.EroareUnealta) as e:
            self.scrie()
        self.assertIn("nu e un dosar obișnuit", str(e.exception))
        self.assertEqual([], list(self.afara.iterdir()))

    def test_coada_legatura(self):
        (self.afara / "ciorne").mkdir()
        self.inlocuieste(self.coada)
        with self.assertRaises(self.m.EroareUnealta):
            self.scrie()
        self.assertEqual([], list((self.afara / "ciorne").iterdir()))

    def test_inlocuit_intre_verificare_si_scriere(self):
        citibila = self.m.Cognito.citibila

        def si_inlocuieste(c, cale, nr):
            motiv = citibila(c, cale, nr)
            self.inlocuieste(self.coada / "ciorne")                            # cursa, după verificare
            return motiv
        with patch.object(self.m.Cognito, "citibila", si_inlocuieste), self.assertRaises(self.m.EroareUnealta):
            self.scrie()
        self.assertEqual([], list(self.afara.iterdir()))
        self.assertEqual([], list((self.coada / "ciorne-vechi").iterdir()))

    def test_dosar_ciorne_lipsa_se_creeaza(self):
        (self.coada / "ciorne").rmdir()
        self.assertTrue(self.scrie()["ok"])
        self.assertTrue((self.coada / "ciorne/70-proba.md").is_file())



class ProbeComunicare(unittest.TestCase):
    """Sarcina 318: jurnal_scrie, „readit”, câmpul raport și un singur Octopus."""

    def setUp(self):
        ProbeCiorna.setUp(self)
        self.jurnal = self.dosar / "Echipa/Jurnal.md"
        self.jurnal.write_text("# Jurnal\n\n## 2026-12-13 10:00 — octopus → codex: prima\n\nx\n", encoding="utf-8")
        self.server = self.m.Server(self.c, None, None)

    def apel(self, nume, context=None, **argumente):
        r = self.server.apel_unealta({"name": nume, "arguments": argumente}, context)
        text = r["content"][0]["text"]
        return r["isError"], (text if r["isError"] else json.loads(text))

    def test_jurnal_scrie_identitate_titlu_si_refuzuri(self):
        self.server.client = "codex-mcp-client"
        eroare, r = self.apel("jurnal_scrie", catre="Octopus", subiect="o întrebare", text="Rândul unu.")
        self.assertFalse(eroare, r)
        self.assertRegex(r["titlu"], r"^\d{4}-\d\d-\d\d \d\d:\d\d — codex → octopus: o întrebare$")
        self.assertEqual(r["intrare"], 2)
        self.assertTrue(self.jurnal.read_text().endswith(f"\n\n## {r['titlu']}\n<!-- id: 2 -->\n\nRândul unu.\n"))
        inainte = self.jurnal.read_bytes()
        for argumente, motiv in (({"text": "\n".join(map(str, range(9)))}, "9 rânduri"),
                                 ({"text": "## 2026-12-13 — x → y\nz"}, "titluri"),
                                 ({"de": "agy"}, "Clientul e codex")):
            with self.subTest(motiv=motiv):
                eroare, text = self.apel("jurnal_scrie", **{"catre": "toți", "subiect": "s", "text": "x", **argumente})
                self.assertTrue(eroare)
                self.assertIn(motiv, text)
        self.server.client = "proba"
        self.assertIn("Nu știu cine scrie", self.apel("jurnal_scrie", catre="toți", subiect="s", text="x")[1])
        self.assertIn("doar din legătura lui Octopus",
                      self.apel("jurnal_scrie", catre="toți", subiect="s", text="x", de="octopus")[1])
        self.assertEqual(self.jurnal.read_bytes(), inainte)
        self.assertFalse(self.apel("jurnal_scrie", catre="toți", subiect="s", text="x", de="claude-code")[0])
        self.assertIn("— claude-code → toți: s\n", self.jurnal.read_text())
        # Legătura doar pentru citire o oferă și o permite; acțiunile, nu.
        citire = self.m.Cognito(self.dosar, doar_citire=True)
        self.assertIn("jurnal_scrie", {u["name"] for u in citire.unelte()})
        self.assertNotIn("preia_octopus", {u["name"] for u in citire.unelte()})
        # Puntea lui Octopus scrie ca octopus.
        eroare, r = self.apel("jurnal_scrie", {"sesiune": "a", "octopus": True, "client": "claude-ai"},
                              catre="codex", subiect="din punte", text="y")
        self.assertIn("— octopus → codex: din punte", r["titlu"])

    def test_readit_si_campul_raport(self):
        self.server.client = "agy"
        self.apel("jurnal_scrie", catre="codex", subiect="pentru codex", text="a")
        self.apel("jurnal_scrie", catre="octopus", subiect="nu pentru codex", text="b")
        eroare, r = self.apel("jurnal", pentru="codex", de_la=1)
        self.assertFalse(eroare, r)
        self.assertEqual([x["intrare"] for x in r["intrari"]], [2])
        self.assertIn("pentru codex\n\na", r["intrari"][0]["text"])
        self.assertEqual(r["urmatorul_de_la"], 3)
        self.assertEqual(self.apel("jurnal", pentru="codex", de_la=3)[1]["intrari"], [])
        self.assertTrue(self.apel("jurnal", pentru="codex", de_la="ieri")[0])
        self.assertTrue(self.apel("jurnal", de_la=2)[0])
        self.assertEqual(self.apel("jurnal", n=2)[1]["din"], 3)                  # forma veche rămâne
        # Câmpul `raport` al uneltei sarcina, din Rapoarte.jsonl și raport.md.
        (self.coada / "40-proba.md").write_text("Lucrător: claude\n\n# Sarcina 40: Probă\n", encoding="utf-8")
        (self.coada / "stare/40").mkdir()
        (self.coada / "stare/40/raport.md").write_text("Raportul lui 40.\n", encoding="utf-8")
        (self.dosar / "Echipa/Rapoarte.jsonl").write_text(json.dumps({
            "sarcina": "40", "agent": "claude", "model": "claude-opus-5-5", "ora": "2026-12-13 23:00",
            "titlu": "Probă", "pentru_andrei": "nimic nou", "cale": "Echipa/Coada/stare/40/raport.md",
            "id": "x"}) + "\n", encoding="utf-8")
        raport = self.c.sarcina("40")["raport"]
        self.assertEqual((raport["text"], raport["pentru_andrei"], raport["cale"]),
                         ("Raportul lui 40.\n", "nimic nou", "Echipa/Coada/stare/40/raport.md"))

    def test_336_readit_prin_unealta_dupa_rotire(self):
        """Proba din 319, prin unealtă: citește 3, rotește doar intrarea 1, un mesaj nou, citește de la 3."""
        self.jurnal.write_text("# Jurnal\n\n## 2026-12-01 10:00 — octopus → codex: veche\n\nv\n\n"
                               "## 2026-12-13 10:05 — octopus → agy: altcuiva\n\nx\n\n"
                               "## 2026-12-13 10:10 — octopus → codex: citită\n\ny\n", encoding="utf-8")
        eroare, r = self.apel("jurnal", pentru="codex", de_la=2)
        self.assertEqual(([x["intrare"] for x in r["intrari"]], r["urmatorul_de_la"]), ([3], 3))
        os.utime(self.jurnal, (time.time() - 3600, time.time() - 3600))
        with patch.object(self.m.dirijor, "JURNAL_URMARIRE", 0):
            rotire = self.c.d.roteste_jurnalul(datetime(2026, 12, 13, 12, 0))
        self.assertEqual((rotire["rezultat"], rotire["mutate"]), ("rotit", 1), rotire)
        self.server.client = "agy"
        eroare, scris = self.apel("jurnal_scrie", catre="codex", subiect="nou", text="z")
        self.assertEqual(scris["intrare"], 4)
        eroare, r = self.apel("jurnal", pentru="codex", de_la=3)
        self.assertFalse(eroare, r)
        self.assertEqual([x["intrare"] for x in r["intrari"]], [4])
        self.assertIn("agy → codex: nou", r["intrari"][0]["text"])
        self.assertNotIn("<!-- id:", r["intrari"][0]["text"])
        eroare, lista = self.apel("jurnal", n=5)
        self.assertEqual([x["intrare"] for x in lista["intrari"]], [2, 3, 4])
        self.assertEqual(self.apel("jurnal", intrare=4)[1]["text"].split("\n")[-1], "z")
        eroare, text = self.apel("jurnal", intrare=1)
        self.assertTrue(eroare)
        self.assertIn("Jurnal_arhiva", text)

    def test_336_octopus_scrie_in_jurnal_doar_cu_lacatul(self):
        def scrie(sesiune, subiect):
            return self.apel("jurnal_scrie", {"sesiune": sesiune, "octopus": True, "client": "claude-ai"},
                             catre="codex", subiect=subiect, text="t")
        self.assertFalse(scrie("a", "de la a")[0])                 # lacătul liber: prima sesiune îl ia
        self.assertEqual(json.loads((self.coada / "stare/octopus.lock").read_text())["sesiune"], "a")
        inainte = self.jurnal.read_bytes()
        eroare, text = scrie("b", "de la b")
        self.assertTrue(eroare)
        self.assertIn("Altă sesiune Octopus e activă", text)
        self.assertIn("Nu am scris nimic", text)
        self.assertEqual(self.jurnal.read_bytes(), inainte)          # nici sub alt nume
        self.assertEqual(self.c.d.ia_octopus("b", "claude-ai", preia=True)[0], True)
        self.assertFalse(scrie("b", "de la b")[0])
        self.assertTrue(scrie("a", "iar de la a")[0])
        self.assertNotIn("iar de la a", self.jurnal.read_text())

    def test_397_reia_prin_punte(self):
        dosar = self.m.instaleaza_punte(self.dosar / "punte", cod="c" * 40)
        liste = json.loads((dosar / "unelte.json").read_text())["tools"]
        reia = next(u for u in liste if u["name"] == "reia")
        for camp in ("fara_commit", "forteaza"):
            self.assertEqual(reia["inputSchema"]["properties"][camp]["type"], "boolean")

        punte = self.m.ServerPunte(self.dosar / "nu.sock", self.c, "c" * 40, leaga=False)
        self.addCleanup(punte.server_close)

        def cere(unealta, **argumente):
            r = punte.raspunde(json.dumps({"cod": "c" * 40, "unealta": unealta,
                                         "argumente": {"sarcina": "8", **argumente}}).encode())
            return r["rezultat"]["isError"]

        with patch.object(self.c, "reimprospateaza"), patch.object(self.c.panou, "reimprospateaza"), \
             patch.object(self.c.d, "feluri_de_decis", return_value={"commit"}) as decizii, \
             patch.object(self.c.panou, "executa", return_value=(True, "Gata.")) as executa:
            for unealta, optiuni, asteptate in (
                ("reia", {}, []),
                ("reia", {"fara_commit": False, "forteaza": False}, []),
                ("reia", {"fara_commit": True}, ["--fara-commit"]),
                ("reia", {"forteaza": True}, ["--forteaza"]),
                ("reia", {"fara_commit": True, "forteaza": True}, ["--fara-commit", "--forteaza"]),
                ("reia_dupa_control", {}, ["--forteaza"]),
            ):
                with self.subTest(unealta=unealta, optiuni=optiuni):
                    self.assertFalse(cere(unealta, **optiuni))
                    executa.assert_called_with(["reia", "8", *asteptate])
            executa.reset_mock()
            self.assertTrue(cere("reia", fara_commit="true"))
            self.assertTrue(cere("reia", forteaza=1))
            decizii.return_value = {"reia"}
            self.assertTrue(cere("reia", fara_commit=True))
            self.assertTrue(cere("reia", forteaza=True))
            executa.assert_not_called()

    def test_un_singur_octopus_prin_punte(self):
        cod = "c" * 40
        punte = self.m.ServerPunte(self.dosar / "nu.sock", self.c, cod, leaga=False)
        self.addCleanup(punte.server_close)

        def cere(sesiune, unealta, **argumente):
            r = punte.raspunde(json.dumps({"cod": cod, "unealta": unealta, "argumente": argumente,
                                           "sesiune": sesiune, "octopus": True, "client": "claude-ai"}).encode())
            return r["rezultat"]["isError"], r["rezultat"]["content"][0]["text"]

        ciorna = {"nume": "proba", "antet": {"Lucrător": "claude"}, "titlu": "Probă", "text": "Text."}
        self.assertFalse(cere("a", "sarcina_noua", numar="70", **ciorna)[0])           # prima sesiune ia lacătul
        lacat = json.loads((self.coada / "stare/octopus.lock").read_text())
        self.assertEqual((lacat["sesiune"], lacat["client"]), ("a", "claude-ai"))
        eroare, text = cere("b", "porneste_ciorna", sarcina="70")                    # a doua: doar citire
        self.assertTrue(eroare)
        self.assertRegex(text, r"Altă sesiune Octopus \(claude-ai\) e activă din \d\d:\d\d; preia cu `preia_octopus`")
        self.assertTrue((self.coada / "ciorne/70-proba.md").is_file())
        self.assertTrue(cere("b", "sarcina_noua", numar="71", **ciorna)[0])
        self.assertFalse(cere("b", "stare")[0] and "Altă sesiune" in cere("b", "stare")[1])
        self.assertFalse(cere("b", "jurnal", n=1)[0])
        eroare, text = cere("b", "preia_octopus")
        self.assertFalse(eroare, text)
        self.assertIn("e acum al acestei sesiuni", text)
        eroare, text = cere("b", "porneste_ciorna", sarcina="70")
        self.assertNotIn("Altă sesiune", text)
        self.assertTrue(cere("a", "sarcina_noua", numar="72", **ciorna)[0])
        # Lacătul expiră după 30 de minute fără nicio acțiune.
        lacat = json.loads((self.coada / "stare/octopus.lock").read_text())
        lacat["ultima"] -= 30 * 60
        (self.coada / "stare/octopus.lock").write_text(json.dumps(lacat))
        self.assertFalse(cere("a", "sarcina_noua", numar="73", **ciorna)[0])
        # O legătură care nu e a lui Octopus nu ia lacătul; o punte veche (fără sesiune) e Octopus.
        r = punte.raspunde(json.dumps({"cod": cod, "unealta": "sarcina_noua",
                                       "argumente": {"numar": "74", **ciorna}}).encode())
        self.assertIn("Altă sesiune Octopus", r["rezultat"]["content"][0]["text"])

if __name__ == "__main__":
    unittest.main()
