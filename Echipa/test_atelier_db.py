import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys
import tempfile
import unittest

if __package__:
    from . import atelier_db
else:
    import atelier_db


class ProbeAtelierDB(unittest.TestCase):
    def setUp(self):
        dosar = tempfile.TemporaryDirectory(prefix="cognito-atelier-db-", dir="/tmp")
        self.addCleanup(dosar.cleanup)
        self.echipa = Path(dosar.name)
        self.stari = self.echipa / "Coada/stare"
        self.stari.mkdir(parents=True)
        self.tsv = self.echipa / "Consum.tsv"
        self.baza = atelier_db.Baza(self.stari / "atelier.db")

    def serial(self, cale, date):
        cale.parent.mkdir(parents=True, exist_ok=True)
        cale.write_text(json.dumps(date) + "\n")

    def sarcina(self, nr, antet=""):
        (self.stari.parent / f"{nr}-proba.md").write_text(f"Lucrător: claude\n{antet}\n# Probă\n")

    def importa(self):
        return atelier_db.importa(self.stari, self.tsv)

    def test_import_idempotent_cu_istoric_si_raport(self):
        self.sarcina("1", "Fel: cod")
        self.sarcina("2", "Depinde de: 1")
        i = {"id": "abc", "inceput": 1780000000, "durata": 60, "tokeni": 60, "rezultat": "produs", "asteptare": 20}
        st = {"faza": "publicat", "incercari": [i], "incercari_anterioare": [], "publicat_la": 1780000300}
        self.serial(self.stari / "1/stare.json", st)
        self.serial(self.stari / "2/asteptare.json", {"de_la": 100, "motive": {}, "curent": ["dependențe: 1", 100]})
        self.serial(self.stari / "cote.jsonl", {"agent": "claude", "citita": 1780000100, "sesiune": {"ramas": 80}})
        self.serial(self.stari / "estimari.jsonl", {"v": 1, "id": "abc", "tip": "estimare", "profil": {"fel": "cod"}})
        self.serial(self.stari / "limite.json", {"claude": {"reluare": 1780010000}})
        self.serial(self.stari / "liberi.json", {"claude": {"de_la": 1780000100}})
        self.serial(self.stari / "tablou.json", {"de_decis": [{"fel": "test", "sarcina": "2", "text": "Probă"}]})
        self.serial(self.echipa / "Rapoarte.jsonl", {"id": "raport1", "sarcina": "1", "pentru_andrei": "Probă"})
        (self.stari / "1/raport.md").write_text("Textul raportului.")
        self.tsv.write_text("data\tsarcina\tlucrator\tefort\ttokeni\tminute\trezultat\tincercare\n"
                            "2026-05-28 23:00\t1-proba\tclaude\thigh\t60\t1\tprodus\tabc\n"
                            "2026-05-27 23:00\t2-proba\tclaude\thigh\t10\t2\t\t\n")
        raport = self.importa()
        self.assertEqual(raport["nepereche"], {"doar_stare": 0, "doar_consum": 0})
        self.assertEqual(raport["diferente"], [])
        self.assertEqual(self.baza.stari(), {"1": st})
        self.assertEqual(self.baza.asteapta("2", "dependențe: 1", 120), None)
        self.assertEqual(self.baza.asteptare("2")["de_la"], 100)
        self.assertTrue(self.baza.dependente_publicate("2"))
        self.assertEqual([r["tokeni"] for r in self.baza.consum()], ["60", "10"])
        self.assertEqual(self.baza.text_raport("1"), "Textul raportului.")
        self.assertEqual(self.baza.limite()["claude"]["reluare"], 1780010000)
        self.assertEqual(len(self.baza.cote()), 1)
        self.assertEqual(len(self.baza.istoric_estimari()), 1)
        self.assertEqual(self.baza.configuratie("liberi")["claude"]["de_la"], 1780000100)
        self.assertEqual(len(self.baza.citeste("SELECT * FROM decizii")), 1)
        brut = self.baza.cale.read_bytes()
        self.assertEqual(self.importa(), {**raport, "scrieri": 0})
        self.assertEqual(self.baza.cale.read_bytes(), brut)
        with self.tsv.open("a") as f:
            f.write("2026-05-28 23:00\t1-proba\tclaude\thigh\t1\t1\tprodus\tnou\n")
        with self.assertRaisesRegex(ValueError, "diferă"):
            self.importa()

    def test_rezervare_revendicare_si_decizie(self):
        self.sarcina("1")
        self.sarcina("2", "Depinde de: 1")
        self.importa()
        self.assertIsNone(self.baza.rezerva("2", "lucru-claude", "lucru", "claude"))
        r = self.baza.rezerva("1", "lucru-claude", "lucru", "claude")
        self.assertTrue(r)
        self.assertIsNone(self.baza.rezerva("1", "date", "date", "codex"))
        self.assertFalse(self.baza.revendica("1", r, "date"))
        self.assertTrue(self.baza.revendica("1", r, "lucru"))
        self.assertFalse(self.baza.revendica("1", r, "lucru"))
        self.baza.asteapta("1", "la rând", 100)
        stare = self.baza.salveaza("1", {"faza": "in_lucru"}, pornire=(130, lambda r, _: r["curent"][0]))
        self.assertEqual(stare["asteptare_rulare"], [30, "la rând"])
        self.assertEqual(self.baza.asteptare("1"), {})
        self.baza.termina("1", r, "Oprită între două scrieri")
        self.assertEqual(self.baza.stari("1")["1"]["faza"], "neconfirmat")
        self.assertIsNone(self.baza.rezerva("2", "lucru-claude", "lucru", "claude"))
        self.baza.salveaza("1", {"faza": "publicat", "inchisa": "Decizie de probă"})
        self.assertTrue(self.baza.rezerva("2", "lucru-claude", "lucru", "claude"))
        self.assertEqual(self.baza.citeste("SELECT rezolvare FROM decizii")[0][0], "închisă: Decizie de probă")
        with self.assertRaises(sqlite3.IntegrityError), self.baza.tranzactie() as db:
            db.execute("DELETE FROM evenimente")

    def test_statistici_agent_durate_tokeni_si_constatari(self):
        self.sarcina("1", "Tip: verificare")
        self.sarcina("2", "Fel: cod")
        self.importa()
        i = {"id": "a", "durata": 120, "asteptare": 30, "tokeni": 40, "rezultat": "limita", "lucrator": "claude"}
        bune = {**i, "id": "b", "durata": 240, "asteptare": 90, "tokeni": 100, "rezultat": "produs"}
        self.baza.salveaza("1", {"faza": "publicat", "incercari": [i, bune], "promovare": {
            "promovate": ["a"], "arbitraj": {"b": ["verdict corectura: B"], "c": ["semnale: OCR"]}}})
        self.baza.salveaza("2", {"faza": "publicat", "incercari": [{**bune, "id": "c", "tokeni": None}]})
        s = self.baza.statistici()
        v = next(r for r in s["feluri"] if r["fel"] == "verificare")
        self.assertEqual(v["durata"], {"n": 2, "mediana": 3, "p95": 4})
        self.assertEqual(v["asteptare"], {"n": 2, "mediana": 1, "p95": 1.5})
        self.assertEqual(s["tokeni"], {"publicate": 2, "masurate": 1, "total": 140, "pe_rezultat": 140})
        self.assertEqual(s["agenti"][0]["reusite"], 2)
        self.assertEqual(s["verificator"]["constatari"], 1)
        self.assertEqual((s["verificator"]["arbitraj"], s["verificator"]["grile"]), (2, 3))

    def test_sigkill_inainte_si_dupa_commit(self):
        self.sarcina("1")
        self.importa()
        self.baza.salveaza("1", {"faza": "in_lucru"})
        script = """
import sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from atelier_db import Baza
b = Baza(sys.argv[2])
def punct():
    print('gata', flush=True)
    time.sleep(120)
with b.tranzactie() as db:
    b._salveaza(db, '1', {'faza': 'produs', 'incercari': [{'id': 'inc', 'tokeni': 12}]})
    if sys.argv[3] == 'stare':
        punct()
    b._consum(db, [{"sarcina": "1-proba", "incercare": "inc", "tokeni": "12"}])
    if sys.argv[3] == 'consum':
        punct()
if sys.argv[3] == 'commit':
    punct()
"""
        for punct in ("stare", "consum", "commit"):
            with self.subTest(punct=punct):
                with subprocess.Popen([sys.executable, "-B", "-c", script, str(Path(atelier_db.__file__).parent),
                                       str(self.baza.cale), punct], stdout=subprocess.PIPE, text=True) as p:
                    try:
                        self.assertEqual(p.stdout.readline().strip(), "gata")
                    finally:
                        if p.poll() is None:
                            os.kill(p.pid, signal.SIGKILL)
                        self.assertEqual(p.wait(timeout=10), -signal.SIGKILL)
                self.assertEqual(self.baza.citeste("PRAGMA integrity_check")[0][0], "ok")
                self.assertFalse(self.baza.citeste("PRAGMA foreign_key_check"))
                self.assertEqual(self.baza.citeste("PRAGMA journal_mode")[0][0], "wal")
                self.assertEqual(self.baza.citeste("PRAGMA busy_timeout")[0][0], 5000)
                faza = "produs" if punct == "commit" else "in_lucru"
                self.assertEqual(self.baza.stari("1")["1"]["faza"], faza)
                self.assertEqual(len(self.baza.consum()), int(faza == "produs"))


if __name__ == "__main__":
    unittest.main()
