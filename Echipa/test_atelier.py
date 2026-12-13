"""Probe ale importului și ale atelierului într-un depozit separat de date."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
import os
from pathlib import Path
import shlex
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

import dirijor
import punte_mcp
from test_dirijor import PueueSimulat

from test_sprijin import FARA_SISTEM, SISTEM, executa, git, init_git

if (SISTEM / "import_copie.py").is_file():
    sys.path.insert(0, str(SISTEM))
    import import_copie
    import registru

SURSA = {"id": "test", "fisier": "test.pdf", "autor": "Probă", "titlu": "Inițial", "fel": "referinta"}
SECTIUNE = {"id": "test:s", "sursa": "test", "titlu": "Secțiune", "pagina_de": 1, "pagina_la": 3}
CERINTA = {"id": "test:c", "sectiune": "test:s", "text": "Text de probă", "tip": "definiție", "pagina": 1}
ITEM = {"id": "test:i", "tip": "valoare", "rang": "D", "cerinte": ["test:c"],
        "enunt": "Întrebare sintetică", "raspuns": "3", "generat_de": "probă"}

AGENT = """
import json
import os
from pathlib import Path
import subprocess
import sys
import time
agent = Path(sys.argv[0]).name
if Path("Sistem/cognito.db").is_file():
    assert "COGNITO_ROOT" not in os.environ
    proba = Path(os.environ["COGNITO_PROBA_ACTIVA"])
    (proba / agent).write_text(str(Path.cwd()))
    for _ in range(500):
        if (proba / "codex").exists() and (proba / "claude").exists():
            break
        time.sleep(0.01)
    else:
        raise RuntimeError("Cei doi agenți nu au lucrat deodată.")
    assert not (proba / "Atelier/Echipa/Coada/stare/banda_date.json").exists()
    script = [sys.executable, "-B", "Sistem/registru.py"]
    if agent == "codex":
        assert "--sandbox" in sys.argv and "workspace-write" in sys.argv
        assert Path(sys.argv[sys.argv.index("-C") + 1]).resolve() == Path.cwd()
        Path("intrare.json").write_text(json.dumps({"surse": [
            {"id": "import", "fisier": "proba.pdf", "autor": "Probă", "titlu": "Import", "fel": "referinta"}
        ]}))
        subprocess.run(script + ["importa", "intrare.json"], check=True)
    else:
        Path("intrare.json").write_text(json.dumps({"id": "test", "titlu": "Din copia Claude"}))
        subprocess.run(script + ["sursa", "corecteaza", "intrare.json"], check=True)
else:
    Path("Echipa/proba.py").write_text("STARE = 'gata'\\n")
raspuns = "PENTRU ANDREI: Proba a reușit.\\nREZULTAT: făcut"
if agent == "codex":
    print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": raspuns}}))
    print(json.dumps({"type": "turn.completed"}))
else:
    print(json.dumps({"type": "result", "subtype": "success", "result": raspuns}))
