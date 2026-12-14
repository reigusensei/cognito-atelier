"""Probe izolate pentru mutarea întregului folder, inclusiv întreruperi SIGKILL."""
import json
import os
from pathlib import Path
import plistlib
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import unittest

if __package__:
    from . import muta_medicina as medicina
else:
    import muta_medicina as medicina

ECHIPA = Path(__file__).resolve().parent

PUEUE = r"""
import json
import os
from pathlib import Path
import sys

args = sys.argv[1:]
config = Path(args[args.index("-c") + 1])
dosar = Path(json.loads(next(l.split(": ", 1)[1] for l in config.read_text().splitlines()
                             if "pueue_directory:" in l)))
fisier = dosar / "state.json"
viu = dosar / "simulat"
if Path(sys.argv[0]).name == "pueued":
    viu.touch()
    sys.exit(0)
if not viu.exists():
    sys.exit("Connection refused")
poz = args.index("-c") + 2
cmd, *args = args[poz:]
date = json.loads(fisier.read_text())
if cmd == "status":
    print(json.dumps(date))
    sys.exit(0)
if cmd == "remove":
    for id_ in args:
        assert date["tasks"][id_]["status"] in ("Queued", "Stashed", "Locked")
        del date["tasks"][id_]
elif cmd == "shutdown":
    viu.unlink()
elif cmd == "start" or cmd == "pause":
    for grup in date["groups"].values():
        grup["status"] = "Running" if cmd == "start" else "Paused"
elif cmd == "group":
    assert args[0] == "add"
    date["groups"][args[1]] = {"status": "Paused", "parallel_tasks": 1}
elif cmd == "parallel":
    date["groups"][args[-1]]["parallel_tasks"] = int(args[0])
elif cmd == "add":
    id_ = max(map(int, date["tasks"]), default=0) + 1
    date["tasks"][str(id_)] = {"id": id_, "label": args[args.index("--label") + 1],
                              "group": args[args.index("--group") + 1],
                              "command": args[-1], "status": "Queued"}
    print(id_)
else:
    sys.exit("Comandă Pueue neașteptată: " + cmd)
tmp = fisier.with_suffix(".tmp")
tmp.write_text(json.dumps(date))
os.replace(tmp, fisier)
"""

LAUNCHCTL = r"""
import os
from pathlib import Path
import plistlib
import signal
import subprocess
import sys
import time

acasa = Path.home()
pid = acasa / "launchd.pid"
cmd, *args = sys.argv[1:]
with (acasa / "launchd.log").open("a") as log:
    log.write(cmd + "\n")
if cmd == "print":
    if not pid.exists():
        sys.exit("Could not find service")
elif cmd == "bootout":
    if pid.exists():
        os.kill(int(pid.read_text()), signal.SIGTERM)
        pid.unlink()
elif cmd == "bootstrap":
    date = plistlib.loads(Path(args[-1]).read_bytes())
    with (acasa / "launchd-serviciu.log").open("ab") as log:
        proc = subprocess.Popen(date["ProgramArguments"], stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                env=dict(os.environ, **date["EnvironmentVariables"]), start_new_session=True)
    pid.write_text(str(proc.pid))
else:
    sys.exit(2)
"""

AGENT = r"""
import json
print(json.dumps({"type": "item.completed", "item": {"type": "agent_message",
    "text": "Datele de probă se pot citi.\nPENTRU ANDREI: nimic nou\nREZULTAT: făcut"}}))
print(json.dumps({"type": "turn.completed"}))
"""

