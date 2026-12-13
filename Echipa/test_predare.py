"""Probe pentru traseu, reluare și formatul celor trei CLI-uri, în dosare temporare."""

import json
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


from test_sprijin import ECHIPA_PROBA

SCRIPT = ECHIPA_PROBA / "predare.py"
CLI_FALS = r'''
import json
import os
from pathlib import Path
import sys

nume = Path(sys.argv[0]).name
with Path(os.environ["COGNITO_TEST_APELURI"]).open("a") as f:
    f.write(nume + "\n")
if os.environ.get("COGNITO_TEST_OPRESTE") == nume:
    print(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": ""}}))
    sys.exit(0)
if os.environ.get("COGNITO_TEST_COTA") == nume:
    print(json.dumps({"type": "result", "subtype": "error", "is_error": True,
                      "result": "Usage limit; try again at 08:00"}))
    sys.exit(1)
if os.environ.get("COGNITO_TEST_MODIFICA"):
    Path(os.environ["COGNITO_TEST_MODIFICA"]).write_text("Material modificat în timpul predării.")
prompt = sys.argv[2] if nume == "agy" else sys.stdin.read()
anterior = {"agy": "Dovadă de la codex", "claude": "Dovadă de la agy"}.get(nume)
assert not anterior or anterior in prompt
assert "cererea de probă" in prompt or "Temperatura din proba fictivă" in prompt
mesaj = json.dumps({"stare": "predat", "rezumat": f"Dovadă de la {nume}", "urmatorul_pas": "Verifică dovada.",
                    "dovezi": []})
evenimente = {
    "agy": [{"event": "result", "result": {"status": "SUCCESS", "response": mesaj}}],
    "claude": [{"type": "result", "subtype": "success", "result": mesaj}],
    "codex": [{"type": "item.completed", "item": {"type": "agent_message", "text": mesaj}},
              {"type": "turn.completed"}],
}
for eveniment in evenimente[nume]:
    print(json.dumps(eveniment))
'''


