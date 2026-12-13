import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from Echipa import estimari as e


def moment(text):
    return e.moment("2026-12-" + text)


def rulare(inceput, minute=5, tokeni=100, profil=None, rezultat="produs"):
    profil = profil or e.Profil("codex", "sol", "cod", "high")
    sfarsit = inceput + minute * 60
    return e.Rulare("test", profil, inceput, sfarsit, rezultat, False,
                    {"minute": minute, "tokeni": tokeni},
                    {"minute": sfarsit, "tokeni": sfarsit})


def citire(la, ramas, reset=7200, sursa="CodexBar"):
    return e.Citire(la, sursa, {"sesiune": e.Fereastra(ramas, reset)})


class Reset(unittest.TestCase):
    def test_forme_codexbar(self):
        acum = moment("12T21:40")
        self.assertEqual(e.reset_din_text(
            "Resets 10:20pm (Europe/Bucharest) · 3h 20m of 5h", acum), moment("12T22:20"))
        self.assertEqual(e.reset_din_text(
            "Resets Dec 13 at 10am (Europe/Bucharest) · day 7 of 7", acum), moment("13T10:00"))

    def test_miezul_noptii_amiaza_si_ziua_urmatoare(self):
        cazuri = (
            ("12am", "12T21:40", "13T00:00"),
            ("12pm", "12T11:00", "12T12:00"),
            ("10:20pm", "12T22:25", None),
            ("12pm", "12T12:00", None),
        )
        for ceas, citita, reset in cazuri:
            with self.subTest(ceas=ceas, citita=citita):
                self.assertEqual(e.reset_din_text(f"Resets {ceas} (Europe/Bucharest)", moment(citita)),
                                 moment(reset) if reset else None)

    def test_ora_inexistenta_nu_devine_reset_a_doua_zi(self):
        citita = e.moment("2027-03-28T02:25:00")
        for text in ("Resets 3:30am (Europe/Bucharest)", "Resets Mar 28 at 3:30am (Europe/Bucharest)"):
            self.assertIsNone(e.reset_din_text(text, citita))

    def test_an_nou_si_date_nevalide(self):
        acum = moment("31T23:59")
        self.assertEqual(e.reset_din_text("Resets Jan 1 at 12am (Europe/Bucharest)", acum),
                         e.moment("2027-01-01T00:00"))
        for text in ("Resets 13am (Europe/Bucharest)", "Resets 12:99pm (Europe/Bucharest)",
                     "Resets Dec 30 at 1pm (Europe/Bucharest)", "Resets 12pm (Zona/Invalida)", "?"):
            with self.subTest(text=text):
                self.assertIsNone(e.reset_din_text(text, acum))

    def test_fusul_si_ora_repetata(self):
        citita = e.moment("2026-10-25T00:45:00Z")
        self.assertEqual(e.reset_din_text("Resets 3:30am (Europe/Bucharest)", citita),
                         e.moment("2026-10-25T01:30:00Z"))


