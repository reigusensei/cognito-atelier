import csv
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

from Echipa import impartire as i


ACUM = i.estimari.moment("2026-12-12T18:00:00+02:00")


def fereastra(cheie="saptamana", ramas=20, ore=2, grup=None):
    reset = ACUM + ore * 3600 if ore is not None else None
    return i.Fereastra(cheie, ramas, reset, grup)


def cost(mic, mare=None):
    return {"interval": [mic, mic if mare is None else mare], "mediana": None if mare is not None else mic}


def opt(agent, estimari=None, grup=None, furnizor=None):
    return i.Optiune(agent, furnizor or i.FURNIZORI.get(agent),
                     {"saptamana": cost(2)} if estimari is None else estimari, grup)


def lucrare(*optiuni, **campuri):
    return i.Lucrare("lucrare", optiuni, **campuri)


class Impartire(unittest.TestCase):
    def test_302_productie_dupa_cota_si_verificare_la_celalalt_furnizor(self):
        productie = i.lucrare_din_antet("307-productie", {
            "tip": "productie", "eligibili": "claude, codex"}, [], {}, ACUM)
        verificare = i.lucrare_din_antet("308-verificare", {
            "tip": "verificare", "eligibili": "claude, codex", "verifică": "307"}, [], {}, ACUM)
        cote = {"claude": [fereastra(ore=2)], "codex": [fereastra(ore=1)]}
        ales, control = i.imparte([productie, verificare], cote, ACUM)
        self.assertEqual("codex", ales.agent)
        self.assertEqual("claude", control.agent)

    def test_expirarea_are_prioritate_intre_optiuni_fezabile(self):
        cl, co = opt("claude"), opt("codex")
        cote = {"claude": [fereastra(ramas=6, ore=1)], "codex": [fereastra(ramas=80, ore=2)]}
        ales, = i.imparte([lucrare(co, cl)], cote, ACUM)
        self.assertEqual((ales.agent, ales.buget_ora), ("claude", 6))

    def test_la_acelasi_reset_alege_bugetul_orar_al_ferestrei_care_strange(self):
        cl = opt("claude", {"sesiune": cost(2), "saptamana": cost(2)})
        co = opt("codex")
        cote = {
            "claude": [fereastra("sesiune", ramas=80, ore=2), fereastra(ramas=9, ore=9)],
            "codex": [fereastra(ramas=10, ore=2)],
        }
        ales, = i.imparte([lucrare(cl, co)], cote, ACUM)
        self.assertEqual((ales.agent, ales.buget_ora), ("codex", 5))
        ales, = i.imparte([lucrare(cl)], cote, ACUM)
        self.assertEqual((ales.fereastra_stransa, ales.buget_ora), ("saptamana", 1))

    def test_rezerva_capetele_intervalului_fara_a_schimba_intrarea(self):
        cl = opt("claude", {"sesiune": cost(1, 4), "saptamana": cost(1, 6)})
        co = opt("codex")
        cote = {"claude": [fereastra("sesiune", ramas=8, ore=1), fereastra(ramas=10)], "codex": [fereastra()]}
        lucrari = [lucrare(cl, co), lucrare(cl, co)]
        prima, a_doua = i.imparte(lucrari, cote, ACUM)
        self.assertEqual([prima.agent, a_doua.agent], ["claude", "codex"])
        self.assertIn("am rezervat maximul", prima.motiv)
        self.assertEqual(cote["claude"][1].ramas, 10)
        self.assertEqual(i.imparte(lucrari, cote, ACUM), [prima, a_doua])

    def test_verificarea_foloseste_furnizorul_modelului_nu_numele_agentului(self):
        cl = opt("claude")
        co = opt("codex")
        agy = opt("agy", {"ag": cost(1)}, "claude-gpt", "anthropic")
        cote = {"claude": [fereastra(ore=1)], "codex": [fereastra(ore=3)],
                "agy": [fereastra("ag", ore=1, grup="claude-gpt")]}
        extern = lucrare(cl, co, agy, verificare=True, furnizori_verificati=("anthropic",))
        conflict = lucrare(cl, co, verificare=True, furnizori_verificati=("anthropic",), impus="claude")
        necunoscut = lucrare(co, verificare=True, furnizori_verificati=("anthropic", None))
        numit = lucrare(cl, co, impus="codex")
        self.assertEqual([a.agent for a in i.imparte([extern, conflict, necunoscut, numit], cote, ACUM)],
                         ["codex", None, None, "codex"])

    def test_cota_fable_e_separata_si_imparte_ferestrele_generale(self):
        normal = opt("claude", {"sesiune": cost(3), "saptamana": cost(2)})
        fable = opt("claude", {"sesiune": cost(3), "saptamana": cost(2), "fable": cost(1)}, "fable")
        generale = [fereastra("sesiune", ramas=5), fereastra()]
        cote = {"claude": generale + [fereastra("fable", ramas=0, grup="fable")]}
        self.assertEqual([a.stare for a in i.imparte([lucrare(fable), lucrare(normal)], cote, ACUM)],
                         ["asteapta", "atribuita"])
        cote["claude"] = generale + [fereastra("fable", ramas=20, grup="fable")]
        self.assertEqual([a.stare for a in i.imparte([lucrare(fable), lucrare(normal)], cote, ACUM)],
                         ["atribuita", "asteapta"])
        ales, = i.imparte([lucrare(fable)], {"claude": generale}, ACUM)
        self.assertEqual(ales.stare, "de_confirmat")

    def test_antigravity_separa_gemini_de_claude_gpt(self):
        gem = opt("agy", {"gem": cost(1)}, "gemini", "google")
        gpt = opt("agy", {"extern": cost(3)}, "claude-gpt", "openai")
        cl = opt("claude")
        cote = {"agy": [fereastra("gem", ramas=0, grup="gemini"),
                        fereastra("extern", ramas=5, ore=1, grup="claude-gpt")],
                "claude": [fereastra()]}
        rezultat = i.imparte([lucrare(gem), lucrare(gpt, cl), lucrare(gpt, cl)], cote, ACUM)
        self.assertEqual([a.agent for a in rezultat], [None, "agy", "claude"])

    def test_lipsa_costului_si_resetul_vechi_cer_confirmare(self):
        co, cl = opt("codex"), opt("claude", {})
        cote = {"codex": [fereastra(ramas=0, ore=-1)], "claude": [fereastra(ore=None)]}
        a, b = i.imparte([lucrare(cl, co), lucrare(cl, impus="claude")], cote, ACUM)
        self.assertEqual((a.agent, a.stare, b.agent, b.stare), (None, "asteapta", "claude", "de_confirmat"))
        self.assertIn("după reset", a.motiv)
        self.assertIn("lipsește estimarea", b.motiv)
        self.assertIn("lipsește resetul", b.motiv)

    def test_fara_estimari_foloseste_cota_care_expira_prima(self):
        cl, co = opt("claude", {}), opt("codex", {})
        l = lucrare(cl, co, cere_confirmare=True)
        for claude, codex, asteptat in ((22, 70, "codex"), (84, 55, "claude")):
            cote = {agent: [fereastra("sesiune", ramas=ramas, ore=1),
                            fereastra(ramas=100-ramas, ore=10)]
                    for agent, ramas in (("claude", claude), ("codex", codex))}
            propunere, = i.imparte([l], cote, ACUM)
            self.assertEqual((propunere.agent, propunere.stare, propunere.fereastra_stransa),
                             (asteptat, "de_confirmat", "sesiune"))
            self.assertIn("estimarea lipsește", propunere.motiv)

    def test_unic_verificator_chiar_fara_cota(self):
        cl, co = opt("claude", {}), opt("codex", {})
        l = lucrare(cl, co, verificare=True, furnizori_verificati=("anthropic",), cere_confirmare=True)
        propunere, = i.imparte([l], {"codex": [fereastra(ramas=0)]}, ACUM)
        self.assertEqual(propunere.agent, "codex")
        self.assertIn("singurul agent eligibil de la alt furnizor", propunere.motiv)

    def test_o_repartizare_neconfirmata_nu_lasa_sa_se_rezerve_aceeasi_cota(self):
        co = opt("codex")
        cote = {"codex": [fereastra()]}
        a, b = i.imparte([lucrare(opt("codex", {}), impus="codex"), lucrare(co)], cote, ACUM)
        self.assertEqual([a.stare, b.stare], ["de_confirmat", "de_confirmat"])
        self.assertIn("repartizare anterioară de confirmat", b.motiv)