class ProbePredare(unittest.TestCase):
    def setUp(self):
        temporar = TemporaryDirectory(prefix="cognito-test-predare-")
        self.addCleanup(temporar.cleanup)
        self.radacina = Path(temporar.name)
        binare = self.radacina / "bin"
        binare.mkdir()
        for nume in ("agy", "claude", "codex"):
            cli = binare / nume
            cli.write_text(f"#!{sys.executable}\n{CLI_FALS}", encoding="utf-8")
            cli.chmod(0o700)
        self.apeluri = self.radacina / "apeluri.txt"
        self.env = {**os.environ, "PATH": f"{binare}{os.pathsep}{os.environ['PATH']}",
                    "COGNITO_TEST_APELURI": str(self.apeluri), "TMPDIR": str(self.radacina)}

    def comanda(self, *args, cod=0):
        r = subprocess.run([sys.executable, "-B", str(SCRIPT), "--dosar", str(self.radacina), *args],
                           capture_output=True, text=True, env=self.env, check=False)
        self.assertEqual(r.returncode, cod, r.stderr)
        return json.loads(r.stdout) if r.stdout else r.stderr

    def deschide(self, *args):
        return self.comanda("deschide", "Probă de predare", "--mesaj", "cererea de probă", *args)

    def sarcina_cu_material(self, nr="8"):
        coada = self.radacina / "Echipa/Coada"
        coada.mkdir(parents=True, exist_ok=True)
        fisa = coada / f"{nr}-proba.md"
        fisa.write_text("# Probă fictivă\n", encoding="utf-8")
        material = self.radacina / f"material-{nr}.md"
        material.write_text("Prima versiune.", encoding="utf-8")
        return fisa, material

    def verdict(self, fisa, model, verdict="acceptat", *, motiv="Verificare fictivă.", fragment="Prima versiune.",
                revizie=None, cod=0):
        referinta = fisa["legatura"]
        return self.comanda("verdict", fisa["id"], "--de", model, "--revizie-material",
                            str(referinta["revizie_material"] if revizie is None else revizie),
                            "--verdict", verdict, "--motiv", motiv,
                            "--dovada", f"material-{referinta['sarcina']}.md", fragment, cod=cod)

    def test_traseu_automat_o_singura_data_si_rezultate_persistate(self):
        rezultat = self.deschide("--ruleaza")
        id_ = rezultat["id"]
        self.assertEqual(rezultat["stare"], "la_andrei")
        context = self.comanda("context", id_)
        self.assertEqual([x["de"] for x in context["predari"]], ["codex", "gemini", "claude"])
        self.assertEqual(self.comanda("ruleaza", id_), rezultat)
        self.assertEqual(self.apeluri.read_text().splitlines(), ["codex", "agy", "claude"])

    def test_success_gol_ramane_la_destinatar_si_reluarea_pastreaza_ce_e_gata(self):
        id_ = self.deschide()["id"]
        self.env["COGNITO_TEST_OPRESTE"] = "agy"
        blocat = self.comanda("ruleaza", id_, cod=1)
        self.assertEqual((blocat["stare"], blocat["la"]), ("blocat", "gemini"))
        self.assertEqual(self.comanda("lista", "--pentru", "andrei"), [blocat])
        self.assertIn("--reia", self.comanda("ruleaza", id_, cod=1))
        self.env.pop("COGNITO_TEST_OPRESTE")
        self.assertEqual(self.comanda("ruleaza", id_, "--reia")["la"], "andrei")
        self.assertEqual(self.apeluri.read_text().splitlines(), ["codex", "agy", "agy", "claude"])

    def test_utilizatorul_continua_acelasi_fir(self):
        id_ = self.deschide("--ruleaza", "--traseu", "codex")["id"]
        rezultat = self.comanda("raspunde", id_, "--mesaj", "O clarificare nouă.", "--ruleaza")
        self.assertEqual((rezultat["id"], rezultat["la"]), (id_, "andrei"))
        context = self.comanda("context", id_)
        self.assertEqual(len(context["predari"]), 2)
        self.assertEqual(context["raspunsuri_andrei"][0]["rezumat"], "O clarificare nouă.")

    def test_comanda_proba_pastreaza_datele_de_test_separate(self):
        rezultat = self.comanda("proba")
        self.assertEqual(rezultat["stare"], "la_andrei")
        self.assertFalse((self.radacina / "Echipa").exists())
        fisa, = self.radacina.glob(f"cognito-proba-predare-*/Echipa/Predari/{rezultat['id']}.json")
        self.assertIn("21 °C", fisa.read_text(encoding="utf-8"))

    def test_predarea_din_chat_respinge_o_revizie_veche(self):
        anexa = self.radacina / "dovada.md"
        anexa.write_text("Prima versiune", encoding="utf-8")
        id_ = self.deschide("--fisier", "dovada.md", "--traseu", "codex,claude")["id"]
        anexa.write_text("O versiune ulterioară", encoding="utf-8")
        context = self.comanda("context", id_)
        self.assertEqual(context["anexe"][0]["text"], "Prima versiune")
        args = ("preda", id_, "--de", "codex", "--revizie", "0", "--rezumat", "Dovadă",
                "--urmatorul-pas", "Verifică anexa.")
        self.assertIn("Fragmentul citat nu apare", self.comanda(*args, "--dovada", "dovada.md",
                                                               "O versiune ulterioară", cod=1))
        self.assertEqual(self.comanda(*args, "--dovada", "dovada.md", "Prima versiune")["la"], "claude")
        self.assertIn("Predare depășită", self.comanda(*args, cod=1))

    def test_deschideri_concurente_pentru_aceeasi_sarcina_si_revizie(self):
        _, material = self.sarcina_cu_material()
        (self.radacina / "Echipa/PAUZA").touch()
        alta = self.radacina / "sursa.md"
        alta.write_text("Încă o dovadă.", encoding="utf-8")
        with ThreadPoolExecutor(max_workers=2) as executor:
            prima = executor.submit(self.deschide, "--sarcina", "8", "--fisier", material, "--fisier", alta)
            a_doua = executor.submit(self.deschide, "--sarcina", "8", "--fisier", alta, "--fisier", material)
            fisa = prima.result()
            self.assertEqual(fisa, a_doua.result())
        self.assertEqual(fisa["legatura"]["revizie_material"], 1)
        self.assertEqual(fisa["legatura"]["definitie"], "Echipa/Coada/8-proba.md")
        self.assertEqual(self.comanda("lista"), [fisa])
        self.assertFalse(self.apeluri.exists())
        self.assertFalse((self.radacina / "Echipa/Coada/stare").exists())

    def test_respinge_predarea_dupa_modificarea_materialului_sau_a_sarcinii(self):
        sarcina, material = self.sarcina_cu_material()
        opt = ("--sarcina", "8", "--fisier", material, "--traseu", "codex")
        prima = self.deschide(*opt)
        args = ("preda", prima["id"], "--de", "codex", "--revizie", "0",
                "--rezumat", "Dovadă.", "--urmatorul-pas", "Verifică dovada.")
        material.write_text("A doua versiune.", encoding="utf-8")
        self.assertIn("s-a schimbat", self.comanda(*args, cod=1))
        self.assertEqual(self.comanda("context", prima["id"])["predari"], [])
        a_doua = self.deschide(*opt)
        self.assertEqual(a_doua["legatura"]["revizie_material"], 2)
        self.assertIn("revizie mai nouă", self.comanda(*args, cod=1))

        # Chiar dacă textul revine la prima versiune, fișa veche nu se reactivează.
        material.write_text("Prima versiune.", encoding="utf-8")
        a_treia = self.deschide(*opt)
        self.assertEqual(a_treia["legatura"]["amprenta_material"], prima["legatura"]["amprenta_material"])
        self.assertNotEqual(a_treia["id"], prima["id"])
        self.assertIn("revizie mai nouă", self.comanda(*args, cod=1))
        sarcina.write_text("# Instrucțiune revizuită\n", encoding="utf-8")
        self.assertEqual(self.comanda("context", a_treia["id"])["stare"], "depasita")
        self.assertIn("s-a schimbat", self.comanda("ruleaza", a_treia["id"], cod=1))
        self.assertFalse(self.apeluri.exists())
        self.assertEqual(self.deschide(*opt)["legatura"]["revizie_material"], 4)

    def test_respinge_raspunsul_automat_daca_materialul_s_a_schimbat_in_timpul_apelului(self):
        _, material = self.sarcina_cu_material()
        fisa = self.deschide("--sarcina", "8", "--fisier", material, "--traseu", "codex")
        self.env["COGNITO_TEST_MODIFICA"] = str(material)
        self.assertIn("s-a schimbat", self.comanda("ruleaza", fisa["id"], cod=1))
        context = self.comanda("context", fisa["id"])
        self.assertEqual((context["stare"], context["predari"]), ("depasita", []))
        self.assertEqual(self.apeluri.read_text().splitlines(), ["codex"])

    def test_cota_blocheaza_o_fisa_iar_alta_poate_continua(self):
        _, material = self.sarcina_cu_material()
        prima = self.deschide("--sarcina", "8", "--fisier", material)
        self.env["COGNITO_TEST_COTA"] = "claude"
        blocat = self.comanda("ruleaza", prima["id"], cod=1)
        self.assertEqual((blocat["stare"], blocat["la"]), ("blocat", "claude"))
        _, alt_material = self.sarcina_cu_material("11b")
        separat = self.deschide("--sarcina", "11b", "--fisier", alt_material, "--traseu", "codex", "--ruleaza")
        self.assertEqual(separat["stare"], "la_andrei")
        self.assertEqual([x["de"] for x in self.comanda("context", prima["id"])["predari"]], ["codex", "gemini"])
        self.env.pop("COGNITO_TEST_COTA")
        self.assertEqual(self.comanda("ruleaza", prima["id"], "--reia")["stare"], "la_andrei")
        self.assertEqual(self.apeluri.read_text().splitlines(), ["codex", "agy", "claude", "codex", "claude"])

    def test_verificare_independenta_fara_ordine_si_cu_autocontrol(self):
        _, material = self.sarcina_cu_material()
        (self.radacina / "Echipa/PAUZA").touch()
        fisa = self.deschide("--sarcina", "8", "--fisier", material, "--verificare", "--autor", "codex")
        id_ = fisa["id"]
        pachet_gemini = self.comanda("verificator", id_, "--pentru", "gemini")
        self.assertIn("verdicte individuale", self.comanda("ruleaza", id_, cod=1))
        # Claude ar fi ultimul în traseu. Aici poate depune primul.
        with ThreadPoolExecutor(max_workers=2) as executor:
            prima = executor.submit(self.verdict, fisa, "claude", motiv="Dovada confidențială Claude.")
            a_doua = executor.submit(self.verdict, fisa, "codex")
            self.assertEqual({prima.result()["verificari_primite"], a_doua.result()["verificari_primite"]}, {1, 2})
        partial = self.comanda("context", id_)
        self.assertEqual(partial["stare"], "asteapta_verificari")
        self.assertEqual(partial["verificatori_in_asteptare"], ["gemini"])
        self.assertNotIn("verdicte", partial)
        self.assertEqual(pachet_gemini, self.comanda("verificator", id_, "--pentru", "gemini"))
        self.assertEqual(self.comanda("lista", "--pentru", "claude"), [])
        self.assertEqual([x["id"] for x in self.comanda("lista", "--pentru", "gemini")], [id_])
        self.assertEqual(self.comanda("lista", "--pentru", "andrei"), [])
        complet = self.verdict(fisa, "gemini")
        self.assertEqual((complet["verificari_primite"], complet["stare"], complet["la"]),
                         (3, "gata_de_decizie", "andrei"))
        self.assertEqual(self.comanda("lista", "--pentru", "andrei"), [complet])
        verdicte = self.comanda("context", id_)["verdicte"]
        self.assertEqual(verdicte["codex"]["rol"], "autocontrol")
        self.assertEqual(verdicte["claude"]["rol"], "verificare independenta")
        self.assertNotIn("verdicte", self.comanda("verificator", id_, "--pentru", "gemini"))
        self.assertFalse(self.apeluri.exists())
        self.assertFalse((self.radacina / "Echipa/Coada/stare").exists())

    def test_verdict_cu_dovezi_fara_dubluri_si_cu_dezacord(self):
        _, material = self.sarcina_cu_material()
        fisa = self.deschide("--sarcina", "8", "--fisier", material, "--verificare")
        self.assertIn("nu apare în anexa", self.verdict(fisa, "codex", fragment="Citat inexistent.", cod=1))
        self.assertIn("nu corespunde reviziei", self.verdict(fisa, "codex", revizie=2, cod=1))
        prima = self.verdict(fisa, "codex")
        self.assertEqual(self.verdict(fisa, "codex"), prima)
        self.assertIn("a depus deja", self.verdict(fisa, "codex", "respins", cod=1))
        self.verdict(fisa, "claude", "respins")
        self.assertNotIn("verdicte", self.comanda("context", fisa["id"]))
        final = self.verdict(fisa, "gemini")
        self.assertEqual((final["verificari_primite"], final["stare"]), (3, "revizie_contestata"))
        self.assertEqual(self.comanda("context", fisa["id"])["verdicte"]["claude"]["verdict"], "respins")

    def test_verdicturile_nu_se_transfera_la_revizie_noua(self):
        _, material = self.sarcina_cu_material()
        opt = ("--sarcina", "8", "--fisier", material, "--verificare")
        prima = self.deschide(*opt)
        self.verdict(prima, "codex")
        material.write_text("A doua versiune.", encoding="utf-8")
        noua = self.deschide(*opt)
        self.assertIn("revizie mai nouă", self.verdict(prima, "gemini", cod=1))
        self.assertIn("revizie mai nouă", self.comanda("verificator", prima["id"], "--pentru", "gemini", cod=1))
        self.assertEqual(noua["verificari_primite"], 0)
        self.assertEqual(self.verdict(noua, "gemini", fragment="A doua versiune.")["verificari_primite"], 1)


if __name__ == "__main__":
    unittest.main()
