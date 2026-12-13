"""Sarcina 253: împărțirea pe bune, resetul lui Claude din text, estimarea vie și bara de progres."""

import csv
from datetime import datetime
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import dirijor
import estimari


class Echilibrare(unittest.TestCase):
    def setUp(self):
        dosar = tempfile.TemporaryDirectory(prefix="cognito-echilibrare-")
        self.addCleanup(dosar.cleanup)
        self.d = dirijor.Dirijor(Path(dosar.name))
        self.d.stari.mkdir(parents=True)
        self.acum = estimari.moment("2026-12-13T21:40")
        ceas = patch.object(dirijor.time, "time", return_value=self.acum)
        ceas.start()
        self.addCleanup(ceas.stop)

    def lucrare(self, nr, antet, nume="lucrare"):
        (self.d.coada / f"{nr}-{nume}.md").write_text(
            f"Dosar: {self.d.radacina}\nFel: cod\n{antet}\n# Lucrare de probă\n", encoding="utf-8")

    def pregateste(self, cote, istoric=True, sarcina="8-cod", model="implicit"):
        """`cote`: {agent: (reset de 5 ore față de acum, rămas 5 ore, rămas săptămână)}. Cu `istoric`, cinci
        rulări reușite pe agent, fiecare cu 4 pp din fiecare fereastră, dau estimarea de durată și de cost."""
        joburi = [{"id": 1, "stare": "Running", "eticheta": "1-lucrare", "sarcina": "1"}]
        date = {"actualizat": datetime.fromtimestamp(self.acum).astimezone().isoformat(),
                "coada": {"verificata": True, "joburi": joburi}, "agenti": []}
        self.lucrare(1, "Lucrător: codex")
        self.d.salveaza("1", {"faza": "in_lucru", "inceput": self.acum - 60, "lucrator": "codex",
                             "log": "activa.log"})
        with (self.d.echipa / "Consum.tsv").open("w", encoding="utf-8", newline="") as f:
            scriitor = csv.DictWriter(f, fieldnames=dirijor.COLOANE.split("\t"), delimiter="\t")
            scriitor.writeheader()
            for agent, (reset, sesiune, saptamana) in cote.items():
                reset = self.acum + reset

                def citire(la, ramas_sesiune, ramas_saptamana):
                    return dirijor.cota("CodexBar", citita=la,
                                        sesiune={"ramas": ramas_sesiune, "reset": reset},
                                        saptamana={"ramas": ramas_saptamana, "reset": reset + 86400})

                for i in range(5 if istoric else 0):
                    start = self.acum - (7 - i) * 1800
                    scriitor.writerow({"data": datetime.fromtimestamp(start, estimari.ZONA).isoformat(),
                                        "sarcina": sarcina, "lucrator": agent, "efort": "medium",
                                        "model": model, "minute": 5 + i, "incercare": f"{agent}-{i}",
                                        "tokeni": 100 + i, "cache": 80, "rezultat": "produs"})
                    for la, delta in ((start - 60, 0), (start + (7 + i) * 60, 4)):
                        self.d.noteaza_cotele({agent: citire(la, 96 - delta, 95 - delta)}, la)
                for i in range(3):
                    la = self.acum - (2 - i) * 600
                    cota = citire(la, sesiune - i, saptamana - i)
                    self.d.noteaza_cotele({agent: cota}, la)
                date["agenti"].append({"agent": agent, "nume": agent.title(), "cote": cota})
        (self.d.stari / "tablou.json").write_text(json.dumps(date), encoding="utf-8")
        return date

    def cere_date(self):
        panou = dirijor.Panou(self.d, "proba", 8747)
        cerere = object.__new__(dirijor.CererePanou)
        cerere.server = SimpleNamespace(panou=panou)
        cerere.headers = {"Host": "localhost:8747"}
        cerere.path = "/date"
        with patch.object(cerere, "raspunde") as raspunde, patch.object(panou, "reimprospateaza"):
            cerere.do_GET()
        cod, corp, *_ = raspunde.call_args.args
        self.assertEqual(cod, 200)
        return corp

    # --- 1. Împărțirea ---------------------------------------------------------------------------
    def test_alege_singur_agentul_cu_bugetul_orar_mai_mare(self):
        # Aceleași reseturi: decide bugetul pe oră al ferestrei celei mai strânse (aici, săptămâna).
        self.pregateste({"claude": (6000, 90, 20), "codex": (6000, 90, 70)})
        self.lucrare(2, "Eligibili: claude, codex")
        self.assertTrue(self.d.sarcina("2").asteapta_agent)
        self.assertEqual(self.d.atribuie_automat(), ["2"])
        alegere = self.d.citeste_stare("2")["atribuire"]
        self.assertEqual((alegere["agent"], alegere["automat"]), ("codex", True))
        self.assertTrue(alegere["motiv"].startswith("Am ales Codex"), alegere["motiv"])
        self.assertIn("puncte procentuale pe oră", alegere["motiv"])
        s = self.d.sarcina("2")
        self.assertEqual(s.lucrator, "codex")
        self.assertFalse(s.asteapta_agent)
        self.assertIn("2", self.d.gata_de_pornire()[0])
        # Motivul, în cuvinte, în Stare.md și în panou.
        self.assertIn("merge la Codex (ales de dirijorul): Am ales Codex", "\n".join(self.d.rezumat_alegeri()))
        fisa = self.cere_date()["sfat"]["lucrari"]
        self.assertNotIn("2-lucrare", fisa)          # tabloul de probă nu are încă jobul 2 în Pueue
        date = json.loads((self.d.stari / "tablou.json").read_text())
        date["coada"]["joburi"].append({"id": 2, "stare": "Queued", "eticheta": "2-lucrare", "sarcina": "2"})
        (self.d.stari / "tablou.json").write_text(json.dumps(date))
        fisa = self.cere_date()["sfat"]["lucrari"]["2-lucrare"]
        self.assertEqual(fisa["alegere"]["agent"], "codex")
        self.assertTrue(fisa["alegere"]["automat"])
        # A doua trecere nu schimbă alegerea.
        self.assertEqual(self.d.atribuie_automat(), [])

    def test_cota_care_expira_prima_are_intaietate(self):
        self.pregateste({"claude": (6000, 90, 70), "codex": (2400, 90, 20)})
        self.lucrare(2, "Eligibili: claude, codex")
        self.assertEqual(self.d.atribuie_automat(), ["2"])
        self.assertEqual(self.d.citeste_stare("2")["atribuire"]["agent"], "codex")

    def test_planificarea_atribuie_inainte_de_pornire(self):
        self.pregateste({"claude": (6000, 90, 70), "codex": (6000, 90, 20)})
        self.lucrare(2, "Eligibili: claude, codex")
        (self.d.stari / "automat").touch()
        with patch.object(self.d, "scoate_joburi_moarte"), patch.object(self.d, "adauga") as adauga, \
                patch.object(self.d, "noteaza_asteptarile_planului"):
            self.d.planifica()
        self.assertEqual(self.d.citeste_stare("2")["atribuire"]["agent"], "claude")
        self.assertIn("2", adauga.call_args.args[0])

    def test_fara_estimare_ramane_la_de_decis(self):
        self.pregateste({"claude": (6000, 90, 70), "codex": (6000, 90, 70)}, istoric=False)
        self.lucrare(2, "Eligibili: claude, codex")
        self.assertEqual(self.d.atribuie_automat(), [])
        self.assertNotIn("atribuire", self.d.citeste_stare("2"))
        self.assertTrue(self.d.sarcina("2").asteapta_agent)
        self.d._tablou = json.loads((self.d.stari / "tablou.json").read_text())
        with patch.object(self.d, "urmareste_agentii_liberi", return_value=[]), \
                patch.object(self.d, "anunta_decizii"):
            randuri = "\n".join(self.d.de_decis())
        self.assertIn("2-lucrare` așteaptă alegerea agentului", randuri)
        self.assertNotIn("2", self.d.gata_de_pornire()[0])

    def test_estimarea_care_nu_incape_ramane_la_de_decis(self):
        # 3 pp rămase în ambele cote, iar o rulare costă 4 pp: nu încape nicăieri.
        self.pregateste({"claude": (6000, 5, 70), "codex": (6000, 5, 70)})
        self.lucrare(2, "Eligibili: claude, codex")
        self.assertEqual(self.d.atribuie_automat(), [])
        self.assertTrue(self.d.sarcina("2").asteapta_agent)

    def test_tabloul_vechi_nu_atribuie(self):
        date = self.pregateste({"claude": (6000, 90, 20), "codex": (6000, 90, 70)})
        date["actualizat"] = datetime.fromtimestamp(self.acum - 3600).astimezone().isoformat()
        (self.d.stari / "tablou.json").write_text(json.dumps(date))
        self.lucrare(2, "Eligibili: claude, codex")
        self.assertEqual(self.d.atribuie_automat(), [])

    def test_verificarea_merge_la_celalalt_furnizor(self):
        # Codex are bugetul mai mare, dar lucrarea verificată e a lui: verificarea merge la Claude.
        self.pregateste({"claude": (6000, 90, 20), "codex": (6000, 90, 70)}, sarcina="8-verificarea-cod-7")
        self.lucrare(3, "Lucrător: codex", "autor")
        self.d.salveaza("3", {"faza": "publicat", "lucrator": "codex"})
        self.lucrare(4, "Eligibili: claude, codex\nVerifică: 3", "verificarea-3")
        self.assertEqual(self.d.atribuie_automat(), ["4"])
        alegere = self.d.citeste_stare("4")["atribuire"]
        self.assertEqual(alegere["agent"], "claude")
        self.assertIn("singurul agent eligibil de la alt furnizor", alegere["motiv"])

    def test_verificarea_cu_autor_necunoscut_asteapta(self):
        self.pregateste({"claude": (6000, 90, 20), "codex": (6000, 90, 70)}, sarcina="8-verificarea-cod-7")
        self.lucrare(3, "Lucrător: codex", "autor")
        self.lucrare(4, "Eligibili: claude, codex\nVerifică: 3", "verificarea-3")
        self.assertEqual(self.d.atribuie_automat(), [])
        self.assertTrue(self.d.sarcina("4").asteapta_agent)
        # Fără istoricul verificărilor, nici verificarea cu autor cunoscut nu pornește singură.
        self.d.salveaza("3", {"faza": "publicat", "lucrator": "codex"})
        (self.d.echipa / "Consum.tsv").unlink()
        self.assertEqual(self.d.atribuie_automat(), [])

    # --- 1b. Sarcina 257: agentul fără cotă și tabloul vechi -----------------------------------------
    def planifica_proba(self):
        (self.d.stari / "automat").touch()
        with patch.object(self.d, "scoate_joburi_moarte"), patch.object(self.d, "adauga") as adauga, \
                patch.object(self.d, "noteaza_asteptarile_planului"):
            self.d.planifica()
        return adauga.call_args.args[0] if adauga.called else []

    def test_257_agentul_cu_limita_consemnata_nu_e_ales(self):
        # Claude are resetul mai apropiat (ar fi ales), dar limita lui e consemnată: lucrarea merge la Codex.
        self.pregateste({"claude": (2400, 90, 70), "codex": (6000, 90, 70)})
        self.d.noteaza_limita("claude", self.acum + 3600, "9")
        self.lucrare(2, "Eligibili: claude, codex")
        self.assertIn("2", self.planifica_proba())
        alegere = self.d.citeste_stare("2")["atribuire"]
        self.assertEqual(alegere["agent"], "codex")
        # Cu ambii agenți la limită, lucrarea rămâne la „De decis”, cu motivul.
        self.d.sterge_limita("claude")
        self.d.salveaza("2", {})
        self.d.noteaza_limita("claude", self.acum + 3600, "9")
        self.d.noteaza_limita("codex", self.acum + 3600, "9")
        self.assertNotIn("2", self.planifica_proba())
        self.assertNotIn("atribuire", self.d.citeste_stare("2"))
        self.d._tablou = json.loads((self.d.stari / "tablou.json").read_text())
        with patch.object(self.d, "urmareste_agentii_liberi", return_value=[]), \
                patch.object(self.d, "anunta_decizii"):
            randuri = "\n".join(self.d.de_decis())
        self.assertIn("2-lucrare` așteaptă alegerea agentului", randuri)
        self.assertIn("limită consemnată până la", randuri)

    def test_257_fereastra_modelului_la_zero_nu_e_aleasa(self):
        # Cota comună a lui Codex e pozitivă, dar fereastra Spark (modelul cerut) e la 0%.
        spark = "gpt-5.3-codex-spark"
        date = self.pregateste({"codex": (6000, 90, 70)}, model=spark)
        cota = date["agenti"][0]["cote"]
        cota["modele"] = {dirijor.cheie_model_limita("codex", spark): [{"ramas": 0, "reset": self.acum + 3600}]}
        (self.d.stari / "tablou.json").write_text(json.dumps(date))
        (self.d.stari / "agenti.json").write_text(json.dumps({"ora": self.acum, "tokeni": {},
                                                               "cote": {"codex": cota}}))
        self.lucrare(2, f"Eligibili: codex\nModel: {spark}")
        self.assertNotIn("2", self.planifica_proba())
        self.assertNotIn("atribuire", self.d.citeste_stare("2"))
        self.assertTrue(self.d.sarcina("2").asteapta_agent)
        date = json.loads((self.d.stari / "tablou.json").read_text())
        fisa = self.d.sfat_panou(date, self.acum, self.d.sarcini_de_atribuit())["atribuiri"]["2-lucrare"]
        self.assertEqual(fisa["stare"], "asteapta")
        self.assertIn("la limită până la", fisa["motiv"])
        # Cu Claude eligibil și cotă, lucrarea merge la Claude.
        self.pregateste({"codex": (6000, 90, 70), "claude": (7000, 90, 70)}, model=spark)
        date = json.loads((self.d.stari / "tablou.json").read_text())
        date["agenti"][0]["cote"]["modele"] = cota["modele"]
        (self.d.stari / "tablou.json").write_text(json.dumps(date))
        self.lucrare(3, f"Eligibili: codex, claude\nModel: {spark}")
        self.assertIn("3", self.planifica_proba())
        self.assertEqual(self.d.citeste_stare("3")["atribuire"]["agent"], "claude")

    def test_257_veghea_reimprospateaza_tabloul_vechi(self):
        # Tabloul are 31 de minute și panoul e închis: veghea îl rescrie înainte să planifice.
        date = self.pregateste({"claude": (6000, 90, 70), "codex": (6000, 90, 20)})
        date["actualizat"] = datetime.fromtimestamp(self.acum - 31 * 60).astimezone().isoformat()
        (self.d.stari / "tablou.json").write_text(json.dumps(date))
        (self.d.stari / "agenti.json").write_text(json.dumps({
            "ora": self.acum, "tokeni": {}, "cote": {a["agent"]: a["cote"] for a in date["agenti"]}}))
        self.lucrare(2, "Eligibili: claude, codex")
        (self.d.stari / "automat").touch()
        treceri, planificate = [], []
        planifica = self.d.planifica

        def trecere():
            planificate.extend(planifica())
            treceri.append(1)
            if len(treceri) == 2:
                (self.d.stari / "automat").unlink()
            return []

        pueue = ({"tasks": {"1": {"id": 1, "label": "1-lucrare", "group": "codex",
                                  "status": {"Running": {"start": "2026-12-13T21:39:00+02:00"}}}},
                  "groups": {"codex": {"status": "Running", "parallel_tasks": 1}}}, "acum", True, None)
        with patch.object(dirijor, "VEGHE", 0), patch.object(self.d, "planifica", side_effect=trecere), \
                patch.object(self.d, "recupereaza_importul_intrerupt", return_value=False), \
                patch.object(self.d, "urmareste_agentii_liberi"), patch.object(self.d, "asigura_panou"), \
                patch.object(self.d, "citeste_pueue", return_value=pueue), \
                patch.object(self.d, "scoate_joburi_moarte"), patch.object(self.d, "noteaza_asteptarile_planului"), \
                patch.object(self.d, "adauga", side_effect=lambda plan, *a, **k: planificate.extend(plan)):
            self.d.veghe()
        self.assertEqual(len(treceri), 2)
        self.assertEqual(self.d.citeste_stare("2")["atribuire"]["agent"], "claude")
        self.assertIn("2", planificate)
        actualizat = estimari.moment(json.loads((self.d.stari / "tablou.json").read_text())["actualizat"])
        self.assertLessEqual(self.acum - actualizat, 60)

    # --- 2. Resetul lui Claude ---------------------------------------------------------------------
    def cote_claude(self, citita, sesiune, saptamana):
        usage = {"updatedAt": datetime.fromtimestamp(citita, estimari.ZONA).isoformat(),
                 "primary": {"usedPercent": 30, "windowMinutes": 300, "resetDescription": sesiune},
                 "secondary": {"usedPercent": 10, "windowMinutes": 10080, "resetDescription": saptamana}}
        raspuns = SimpleNamespace(stdout=json.dumps([{"provider": "claude", "usage": usage}]))
        with patch.object(dirijor, "cale_codexbar", return_value="codexbar"), \
                patch.object(dirijor, "comanda", return_value=raspuns):
            return dirijor.cote_codexbar()["claude"]

    def test_resetul_din_text_in_fusul_scris(self):
        citita = estimari.moment("2026-12-13T19:05")
        c = self.cote_claude(citita, "Resets 10:20pm (Europe/Bucharest) · 1h 45m of 5h",
                             "Resets Dec 20 at 10am (Europe/Bucharest) · day 1 of 7")
        self.assertEqual(c["sesiune"]["reset"], estimari.moment("2026-12-13T22:20"))
        self.assertEqual(c["saptamana"]["reset"], estimari.moment("2026-12-20T10:00"))
        self.assertIn("(reset 22:20)", dirijor.cota_text(c, citita))
        # Alt fus: ora de Londra este cu două ore în urma Bucureștiului.
        c = self.cote_claude(citita, "Resets 8:20pm (Europe/London)", "?")
        self.assertEqual(c["sesiune"]["reset"], estimari.moment("2026-12-13T22:20"))
        self.assertIsNone(c["saptamana"]["reset"])

    def test_resetul_din_text_peste_miezul_noptii(self):
        citita = estimari.moment("2026-12-13T23:30")
        c = self.cote_claude(citita, "Resets 1:20am (Europe/Bucharest) · 3h 10m of 5h", "Resets 9am (Europe/Bucharest)")
        self.assertEqual(c["sesiune"]["reset"], estimari.moment("2026-12-14T01:20"))
        self.assertEqual(c["saptamana"]["reset"], estimari.moment("2026-12-14T09:00"))
        self.assertIn("reset 14.12 01:20", dirijor.cota_text(c, citita))

    def test_textul_necitibil_lasa_resetul_necunoscut(self):
        citita = estimari.moment("2026-12-13T23:30")
        c = self.cote_claude(citita, "Resetează curând", "Resets 9am (Mars/Olympus)")
        self.assertIsNone(c["sesiune"]["reset"])
        self.assertIsNone(c["saptamana"]["reset"])
        self.assertEqual(c["sesiune"]["resetDescription"], "Resetează curând")
        self.assertNotIn("reset", dirijor.cota_text(c, citita))

    # --- 3. Estimarea vie --------------------------------------------------------------------------
    def test_estimarea_si_rezultatul_o_singura_data_pe_incercare(self):
        self.pregateste({"claude": (6000, 90, 70), "codex": (6000, 90, 70)})
        s = self.d.sarcina("1")
        st = {"inceput": self.acum - 600, "log": "incercare.log", "lucrator": "codex"}
        self.d.noteaza_estimare(s, st)
        self.d.noteaza_estimare(s, st)                     # o pornire reluată nu dublează estimarea
        rezultat = estimari.eveniment_rezultat("incercare", self.acum, "produs", {"minute": 10, "tokeni": 90})
        self.d.noteaza_rezultate_estimari([rezultat])
        self.d.noteaza_rezultate_estimari([dict(rezultat, la=self.acum + 5, valori=dict(rezultat["valori"]))])
        evenimente = list(estimari.obiecte_jsonl(self.d.stari / dirijor.ESTIMARI_ISTORIC))
        self.assertEqual([(e["tip"], e["id"]) for e in evenimente],
                         [("estimare", "incercare"), ("rezultat", "incercare")])
        self.assertEqual(evenimente[0]["estimari"]["minute"]["interval"], [5, 9])
        self.assertEqual(evenimente[0]["profil"]["fel"], "cod")

    def test_abaterea_e_interval_sub_cinci_exemple_si_cifra_de_la_cinci(self):
        def pereche(real, mediana=None):
            return (0, {}, {"minute": {"interval": [4, 8], "mediana": mediana}}, {"minute": real})
        putine = estimari.abatere_masurata([pereche(9), pereche(5)], "minute")
        self.assertEqual((putine["n"], putine["abatere"], putine["interval"]), (2, None, [-1, 3]))
        multe = estimari.abatere_masurata([pereche(v, 6) for v in (5, 6, 7, 8, 30)], "minute")
        self.assertEqual((multe["n"], multe["abatere"], multe["interval"], multe["in_interval"]), (5, 1, None, 4))
        ultimele = estimari.abatere_masurata([pereche(100, 6)] + [pereche(6, 6)] * 20, "minute")
        self.assertEqual((ultimele["n"], ultimele["abatere"]), (20, 0))

    def test_ritmul_de_acum_spune_cand_ajunge_la_zero(self):
        citiri = [estimari.Citire(1000 + i * 600, "CodexBar", {"sesiune": estimari.Fereastra(r, 9000)})
                  for i, r in enumerate((60, 50, 40))]
        z = estimari.proiecteaza_agent(citiri, 2300)["sesiune"]["ritm_zero"]
        self.assertEqual(z["la"], 2200 + 40 * 60)                   # 60 pp/oră, 40 pp rămase
        self.assertEqual(z["interval"], [2200 + 40 * 3600 / 66, 2200 + 40 * 3600 / 54])
        self.assertFalse(z["tine_pana_la_reset"])
        departe = [estimari.Citire(c.la, c.sursa, {"sesiune": estimari.Fereastra(c.ferestre["sesiune"].ramas, 4000)})
                   for c in citiri]
        self.assertTrue(estimari.proiecteaza_agent(departe, 2300)["sesiune"]["ritm_zero"]["tine_pana_la_reset"])

    # --- 4. Bara de progres și răspunsul panoului ---------------------------------------------------
    def test_bara_si_abaterea_in_raspunsul_panoului(self):
        self.pregateste({"claude": (6000, 90, 70), "codex": (6000, 90, 70)})
        s = self.d.sarcina("1")
        for i, minute in enumerate((6, 7)):                 # două lucrări „cod” încheiate, cu rezultat
            self.d.noteaza_estimare(s, {"inceput": self.acum - 9000 + i * 900, "log": f"vechi{i}.log",
                                        "lucrator": "codex"})
            self.d.noteaza_rezultate_estimari([estimari.eveniment_rezultat(
                f"vechi{i}", self.acum - 8000 + i * 900, "produs", {"minute": minute})])
        self.d.noteaza_estimare(s, self.d.citeste_stare("1"))
        sfat = self.cere_date()["sfat"]
        fisa = sfat["lucrari"]["1-lucrare"]
        p = fisa["progres"]
        self.assertEqual((p["eticheta"], p["scurs_min"], p["interval"]), ("estimat", 1, [5, 9]))
        self.assertIsNotNone(p["mediana"])
        self.assertAlmostEqual(p["procent"], 100 / p["mediana"])
        self.assertIsNone(p["peste_min"])
        abatere = p["abatere"]
        self.assertEqual((abatere["n"], abatere["abatere"]), (2, None))
        self.assertEqual(len(abatere["interval"]), 2)
        self.assertEqual(fisa["abateri"]["minute"], abatere)
        self.assertEqual(sfat["coada"]["lucrari"], 1)
        self.assertEqual(len(sfat["coada"]["sfarsit"]), 2)
        self.assertEqual(sfat["coada"]["abatere"]["n"], 2)
        # Peste estimare: bara rămâne plină și spune cu câte minute a trecut.
        st = self.d.citeste_stare("1")
        st["inceput"] = self.acum - 20 * 60
        self.d.salveaza("1", st)
        p = self.cere_date()["sfat"]["lucrari"]["1-lucrare"]["progres"]
        self.assertEqual(p["procent"], 100)
        self.assertAlmostEqual(p["peste_min"], 20 - p["mediana"])

    def test_progres_fara_mediana_da_intervalul_de_procente(self):
        p = dirijor.Dirijor.progres_lucrare(0, {"interval": [5, 10], "mediana": None}, 300)
        self.assertEqual((p["procent"], p["procent_interval"], p["peste_min"]), (50, [50, 100], None))
        p = dirijor.Dirijor.progres_lucrare(0, {"interval": [5, 10], "mediana": None}, 720)
        self.assertEqual((p["procent"], p["peste_min"]), (100, 2))
        p = dirijor.Dirijor.progres_lucrare(0, {"interval": None}, 720)
        self.assertEqual((p["procent"], p["eticheta"]), (None, "estimat"))

    @unittest.skipUnless(shutil.which("node"), "Proba paginii cere Node.")
    def test_pagina_deseneaza_bara_ritmul_si_sfarsitul_cozii(self):
        date = {
            "agenti": [{"agent": "codex", "nume": "Codex", "acum": {},
                        "cote": {"sesiune": {"ramas": 40, "reset": self.acum + 9000}, "sursa": "CodexBar"}}],
            "coada": {"verificata": True, "joburi": [
                {"id": 1, "stare": "Running", "eticheta": "1-lucrare", "sarcina": "1", "titlu": "Lucrare"}]},
            "sfat": {
                "marimi": estimari.MARIMI, "stari_cota": estimari.STARI_COTA,
                "agenti": {"codex": {"sesiune": {"stare": "estimat", "ramas": 40, "reset": self.acum + 9000,
                                                 "ritm_zero": {"la": self.acum + 2400,
                                                               "interval": [self.acum + 2000, self.acum + 2700],
                                                               "tine_pana_la_reset": False},
                                                 "abatere": {"n": 6, "abatere": 1.5, "interval": None}}}},
                "lucrari": {"1-lucrare": {
                    "in_lucru": True, "agent": "codex",
                    "estimari": {k: {"n": 2, "grup": None, "interval": [1, 3], "mediana": None}
                                 for k in estimari.MARIMI},
                    "abateri": {"minute": {"n": 2, "abatere": None, "interval": [-1, 2]}},
                    "alegere": {"agent": "codex", "automat": True, "motiv": "Am ales Codex pentru că."},
                    "progres": {"eticheta": "estimat", "scurs_min": 14, "interval": [5, 9], "mediana": 7,
                                "procent": 100, "procent_interval": None, "peste_min": 7,
                                "abatere": {"n": 2, "abatere": None, "interval": [-1, 2]}}}},
                "coada": {"sfarsit": [self.acum + 600, self.acum + 1200], "lucrari": 1, "fara_estimare": [],
                          "fara_agent": [], "abatere": {"n": 6, "abatere": -2, "interval": None}},
            }}
        proba = r"""
const assert = require("node:assert/strict");
const vm = require("node:vm");
const {pagina, date} = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
class Node {
  constructor() { this.copii = []; this.textContent = ""; this.atribute = {}; }
  append(x) { this.copii.push(x); }
  replaceChildren(...copii) { this.copii = copii; }
  setAttribute(k, v) { this.atribute[k] = v; }
  addEventListener() {}
  text() { return [this.textContent, ...this.copii.flat(9).map(c => c instanceof Node ? c.text() : c)].join(" "); }
  stiluri() { return [this.atribute.style, ...this.copii.flat(9).map(c => c instanceof Node ? c.stiluri() : "")].join(" "); }
}
const noduri = new Map();
const document = {
  createElement: () => new Node(),
  getElementById(id) { if (!noduri.has(id)) noduri.set(id, new Node()); return noduri.get(id); },
  querySelectorAll: () => [],
};
const context = {Node, document, setInterval() {}, fetch: async () => ({ok: true, json: async () => date})};
vm.runInNewContext(pagina.match(/<script nonce="[^"]+">([\s\S]+?)<\/script>/)[1], context);
setImmediate(() => {
  const coada = document.getElementById("coada"), agenti = document.getElementById("agenti");
  assert.match(coada.text(), /Progres, estimat · a trecut cu 7 min peste estimare \(14 min scurse, interval 5–9 min\)/);
  assert.match(coada.text(), /abatere între −1 și \+2 min \(2 măsurători, prea puține pentru o cifră\)/);
  assert.match(coada.stiluri(), /width:100%/);
  assert.match(coada.text(), /Ales de dirijor: Am ales Codex/);
  assert.match(coada.text(), /Coada se termină între .* \(estimat, agenții în paralel, fără pauze\) · abatere −2 min pe lucrare \(mediana ultimelor 6\)/);
  assert.match(agenti.text(), /în ritmul de acum, 0% pe la .*, nu ține până la reset/);
  assert.match(agenti.text(), /cota pe lucrare: abatere \+1,5 pp/);
});
"""
        pagina = dirijor.PAGINA_PANOU.read_text().replace("__NONCE__", "proba")
        r = subprocess.run(["node", "-e", proba], input=json.dumps({"pagina": pagina, "date": date}),
                           text=True, capture_output=True, timeout=15)
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