class Estimare(unittest.TestCase):
    def test_302_p95_cere_cinci_masuratori_ale_profilului(self):
        profil = e.Profil("codex", "sol", "cod", "high")
        istoric = [rulare(0, minute=m, profil=profil) for m in (11, 12, 13, 14, 50)]
        istoric.append(rulare(0, minute=150, profil=e.Profil("codex", "alt", "import", "high")))
        istoric.append(rulare(0, minute=150, profil=profil, rezultat="timp_depasit"))
        self.assertIsNone(e.p95_durata(istoric[1:4], profil, 10000))
        self.assertEqual(50, e.p95_durata(istoric, profil, 10000))

    def test_grupul_ales_pe_fiecare_marime_si_intervalul_rar(self):
        profil = e.Profil("codex", "sol", "cod", "high")
        medium = e.Profil("codex", "sol", "cod", "medium")
        altii = e.Profil("claude", "sol", "cod", "high")
        rulari = [rulare(i*1000, i+1, 100+i if i < 2 else None,
                         profil if i < 2 else medium) for i in range(5)]
        rulari.extend(rulare(100, 50, 900, altii) for _ in range(5))
        rezultat = e.estimeaza(rulari, profil, 9000)
        self.assertEqual(rezultat["minute"], {"n": 5, "grup": {"lucrator": "codex", "model": "sol", "fel": "cod"},
                                             "interval": [1, 5], "mediana": 3})
        self.assertEqual(rezultat["tokeni"]["interval"], [100, 101])
        self.assertEqual(rezultat["tokeni"]["grup"]["efort"], "high")
        self.assertIsNone(rezultat["tokeni"]["mediana"])

    def test_disponibile_inainte_fara_esecuri(self):
        veche = rulare(60)
        inca_ruleaza = rulare(100, 50)
        viitoare = rulare(2000)
        esecuri = [rulare(10, rezultat=x) for x in ("neconfirmat", "limita", "eroare", None)]
        rezultat = e.estimeaza([veche, inca_ruleaza, viitoare, *esecuri], veche.profil, 900)
        self.assertEqual(rezultat["minute"]["n"], 1)
        self.assertIsNone(rezultat["minute"]["interval"])
        self.assertEqual(rezultat["tokeni"]["n"], 1)

    def test_cota_devine_cunoscuta_abia_dupa_citire(self):
        rulari = [rulare(1000), rulare(2000)]
        cote = {"codex": [citire(990, 90), citire(1990, 85), citire(2400, 82)]}
        rulari = e.adauga_masuratori(rulari, cote)
        self.assertEqual(rulari[1].valori["sesiune"], 3)
        self.assertEqual(e.estimeaza(rulari, rulari[0].profil, 2301)["sesiune"]["n"], 1)
        self.assertEqual(e.estimeaza(rulari, rulari[0].profil, 2401)["sesiune"]["interval"], [3, 5])

    def test_cota_nu_se_atribuie_la_suprapunere_reset_sau_sursa_noua(self):
        prima = rulare(1000)
        cazuri = (
            ([prima, rulare(1290, rezultat="limita")], [citire(990, 90), citire(1390, 85)]),
            ([prima], [citire(990, 90, 1100), citire(1390, 85, 7000)]),
            ([prima], [citire(990, 90), citire(1390, 85, sursa="alt cont")]),
            ([prima], [citire(990, 90, None), citire(1110, 92, None), citire(1390, 85, None)]),
            ([prima], [citire(990, 90), e.Citire(1110, "CodexBar", {}), citire(1390, 85)]),
            ([prima], [citire(990, 90), citire(3400, 85)]),
        )
        for rulari, citiri in cazuri:
            with self.subTest(citiri=citiri):
                self.assertNotIn("sesiune", e.adauga_masuratori(rulari, {"codex": citiri})[0].valori)

    def test_cota_nu_se_atribuie_daca_o_alta_rulare_este_in_curs(self):
        rulari = [rulare(1000), rulare(1290, 100)]
        cote = {"codex": [citire(990, 90), citire(1390, 85)]}
        self.assertEqual(e.raport(rulari, cote, None, 1400)["istoric"]["masuratori"]["sesiune"], 0)

    def test_coada_si_durata_ramasa(self):
        rulari = [rulare(100, 5), rulare(200, 8), rulare(300, 10)]
        lucrare = {"sarcina": "x", "lucrator": "codex", "model": "sol", "fel": "cod", "efort": "high"}
        coada = e.estimeaza_coada(rulari, [dict(lucrare, minute_trecute=6), lucrare], 2000)
        self.assertEqual(coada["lucrari"][0]["estimari"]["minute"]["interval"], [2, 4])
        self.assertEqual(coada["lucrari"][0]["estimari"]["tokeni"]["n"], 3)
        self.assertEqual(coada["sfarsit"], [2000+7*60, 2000+14*60])
        coada = e.estimeaza_coada(rulari, [lucrare, dict(lucrare, lucrator="agy"), lucrare], 2000)
        self.assertIsNone(coada["lucrari"][2]["sfarsit"])
        self.assertIsNotNone(coada["lucrari"][2]["estimari"]["minute"]["interval"])
        self.assertIsNone(coada["sfarsit"])

    def test_verificarile_nu_se_amesteca_nici_cand_sunt_putine(self):
        grile = e.Profil.din_rand({"tip": "verificare", "lucrator": "codex"})
        cod = e.Profil.din_rand({"sarcina": "190-verificarea-reparatiilor", "lucrator": "codex"})
        necunoscuta = e.Profil.din_rand({"sarcina": "190-verificare-necunoscuta", "lucrator": "codex"})
        self.assertEqual((grile.fel, cod.fel, necunoscuta.fel), ("verificare-grile", "verificare-cod", "verificare"))
        rulari = [rulare(i*1000, 0.41, profil=grile) for i in range(5)]
        rulari.extend([rulare(5000, 20, profil=cod), rulare(6000, 33, profil=cod),
                       rulare(6500, 3, profil=necunoscuta), rulare(7000, 5, profil=necunoscuta)])
        self.assertEqual(e.estimeaza(rulari, cod, 10_000)["minute"]["interval"], [20, 33])
        self.assertEqual(e.estimeaza(rulari, grile, 10_000)["minute"]["mediana"], 0.41)
        self.assertIsNone(e.estimeaza(rulari, necunoscuta, 10_000)["minute"]["interval"])


