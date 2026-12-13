"""Sarcina 179: căile atelierului separat (predare.py, pregateste.py), refuzul dirijorului fără COGNITO_ROOT,
blocarea Echipa vechi și drepturile de scriere ale agenților pe atelier. Totul pe copii, în /tmp."""

import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import dirijor
import predare
from test_dirijor import PueueSimulat

ECHIPA = dirijor.SCRIPT.parent
from test_sprijin import FARA_SISTEM, SISTEM

# Agentul fals: notează argumentele, mediul și promptul, apoi pune raportul în jurnalul din COGNITO_ECHIPA.
AGENT = """
import json
import os
from pathlib import Path
import sys
agent = Path(sys.argv[0]).name
argv = sys.argv[1:]
prompt = next((x[3:] for x in argv if x.startswith("-p=")), None) if agent == "agy" else argv[-1]
proba = Path(os.environ["COGNITO_PROBA_ACTIVA"])
(proba / f"{agent}.json").write_text(json.dumps({
    "argv": argv, "cwd": os.getcwd(), "prompt": prompt,
    "echipa": os.environ.get("COGNITO_ECHIPA"), "root": os.environ.get("COGNITO_ROOT")}))
with open(Path(os.environ["COGNITO_ECHIPA"]) / "Jurnal.md", "a", encoding="utf-8") as f:
    f.write(f"\\n## raport {agent}\\n")
raspuns = "PENTRU ANDREI: Proba a reușit.\\nREZULTAT: făcut"
if agent == "codex":
    print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": raspuns}}))
    print(json.dumps({"type": "turn.completed"}))
elif agent == "claude":
    print(json.dumps({"type": "result", "subtype": "success", "result": raspuns}))
else:
    print(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": raspuns}}))
"""


def executa(*args, cwd=None, env=None, ok=0):
    r = subprocess.run(args, cwd=cwd, env=env, text=True, capture_output=True, timeout=60)
    if r.returncode != ok:
        raise AssertionError(f"{args}: {r.returncode}\n{r.stdout}\n{r.stderr}")
    return r


def init_git(repo):
    for args in (("init", "-q", "-b", "main"), ("config", "user.name", "Probă Cognito"),
                 ("config", "user.email", "proba@cognito.invalid"), ("add", "."),
                 ("commit", "-qm", "Pornirea probei")):
        executa("git", "-C", str(repo), *args)


def fisiere(dosar):
    """Instantaneul unui dosar: {cale: conținut}, ca să arătăm că nimic nu s-a scris acolo."""
    return {str(f.relative_to(dosar)): f.read_bytes() for f in sorted(Path(dosar).rglob("*")) if f.is_file()}