RULARE = r"""
import json
import os
import signal
import socket
import subprocess
import tempfile
import sys
from pathlib import Path
import muta_medicina as m

muta_real, scrie_real = m.muta, m.scrie
def muta(cale, tinta):
    muta_real(cale, tinta)
    if str(tinta) == os.environ.get("TINTE_SIGKILL"):
        os.kill(os.getpid(), signal.SIGKILL)

def scrie(cale, continut, mod=0o600):
    scrie_real(cale, continut, mod)
    if str(cale) == os.environ.get("TINTE_SIGKILL"):
        os.kill(os.getpid(), signal.SIGKILL)

def procese_simulate(echipa, cognito):
    stari = echipa / "Coada/stare"
    if m.lacat_liber(stari / "veghe-serviciu.lock"):
        return {}
    pid = json.loads((stari / "veghe.json").read_text())["pid"]
    return {pid: f"{sys.executable} {echipa / 'dirijor.py'} porneste --fara-planificare"}

try:
    ps = subprocess.run(["/bin/ps", "-p", str(os.getpid())], capture_output=True, check=True)
except (OSError, subprocess.SubprocessError):
    m.procese_servicii = procese_simulate
porneste_real = m.Lansare.porneste
def porneste_simulat(lansare):
    # Pornirea socketului rămâne acoperit de proba nativă pe Mac; aici daemonul este simulat.
    subprocess.run(["pueued", "-c", str(lansare.coada.config), "-d"], check=True)
    porneste_real(lansare)

with tempfile.TemporaryDirectory(dir=Path.home()) as tmp:
    try:
        with socket.socket(socket.AF_UNIX) as sonda:
            sonda.bind(str(Path(tmp) / "p.sock"))
    except PermissionError:
        m.Lansare.porneste = porneste_simulat
m.muta, m.scrie = muta, scrie
sys.exit(m.main())
"""