class Ritm(unittest.TestCase):
    def test_rotunjirea_singura_nu_e_suficienta_pentru_ora_epuizarii_sau_verdict(self):
        citiri = [citire(1000 + i * 600, ramas, 5100) for i, ramas in enumerate([35, 25, 15])]
        f = e.proiecteaza_agent(citiri, 2300)["sesiune"]
        self.assertEqual(f["ritm_pp_ora"], 60)
        self.assertIsNone(f["zero_la"])
        self.assertNotIn("zero_interval", f)
        self.assertIsNone(f.get("ajunge_la_reset"))
        epuizat = e.proiecteaza_agent([*citiri, citire(2900, 0, 5100)], 2900)["sesiune"]
        self.assertEqual((epuizat["stare"], epuizat["zero_la"]), ("epuizat", 2900))

    def test_ritm_si_buget_in_contul_curent(self):
        citiri = [citire(1000, 35, 5100), citire(1600, 25, 5100), citire(2200, 15, 5100)]
        f = e.proiecteaza_agent(citiri, 2300)["sesiune"]
        self.assertEqual(f["ritm_pp_ora"], 60)
        self.assertEqual(f["ritm_interval"], [54, 66])
        self.assertAlmostEqual(f["buget_pp_ora"], 15*3600/2800)

    def test_cont_nemiscat_reset_trecut_si_lipsa_ferestrei(self):
        citiri = [citire(1000 + i*600, 40, 2600) for i in range(3)]
        f = e.proiecteaza_agent(citiri, 2300)["sesiune"]
        self.assertEqual(f["stare"], "prea_putine_date")
        self.assertEqual(f["ritm_interval"], [0, 6])
        self.assertIsNone(f["zero_la"])
        self.assertIsNone(f.get("ajunge_la_reset"))
        self.assertEqual(e.proiecteaza_agent(citiri, 2700)["sesiune"]["stare"], "reset_trecut")
        lipsa = e.Citire(2300, "CodexBar", {})
        self.assertEqual(e.proiecteaza_agent([*citiri, lipsa], 2400)["sesiune"]["stare"], "fara_citire")

    def test_reset_necunoscut_sau_citire_veche(self):
        citiri = [citire(1000 + i*600, 25 - i*5, None) for i in range(3)]
        f = e.proiecteaza_agent(citiri, 2400)["sesiune"]
        self.assertIsNone(f["zero_la"])
        self.assertEqual(f["ritm_pp_ora"], 30)
        self.assertIsNone(f.get("ajunge_la_reset"))
        self.assertEqual(e.proiecteaza_agent(citiri, 4100)["sesiune"]["stare"], "citire_veche")
        reset = citire(2300, 100, 3000)
        self.assertIsNone(e.proiecteaza_agent([*citiri, reset], 2400)["sesiune"]["zero_la"])

    def test_doua_pp_nu_sunt_suficiente_pentru_ritm(self):
        citiri = [citire(1000 + i*600, ramas, 15000) for i, ramas in enumerate([100, 99, 98])]
        f = e.proiecteaza_agent(citiri, 2250)["sesiune"]
        self.assertEqual(f["ritm_interval"], [0, 12])
        self.assertEqual(f["stare"], "prea_putine_date")
        self.assertIsNone(f["ritm_pp_ora"])