class ProbeAtelierCai(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="cognito-179-", dir="/tmp")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        # Atelierul, cu marcajul lui și codul din această clonă.
        self.atelier = self.tmp / "Atelier"
        self.echipa = self.atelier / "Echipa"
        (self.echipa / "Coada").mkdir(parents=True)
        (self.echipa / "Import").mkdir()
        (self.atelier / dirijor.MARCAJ_ATELIER).write_text("Atelierul Cognito (probă).\n")
        for nume in ("dirijor.py", "mcp_cognito.py", "punte_mcp.py", "panou.html", "modele.json", "predare.py",
                     "estimari.py", "impartire.py"):
            shutil.copyfile(ECHIPA / nume, self.echipa / nume)
        (self.echipa / "Jurnal.md").write_text("# Jurnalul atelierului\n")
        (self.echipa / "Coada/_comun.md").write_text("Raportul, la sfârșitul `Echipa/Jurnal.md`.\n")
        (self.echipa / "Import/FISA.md").write_text("FIȘA DIN ATELIER\n")
        (self.atelier / ".gitignore").write_text("Echipa/Coada/stare/\nEchipa/Consum.tsv\nEchipa/Stare.md\n"
                                                 "Echipa/Predari/\n*.lock\n__pycache__/\n")
        # Cognito, cu Echipa veche (ce coexistă cu atelierul) și dosarele de date.
        self.cognito = self.tmp / "Cognito"
        self.veche = self.cognito / "Echipa"
        (self.veche / "Coada").mkdir(parents=True)
        (self.veche / "Import").mkdir()
        (self.veche / "Jurnal.md").write_text("# Jurnalul vechi\n")
        (self.veche / "Import/FISA.md").write_text("FIȘA VECHE\n")
        for nume in ("Sistem", "Harta", "Materii", "Lucru"):
            (self.cognito / nume).mkdir()
        (self.cognito / "Sistem/registru.py").write_text("# copie de probă\n")
        (self.cognito / "Lucru/material.md").write_text("Material de probă.\n")
        (self.cognito / ".gitignore").write_text("Lucru/rtk/\n__pycache__/\n")
        init_git(self.atelier)
        init_git(self.cognito)
        self.mediu = dict(os.environ, COGNITO_ROOT=str(self.cognito), COGNITO_FARA_ANUNT="1",
                          COGNITO_FARA_PANOU="1", COGNITO_CODEXBAR="", PYTHONDONTWRITEBYTECODE="1",
                          COGNITO_PROBA_ACTIVA=str(self.tmp))
        for nume in ("COGNITO_PUNTE", dirijor.VAR_ECHIPA):
            self.mediu.pop(nume, None)
        self.fara_root = {k: v for k, v in self.mediu.items() if k != dirijor.VAR_COGNITO}

    def dirijor_atelier(self, *args, env, ok=0):
        return executa(sys.executable, "-B", str(self.echipa / "dirijor.py"), "--dosar", str(self.cognito), *args,
                       cwd=self.cognito, env=env, ok=ok)

    def in_atelier(self):
        """Modulul dirijor ca și cum ar rula din atelier, cu COGNITO_ROOT pe copia Cognito."""
        return (patch.object(dirijor, "SCRIPT", self.echipa / "dirijor.py"),
                patch.object(dirijor, "COGNITO_CONFIGURAT", str(self.cognito)),
                patch.object(dirijor, "COGNITO", self.cognito))

    # --- 2. Dirijorul fără COGNITO_ROOT, dar cu --dosar ------------------------------------------
    def test_dirijorul_din_atelier_refuza_fara_cognito_root(self):
        veche, atelier = fisiere(self.veche), fisiere(self.echipa)
        r = self.dirijor_atelier("stare", env=self.fara_root, ok=2)
        self.assertIn("COGNITO_ROOT", r.stderr)
        self.assertIn(str(self.veche), r.stderr)
        alt = self.tmp / "AltCognito"
        alt.mkdir()
        r = self.dirijor_atelier("stare", env=dict(self.mediu, COGNITO_ROOT=str(alt)), ok=2)
        self.assertIn("nu e Cognito-ul din COGNITO_ROOT", r.stderr)
        self.assertEqual((fisiere(self.veche), fisiere(self.echipa)), (veche, atelier))   # nimic scris, nicăieri
        # Cu variabila: lucrează în atelier, iar Echipa veche rămâne neatinsă.
        self.dirijor_atelier("stare", env=self.mediu)
        self.assertTrue((self.echipa / "Stare.md").is_file())
        self.assertTrue((self.echipa / "Coada/stare").is_dir())
        self.assertEqual(fisiere(self.veche), veche)

    def test_dirijorul_unei_clone_nu_isi_ia_echipa_de_langa_el(self):
        """Doar atelierul marcat își folosește Echipa/ de lângă script; o clonă cu COGNITO_ROOT pe o copie lucrează
        pe Echipa/ copiei (înainte o lua în tăcere pe a clonei)."""
        stare_clona = (ECHIPA / "Stare.md").stat().st_mtime_ns if (ECHIPA / "Stare.md").exists() else None
        with patch.object(dirijor, "COGNITO_CONFIGURAT", str(self.cognito)), \
                patch.object(dirijor, "COGNITO", self.cognito):
            self.assertEqual(dirijor.Dirijor(self.cognito).echipa, self.veche)
        executa(sys.executable, "-B", str(dirijor.SCRIPT), "--dosar", str(self.cognito), "stare",
                cwd=self.cognito, env=self.mediu)
        self.assertTrue((self.veche / "Stare.md").is_file())
        self.assertEqual((ECHIPA / "Stare.md").stat().st_mtime_ns if (ECHIPA / "Stare.md").exists() else None,
                         stare_clona)

    def test_echipa_veche_cu_marcaj_e_refuzata(self):
        (self.veche / dirijor.MARCAJ_MUTARE).write_text(f"{self.echipa}\nEchipa s-a mutat în atelier.\n")
        shutil.copyfile(ECHIPA / "dirijor.py", self.veche / "dirijor.py")      # codul nou, lăsat în locul vechi
        veche = fisiere(self.veche)
        for env in (self.fara_root, self.mediu):
            r = executa(sys.executable, "-B", str(self.veche / "dirijor.py"), "--dosar", str(self.cognito), "stare",
                        cwd=self.cognito, env=env, ok=2)
            self.assertIn(f"s-a mutat în {self.echipa}", r.stderr)
        # Și dirijorul unei clone, pornit pe Cognito-ul cu Echipa mutată.
        r = executa(sys.executable, "-B", str(dirijor.SCRIPT), "--dosar", str(self.cognito), "stare",
                    cwd=self.cognito, env=self.fara_root, ok=2)
        self.assertIn(dirijor.MARCAJ_MUTARE, r.stderr)
        self.assertEqual(fisiere(self.veche), veche)
        self.dirijor_atelier("stare", env=self.mediu)                           # atelierul merge mai departe
        self.assertTrue((self.echipa / "Stare.md").is_file())

    # --- 1. predare.py și pregateste.py ------------------------------------------------------------
    def predare(self, *args, env=None, ok=0):
        return executa(sys.executable, "-B", str(self.echipa / "predare.py"), "--dosar", str(self.cognito), *args,
                       cwd=self.cognito, env=env or self.mediu, ok=ok)

    def test_predarea_scrie_in_atelier_si_citeste_sarcina_de_acolo(self):
        (self.echipa / "Coada/8-proba.md").write_text("# Probă din atelier\n")
        (self.veche / "Coada/8-proba.md").write_text("# Sarcina veche, de neluat\n")
        (self.veche / "vechi.md").write_text("Anexă din Echipa veche.\n")
        veche = fisiere(self.veche)
        deschide = ("deschide", "Probă", "--mesaj", "cerere", "--sarcina", "8")
        fisa = json.loads(self.predare(*deschide, "--fisier", "Lucru/material.md").stdout)
        self.assertEqual(fisa["legatura"]["definitie"], "Echipa/Coada/8-proba.md")
        salvata = json.loads((self.echipa / "Predari" / f"{fisa['id']}.json").read_text())
        self.assertEqual(salvata["anexe"], [{"cale": "Lucru/material.md", "text": "Material de probă.\n"}])
        context = json.loads(self.predare("context", fisa["id"]).stdout)                # relegarea, tot din atelier
        self.assertEqual(context["id"], fisa["id"])
        self.assertEqual([x["id"] for x in json.loads(self.predare("lista").stdout)], [fisa["id"]])
        # Sarcina din atelier se schimbă: revizia e recunoscută ca veche (deci se citește de acolo).
        (self.echipa / "Coada/8-proba.md").write_text("# Probă din atelier, schimbată\n")
        context = json.loads(self.predare("context", fisa["id"]).stdout)
        self.assertEqual(context["stare"], "depasita")
        self.assertIn("s-a schimbat", context["urmatorul_pas"])
        # O anexă din Echipa veche e refuzată, cu cale absolută sau ca `Echipa/…` (care e a atelierului).
        r = self.predare("deschide", "Probă", "--mesaj", "cerere", "--fisier", str(self.veche / "vechi.md"), ok=1)
        self.assertIn("Echipa veche", r.stderr)
        self.predare("deschide", "Probă", "--mesaj", "cerere", "--fisier", "Echipa/vechi.md", ok=1)
        r = self.predare("lista", env=self.fara_root, ok=1)
        self.assertIn("COGNITO_ROOT", r.stderr)
        self.assertFalse((self.veche / "Predari").exists())
        self.assertEqual(fisiere(self.veche), veche)

    def test_predarea_si_dirijorul_tin_acelasi_lacat_al_modelelor(self):
        luate = []
        real = predare.lacat

        def lacat(cale, *a, **k):
            luate.append(Path(cale))
            return real(cale, *a, **k)

        a, b, c = self.in_atelier()
        with a, b, c, patch.object(predare, "lacat", lacat), patch.object(predare, "ruleaza"), \
                patch.object(sys, "stdout"):
            d = dirijor.Dirijor(self.cognito)
            argv = ["predare.py", "--dosar", str(self.cognito), "deschide", "Probă", "--mesaj", "cerere",
                    "--fisier", "Lucru/material.md", "--traseu", "codex", "--ruleaza"]
            with patch.object(sys, "argv", argv):
                self.assertEqual(predare.main(), 0)
        self.assertEqual(d.echipa, self.echipa)
        self.assertIn(d.echipa / "modele.lock", luate)                         # același fișier ca la dirijor
        self.assertFalse(any(p.is_relative_to(self.veche) for p in luate))
        self.assertEqual(len(list((self.echipa / "Predari").glob("*.json"))), 1)

    @unittest.skipUnless((SISTEM / "pregateste.py").is_file(), FARA_SISTEM)
    def test_pregateste_ia_fisa_din_atelier(self):
        sys.path.insert(0, str(SISTEM))
        self.addCleanup(sys.path.remove, str(SISTEM))
        import pregateste
        self.assertEqual((pregateste.VAR_ECHIPA, pregateste.MARCAJ_MUTARE),
                         (dirijor.VAR_ECHIPA, dirijor.MARCAJ_MUTARE))
        with patch.dict(os.environ, {dirijor.VAR_ECHIPA: str(self.echipa)}):
            self.assertEqual(pregateste.dosar_echipa(self.cognito), self.echipa)
        with patch.dict(os.environ):
            os.environ.pop(dirijor.VAR_ECHIPA, None)
            self.assertEqual(pregateste.dosar_echipa(self.cognito), self.veche)      # fără atelier, ca până acum
            (self.veche / dirijor.MARCAJ_MUTARE).write_text(f"{self.echipa}\nMutată.\n")
            self.assertEqual(pregateste.dosar_echipa(self.cognito), self.echipa)     # de mână: urmează marcajul
            (self.veche / dirijor.MARCAJ_MUTARE).write_text("Atelier/Echipa\n")
            with self.assertRaises(pregateste.registru.Eroare):
                pregateste.dosar_echipa(self.cognito)
        # Dirijorul îi dă calea prin mediu la producție.
        a, b, c = self.in_atelier()
        with a, b, c:
            d = dirijor.Dirijor(self.cognito)
            s = dirijor.Sarcina("1", self.echipa / "Coada/1-x.md", "claude", "high", self.cognito, [],
                                sursa="s", pagini="1-2")
            with patch.object(dirijor, "comanda", return_value=subprocess.CompletedProcess([], 1, "", "x")) as cmd:
                with self.assertRaises(RuntimeError):
                    d.pachet_productie(s)
        self.assertEqual(cmd.call_args.kwargs["env"][dirijor.VAR_ECHIPA], str(self.echipa))

    # --- 3. Drepturile agenților ---------------------------------------------------------------
    def test_agentii_scriu_raportul_in_atelier_nu_in_echipa_veche(self):
        antet = "Efort: high\n"
        (self.echipa / "Coada/1-claude.md").write_text("Lucrător: claude\n" + antet + "\n# Probă Claude\n")
        (self.echipa / "Coada/2-codex.md").write_text("Lucrător: codex\nDoar citire: da\n" + antet +
                                                       "\n# Probă Codex\n")
        (self.echipa / "Coada/3-agy.md").write_text("Lucrător: agy\nDoar citire: da\n" + antet + "\n# Probă agy\n")
        executa("git", "-C", str(self.atelier), "add", ".")
        executa("git", "-C", str(self.atelier), "commit", "-qm", "Sarcinile probei")
        binare = self.tmp / "bin"
        binare.mkdir()
        for agent in ("claude", "codex", "agy"):
            (binare / agent).write_text(f"#!{sys.executable}\n" + AGENT)
            (binare / agent).chmod(0o700)
        mediu = dict(self.mediu, PATH=str(binare) + os.pathsep + os.environ["PATH"])
        veche = fisiere(self.veche)
        comenzi, pueue = [], PueueSimulat()

        def simuleaza(*args):
            if args[0] == "add":
                comenzi.append(shlex.split(args[-1])[1:])
            return pueue(*args)

        a, b, c = self.in_atelier()
        with a, b, c:
            d = dirijor.Dirijor(self.cognito)
            with patch.object(d, "pueue", simuleaza), patch.object(d, "porneste_daemon", pueue.status), \
                 patch.object(d, "stare"), patch.object(dirijor, "tyto_deschis", return_value=False):
                d.adauga(["1", "2", "3"])
        for comanda in comenzi:
            executa(*comanda, cwd=self.cognito, env=mediu)
        rulari = {x: json.loads((self.tmp / f"{x}.json").read_text()) for x in ("claude", "codex", "agy")}
        sistem, echipa_veche = str(self.cognito / "Sistem"), str(self.veche)
        for agent, r in rulari.items():
            self.assertEqual(r["echipa"], str(self.echipa), agent)
            self.assertIn(f"`{self.echipa}`", r["prompt"], agent)
        # Claude: atelierul e dosar de lucru și de scriere în sandbox; Sistem/ și Echipa veche, refuzate.
        argv = rulari["claude"]["argv"]
        setari = json.loads(argv[argv.index("--settings") + 1])
        self.assertIn(str(self.atelier), argv[argv.index("--add-dir") + 1:argv.index("--tools")])
        self.assertIn(str(self.atelier), setari["sandbox"]["filesystem"]["allowWrite"])
        self.assertEqual(setari["sandbox"]["filesystem"]["denyWrite"], [sistem, echipa_veche])
        self.assertEqual(setari["permissions"]["deny"], [f"Edit(/{sistem}/**)", f"Edit(/{echipa_veche}/**)"])
        # Codex (sarcina 184): lucrează în copia lui de Git a lui Cognito; atelierul nu mai e dosar cu drept de
        # scriere (raportul îl scrie în jurnalul copiei, iar dirijorul îl mută în jurnalul atelierului).
        argv = rulari["codex"]["argv"]
        self.assertEqual(argv[argv.index("-C") + 1], str(self.echipa / "Coada/stare/2/copie"))
        self.assertNotIn(str(self.atelier), [argv[i + 1] for i, x in enumerate(argv) if x == "--add-dir"])
        # agy: atelierul în spațiul de lucru; refuzurile „doar citire” rămân, plus Echipa veche.
        argv = rulari["agy"]["argv"]
        self.assertEqual(argv[argv.index("--add-dir") + 1], str(self.atelier))
        refuz = json.loads(argv[argv.index("--settings") + 1])["permissions"]["deny"]
        self.assertEqual(refuz, [f"write_file({self.cognito / x}/**)" for x in ("Sistem", "Harta", "Materii")]
                         + [f"write_file({echipa_veche}/**)"])
        # Rapoartele sunt în jurnalul atelierului; Echipa veche și Cognito, neatinse.
        jurnal = (self.echipa / "Jurnal.md").read_text()
        self.assertTrue(all(f"## raport {x}" in jurnal for x in rulari))
        self.assertEqual(fisiere(self.veche), veche)
        with self.in_atelier()[0], self.in_atelier()[1], self.in_atelier()[2]:
            d = dirijor.Dirijor(self.cognito)
            self.assertEqual({nr: d.citeste_stare(nr)["faza"] for nr in "123"},
                             {"1": "publicat", "2": "publicat", "3": "publicat"})

    def test_restrangerile_de_acum_raman_la_fel(self):
        """Fără atelier, argumentele sunt cele de dinainte; cu atelier, doar se adaugă atelierul și Echipa veche."""
        interzise = tuple(str(self.cognito / x) for x in ("Sistem", "Harta", "Materii"))
        veche, atelier = str(self.veche), str(self.atelier)

        for lucrator in ("claude", "codex", "agy"):
            for doar_citire in (False, True):
                s = dirijor.Sarcina("1", self.echipa / "Coada/1-x.md", lucrator, "high", self.cognito, [],
                                    doar_citire=doar_citire)
                for sesiune in (None, "s1"):
                    vechi = s.cli("p", sesiune, interzise)
                    nou = s.cli("p", sesiune, interzise, atelier=self.atelier, blocate=(veche,))
                    if lucrator == "claude":
                        k, n = vechi.index("--settings") + 1, nou.index("--settings") + 1
                        sv, sn = json.loads(vechi[k]), json.loads(nou[n])
                        self.assertEqual(sn["sandbox"]["filesystem"]["denyWrite"],
                                         [*sv["sandbox"]["filesystem"]["denyWrite"], veche])
                        self.assertEqual(sn["permissions"]["deny"], [*sv["permissions"]["deny"], f"Edit(/{veche}/**)"])
                        self.assertEqual([x for x in sn["sandbox"]["filesystem"]["allowWrite"] if x != atelier],
                                         sv["sandbox"]["filesystem"]["allowWrite"])
                        curat = [x for x in nou if x != atelier]
                        self.assertEqual(curat[:curat.index("--settings")], vechi[:k - 1])
                    elif lucrator == "codex":
                        self.assertEqual([x for k, x in enumerate(nou) if x != atelier
                                          and not (x == "--add-dir" and nou[k + 1] == atelier)], vechi)
                        self.assertEqual(nou[nou.index("--add-dir") + 1], atelier)
                        if sesiune:
                            self.assertLess(nou.index("--add-dir"), nou.index("resume"))
                    else:
                        self.assertEqual("--settings" in vechi, doar_citire)
                        refuz = json.loads(nou[nou.index("--settings") + 1])["permissions"]["deny"]
                        self.assertEqual(refuz, [f"write_file({x}/**)" for x in (*interzise * doar_citire, veche)])
                        if doar_citire:
                            refuz_vechi = json.loads(vechi[vechi.index("--settings") + 1])["permissions"]["deny"]
                            self.assertEqual(refuz[:-1], refuz_vechi)
                        self.assertEqual(nou[nou.index("--add-dir") + 1], atelier)


if __name__ == "__main__":
    unittest.main()