class DateSiProba(unittest.TestCase):
    def test_citire_veche_si_extinsa_cu_reset_din_text(self):
        with tempfile.TemporaryDirectory() as d:
            cale = Path(d) / "cote.jsonl"
            date_cota = [
                {"agent": "claude", "citita": ACUM, "sesiune": {
                    "ramas": 20, "resetDescription": "Resets 10:20pm (Europe/Bucharest)"}},
                {"agent": "agy", "citita": ACUM, "ferestre": [
                    {"cheie": "gpu", "ramas": 30, "resetsAt": ACUM + 80, "grup": "gemini"},
                    {"cheie": "alte-modele", "ramas": 40, "reset": ACUM + 200, "grup": "claude-gpt"}]},
                {"agent": "codex", "citita": ACUM + 10, "saptamana": {"ramas": 95, "reset": ACUM + 500}},
            ]
            cale.write_text("\n".join(map(json.dumps, date_cota)), encoding="utf-8")
            citiri = i.citeste_cote(cale)
            cote = i.cote_la(citiri, ACUM)
            self.assertEqual(cote["claude"][0].reset, ACUM + 4 * 3600 + 20 * 60)
            self.assertEqual([f.grup for f in cote["agy"]], ["gemini", "claude-gpt"])
            self.assertEqual(cote["codex"], [])
            self.assertEqual(i.cote_la(citiri, ACUM + i.VECHIME_MAXIMA + 20)["agy"], [])

    def test_antetul_considera_tintele_din_titlu_si_autorii_confirmati(self):
        et = "185-verificarea-184"
        antet = {"lucrător": "codex", "eligibili": "claude, codex", "depinde de": "183, 184"}
        l = i.lucrare_din_antet(et, antet, [], {"183": {"openai"}, "184": {"anthropic"}}, ACUM)
        self.assertEqual((l.impus, l.verificare, l.furnizori_verificati), ("codex", True, ("anthropic",)))
        self.assertEqual([o.agent for o in l.optiuni], ["claude", "codex"])

    def test_fel_cod_cu_tinta_numerica_ramane_verificare(self):
        lucrare = i.lucrare_din_antet("20-verificarea-9", {"eligibili": "claude, codex", "fel": "cod"},
                                     [], {"9": {"anthropic"}}, ACUM)
        self.assertTrue(lucrare.verificare)
        self.assertEqual(lucrare.furnizori_verificati, ("anthropic",))
        self.assertEqual(lucrare.fel, "verificare-cod")

    def test_minute_fara_rulare_nu_dubleaza_asteptari_sau_rulari(self):
        self.assertEqual(i.minute_libere([(0, 60), (30, 180)], [(60, 120), (90, 150)]), 1.5)

    def test_proba_tine_distincte_pornirea_limita_si_finalizarea(self):
        with tempfile.TemporaryDirectory() as d:
            echipa = Path(d)
            (echipa / "Coada").mkdir()
            (echipa / "Coada/1-repara.md").write_text("Lucrător: codex\n", encoding="utf-8")
            with (echipa / "Consum.tsv").open("w", encoding="utf-8", newline="") as fisier:
                w = csv.writer(fisier, delimiter="\t")
                w.writerow(["data", "sarcina", "lucrator", "minute", "rezultat", "asteptare_min"])
                w.writerow(["2026-12-12 18:05", "1-repara", "codex", 3, "limita", 4])
                w.writerow(["2026-12-12 18:16", "1-repara", "codex", 4, "produs", 8])
                w.writerow(["2026-12-12 18:21", "20261212-182100-discutie", "codex", 1, "gata", ""])
            citiri = {"codex": [(ACUM, [fereastra()]), (ACUM + 9 * 60, [fereastra(ramas=0)])]}
            rezultat = i.proba(echipa, date(2026, 12, 12), [], citiri)
            co = rezultat["observat"]["codex"]
            self.assertEqual(co["minute_fara_rulare_cu_asteptare_consemnata"], 12)
            self.assertEqual(co["primele_citiri_la_zero"]["saptamana"], {"la": ACUM + 9 * 60, "dupa": ACUM})
            self.assertEqual(rezultat["lucrari_distincte_terminate"], 1)
            self.assertEqual(rezultat["regula"]["decizii"], {"de_confirmat": 1, "asteapta": 1})
            self.assertIsNone(rezultat["regula"]["lucrari_terminate"])

    def test_comanda_text_si_json_citesc_coada_in_ordinea_consultativa(self):
        with tempfile.TemporaryDirectory() as d:
            echipa = Path(d) / "Echipa"
            stare = echipa / "Coada/stare"
            stare.mkdir(parents=True)
            data = "2026-12-12T18:00:00+02:00"
            (stare / "tablou.json").write_text(json.dumps({
                "actualizat": data, "coada": {"verificata": True, "joburi": [
                    {"id": 3, "eticheta": "3-activ", "stare": "Running"},
                    {"id": 2, "eticheta": "2-scrie", "stare": "Queued"},
                    {"id": 1, "eticheta": "1-scrie", "stare": "Queued"},
                ]},
            }), encoding="utf-8")
            for nr in (1, 2):
                (echipa / f"Coada/{nr}-scrie.md").write_text("Lucrător: codex\n", encoding="utf-8")
            comanda = [sys.executable, "-B", i.__file__, "arata", "--dosar", d, "--acum", data]
            text = subprocess.check_output(comanda, text=True)
            rezultat = json.loads(subprocess.check_output(comanda + ["--json"], text=True))
            self.assertTrue(text.startswith("1-scrie"))
            self.assertEqual([a["sarcina"] for a in rezultat], ["1-scrie", "2-scrie"])
            self.assertTrue(all(a["stare"] == "de_confirmat" for a in rezultat))


if __name__ == "__main__":
    unittest.main()