class Abateri(unittest.TestCase):
    def test_proba_merge_inainte_si_nu_invata_rularea_curenta(self):
        rulari = [rulare(i * 5000, i + 1) for i in range(25)]
        m = e.proba_istorica(list(reversed(rulari)))["minute"]
        self.assertEqual(m["total"]["emise"], 23)
        self.assertEqual(m["total"]["cu_mediana"], 20)
        self.assertEqual(m["total"]["distanta_mediana_interval"], 1)
        self.assertEqual(m["total"]["in_interval"], 0)
        self.assertEqual(m["ultimele_20"]["abatere_mediana"], 7.75)

    def test_jurnalul_pastreaza_prima_estimare_si_ultimul_rezultat(self):
        profil = e.Profil("codex", "sol", "cod", "high")
        estimari = {"minute": {"interval": [1, 3], "mediana": 2}}
        alta = {"minute": {"interval": [10, 11], "mediana": 10}}
        evenimente = [
            e.eveniment_estimare("inc", 10, profil, estimari),
            e.eveniment_estimare("inc", 20, profil, alta),
            e.eveniment_rezultat("inc", 30, "produs", {"minute": 3}),
            e.eveniment_rezultat("inc", 40, "produs", {"minute": 5}),
            e.eveniment_estimare("inca", 50, profil, estimari),
            e.eveniment_rezultat("inca", 60, "limita", {"minute": 20}),
        ]
        with tempfile.TemporaryDirectory() as dosar:
            jurnal = Path(dosar) / "estimari.jsonl"
            jurnal.write_text("\n".join(map(json.dumps, evenimente)) + "\n{", encoding="utf-8")
            devreme = e.abateri_jurnal(jurnal, 35)["minute"]["total"]
            tarziu = e.abateri_jurnal(jurnal, 100)["minute"]["total"]
        self.assertEqual(devreme["abatere_mediana"], 1)
        self.assertEqual(tarziu, {"emise": 2, "comparate": 1, "cu_mediana": 1, "abatere_mediana": 3,
                                  "distanta_mediana_interval": 2, "in_interval": 0})


class Intrari(unittest.TestCase):
    def test_felul_estimat_este_reluat_din_jurnal_fara_coloana_noua_in_consum(self):
        with tempfile.TemporaryDirectory() as dosar:
            consum, jurnal = (Path(dosar) / n for n in ("Consum.tsv", "estimari.jsonl"))
            consum.write_text(
                "data\tsarcina\tlucrator\tincercare\tminute\trezultat\n"
                "2026-12-12 21:28\t3-proba\tcodex\tinc\t2\tprodus\n", encoding="utf-8")
            profil = e.Profil("codex", None, "verificare-cod", None)
            jurnal.write_text(json.dumps(e.eveniment_estimare("inc", moment("12T21:28"), profil, {})) + "\n",
                              encoding="utf-8")
            r, = e.citeste_rulari(consum, jurnal)
            self.assertEqual(r.profil, profil)

    def test_tsv_vechi_model_si_fel_lipsa(self):
        with tempfile.TemporaryDirectory() as dosar:
            cale = Path(dosar) / "Consum.tsv"
            cale.write_text(
                "data\tsarcina\tlucrator\tefort\ttokeni\tminute\n"
                "2026-12-12 21:28\t3-explicatii-c1\tcodex\t?\t?\t2\n",
                encoding="utf-8",
            )
            r = e.citeste_rulari(cale)[0]
        self.assertTrue(r.reusita)
        self.assertEqual(r.profil, e.Profil("codex", None, "explicatii", None))
        self.assertEqual(r.inceput, moment("12T21:26"))
        self.assertEqual(r.sfarsit, moment("12T21:31"))
        self.assertIsNone(r.valori["tokeni"])
        self.assertEqual(e.Profil.din_rand({"sarcina": "5-verificare", "tip": "cod"}).fel, "cod")

    def test_cli_tabel_json_si_reset_in_jurnalul_cotelor(self):
        with tempfile.TemporaryDirectory() as dosar:
            cale = Path(dosar)
            (cale / "cote.jsonl").write_text(json.dumps({
                "agent": "claude", "citita": moment("12T21:40"), "sursa": "CodexBar",
                "sesiune": {"ramas": 1, "resetDescription": "Resets 10:20pm (Europe/Bucharest) · 3h 20m of 5h"},
            }), encoding="utf-8")
            (cale / "coada.json").write_text('[{"sarcina":"test","lucrator":"claude"}]', encoding="utf-8")
            cmd = [sys.executable, "-B", str(Path(e.__file__)), "arata", "--cote", str(cale/"cote.jsonl"),
                   "--coada", str(cale/"coada.json"), "--consum", str(cale/"Consum.tsv"),
                   "--jurnal", str(cale/"estimari.jsonl"), "--acum", "2026-12-12T21:45"]
            iesire = json.loads(subprocess.check_output([*cmd, "--json"], text=True))
            tabel = subprocess.check_output(cmd, text=True)
        self.assertEqual(iesire["agenti"]["claude"]["sesiune"]["reset"], moment("12T22:20"))
        self.assertIsNone(iesire["coada"]["sfarsit"])
        self.assertIn("Sfârșitul cozii date insuficiente", tabel)


if __name__ == "__main__":
    unittest.main()
