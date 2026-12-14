"""Probe ale importului JSON, inclusiv pe un instantaneu al datelor curente."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
import os
from pathlib import Path
import shutil
import signal
import sys
import tempfile
from threading import Barrier
import unittest
from unittest.mock import patch
from uuid import uuid4

import dirijor
from test_sprijin import FARA_SISTEM, SISTEM, init_git, executa

if not (SISTEM / "import_json_copie.py").is_file():
    raise unittest.SkipTest(FARA_SISTEM)
sys.path.insert(0, str(SISTEM))

import apis
import importa
import import_copie
import import_json_copie
import registru
import tyto


APIS, DATE, LEXIC, DB = "registru_apis.json", "date.json", "lexic.json", "cognito.db"


class ProbeImportJson(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="cognito-178-")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.cognito = self.tmp / "Cognito"
        self.sistem = self.cognito / "Sistem"
        self.sistem.mkdir(parents=True)
        for nume in ("registru.py", "import_copie.py", "import_json_copie.py", "importa.py", "apis.py", "tyto.py"):
            shutil.copyfile(SISTEM / nume, self.sistem / nume)
        sursa = os.environ.get("COGNITO_PROBA_DATE")
        if sursa:
            sursa = Path(sursa)
            importa.continut_sqlite(sursa, self.sistem)
            for n in (APIS, DATE, LEXIC):
                shutil.copyfile(sursa / "Sistem" / n, self.sistem / n)
            shutil.copytree(sursa / "Materii", self.cognito / "Materii")
        else:
            self.registru(self.cognito, "init")
            self.scrie(self.sistem / APIS, {"elemente": [
                {"id": f"t:{i}", "element": i, "tip": "termen", "materie": "Probă", "sens": "Probă"} for i in ("a", "b")
            ]})
            self.scrie(self.sistem / DATE, {"versiune": 1, "banci": [{
                "materie": "Probă", "nume": "Probă", "module": {"1": "Probă"}, "itemi": [
                    {"id": f"data-{i}", "modul": "1", "tip": "valoare", "intrebare": f"Care este valoarea {i}?",
                     "raspuns": "2", "variante": ["3", "4", "5"], "leg": "t:a"} for i in ("a", "b")
                ],
            }]})
            self.scrie(self.sistem / LEXIC, {"elemente": {
                "t:a": {"element": "A", "treapta": 2}, "t:b": {"element": "B", "treapta": 1},
            }, "istoric": []})
            materie = self.cognito / "Materii" / "Probă"
            materie.mkdir(parents=True)
            (materie / "Harta materiei.md").write_text("1. Probă\n", encoding="utf-8")
        harta = self.cognito / "Harta"
        harta.mkdir()
        (harta / apis.NUME_HARTA).write_text("# Harta probei\n", encoding="utf-8")
        self.id_lexic = list(importa.citeste(self.sistem / LEXIC)["elemente"])[:2]

    def registru(self, dosar, *args):
        return executa(sys.executable, "-B", str(SISTEM / "registru.py"), "--dosar", str(dosar), *args)

    def scrie(self, cale, doc):
        importa.scrie_atomic(cale, importa.codifica(doc))

    def schimba(self, sistem, n, muta):
        cale = sistem / n
        continut = importa.citeste(cale)
        muta(continut)
        self.scrie(cale, continut)

    def lucreaza(self, nume, muta, *, aliniere=None):
        i = uuid4().hex
        baza, lucru = self.tmp / f"baza-{i}", self.tmp / f"lucru-{i}"
        (lucru / "Sistem").mkdir(parents=True)
        import_copie.instantaneu(self.cognito, baza, lucru / "Sistem", nume)
        if aliniere:
            aliniere.wait(timeout=10)
        muta(lucru)
        doc = import_copie.diferente_fisiere(baza, lucru / "Sistem", i, nume)
        cale = self.tmp / f"{i}.json"
        self.scrie(cale, doc)
        return cale

    @staticmethod
    def date(doc):
        return [r for banca in doc["banci"] for r in banca["itemi"] if not r.get("ref")]

    def test_lucrari_simultane_pe_intrari_diferite_din_fiecare_fisier(self):
        selectoare = {
            APIS: lambda d, i: d["elemente"][i],
            DATE: lambda d, i: self.date(d)[i],
            LEXIC: lambda d, i: d["elemente"][self.id_lexic[i]],
        }
        for n, rand in selectoare.items():
            camp = "element" if n == LEXIC else "sursa"
            with self.subTest(fisier=n), ThreadPoolExecutor(max_workers=2) as lucratori:
                aliniere = Barrier(2)

                def lucreaza(i):
                    def citeste_si_schimba(lucru):
                        self.schimba(lucru / "Sistem", n, lambda d: rand(d, i).update({camp: f"Probă {i}"}))
                    return self.lucreaza((n,), citeste_si_schimba, aliniere=aliniere)

                for cale in lucratori.map(lucreaza, (0, 1)):
                    self.assertTrue(import_copie.importa(self.cognito, cale))
                    self.assertFalse(import_copie.importa(self.cognito, cale))
                real = importa.citeste(self.sistem / n)
                self.assertEqual([rand(real, i)[camp] for i in (0, 1)], ["Probă 0", "Probă 1"])

    def test_loturile_apis_se_predau_separat_de_termeni(self):
        initial = importa.citeste(self.sistem / APIS)

        def lot(lucru, materie):
            self.schimba(lucru / "Sistem", APIS, lambda doc: apis.lot_nou(doc, materie, "Probă", ""))

        a = self.lucreaza((APIS,), lambda lucru: lot(lucru, "Probă lot A"))
        b = self.lucreaza((APIS,), lambda lucru: lot(lucru, "Probă lot B"))
        for cale in (a, b):
            self.assertEqual(len(importa.citeste(cale)["fisiere"][APIS]), 1)
            self.assertEqual(importa.citeste(cale)["fisiere"][APIS][0][0][0], "loturi")
            self.assertTrue(import_copie.importa(self.cognito, cale))
        final = importa.citeste(self.sistem / APIS)
        self.assertIn("Probă lot A#1", final["loturi"])
        self.assertIn("Probă lot B#1", final["loturi"])
        self.assertEqual({e["id"]: e for e in final["elemente"]}, {e["id"]: e for e in initial["elemente"]})

    def test_aceeasi_data_a_doua_lucrare_ajunge_la_de_decis(self):
        echipa = self.tmp / "Atelier" / "Echipa"
        coada = echipa / "Coada"
        coada.mkdir(parents=True)
        (echipa.parent / dirijor.MARCAJ_ATELIER).write_text("Atelier de probă.\n")
        (echipa / "Jurnal.md").write_text("# Jurnalul probei\n")
        shutil.copyfile(dirijor.SCRIPT.parent / "modele.json", echipa / "modele.json")
        for nr in ("1", "2"):
            (coada / f"{nr}-date.md").write_text(
                "Lucrător: codex\nScrie în Sistem: da\nDate separate: date.json\n\n# Probă pe date\n",
                encoding="utf-8",
            )
        (self.cognito / ".gitignore").write_text("Sistem/*.db*\nSistem/.copii/\n")
        init_git(self.cognito)
        with patch.object(dirijor, "SCRIPT", echipa / "dirijor.py"), \
             patch.object(dirijor, "COGNITO_CONFIGURAT", str(self.cognito)), \
             patch.object(dirijor, "COGNITO", self.cognito), \
             patch.object(dirijor, "tyto_deschis", return_value=False):
            d = dirijor.Dirijor(self.cognito)
            d.banda_curenta = "date"
            d.stare = lambda: None
            for nr in ("1", "2"):
                s = d.sarcina(nr)
                d.marcaj(nr).parent.mkdir(parents=True)
                stare = {"faza": "produs", "rezultat": "REZULTAT: făcut", "incercari": []}
                lucru = d.pregateste_copia_bazei(s, stare)
                self.assertFalse((lucru / "Sistem" / DB).exists())
                self.schimba(lucru / "Sistem", DATE, lambda doc: self.date(doc)[0].update(sursa=f"Probă {nr}"))
                d.preda_copia_bazei(s, stare)
            self.assertEqual(d.ruleaza("1", amana=True), 0)
            with self.assertRaisesRegex(RuntimeError, r"date\.json\[banci / .* / itemi / "):
                d.ruleaza("2", amana=True)
            self.assertEqual(d.citeste_stare("1")["faza"], "publicat")
            self.assertEqual(d.citeste_stare("2")["faza"], "neconfirmat")
            self.assertIn(self.date(importa.citeste(self.sistem / DATE))[0]["id"], d.citeste_stare("2")["motiv"])
            self.assertEqual(self.date(importa.citeste(self.sistem / DATE))[0]["sursa"], "Probă 1")

    def dirijor_proba(self, fisiere):
        echipa = self.tmp / "Atelier" / "Echipa"
        coada = echipa / "Coada"
        coada.mkdir(parents=True)
        (coada / "1-date.md").write_text(
            "Lucrător: codex\nScrie în Sistem: da\nDate separate: " + ", ".join(fisiere) + "\n\n# Probă\n",
            encoding="utf-8",
        )
        with patch.object(dirijor, "echipa_pentru", return_value=echipa):
            d = dirijor.Dirijor(self.cognito)
        d.marcaj("1").parent.mkdir(parents=True)
        return d, d.sarcina("1")

    def test_scripturile_pornesc_in_copia_pregatita_de_dirijor(self):
        d, s = self.dirijor_proba((APIS, DATE, LEXIC))
        stare = {"faza": "produs", "incercari": []}
        lucru = d.pregateste_copia_bazei(s, stare)
        self.addCleanup(shutil.rmtree, lucru)
        for script, cmd in (("apis.py", "loturi"), ("tyto.py", "lista")):
            with self.subTest(script=script):
                executa(sys.executable, "-B", str(lucru / "Sistem" / script), "--dosar", str(lucru), cmd)
        harta = lucru / "Harta" / apis.NUME_HARTA
        self.assertEqual(harta.read_bytes(), (self.cognito / "Harta" / harta.name).read_bytes())
        self.assertEqual(harta.stat().st_mode & 0o222, 0)
        self.assertEqual(importa.citeste(d.preda_copia_bazei(s, stare))["fisiere"], {})

    def test_pozitiile_noi_se_aseaza_fara_a_muta_termenii_existenti(self):
        nume = "Probă#1"
        lot = {"materie": "Probă", "nr": 1}

        def termen(id_, ordine):
            return {"id": id_, "tip": "termen", "materie": "Probă", "element": id_,
                    "lot": nume, "ordine": ordine}

        a, b, c = termen("t:a", 2), termen("t:b", 2), termen("t:c", 3)
        initial = {"elemente": [a], "loturi": {nume: lot}}
        primit, conflicte = import_json_copie.imbina(
            APIS, initial, [[["elemente", e["id"]], None, e] for e in (b, c)])
        self.assertFalse(conflicte)
        self.assertEqual([(e["id"], e["ordine"]) for e in primit["elemente"]],
                         [("t:a", 2), ("t:b", 3), ("t:c", 4)])
        self.assertEqual(b["ordine"], 2)

        completat = {**a, "aparitii": [{"lot": nume, "ordine": 3}]}
        complet, conflicte = import_json_copie.imbina(
            APIS, primit, [[["elemente", a["id"]], a, completat]])
        self.assertFalse(conflicte)
        self.assertEqual(complet["elemente"][0]["ordine"], 2)
        self.assertEqual(complet["elemente"][0]["aparitii"][0]["ordine"], 5)

    def test_predarea_refuza_reordonarea_listelor(self):
        for nume, lista in ((APIS, lambda d: d["elemente"]),
                            (DATE, lambda d: d["banci"][0]["itemi"])):
            with self.subTest(fisier=nume), self.assertRaisesRegex(registru.Eroare, "Reordonare refuzată"):
                self.lucreaza((nume,), lambda lucru: self.schimba(lucru / "Sistem", nume,
                                                                 lambda doc: lista(doc).reverse()))

    def test_backup_cu_doar_shm(self):
        sursa = self.sistem / DB
        shm = sursa.with_name(DB + "-shm")
        with closing(registru.deschide(self.cognito)) as con:
            con.execute("SELECT COUNT(*) FROM meta").fetchone()
            continut = shm.read_bytes()
        sursa.with_name(DB + "-wal").unlink(missing_ok=True)
        shm.write_bytes(continut)
        original = sursa.read_bytes()
        tinta = self.tmp / DB
        import_copie.copiaza(sursa, tinta)
        self.assertTrue(tinta.is_file())
        self.assertEqual(sursa.read_bytes(), original)

    def test_backup_nu_lasa_fisiere_temporare(self):
        iesire = self.tmp / "iesire"
        iesire.mkdir()
        import_copie.copiaza(self.sistem / DB, iesire / DB)
        self.assertEqual([x.name for x in iesire.iterdir()], [DB])

    def test_tyto_deschis_amana_doar_importul_cu_schimbari_json(self):
        for cu_json in (True, False):
            with self.subTest(cu_json=cu_json), tempfile.TemporaryDirectory(dir=self.tmp) as tmp:
                radacina = Path(tmp)
                cognito = radacina / "Cognito"
                shutil.copytree(self.cognito, cognito, ignore=shutil.ignore_patterns("*-wal", "*-shm"))
                init_git(cognito)
                with patch.multiple(self, tmp=radacina, cognito=cognito):
                    d, s = self.dirijor_proba((DB, DATE))
                self.assertFalse(d.scrie_acum(s.nr))
                with patch.object(dirijor, "tyto_deschis", return_value=True) as tyto_deschis:
                    stare = {"faza": "produs"}
                    lucru = d.pregateste_copia_bazei(s, stare)
                    self.addCleanup(shutil.rmtree, lucru)
                    self.sursa_noua(lucru)
                    if cu_json:
                        self.schimba(lucru / "Sistem", DATE,
                                     lambda doc: self.date(doc)[0].update(sursa="Probă Tyto"))
                    d.preda_copia_bazei(s, stare)
                    tyto_deschis.assert_not_called()
                    self.assertEqual(d.scrie_acum(s.nr), cu_json)
                    d.banda_curenta = "date"
                    with patch.object(d, "amana", return_value=0) as amana, \
                         patch.object(d, "publica", return_value=0) as publica:
                        self.assertEqual(d.pas_de_scriere(s, stare), 0)
                        self.assertEqual(amana.called, cu_json)
                        self.assertEqual(publica.called, not cu_json)
                        with patch.object(self, "cognito", cognito):
                            self.assertEqual(self.exista_sursa(), not cu_json)
                        if cu_json:
                            tyto_deschis.return_value = False
                            self.assertEqual(d.pas_de_scriere(s, stare), 0)
                            self.assertTrue(publica.called)
                            with patch.object(self, "cognito", cognito):
                                self.assertTrue(self.exista_sursa())

    def test_veghea_recupereaza_inainte_de_planificare(self):
        d, _ = self.dirijor_proba((DB, DATE, LEXIC))
        cale = self.mixt()
        initial = (self.sistem / DATE).read_bytes()
        self.opreste_importul(cale)
        self.assertNotEqual((self.sistem / DATE).read_bytes(), initial)
        automat = d.stari / "automat"
        automat.touch()

        mesaje = []

        def stare():
            automat.unlink()
            mesaje.extend(d.de_decis())

        with patch.object(dirijor, "VEGHE", 0), patch.object(dirijor, "tyto_deschis", return_value=True), \
             patch.object(d, "stare", side_effect=stare) as afiseaza, \
             patch.object(d, "roteste_la_veghe", side_effect=automat.unlink) as rotire, \
             patch.object(d, "planifica"), patch.object(d, "urmareste_agentii_liberi"), \
             patch.object(d, "asigura_panou"):
            d.veghe()
            afiseaza.assert_called_once()
            rotire.assert_not_called()
        self.assertIn("Ține Tyto, Tyto nou și Cognito închise", "\n".join(mesaje))
        self.assertTrue(importa.pendinte(self.sistem))

        la_planificare = []

        def planifica():
            automat.unlink()
            la_planificare.append(importa.pendinte(self.sistem))

        automat.touch()
        with patch.object(dirijor, "VEGHE", 0), patch.object(dirijor, "tyto_deschis", return_value=False), \
             patch.object(d, "stare"), patch.object(d, "roteste_la_veghe"), \
             patch.object(d, "planifica", side_effect=planifica) as plan, \
             patch.object(d, "urmareste_agentii_liberi"), patch.object(d, "asigura_panou"):
            d.veghe()
            plan.assert_called_once()
        self.assertEqual(la_planificare, [[]])
        self.assertEqual((self.sistem / DATE).read_bytes(), initial)
        self.assertFalse(self.exista_sursa())
        self.assertNotIn("Ține Tyto, Tyto nou și Cognito închise", "\n".join(d.de_decis()))

    def opreste_importul(self, cale, punct="inainte de confirmare"):
        script = """