class ProbeMedicina(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="m339-", dir="/tmp")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.sursa = self.home / "Desktop" / "Medicina"
        self.tinta = self.home / "Medicina"
        self.bin = self.home / "bin"
        self.bin.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("COGNITO_", "GIT_"))}
        self.env.update(HOME=str(self.home), PATH=str(self.bin) + os.pathsep + os.environ["PATH"],
                        PYTHONDONTWRITEBYTECODE="1", COGNITO_FARA_ANUNT="1", COGNITO_FARA_PANOU="1",
                        COGNITO_CODEXBAR="", GIT_CONFIG_NOSYSTEM="1")
        self.addCleanup(self.opreste_servicii)
        self.echipa = self.sursa / "Atelier/Echipa"
        self.coada = self.echipa / "Coada"
        self.stari = self.coada / "stare"
        self.pueue = self.stari / "pueue"
        self.pueue.mkdir(parents=True)
        for nume in ("dirijor.py", "mcp_cognito.py", "punte_mcp.py", "estimari.py", "impartire.py", "predare.py",
                     "modele.json", "panou.html", "muta_medicina.py", "muta_atelier.py"):
            shutil.copyfile(ECHIPA / nume, self.echipa / nume)
        (self.sursa / "Atelier/ATELIER_COGNITO.md").touch()
        self.scrie("Atelier/.gitignore", "Echipa/Coada/stare/\nEchipa/Coada/log/\nEchipa/Stare.md\n*.lock\n")
        self.scrie("Cognito/Sistem/lexic.json", json.dumps({"exemplu": str(self.sursa)}))
        self.scrie("Cognito/.ignore", "Aplicatia/prototip/\n")
        self.scrie(".ignore", "Biblioteca/\nTexte/\nCognito/Materii/ignorat.md\n")
        (self.echipa / "Jurnal.md").write_text("# Jurnal de probă\n")
        (self.coada / "_comun.md").write_text("Lucrează doar pe dosarul de probă.\n")
        relativ = self.sursa.relative_to(self.home).as_posix()
        self.scrie("Cognito/AGENTS.md", f"{self.sursa}/Cognito\n~/{relativ}/Cognito\n"
                   f"$HOME/{relativ}/Cognito\n{relativ}/Cognito\nfile://{self.sursa}/Cognito\n"
                   f"{relativ}_copii\n/alt/{relativ}/Cognito\n")
        self.scrie("Cognito/Aplicatia/prototip/exclus.md", str(self.sursa))
        self.scrie("Cognito/Materii/ignorat.md", str(self.sursa))
        self.scrie("Cognito/Echipa/MUTAT_IN_ATELIER.md", str(self.echipa) + "\n")
        marcaj = self.sursa / medicina.MARCAJ_ATELIER
        marcaj.chmod(0o444)
        marcaj.parent.chmod(0o555)
        self.addCleanup(lambda: [(r / medicina.MARCAJ_ATELIER.parent).chmod(0o755)
                                 for r in (self.sursa, self.tinta) if r.is_dir()])
        antet = f"Dosar: {self.sursa / 'Cognito'}\nLucrător: codex\nEfort: high\nDoar citire: da\n"
        for nr in (1, 2):
            (self.coada / f"{nr}-proba.md").write_text(antet + f"\n# Proba {nr}\nConsultă dosarul de probă.\n")
        self.scrie("Atelier/Echipa/Coada/ciorne/3-proba.md", antet + "\n# Ciornă\n")
        self.scrie("Atelier/Echipa/Coada/stare/1/stare.json", '{"faza":"publicat"}')
        self.scrie("Atelier/Echipa/Coada/stare/1/rezultat.md", "Rezultat vechi de probă.\n")
        (self.stari / "panou-oprit").touch()
        self.config = self.stari / "pueue.yml"
        self.config.write_text("shared:\n" +
                               f"  pueue_directory: {json.dumps(str(self.pueue))}\n" +
                               f"  unix_socket_path: {json.dumps(str(self.stari / 'p.sock'))}\n")
        (self.pueue / "simulat").touch()
        self.job = shlex.join([sys.executable, str(self.echipa / "dirijor.py"),
                               "--dosar", str(self.sursa / "Cognito"), "_ruleaza", "2"])
        self.stare({"1": self.job_date(1, "Done"), "2": self.job_date(2, "Queued")})
        for comanda, cod in (("pueue", PUEUE), ("pueued", PUEUE), ("launchctl", LAUNCHCTL),
                             ("codex", AGENT), ("claude", AGENT)):
            cale = self.bin / comanda
            cale.write_text(f"#!{sys.executable}\n" + cod)
            cale.chmod(0o700)
        for depozit in ("Cognito", "Atelier", "Cognito/Aplicatia"):
            self.init_git(self.sursa / depozit)
        self.git(self.sursa / "Cognito", "worktree", "add", "-qb", "proba-copie",
                 self.sursa / "Cognito/.claude/worktrees/copie")
        self.git(self.sursa / "Cognito/Aplicatia", "worktree", "add", "-qb", "tyto-nou", self.sursa / "Tyto-nou")
        self.codex = self.home / ".codex/config.toml"
        self.codex.parent.mkdir()
        self.codex.write_text(f'root = "{self.sursa / "Cognito"}"\n')
        self.codex.chmod(0o600)
        self.claude = self.home / medicina.SUPORT / "Claude/claude_desktop_config.json"
        self.claude.parent.mkdir(parents=True)
        self.claude.write_text(json.dumps({"args": [str(medicina.punte(self.home, self.sursa) / "punte_mcp.py")]}))

    def scrie(self, rel, continut):
        cale = self.sursa / rel
        cale.parent.mkdir(parents=True, exist_ok=True)
        cale.write_text(continut)

    def job_date(self, id_, stare):
        if stare == "Done":
            stare = {"Done": {"result": "Success"}}
        return {"id": id_, "label": f"{id_}-proba", "command": self.job,
                "group": "lucru-codex", "status": stare, "path": str(self.sursa / "Cognito")}

    def stare(self, jobs):
        (self.pueue / "state.json").write_text(json.dumps({
            "tasks": jobs, "groups": {"lucru-codex": {"status": "Paused", "parallel_tasks": 1}}}))

    def git(self, dosar, *args):
        return self.executa("git", "-C", dosar, *args).stdout.strip()

    def init_git(self, dosar):
        self.git(dosar, "init", "-q", "-b", "main")
        self.git(dosar, "config", "user.email", "proba@cognito.invalid")
        self.git(dosar, "config", "user.name", "Probă")
        self.git(dosar, "add", ".")
        self.git(dosar, "commit", "-qm", "Copie sintetică")

    def executa(self, *args, env=None, ok=0):
        r = subprocess.run([str(x) for x in args], cwd=self.home, env=env or self.env,
                           capture_output=True, text=True, timeout=45)
        jurnale = [self.home / "launchd-serviciu.log"]
        jurnale.extend(r / medicina.STARE / "mutare-veghe.log" for r in (self.sursa, self.tinta))
        mesaj = r.stdout + r.stderr
        if r.returncode != ok:
            mesaj += "".join(p.read_text() for p in jurnale if p.exists())
        self.assertEqual(r.returncode, ok, mesaj)
        return r

    def cli(self, actiune, *args, ok=0, intrerupe=None):
        radacina = self.sursa if self.sursa.exists() else self.tinta
        echipa = radacina / "Atelier/Echipa"
        env = self.env.copy()
        env["PYTHONPATH"] = str(echipa)
        if intrerupe is not None:
            env["TINTE_SIGKILL"] = str(intrerupe)
        return self.executa(sys.executable, "-B", "-c", RULARE, actiune, "--destinatie", self.tinta, *args, env=env, ok=ok)

    def opreste_servicii(self):
        for r in (self.sursa, self.tinta):
            cale = r / medicina.STARE / "veghe.json"
            if cale.is_file():
                try:
                    os.kill(json.loads(cale.read_text())["pid"], signal.SIGTERM)
                except ProcessLookupError:
                    pass

    def agent_launchd(self):
        cai = self.home / medicina.PLIST
        cai.parent.mkdir(parents=True)
        cai.write_bytes(plistlib.dumps({"Label": medicina.AGENT,
                        "ProgramArguments": [sys.executable, "-B", str(self.echipa / "dirijor.py"),
                                             "porneste", "--fara-planificare"],
                        "EnvironmentVariables": {"COGNITO_ROOT": str(self.sursa / "Cognito")}}))

    def confirma_git(self, radacina):
        for rel in ("Cognito/.claude/worktrees/copie", "Tyto-nou"):
            self.assertEqual(self.git(radacina / rel, "rev-parse", "--show-toplevel"), str(radacina / rel))

    def joburi(self, radacina):
        return json.loads((radacina / medicina.STARE / "pueue/state.json").read_text())["tasks"]

    def test_inventar_mutare_revenire(self):
        self.agent_launchd()
        self.executa("launchctl", "bootstrap", "gui/proba", self.home / medicina.PLIST)
        inainte = self.codex.read_bytes(), self.claude.read_bytes()
        raport = json.loads(self.cli("muta", "--proba").stdout)
        fisiere = {f["cale"]: f for f in raport["fisiere"]}
        self.assertEqual(fisiere[str(self.sursa / "Cognito/AGENTS.md")]["total"], 5)
        self.assertNotIn(str(self.sursa / "Cognito/Materii/ignorat.md"), fisiere)
        self.assertNotIn(str(self.sursa / "Cognito/Aplicatia/prototip/exclus.md"), fisiere)
        self.assertEqual(raport["joburi_neincepute"], {"2": "2-proba"})
        self.assertFalse((self.sursa / medicina.CONTROL).exists())
        self.assertFalse(self.tinta.exists())
        self.assertEqual(set(self.joburi(self.sursa)), {"1", "2"})

        self.cli("muta")
        self.assertFalse(self.sursa.exists())
        self.confirma_git(self.tinta)
        self.assertEqual(set(self.joburi(self.tinta)), {"1"})
        self.assertIn(str(self.tinta), self.joburi(self.tinta)["1"]["path"])
        self.assertIn(str(self.tinta), self.codex.read_text())
        self.assertIn(str(medicina.punte(self.home, self.tinta)), self.claude.read_text())
        self.assertIn(str(self.sursa), (self.tinta / "Cognito/Sistem/lexic.json").read_text())
        self.assertIn(str(self.tinta), (self.tinta / medicina.MARCAJ_ATELIER).read_text())
        self.assertEqual((self.tinta / medicina.MARCAJ_ATELIER.parent).stat().st_mode & 0o777, 0o555)
        self.assertTrue((self.tinta / medicina.STARE / "1/rezultat.md").is_file())
        self.assertTrue((self.tinta / "Atelier/Echipa/Coada/ciorne/3-proba.md").is_file())
        self.claude.write_text('{"relucrat": true}')
        self.cli("revino")
        self.confirma_git(self.sursa)
        self.assertFalse(self.tinta.exists())
        self.assertEqual((self.codex.read_bytes(), self.claude.read_bytes()), inainte)
        self.assertEqual(len(list((self.sursa / medicina.CONTROL).glob("*/*.dupa-mutare"))), 1)
        self.assertIn(str(self.sursa), self.joburi(self.sursa)["1"]["path"])
        self.assertIn("bootout", (self.home / "launchd.log").read_text())

    def test_planifica_si_verifica_publicarea_pe_copie(self):
        self.cli("muta")
        echipa = self.tinta / "Atelier/Echipa"
        stari = self.tinta / medicina.STARE
        env = dict(self.env, COGNITO_ROOT=str(self.tinta / "Cognito"), PYTHONPATH=str(echipa))
        iesire = self.executa(sys.executable, "-B", "-c",
                              "import dirijor; d = dirijor.Dirijor(dirijor.COGNITO); d.sarcina('2'); "
                              "print(d.planifica(automat=False))", env=env)
        self.assertIn("['2']", iesire.stdout)
        joburi = self.joburi(self.tinta)
        numar, job = next((i, j) for i, j in joburi.items() if j["label"] == "2-proba")
        self.assertIn(str(echipa), job["command"])
        self.assertNotIn(str(self.sursa), job["command"])
        comanda = shlex.split(job["command"])
        self.assertEqual(comanda.pop(0), "exec")
        self.executa(*comanda, env=env)
        rezultat = stari / "2/rezultat.md"
        self.assertIn("Datele de probă se pot citi", rezultat.read_text())
        stare_pueue = stari / "pueue/state.json"
        data = json.loads(stare_pueue.read_text())
        data["tasks"][numar]["status"] = {"Done": {"result": "Success"}}
        stare_pueue.write_text(json.dumps(data))
        # Folosește datele generate de panoul real și serverul MCP real, cu transportul HTTP simulat.
        (stari / "panou.json").write_text(json.dumps({"adresa": "http://127.0.0.1:8747"}))
        cod = """
from io import BytesIO
import json
from pathlib import Path
from unittest.mock import patch
import dirijor
import muta_medicina as m

d = dirijor.Dirijor(dirijor.COGNITO)
d.stare()
class Client:
    def open(self, adresa, timeout):
        assert adresa == "http://127.0.0.1:8747/date"
        panou = dirijor.Panou(d, "proba", 8747)
        return BytesIO(json.dumps(panou.date()).encode())

with patch.object(m.urllib.request, "build_opener", return_value=Client()):
    m.verifica(m.Cai(Path.home(), dirijor.COGNITO.parent), "3", "1", "2")
"""
        r = self.executa(sys.executable, "-B", "-c", cod, env=env)
        self.assertIn("Rezultate publicate și lizibile: 1, 2", r.stdout)
        self.cli("revino")
        self.assertIn("Datele de probă se pot citi", (self.stari / "2/rezultat.md").read_text())
        self.assertIn(str(self.sursa), self.joburi(self.sursa)[numar]["command"])

    def test_proba_nativa_pueue_panou_si_publicare(self):
        pueue = shutil.which("pueue")
        pueued = shutil.which("pueued")
        if not (pueue and pueued):
            self.skipTest("Instalează Pueue pentru proba nativă.")
        try:
            with socket.socket(socket.AF_INET) as tcp, socket.socket(socket.AF_UNIX) as unix:
                tcp.bind(("127.0.0.1", 0))
                port = tcp.getsockname()[1]
                unix.bind(str(self.home / "proba.sock"))
        except OSError as e:
            self.skipTest(f"Proba nativă cere socketuri locale: {e}")

        for nume in ("pueue", "pueued"):
            (self.bin / nume).rename(self.bin / (nume + "-simulat"))
        self.pueue.rename(self.pueue.with_name("pueue-simulat"))
        self.pueue.mkdir()
        self.env.pop("COGNITO_FARA_PANOU")
        self.env["COGNITO_PANOU_PORT"] = str(port)

        def opreste_daemonul():
            radacina = self.sursa if self.sursa.is_dir() else self.tinta
            self.opreste_servicii()
            cale = radacina / medicina.STARE / "panou.json"
            if cale.is_file():
                try:
                    os.kill(json.loads(cale.read_text())["pid"], signal.SIGTERM)
                except ProcessLookupError:
                    pass
            subprocess.run([pueue, "-c", str(radacina / medicina.STARE / "pueue.yml"), "shutdown"],
                           env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)

        self.addCleanup(opreste_daemonul)
        self.executa(pueued, "-c", self.config, "-d")
        medicina.asteapta(lambda: subprocess.run([pueue, "-c", str(self.config), "status", "--json"],
                                                 env=self.env, capture_output=True).returncode == 0,
                          "Pueue nativ nu răspunde.")
        self.executa(pueue, "-c", self.config, "pause", "--all")
        self.executa(pueue, "-c", self.config, "add", "--stashed", "--label", "2-proba", "exec " + self.job)
        self.cli("muta", "--proba")
        self.cli("muta")
        stari = self.tinta / medicina.STARE
        medicina.asteapta(lambda: (stari / "panou.json").is_file(), "Panoul nativ nu a pornit.")
        self.cli("verifica", "--ciorna", "3", "--rezultat", "1")
        echipa = self.tinta / "Atelier/Echipa"
        env = dict(self.env, COGNITO_ROOT=str(self.tinta / "Cognito"))
        self.executa(sys.executable, "-B", echipa / "dirijor.py", "adauga", "2", env=env)
        def publicata():
            cale = stari / "2/stare.json"
            if cale.is_file() and json.loads(cale.read_text()).get("faza") == "publicat":
                pueue = medicina.Coada(self.tinta).stare()[0]
                return all(medicina.stare_job(j) == "Done" for j in pueue["tasks"].values())
            return False

        medicina.asteapta(publicata, "Agentul simulat nu a încheiat publicarea.", secunde=30)
        self.cli("verifica", "--ciorna", "3", "--rezultat", "1", "--publicata", "2")
        self.executa(sys.executable, "-B", echipa / "dirijor.py", "opreste", env=env)
        self.cli("revino")
        self.assertIn("Datele de probă se pot citi", (self.stari / "2/rezultat.md").read_text())

    def test_refuz_coada_activa_si_lucrare_pornita(self):
        (self.stari / "automat").touch()
        self.assertIn("Coada este pornită", self.cli("muta", ok=1).stderr)
        (self.stari / "automat").unlink()
        for faza in ("Running", "Paused"):
            self.stare({"2": self.job_date(2, {faza: {}})})
            self.assertIn("Lucrare pornită", self.cli("muta", ok=1).stderr)
        self.assertFalse((self.sursa / medicina.CONTROL).exists())

    def test_job_neinceput_cu_daemonul_oprit(self):
        (self.pueue / "simulat").unlink()
        self.assertIn("2-proba", self.cli("muta", "--proba").stdout)
        self.cli("muta")
        self.assertEqual(set(self.joburi(self.tinta)), {"1"})

    def test_sigkill_dupa_mutarea_dosarului_si_dupa_revenire(self):
        self.cli("muta", intrerupe=self.tinta, ok=-signal.SIGKILL)
        self.assertTrue(self.tinta.is_dir())
        self.cli("muta")
        self.confirma_git(self.tinta)
        self.cli("revino", intrerupe=self.sursa, ok=-signal.SIGKILL)
        self.assertTrue(self.sursa.is_dir())
        self.cli("revino")
        self.assertFalse(self.tinta.exists())
        self.confirma_git(self.sursa)

    def test_sigkill_la_rescrierea_marcajului_protejat(self):
        self.cli("muta", intrerupe=self.tinta / medicina.MARCAJ_ATELIER, ok=-signal.SIGKILL)
        self.cli("revino")
        self.assertIn(str(self.sursa), (self.sursa / medicina.MARCAJ_ATELIER).read_text())
        self.assertEqual((self.sursa / medicina.MARCAJ_ATELIER.parent).stat().st_mode & 0o777, 0o555)


if __name__ == "__main__":
    unittest.main()