"""


def registru_cli(dosar, *args):
    return executa(sys.executable, "-B", str(dosar / "Sistem/registru.py"), *args)


@unittest.skipUnless((SISTEM / "import_copie.py").is_file(), FARA_SISTEM)
class ProbeCopiiBaza(unittest.TestCase):
    def setUp(self):
        persistenta = os.environ.get("COGNITO_PROBA_ATELIER")
        if persistenta and self._testMethodName == "test_atelier_separat_si_doua_publicari":
            self.tmp = Path(persistenta).resolve()
            self.tmp.mkdir(mode=0o700)
        else:
            tmp = tempfile.TemporaryDirectory(prefix="cognito-175-", dir="/tmp")
            self.addCleanup(tmp.cleanup)
            self.tmp = Path(tmp.name).resolve()
        self.cognito = self.tmp / "Cognito"
        self.sistem = self.cognito / "Sistem"
        self.sistem.mkdir(parents=True)
        for nume in ("registru.py", "import_copie.py"):
            shutil.copyfile(SISTEM / nume, self.sistem / nume)
        (self.cognito / ".gitignore").write_text("Sistem/*.db*\nSistem/.copii/\n__pycache__/\n")
        self.baza = self.sistem / "cognito.db"
        registru_cli(self.cognito, "init")
        self.importa(self.cognito, surse=[SURSA], sectiuni=[SECTIUNE], cerinte=[CERINTA], itemi=[ITEM])

    def importa(self, dosar, **doc):
        cale = self.tmp / "intrare.json"
        cale.write_text(json.dumps(doc))
        registru_cli(dosar, "importa", str(cale))

    def copie(self):
        baza = self.tmp / "instantaneu.db"
        lucru = self.tmp / "Lucrare"
        (lucru / "Sistem").mkdir(parents=True)
        shutil.copyfile(SISTEM / "registru.py", lucru / "Sistem/registru.py")
        import_copie.copiaza(self.baza, baza)
        import_copie.copiaza(baza, registru.cale_baza(lucru))
        return baza, lucru

    def diferenta(self, baza, lucru):
        cale = self.tmp / "diferenta.json"
        doc = import_copie.diferente(baza, registru.cale_baza(lucru), uuid4().hex)
        cale.write_text(json.dumps(doc))
        return cale

    def progres_tyto(self):
        # Scriitor concurent care imită tranzacția Tyto, pe datele sintetice ale probei.
        with closing(registru.deschide(self.cognito)) as con, con:
            con.execute("BEGIN IMMEDIATE")
            con.execute("INSERT INTO incercari "
                        "(id, item, mod, raspuns, verdict, in_scor, independent, data, revizie) "
                        "VALUES ('tyto-1', 'test:i', 'test', '3', 'corect', 1, 1, '2026-12-12', 1)")
            con.execute("INSERT INTO stari (item, ultima_incercare, revizie) VALUES ('test:i', 'tyto-1', 1)")

    def citeste(self, sql, *args):
        with closing(registru.deschide(self.cognito, doar_citire=True)) as con:
            return [tuple(r) for r in con.execute(sql, args)]

    def test_backup_cuprinde_wal_comis_si_exclude_tranzactia_in_curs(self):
        with closing(sqlite3.connect(self.baza, isolation_level=None)) as con:
            con.execute("PRAGMA wal_autocheckpoint=0")
            con.execute("UPDATE surse SET titlu='Comis'")
            con.execute("BEGIN IMMEDIATE")
            con.execute("UPDATE surse SET titlu='În curs'")
            baza, _ = self.copie()
            with closing(sqlite3.connect(baza)) as copie:
                self.assertEqual(copie.execute("SELECT titlu FROM surse").fetchone()[0], "Comis")
            con.execute("ROLLBACK")

    def test_import_pastreaza_progresul_si_se_poate_relua(self):
        baza, lucru = self.copie()
        self.importa(lucru, surse=[dict(SURSA, id="a")])
        delta = self.diferenta(baza, lucru)
        self.progres_tyto()
        self.assertTrue(import_copie.importa(self.cognito, delta))
        self.assertFalse(import_copie.importa(self.cognito, delta))
        self.assertEqual(self.citeste("SELECT id FROM surse ORDER BY id"), [("a",), ("test",)])
        self.assertEqual(self.citeste("SELECT id FROM incercari"), [("tyto-1",)])
        self.assertEqual(self.citeste("SELECT ultima_incercare FROM stari"), [("tyto-1",)])
        self.assertIn("OK:", registru_cli(self.cognito, "verifica"))

    def test_conflict_anuleaza_tot_si_numeste_randurile(self):
        baza, lucru = self.copie()
        cale = self.tmp / "corectie.json"
        cale.write_text(json.dumps({"id": "test", "titlu": "Din lucrare"}))
        registru_cli(lucru, "sursa", "corecteaza", str(cale))
        self.importa(lucru, surse=[dict(SURSA, id="a")])
        cale.write_text(json.dumps({"id": "test", "titlu": "Din altă lucrare"}))
        registru_cli(self.cognito, "sursa", "corecteaza", str(cale))
        delta = self.diferenta(baza, lucru)
        with self.assertRaisesRegex(registru.Eroare, r"surse\[test\]"):
            import_copie.importa(self.cognito, delta)
        self.assertEqual(self.citeste("SELECT id, titlu FROM surse"), [("test", "Din altă lucrare")])
        self.assertEqual(self.citeste("SELECT COUNT(*) FROM modificari"), [(1,)])

    def test_verificare_in_tranzactie_si_stergere_rand_legatura(self):
        self.importa(self.cognito, profiluri=[{"id": "p", "nume": "P", "continut": [
            {"sursa": "test", "pagina_de": 1}, {"sursa": "test", "pagina_de": 2}]}])
        baza, lucru = self.copie()
        cale = self.tmp / "corectie.json"
        cale.write_text(json.dumps({"id": "p", "continut": [{"sursa": "test", "pagina_de": 1}]}))
        registru_cli(lucru, "profil", "corecteaza", str(cale))
        delta = self.diferenta(baza, lucru)
        doc = json.loads(delta.read_text())
        self.assertIsNone(doc["tabele"]["profil_continut"][0][1])
        self.assertTrue(import_copie.importa(self.cognito, delta))
        self.assertEqual(self.citeste("SELECT ordine FROM profil_continut"), [(0,)])

    def test_progres_pe_itemul_corectat_produce_conflict(self):
        baza, lucru = self.copie()
        cale = self.tmp / "corectie.json"
        cale.write_text(json.dumps({"id": "test:i", "raspuns": "4"}))
        registru_cli(lucru, "item", "corecteaza", str(cale))
        delta = self.diferenta(baza, lucru)
        self.progres_tyto()
        with self.assertRaisesRegex(registru.Eroare, r"incercari\[tyto-1\], stari\[test:i\]"):
            import_copie.importa(self.cognito, delta)
        self.assertEqual(self.citeste("SELECT revizie FROM itemi"), [(1,)])

    def test_validatorul_anuleaza_importul_daca_apare_o_dependenta_noua(self):
        baza, lucru = self.copie()
        cale = self.tmp / "corectie.json"
        cale.write_text(json.dumps({"id": "test:s", "pagina_la": 2}))
        registru_cli(lucru, "sectiune", "corecteaza", str(cale))
        delta = self.diferenta(baza, lucru)
        self.importa(self.cognito, cerinte=[dict(CERINTA, id="test:c2", pagina=3)])
        with self.assertRaisesRegex(registru.Eroare, "cerința test:c2"):
            import_copie.importa(self.cognito, delta)
        self.assertEqual(self.citeste("SELECT pagina_la FROM sectiuni"), [(3,)])
        self.assertEqual(self.citeste("SELECT COUNT(*) FROM modificari"), [(0,)])

    def test_atelier_separat_si_doua_publicari(self):
        atelier = self.tmp / "Atelier"
        echipa = atelier / "Echipa"
        coada = echipa / "Coada"
        coada.mkdir(parents=True)
        for nume in ("dirijor.py", "mcp_cognito.py", "punte_mcp.py", "panou.html", "modele.json",
                     "estimari.py", "impartire.py"):
            shutil.copyfile(dirijor.SCRIPT.parent / nume, echipa / nume)
        (echipa / "Jurnal.md").write_text("# Jurnalul atelierului de probă\n")
        (atelier / dirijor.MARCAJ_ATELIER).write_text("Atelierul de probă.\n")      # sarcina 179
        (coada / "_comun.md").write_text("Probă pe date sintetice.\n")
        (atelier / ".gitignore").write_text("Echipa/Coada/stare/\nEchipa/Consum.tsv\nEchipa/Stare.md\n*.lock\n__pycache__/\n")
        antet = "Lucrător: codex\nEfort: high\n"
        (coada / "1-cod.md").write_text(antet + f"Dosar: {atelier}\nSchimbă: Echipa/proba.py\n\n# Probă cod\n")
        (coada / "2-import.md").write_text(antet + "Scrie în Sistem: da\nBază separată: da\n\n# Probă import\n")
        (coada / "3-conflict.md").write_text(antet.replace("codex", "claude") +
                                            "Scrie în Sistem: da\nBază separată: da\n\n# Probă conflict\n")
        init_git(atelier)
        init_git(self.cognito)
        binare = self.tmp / "bin"
        binare.mkdir()
        for agent in ("codex", "claude"):
            lucrator = binare / agent
            lucrator.write_text(f"#!{sys.executable}\n" + AGENT)
            lucrator.chmod(0o700)
        mediu = dict(os.environ, COGNITO_ROOT=str(self.cognito), COGNITO_FARA_ANUNT="1",
                     COGNITO_FARA_PANOU="1", COGNITO_CODEXBAR="", PYTHONDONTWRITEBYTECODE="1",
                     COGNITO_PROBA_ACTIVA=str(self.tmp),
                     PATH=str(binare) + os.pathsep + os.environ["PATH"])
        mediu.pop("COGNITO_PUNTE", None)
        comenzi = []
        pueue = PueueSimulat()

        def simuleaza(*args):
            if args[0] == "add":
                comenzi.append(shlex.split(args[-1])[1:])
            return pueue(*args)

        with patch.object(dirijor, "COGNITO_CONFIGURAT", str(self.cognito)), \
             patch.object(dirijor, "COGNITO", self.cognito), patch.object(dirijor, "SCRIPT", echipa / "dirijor.py"):
            d = dirijor.Dirijor(self.cognito)
            with patch.object(d, "pueue", simuleaza), patch.object(d, "porneste_daemon", pueue.status), \
                 patch.object(d, "stare"), patch.object(dirijor, "tyto_deschis", return_value=True) as tyto:
                d.adauga(["1", "2", "3"])
                tyto.assert_not_called()
        self.assertEqual([(t["group"], t["dependencies"]) for t in pueue.tasks.values()],
                         [("lucru-codex", []), ("lucru-codex", []), ("date", [102]),
                          ("lucru-claude", []), ("date", [104])])
        executa(*comenzi[0], cwd=self.cognito, env=mediu)
        with ThreadPoolExecutor(max_workers=2) as lucratori:
            faze_lucru = [lucratori.submit(executa, *comenzi[i], cwd=self.cognito, env=mediu) for i in (1, 3)]
            for faza in faze_lucru:
                faza.result()
        self.assertNotEqual((self.tmp / "claude").read_text(), (self.tmp / "codex").read_text())
        self.assertTrue((echipa / "proba.py").is_file())
        # Sarcina 318: commitul raportului vine după cel al lucrării.
        self.assertEqual(git(atelier, "log", "-2", "--format=%s").splitlines(),
                         ["Raportul lucrării 1 (Probă cod)", "Probă cod (sarcina 1)"])
        self.assertEqual(self.citeste("SELECT id FROM surse"), [("test",)])
        self.progres_tyto()
        executa(*comenzi[2], cwd=self.cognito, env=mediu)
        self.assertEqual(self.citeste("SELECT id FROM surse ORDER BY id"), [("import",), ("test",)])
        self.assertEqual(self.citeste("SELECT id FROM incercari"), [("tyto-1",)])
        self.assertEqual(self.citeste("SELECT ultima_incercare FROM stari"), [("tyto-1",)])
        self.assertEqual(git(self.cognito, "log", "-1", "--format=%s"), "Probă import (sarcina 2)")
        self.assertTrue(git(self.cognito, "show", "--format=", "--name-only", "HEAD").startswith("Sistem/importuri/2-"))
        self.assertFalse((self.cognito / "Echipa").exists())
        self.assertTrue(all(d.citeste_stare(nr)["faza"] == "publicat" for nr in ("1", "2")))
        istoric = (d.stari / "banda_date_istoric.jsonl").read_text().splitlines()
        self.assertEqual([json.loads(r)["pas"] for r in istoric], ["importul copiei"])
        cale = self.tmp / "corectie.json"
        cale.write_text(json.dumps({"id": "test", "titlu": "Schimbat după instantaneu"}))
        registru_cli(self.cognito, "sursa", "corecteaza", str(cale))
        executa(*comenzi[4], cwd=self.cognito, env=mediu, ok=1)
        self.assertEqual(d.citeste_stare("3")["faza"], "neconfirmat")
        self.assertIn("surse[test]", d.citeste_stare("3")["motiv"])
        self.assertEqual(self.citeste("SELECT titlu FROM surse WHERE id='test'"), [("Schimbat după instantaneu",)])
        self.assertEqual(git(self.cognito, "rev-list", "--count", "HEAD"), "2")
        executa(sys.executable, "-B", str(echipa / "dirijor.py"), "stare", cwd=self.cognito, env=mediu)
        self.assertTrue((echipa / "Stare.md").is_file())
        verificare = """
import json
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import dirijor, mcp_cognito, punte_mcp
c = mcp_cognito.Cognito(dirijor.COGNITO, doar_citire=True)
assert c.sarcina('2')['fisier'] == 'Echipa/Coada/2-import.md'
assert c.sarcina('2')['stare']['faza'] == 'publicat'
assert c.sarcina('3')['de_decis']
assert c.panou.d.radacina == Path(sys.argv[2])
assert c.panou.tablou() == json.loads((c.d.stari / 'tablou.json').read_text())
assert mcp_cognito.dosar_punte_implicit() == Path(punte_mcp.DOSAR)
assert Path(punte_mcp.DOSAR).name.startswith('.cognito-')
"""
        executa(sys.executable, "-B", "-c", verificare, str(echipa), str(self.cognito), env=mediu)
        with patch.dict(os.environ, mediu, clear=True):
            self.assertTrue(Path(punte_mcp.dosar_configurat("nefolosit")).name.startswith(".cognito-"))


if __name__ == "__main__":
    unittest.main()