import os, signal, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import importa, import_copie
dosar = Path(sys.argv[2])
if sys.argv[4] == "dupa registru":
    scrie = importa.scrie_atomic
    def opreste(cale, *args):
        scrie(cale, *args)
        if cale == dosar / "Sistem/registru_apis.json":
            os.kill(os.getpid(), signal.SIGKILL)
    importa.scrie_atomic = opreste
else:
    import_copie.confirma = lambda *a: os.kill(os.getpid(), signal.SIGKILL)
import_copie.importa(dosar, Path(sys.argv[3]))
"""
        executa(sys.executable, "-B", "-c", script, str(SISTEM), str(self.cognito), str(cale),
                punct, ok=-signal.SIGKILL)

    def import_cu_termen_nou(self, id_):
        def lucreaza(lucru):
            def adauga(doc):
                doc["elemente"].append({"id": id_, "element": "Probă 191", "tip": "termen",
                                        "materie": "Probă", "sens": "Probă"})
            self.schimba(lucru / "Sistem", APIS, adauga)
            self.schimba(lucru / "Sistem", LEXIC, lambda doc: doc["elemente"].update({id_: {"element": "Probă 191"}}))
            self.sursa_noua(lucru)

        return self.lucreaza((DB, APIS, LEXIC), lucreaza)

    def test_200_importul_asteapta_si_conflictul_lasa_lucrul_fara_date_sa_mearga(self):
        id_ = "t:proba-200"
        cale = self.import_cu_termen_nou(id_)
        ulterior = self.lucreaza((DB,), lambda lucru: None)
        d, s = self.dirijor_proba((DB,))
        for nr, antet in ((2, "Scrie în Sistem: da\n"), (3, "Doar citire: da\n")):
            (d.coada / f"{nr}-proba.md").write_text(f"Lucrător: codex\n{antet}\n# Probă\n")
        init_git(self.cognito)
        self.opreste_importul(cale, "dupa registru")
        self.schimba(self.sistem, LEXIC, lambda lex: lex["elemente"].update({
            id_: {"element": "Altă etichetă din Tyto", "treapta": 2},
        }))
        stare = {"faza": "produs"}
        d.salveaza(s.nr, stare)
        with patch.object(d, "preda_copia_bazei", return_value=ulterior), \
                patch.object(d, "publica", return_value=0) as publica:
            self.assertEqual(d.importa_copia_bazei(s, stare), 0)
            publica.assert_not_called()
        asteapta = d.citeste_stare(s.nr)
        self.assertEqual(asteapta["faza"], "produs")
        self.assertIn("recuperarea importului întrerupt", asteapta["amanare"])

        automat = d.stari / "automat"
        automat.touch()
        plan = []
        planifica = d.planifica

        def o_trecere():
            try:
                plan.extend(planifica())
            finally:
                automat.unlink(missing_ok=True)

        def urmatoarea_trecere(*_):
            automat.unlink(missing_ok=True)
            return 0

        with patch.object(dirijor, "VEGHE", 1), patch.object(dirijor, "tyto_deschis", return_value=False), \
             patch.object(d, "stare"), patch.object(d, "roteste_la_veghe"), patch.object(d, "adauga"), \
             patch.object(d, "planifica", side_effect=o_trecere), patch.object(d, "urmareste_agentii_liberi"), \
             patch.object(d, "asigura_panou"), patch.object(dirijor.time, "sleep", side_effect=urmatoarea_trecere):
            d.veghe()
        self.assertEqual(plan, ["3"])
        decizie = "\n".join(d.de_decis())
        self.assertIn("Conflict de recuperare", decizie)
        self.assertIn(id_, decizie)
        self.assertIn("eticheta din Tyto", decizie)
        self.assertIn("eticheta din import", decizie)
        self.assertTrue(importa.pendinte(self.sistem))

        self.schimba(self.sistem, LEXIC, lambda lex: lex["elemente"][id_].update(element="Probă 191"))
        with patch.object(dirijor, "tyto_deschis", return_value=False), patch.object(d, "stare"):
            self.assertTrue(d.recupereaza_importul_intrerupt())
        self.assertEqual(importa.citeste(self.sistem / LEXIC)["elemente"][id_]["treapta"], 2)
        self.assertNotIn("Conflict de recuperare", "\n".join(d.de_decis()))
        with patch.object(d, "preda_copia_bazei", return_value=ulterior), \
                patch.object(d, "publica", return_value=0) as publica:
            self.assertEqual(d.importa_copia_bazei(s, stare), 0)
            publica.assert_called_once()

    def test_termenul_nou_nu_apare_inainte_de_confirmare(self):
        id_ = "t:proba-191"
        cale = self.import_cu_termen_nou(id_)
        initial = [(self.sistem / n).read_bytes() for n in (APIS, LEXIC)]
        self.opreste_importul(cale)
        self.assertEqual([(self.sistem / n).read_bytes() for n in (APIS, LEXIC)], initial)
        self.assertFalse(self.exista_sursa())
        importa.recupereaza(self.cognito)
        self.assertEqual([(self.sistem / n).read_bytes() for n in (APIS, LEXIC)], initial)
        self.assertFalse(importa.pendinte(self.sistem))

        self.opreste_importul(cale, "dupa registru")
        self.assertTrue(self.exista_sursa())
        self.assertIn(id_, {e["id"] for e in importa.citeste(self.sistem / APIS)["elemente"]})
        self.assertEqual((self.sistem / LEXIC).read_bytes(), initial[1])
        with tyto.lacat_lexic(self.cognito):
            lex = tyto.citeste_lexic(self.cognito)
            lex["elemente"][id_] = {"element": "Probă 191", "treapta": 1}
            tyto.scrie_lexic(self.cognito, lex)
        importa.recupereaza(self.cognito)
        self.assertFalse(importa.pendinte(self.sistem))
        self.assertIn(id_, {e["id"] for e in importa.citeste(self.sistem / APIS)["elemente"]})
        self.assertEqual(importa.citeste(self.sistem / LEXIC), lex)

    def test_importul_refuza_stergerile_cu_identificator(self):
        lot = {"materie": "Probă", "nr": 1}
        element = {"id": "t:a", "tip": "termen", "materie": "Probă", "element": "A"}
        registru_apis = {"elemente": [element], "loturi": {"Probă#1": lot}}
        banca = {"materie": "Probă", "itemi": [{"id": "data-a"}]}
        date = {"banci": [banca]}
        lexic = {"elemente": {"t:a": {"element": "A"}}}
        for nume, doc, cheie in (
            (APIS, registru_apis, ("elemente", "t:a")),
            (APIS, registru_apis, ("loturi", "Probă#1")),
            (DATE, date, ("banci", tyto.norm("Probă"), "itemi", "data-a")),
            (DATE, date, ("banci", tyto.norm("Probă"))),
            (LEXIC, lexic, ("elemente", "t:a")),
        ):
            with self.subTest(fisier=nume, cheie=cheie):
                inainte = import_json_copie.intrari(nume, doc)[cheie]
                if nume == LEXIC:
                    inainte = import_json_copie.amprenta(inainte)
                with self.assertRaisesRegex(registru.Eroare, f"Rând protejat: .*{cheie[-1]}"):
                    import_json_copie.imbina(nume, doc, [[list(cheie), inainte, None]])

    def salveaza_tyto(self):
        k = self.id_lexic[1]
        runda = {"id": "proba-178", "i": 0, "raspunsuri": {"0": {"corect": True}}}
        scriitor = os.environ.get("COGNITO_PROBA_TYTO")
        if scriitor:
            executa("node", "-e", """const [cale, root, mesaj] = process.argv.slice(1);
