"""Probe ale mutării cu două depozite temporare și agenți simulați."""

import fcntl
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest
import muta_atelier
from test_sprijin import COGNITO_SURSA, ECHIPA_SURSA, FARA_SISTEM, SISTEM, executa, git, init_git


BAZA = "3a0ba12"
AGENT = """
import json
from pathlib import Path
import re
import sys
# Sarcina 184: Codex lucrează în copia lui (alt nume de dosar), deci fișierul se ia din „Schimbă:”, ca un agent real.
Path(re.search(r"Schimbă: (Echipa/[^\\s]+[.]txt)", sys.argv[-1])[1]).write_text("din lucrare")
raspuns = "PENTRU ANDREI: Proba a reușit.\\nREZULTAT: făcut"
if Path(sys.argv[0]).name == "codex":
    print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": raspuns}}))
    print(json.dumps({"type": "turn.completed"}))
else:
    print(json.dumps({"type": "result", "subtype": "success", "result": raspuns}))
"""
CLI = r"""
import os
import signal
import sys
from unittest.mock import patch
import muta_atelier as modul

modul.__file__ = os.environ["PROBA_MUTATOR"]
muta_real = modul.muta
git_real = modul.git
verifica_real = modul.Mutare.verifica_atelier
replace_real = os.replace

def replace(sursa, tinta, **optiuni):
    cale = modul.Path(tinta)
    if os.getenv("PROBA_INTRERUPERE") in ("replace:" + cale.name,
                                         "replace:" + cale.parent.name + "/" + cale.name):
        os.kill(os.getpid(), signal.SIGKILL)
    return replace_real(sursa, tinta, **optiuni)

def git(dosar, *args, **optiuni):
    rezultat = git_real(dosar, *args, **optiuni)
    if os.getenv("PROBA_INTRERUPERE") == "restore-staged" and args[:2] == ("restore", "--source") \
            and "Sistem/import_copie.py" in args:
        os.kill(os.getpid(), signal.SIGKILL)
    return rezultat

def verifica(self):
    verifica_real(self)
    if os.getenv("PROBA_INTRERUPERE") == "raport-inainte-de-mutat":
        with (self.echipa / "Jurnal.md").open("a") as f:
            f.write("Raport înainte de mutat.\n")
        os.kill(os.getpid(), signal.SIGKILL)

def muta(cale, tinta):
    muta_real(cale, tinta)
    if os.getenv("PROBA_INTRERUPERE") and tinta.name == os.environ["PROBA_INTRERUPERE"]:
        os.kill(os.getpid(), signal.SIGKILL)

with patch.object(modul.Mutare, "panou"), patch.object(modul, "muta", muta), \
        patch.object(modul, "git", git), patch.object(modul.Mutare, "verifica_atelier", verifica), \
        patch.object(os, "replace", replace):
    sys.exit(modul.main())
"""


@unittest.skipUnless((SISTEM / "import_copie.py").is_file(), FARA_SISTEM)
class ProbeMutare(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        istoric = ECHIPA_SURSA.parent if (ECHIPA_SURSA.parent / "Sistem").is_dir() else COGNITO_SURSA
        r = subprocess.run(["git", "-C", str(istoric), "cat-file", "-e", BAZA + "^{commit}"],
                           capture_output=True)
        if r.returncode:
            raise unittest.SkipTest(f"Proba cere istoricul Git Cognito, cu baza {BAZA}.")
        tmp = tempfile.TemporaryDirectory(prefix="c196-sursa-", dir="/tmp")
        cls.addClassCleanup(tmp.cleanup)
        cls.sursa = Path(tmp.name).resolve()
        executa("git", "clone", "-q", "--shared", "--no-checkout", str(istoric), str(cls.sursa))
        git(cls.sursa, "config", "user.name", "Probă Cognito")
        git(cls.sursa, "config", "user.email", "proba@cognito.invalid")
        git(cls.sursa, "read-tree", BAZA)
        fisiere = {
            **{"Echipa/" + n: ECHIPA_SURSA / n for n in muta_atelier.COD_ECHIPA
               if (ECHIPA_SURSA / n).is_file()},
            **{"Echipa/" + p.name: p for p in ECHIPA_SURSA.glob("test_*.py")},
            **{n: SISTEM / Path(n).name for n in muta_atelier.COD_SISTEM},
        }
        for rel, cale in fisiere.items():
            tinta = cls.sursa / rel
            tinta.parent.mkdir(exist_ok=True)
            shutil.copyfile(cale, tinta)
        git(cls.sursa, "add", "--", *fisiere)
        git(cls.sursa, "commit", "--allow-empty", "-qm", "Codul din proba curentă")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="c186-", dir="/tmp")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.cognito = self.tmp / "Cognito"
        self.atelier = self.tmp / "Atelier"
        self.echipa = self.cognito / "Echipa"
        self.cognito.mkdir()
        (self.cognito / "Sistem").mkdir()
        (self.echipa / "Coada/ciorne").mkdir(parents=True)
        for nume in ("dirijor.py", "mcp_cognito.py", "punte_mcp.py", "predare.py", "panou.html", "modele.json"):
            self.extrage("Echipa/" + nume)
        for nume in ("registru.py", "apis.py", "tyto.py", "importa.py", "pregateste.py", "harta.py",
                     "pachet_verificare.py"):
            self.extrage("Sistem/" + nume)
        self.extrage("Echipa/Coada/_comun.md")
        (self.echipa / "Jurnal.md").write_text("# Jurnalul dinainte\n")
        (self.echipa / "Coada/ciorne/9-ciorna.md").write_text("# Ciornă\n")
        (self.echipa / "Coada/ciorne/9-ciorna.md").chmod(0o440)
        (self.cognito / ".gitignore").write_text("*.lock\nEchipa/Coada/stare/\nEchipa/Coada/log/\nSistem/*.db*\n")
        self.agents = self.cognito / "AGENTS.md"
        self.agents.write_text("Instrucțiunile dinainte.\n")
        agents_nou = self.tmp / "agents-nou"
        agents_nou.write_text("Instrucțiunile atelierului.\n")
        self.sarcina(1, self.echipa, self.cognito)
        self.sarcina(2, self.echipa, self.cognito, agent="claude")
        init_git(self.cognito)
        # O modificare locală din Echipa trebuie copiată și restaurată byte cu byte.
        (self.echipa / "Jurnal.md").write_text("# Modificare încă necomisă\n")
        self.lansator = self.tmp / "lansator"
        self.lansator.write_text(str(self.echipa / "dirijor.py") + "\n")
        nou = self.tmp / "lansator-nou"
        nou.write_text(str(self.atelier / "Echipa/dirijor.py") + "\n")
        self.plan = self.tmp / "plan.json"
        sarcina = self.echipa / "Coada/1-proba.md"
        noua = self.tmp / "sarcina-noua"
        noua.write_text(sarcina.read_text().replace(str(self.cognito), str(self.atelier))
                        .replace("Cognito.txt", "Atelier.txt"))
        self.plan.write_text(json.dumps({"fisiere": [
            {"cale": str(vechi), "nou": nou.name, "sha256": hashlib.sha256(vechi.read_bytes()).hexdigest()}
            for vechi, nou in ((self.lansator, nou), (sarcina, noua), (self.agents, agents_nou))
        ]}))
        binare = self.tmp / "bin"
        binare.mkdir()
        for nume in ("codex", "claude"):
            agent = binare / nume
            agent.write_text(f"#!{sys.executable}\n" + AGENT)
            agent.chmod(0o700)
        self.env = dict(os.environ, PATH=str(binare) + os.pathsep + os.environ["PATH"],
                        PYTHONPATH=str(ECHIPA_SURSA), PROBA_MUTATOR=str(self.sursa / "Echipa/muta_atelier.py"),
                        PYTHONDONTWRITEBYTECODE="1",
                        COGNITO_FARA_ANUNT="1", COGNITO_FARA_PANOU="1", COGNITO_CODEXBAR="")
        self.env.pop("COGNITO_ROOT", None)
        self.env.pop("COGNITO_PUNTE", None)

    def extrage(self, nume):
        (self.cognito / nume).write_bytes(subprocess.check_output(
            ["git", "-C", str(self.sursa), "show", f"{BAZA}:{nume}"]))

    def sarcina(self, numar, echipa, dosar, antet="", agent="codex"):
        (echipa / "Coada" / f"{numar}-proba.md").write_text(
            f"Dosar: {dosar}\nLucrător: {agent}\nEfort: high\nSchimbă: Echipa/{dosar.name}.txt\n"
            f"{antet}\n# Probă {numar}\n")

    def migrare(self, actiune, *args, ok=0, intrerupe=None):
        env = self.env.copy()
        if intrerupe:
            env["PROBA_INTRERUPERE"] = intrerupe
        r = subprocess.run([sys.executable, "-B", "-c", CLI, actiune, "--cognito", str(self.cognito),
                            "--plan", str(self.plan), "--ref", "HEAD", *args],
                           env=env, text=True, capture_output=True, timeout=30)
        self.assertEqual(r.returncode, ok, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def instantaneu(self):
        return {str(p.relative_to(self.cognito)): (p.stat().st_mode, p.read_bytes() if p.is_file() else None)
                for dosar in ("Echipa", "Sistem") for p in (self.cognito / dosar).rglob("*")
                if p.name not in ("cognito.db-shm", "cognito.db-wal")}  # fișiere temporare SQLite

    def trece_lucrarea(self, nr, echipa, dosar):
        mediu = self.env.copy()
        if dosar == self.atelier:
            mediu["COGNITO_ROOT"] = str(self.cognito)
        # Planifică folosind chiar codul instalat, inclusiv versiunea veche după revenire.
        cod = """
import sys
from pathlib import Path
from unittest.mock import patch
from test_dirijor import PueueSimulat
sys.modules.pop("dirijor", None)
cognito, echipa, nr = sys.argv[1:]
sys.path.insert(0, echipa)
import dirijor
sys.path.remove(echipa)
assert str(dirijor.SCRIPT) == str(Path(echipa) / "dirijor.py")
d = dirijor.Dirijor(Path(cognito))
p = PueueSimulat()
def simuleaza(*args):
    if args[0] == "add":
        print("PLAN " + args[-1])
    return p(*args)
with patch.object(d, "pueue", simuleaza), patch.object(d, "porneste_daemon", p.status), patch.object(d, "stare"):
    d.adauga([nr])
"""
        iesire = executa(sys.executable, "-B", "-c", cod, str(self.cognito), str(echipa), str(nr), env=mediu)
        plan = [shlex.split(l[5:])[1:] for l in iesire.splitlines() if l.startswith("PLAN ")]
        self.assertEqual(len(plan), 1, iesire)
        executa(*plan[0], cwd=dosar, env=mediu)
        stare = echipa / f"Coada/stare/{nr}/stare.json"
        self.assertEqual(json.loads(stare.read_text())["faza"], "publicat", stare.read_text())
        self.assertEqual((echipa / f"{dosar.name}.txt").read_text(), "din lucrare")

    def test_proba_si_revenire_identica(self):
        executa(sys.executable, "-B", str(self.cognito / "Sistem/registru.py"), "init", env=self.env)
        inainte = self.instantaneu()
        cap = git(self.cognito, "rev-parse", "HEAD")
        self.assertIn("pregătește copia", self.migrare("muta", "--proba"))
        dupa = self.instantaneu()
        self.assertEqual([k for k in sorted(inainte.keys() | dupa.keys()) if inainte.get(k) != dupa.get(k)], [])
        self.assertEqual(cap, git(self.cognito, "rev-parse", "HEAD"))
        self.assertFalse((self.cognito / ".git/cognito-atelier").exists())
        self.assertFalse(self.atelier.exists())
        self.migrare("muta")
        self.assertEqual((self.echipa / "MUTAT_IN_ATELIER.md").read_text().splitlines()[0],
                         str(self.atelier / "Echipa"))
        with self.assertRaises(PermissionError):
            (self.echipa / "refuz").write_text("refuz")
        echipa = self.atelier / "Echipa"
        (echipa / "Jurnal.md").write_bytes((echipa / "Jurnal.md").read_bytes())
        self.assertEqual((echipa / "dirijor.py").read_bytes(), (ECHIPA_SURSA / "dirijor.py").read_bytes())
        self.assertEqual((echipa / "panou.html").read_bytes(), (ECHIPA_SURSA / "panou.html").read_bytes())
        self.assertEqual({p.name for p in echipa.glob("test_*.py")},
                         {p.name for p in ECHIPA_SURSA.glob("test_*.py")})
        self.assertTrue((self.cognito / "Sistem/import_json_copie.py").is_file())
        cap_atelier = git(self.atelier, "rev-parse", "HEAD")
        cap_cognito = git(self.cognito, "rev-parse", "HEAD")
        self.migrare("muta")
        self.assertEqual(cap_atelier, git(self.atelier, "rev-parse", "HEAD"))
        self.assertEqual(cap_cognito, git(self.cognito, "rev-parse", "HEAD"))
        self.migrare("revino", "--proba")
        self.assertTrue(self.atelier.exists())
        iesire = self.migrare("revino")
        self.migrare("revino")
        dupa = self.instantaneu()
        arhiva = next((self.cognito / ".git/cognito-atelier").glob("*/atelier-retras"))
        jurnal = self.echipa / "Jurnal.md"
        self.assertIn(str(arhiva), iesire)
        initial = inainte["Echipa/Jurnal.md"][1]
        self.assertTrue(jurnal.read_bytes().startswith(initial))
        audit = jurnal.read_bytes()[len(initial):].decode()
        self.assertRegex(audit, r"^\n## \d{4}-\d{2}-\d{2} \d{2}:\d{2} — Revenirea din atelier\n")
        rand = f"- Atelierul retras, cu istoricul Git și fișierele păstrate: `{arhiva}`."
        self.assertEqual(audit.splitlines()[2:], [rand])
        dupa["Echipa/Jurnal.md"] = (dupa["Echipa/Jurnal.md"][0], initial)
        self.assertEqual([k for k in sorted(inainte.keys() | dupa.keys()) if inainte.get(k) != dupa.get(k)], [])
        self.assertEqual((str(self.echipa / "dirijor.py") + "\n"), self.lansator.read_text())
        self.assertEqual(git(self.cognito, "rev-parse", "HEAD^{tree}"), git(self.cognito, "rev-parse", cap + "^{tree}"))
        self.trece_lucrarea(2, self.echipa, self.cognito)

    def test_lucrare_prin_atelier_si_rezultatul_revine(self):
        self.migrare("muta")
        echipa = self.atelier / "Echipa"
        self.trece_lucrarea(1, echipa, self.atelier)
        (echipa / "Jurnal.md").write_text("# Raport păstrat la revenire\n")
        (echipa / "Jurnal_arhiva").mkdir()
        (echipa / "Jurnal_arhiva/2026-12.md").write_text("# Raport arhivat\n")
        self.sarcina(3, echipa, self.cognito, "Date separate: lexic.json\n")
        self.migrare("revino")
        self.assertTrue((self.echipa / "Coada/stare/1/rezultat.md").is_file())
        self.assertTrue((self.echipa / "Jurnal.md").read_text().startswith("# Raport păstrat la revenire\n"))
        self.assertEqual((self.echipa / "Jurnal_arhiva/2026-12.md").read_text(), "# Raport arhivat\n")
        self.assertTrue((self.echipa / "Coada/ciorne/3-proba.md").is_file())
        self.trece_lucrarea(2, self.echipa, self.cognito)

    def test_refuz_coada_activa_sau_lucrare(self):
        stari = self.echipa / "Coada/stare"
        stari.mkdir()
        automat = stari / "automat"
        automat.touch()
        self.migrare("muta", ok=1)
        automat.rename(self.tmp / "automat-oprit")
        with (stari / "date.lock").open("a") as f:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.migrare("muta", ok=1)
        self.assertFalse(self.atelier.exists())
        self.assertFalse((self.cognito / ".git/cognito-atelier").exists())

    def test_reia_dupa_sigkill(self):
        self.migrare("muta", intrerupe="Echipa-initiala", ok=-signal.SIGKILL)
        self.assertFalse(self.echipa.exists())
        r = subprocess.run([sys.executable, "-B", str(self.sursa / "Echipa/dirijor.py"), "--dosar", str(self.cognito),
                            "stare"], env=self.env, cwd=self.sursa, capture_output=True, text=True)
        self.assertIn("este retrasă în timpul mutării", r.stderr)
        self.assertFalse(self.echipa.exists())
        self.migrare("muta")
        self.assertTrue((self.atelier / "Echipa/dirijor.py").exists())

    def test_revino_dupa_sigkill(self):
        inainte = self.instantaneu()
        self.migrare("muta", intrerupe="Echipa-initiala", ok=-signal.SIGKILL)
        self.migrare("revino")
        dupa = self.instantaneu()
        self.assertEqual([k for k in sorted(inainte.keys() | dupa.keys()) if inainte.get(k) != dupa.get(k)], [])

    def test_revino_dupa_index_restaurat(self):
        cap = git(self.cognito, "rev-parse", "HEAD")
        self.migrare("muta")
        self.migrare("revino", intrerupe="restore-staged", ok=-signal.SIGKILL)
        self.migrare("revino")
        self.assertEqual(git(self.cognito, "rev-parse", "HEAD^{tree}"),
                         git(self.cognito, "rev-parse", cap + "^{tree}"))
        self.assertFalse((self.cognito / "Sistem/import_copie.py").exists())

    def test_revino_pastreaza_editari_din_plan_si_sistem(self):
        script = self.cognito / "Sistem/import_copie.py"
        script_vechi = self.cognito / "Sistem/tyto.py"
        original = script_vechi.read_bytes()
        self.migrare("muta")
        self.agents.write_text("Instrucțiuni în index.\n")
        git(self.cognito, "add", "AGENTS.md")
        self.agents.write_text("Instrucțiuni editate după mutare.\n")
        script.write_text("# Cod editat după mutare.\n")
        script.chmod(0o640)
        script_vechi.write_text("# Editare într-un script existent.\n")
        iesire = self.migrare("revino")
        self.assertEqual(self.agents.read_text(), "Instrucțiunile dinainte.\n")
        self.assertFalse(script.exists())
        control = self.cognito / ".git/cognito-atelier"
        salvate = {p.name.split("-", 1)[1]: p for p in control.glob("*/editari-revenire/*")}
        self.assertEqual(salvate["AGENTS.md"].read_text(), "Instrucțiuni editate după mutare.\n")
        self.assertEqual(salvate["index-AGENTS.md"].read_text(), "Instrucțiuni în index.\n")
        self.assertEqual(salvate["import_copie.py"].read_text(), "# Cod editat după mutare.\n")
        self.assertEqual(salvate["tyto.py"].read_text(), "# Editare într-un script existent.\n")
        self.assertEqual(script_vechi.read_bytes(), original)
        self.assertEqual(salvate["import_copie.py"].stat().st_mode & 0o777, 0o640)
        for cale in salvate.values():
            self.assertIn(str(cale), iesire)

    def test_raportul_scris_inainte_de_mutat_revine(self):
        self.migrare("muta", intrerupe="raport-inainte-de-mutat", ok=-signal.SIGKILL)
        self.migrare("revino")
        self.assertIn("Raport înainte de mutat.", (self.echipa / "Jurnal.md").read_text())

    def test_revino_preia_datele_si_pastreaza_atelierul_retras(self):
        comun = self.echipa / "Coada/_comun.md"
        initial = comun.read_text()
        nou = self.plan.parent / "comun-nou.md"
        nou.write_text("Instrucțiunile atelierului.\n")
        plan = json.loads(self.plan.read_text())
        plan["fisiere"].append({"cale": str(comun), "nou": nou.name,
                                "sha256": hashlib.sha256(comun.read_bytes()).hexdigest()})
        self.plan.write_text(json.dumps(plan))
        self.migrare("muta")
        echipa = self.atelier / "Echipa"
        for nume in ("modele.json", "Predare.md", "Coada/_comun.md", "dirijor.py"):
            with (echipa / nume).open("a") as f:
                f.write("\n# Editarea probei\n")
        (echipa / "Import").mkdir()
        (echipa / "Import/rezultat.md").write_text("Rezultat\n")
        (echipa / "Import/dosar-gol").mkdir()
        git(self.atelier, "add", "-A")
        git(self.atelier, "commit", "-m", "Date și cod noi")
        cap = git(self.atelier, "rev-parse", "HEAD")
        self.migrare("revino", intrerupe="atelier-retras", ok=-signal.SIGKILL)
        iesire = self.migrare("revino")
        arhiva = next((self.cognito / ".git/cognito-atelier").glob("*/atelier-retras"))
        self.assertIn(str(arhiva), iesire)
        self.assertIn(str(arhiva), (self.echipa / "Jurnal.md").read_text())
        self.assertEqual(git(arhiva, "rev-parse", "HEAD"), cap)
        for nume in ("modele.json", "Predare.md"):
            self.assertIn("# Editarea probei", (self.echipa / nume).read_text())
        self.assertEqual(comun.read_text(), initial + "\n# Editarea probei\n")
        self.assertIn("Instrucțiunile atelierului.", (arhiva / "Echipa/Coada/_comun.md").read_text())
        self.assertNotIn("# Editarea probei", (self.echipa / "dirijor.py").read_text())
        self.assertIn("# Editarea probei", (arhiva / "Echipa/dirijor.py").read_text())
        self.assertEqual((self.echipa / "Import/rezultat.md").read_text(), "Rezultat\n")
        self.assertTrue((self.echipa / "Import/dosar-gol").is_dir())

    def test_revino_refuza_atelierul_absent_sau_inlocuit(self):
        self.migrare("muta")
        mutat = self.atelier.with_name("Atelier-mut-at")
        (self.atelier / "Echipa/Jurnal.md").write_text("Rezultatul din atelier.\n")
        self.atelier.rename(mutat)
        inainte = self.instantaneu()
        cap = git(self.cognito, "rev-parse", "HEAD")
        self.assertIn("Atelierul lipsește", self.migrare("revino", "--proba", ok=1))
        self.assertIn("Atelierul lipsește", self.migrare("revino", ok=1))
        shutil.copytree(mutat, self.atelier, symlinks=True)
        self.assertIn("nu se află atelierul acestei tranzacții", self.migrare("revino", ok=1))
        self.assertEqual(self.instantaneu(), inainte)
        self.assertEqual(git(self.cognito, "rev-parse", "HEAD"), cap)
        self.atelier.rename(self.atelier.with_name("Atelier-copie"))
        mutat.rename(self.atelier)
        self.migrare("revino")
        self.assertIn("Rezultatul din atelier.", (self.echipa / "Jurnal.md").read_text())

    def test_reia_dupa_temporarele_marcajului_si_lansatoarelor(self):
        for nume in ("marcaj/MUTAT_IN_ATELIER.md", "marcaj/PAUZA", "lansator", "AGENTS.md"):
            with self.subTest(nume=nume):
                self.migrare("muta", intrerupe="replace:" + nume, ok=-signal.SIGKILL)
                self.migrare("muta")
                self.assertEqual({p.name for p in self.echipa.iterdir()}, {"MUTAT_IN_ATELIER.md", "PAUZA"})
                self.assertFalse(list(self.tmp.glob(".muta-*")))
                self.assertFalse(list(self.cognito.glob(".muta-*")))
                self.migrare("revino")


class ProbeUnelteMcp(unittest.TestCase):
    def test_336_lista_uneltelor_vine_din_mcp_cognito(self):
        """Sarcina 336: verificarea mutării ia uneltele din mcp_cognito.py, nu dintr-o listă fixă."""
        mutare = type("M", (), {"mediu": lambda self: dict(os.environ, PYTHONDONTWRITEBYTECODE="1")})()
        citire, actiuni = muta_atelier.Mutare.unelte_mcp(mutare, ECHIPA_SURSA)
        self.assertEqual(citire, {"stare", "sarcina", "jurnal", "jurnal_scrie"})
        self.assertLessEqual({"porneste_coada", "preia_octopus", "sarcina_noua", "roteste_jurnalul"}, actiuni)
        self.assertFalse(citire & actiuni)


if __name__ == "__main__":
    unittest.main()