require(cale).actualizeazaLexic(root, JSON.parse(mesaj)).catch(e => { console.error(e); process.exitCode = 1; });""",
                    scriitor, str(self.cognito), json.dumps({
                        "elemente": {k: {"treapta": 3}}, "runda": runda,
                        "istoric": [{"cheie": "proba-178"}], "stare_lot": {
                            "id": "Probă#1", "stare": "pauza", "initiale": {},
                        },
                    }))
        else:
            with tyto.lacat_lexic(self.cognito):
                lex = tyto.citeste_lexic(self.cognito)
                lex["elemente"][k]["treapta"] = 3
                lex["istoric"].append({"cheie": "proba-178"})
                lex.setdefault("tyto_app", {}).update(runda=runda, stari_loturi={"Probă#1": "pauza"})
                tyto.scrie_lexic(self.cognito, lex)
        return importa.citeste(self.sistem / LEXIC)

    def schimba_lexicul(self, lucru):
        self.schimba(lucru / "Sistem", LEXIC, lambda x: x["elemente"][self.id_lexic[0]].update(element="Etichetă"))

    def test_progresul_tyto_in_timpul_lucrarii_ramane(self):
        def lucreaza(lucru):
            self.schimba_lexicul(lucru)
            self.progres = self.salveaza_tyto()
        cale = self.lucreaza((LEXIC,), lucreaza)
        self.assertTrue(import_copie.importa(self.cognito, cale))
        self.progres["elemente"][self.id_lexic[0]]["element"] = "Etichetă"
        self.assertEqual(importa.citeste(self.sistem / LEXIC), self.progres)
        self.assertNotIn("raspunsuri", cale.read_text())

    def test_lexicul_refuza_progresul_din_copie_si_conflictul_pe_acelasi_termen(self):
        k = self.id_lexic[0]
        with self.assertRaisesRegex(registru.Eroare, "Progres protejat"):
            self.lucreaza((LEXIC,), lambda lucru: self.schimba(
                lucru / "Sistem", LEXIC, lambda d: d["elemente"][k].update(treapta=3, exclus=True)))
        cale = self.lucreaza((LEXIC,), self.schimba_lexicul)
        with tyto.lacat_lexic(self.cognito):
            real = tyto.citeste_lexic(self.cognito)
            real["elemente"][k]["ultima"] = "proba-178"
            tyto.scrie_lexic(self.cognito, real)
        with self.assertRaisesRegex(registru.Eroare, r"lexic\.json\[elemente / "):
            import_copie.importa(self.cognito, cale)
        self.assertEqual(importa.citeste(self.sistem / LEXIC), real)

    def sursa_noua(self, lucru):
        cale = lucru / "sursa.json"
        self.scrie(cale, {"surse": [{"id": "proba-178", "fisier": "proba.pdf", "autor": "Probă",
                                   "titlu": "Probă", "fel": "referinta"}]})
        self.registru(lucru, "importa", str(cale))

    def exista_sursa(self):
        with closing(registru.deschide(self.cognito, doar_citire=True)) as con:
            return con.execute("SELECT id FROM surse WHERE id='proba-178'").fetchone() is not None

    def test_baza_nu_intra_cand_validarea_json_refuza_importul(self):
        initial = (self.sistem / DATE).read_bytes()

        def lucreaza(lucru):
            self.sursa_noua(lucru)
            self.schimba(lucru / "Sistem", DATE, lambda doc: self.date(doc)[0].update(variante=[]))

        cale = self.lucreaza((DB, DATE), lucreaza)
        with self.assertRaisesRegex(registru.Eroare, "Verificarea JSON"):
            import_copie.importa(self.cognito, cale)
        self.assertEqual((self.sistem / DATE).read_bytes(), initial)
        self.assertFalse(self.exista_sursa())
        self.assertEqual(importa.pendinte(self.sistem), [])

    def mixt(self):
        def lucreaza(lucru):
            self.sursa_noua(lucru)
            self.schimba(lucru / "Sistem", DATE, lambda doc: self.date(doc)[0].update(sursa="Probă 178"))
            self.schimba_lexicul(lucru)
        return self.lucreaza((DB, DATE, LEXIC), lucreaza)

    def test_eroare_la_scriere_anuleaza_baza_si_json_deja_inlocuit(self):
        initiale = [(self.sistem / n).read_bytes() for n in (DATE, LEXIC)]
        cale = self.mixt()
        scrie = importa.scrie_atomic

        def refuza(tinta, date):
            if tinta == self.sistem / LEXIC:
                raise OSError("Probă: scriere lexic refuzată")
            scrie(tinta, date)

        with patch.object(importa, "scrie_atomic", side_effect=refuza):
            with self.assertRaisesRegex(OSError, "scriere lexic refuzată"):
                import_copie.importa(self.cognito, cale)
        self.assertFalse(self.exista_sursa())
        self.assertEqual([(self.sistem / n).read_bytes() for n in (DATE, LEXIC)], initiale)
        self.assertTrue(import_copie.importa(self.cognito, cale))
        self.assertTrue(self.exista_sursa())

    def test_recuperare_dupa_oprire_intre_json_si_commit_pastreaza_ce_a_scris_tyto(self):
        cale = self.mixt()
        initial_date = (self.sistem / DATE).read_bytes()
        eticheta = importa.citeste(self.sistem / LEXIC)["elemente"][self.id_lexic[0]]["element"]
        self.opreste_importul(cale)
        self.assertEqual(len(importa.pendinte(self.sistem)), 1)
        self.assertFalse(self.exista_sursa())
        progres = self.salveaza_tyto()
        importa.recupereaza(self.cognito)
        progres["elemente"][self.id_lexic[0]]["element"] = eticheta
        self.assertEqual(importa.citeste(self.sistem / LEXIC), progres)
        self.assertEqual((self.sistem / DATE).read_bytes(), initial_date)
        self.assertFalse(self.exista_sursa())
        self.assertEqual(importa.pendinte(self.sistem), [])


if __name__ == "__main__":
    unittest.main()
