"""Mută Echipa într-un depozit separat. Jurnalul din Git permite reluarea sau revenirea."""

import argparse
import base64
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import time
from urllib.request import ProxyHandler, build_opener


COD_ECHIPA = ("Atelier.md", "dirijor.py", "mcp_cognito.py", "punte_mcp.py",
              "predare.py", "muta_atelier.py", "estimari.py", "impartire.py", "panou.html")
COD_SISTEM = tuple("Sistem/" + nume + ".py" for nume in (
    "apis", "import_copie", "import_json_copie", "importa", "pregateste", "registru", "tyto"))
MARCAJ = "MUTAT_IN_ATELIER.md"
PAUZA = "PAUZA"
STARE = Path("Coada/stare")
IGNORA_GIT = """Echipa/Coada/stare/
Echipa/Coada/log/
Echipa/Predari/
Echipa/Imagini/
*.lock
*.log
__pycache__/
.DS_Store
"""
PASI = (
    "Oprește serviciile inactive și pregătește copia cu codul îmbinat.",
    "Instalează codul de import și blochează Echipa veche.",
    "Comite marcajul și verifică atelierul cu coada oprită.",
    "Aplică intrările de pornire aprobate și deschide atelierul.",
)
PASI_REVENIRE = (
    "Oprește serviciile inactive și pregătește Echipa inițială cu rezultatele noi.",
    "Restaurează codul, configurările și arborele Git al Echipa veche.",
    "Retrage atelierul și pune la loc Echipa veche.",
)


def cere(conditie, mesaj):
    if not conditie:
        raise RuntimeError(mesaj)


def comanda(*args, env=None, ok=(0,), timeout=45, intrare=None):
    r = subprocess.run([str(x) for x in args], capture_output=True, env=env, timeout=timeout, input=intrare)
    if ok is not None and r.returncode not in ok:
        detaliu = (r.stderr or r.stdout).decode(errors="replace").strip()
        raise RuntimeError(f"{shlex.join(str(x) for x in args)} ({r.returncode}): {detaliu}")
    return r


def git(dosar, *args, **optiuni):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    for cheie in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
        env.pop(cheie, None)
    return comanda("git", "-C", dosar, *args, env=env, **optiuni)


def text_git(dosar, *args):
    return git(dosar, *args).stdout.decode().strip()


def fsync(dosar):
    with descriptor(dosar) as fd:
        os.fsync(fd)


@contextmanager
def descriptor(cale):
    fd = os.open(cale, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        yield fd
    finally:
        os.close(fd)


def muta(cale, tinta):
    cale.rename(tinta)
    fsync(tinta.parent)
    if cale.parent != tinta.parent:
        fsync(cale.parent)


def scrie(cale, date, mod=0o600):
    fd, tmp = tempfile.mkstemp(prefix=prefix_temporar(cale), dir=cale.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(date)
            os.fchmod(f.fileno(), mod)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, cale)
    finally:
        Path(tmp).unlink(missing_ok=True)
    fsync(cale.parent)


def prefix_temporar(cale):
    return ".muta-" + hashlib.sha256(os.fsencode(cale.name)).hexdigest()[:16] + "-"


def curata_temporare(dosar, tinte=(), date_vechi=(), privat=False):
    """În dosarele comune, recunoaște temporarele vechi după conținutul pregătit."""
    if not dosar.is_dir():
        return
    prefixe = tuple(prefix_temporar(t) for t in tinte)
    schimbat = False
    for cale in dosar.glob(".muta-*"):
        if not re.fullmatch(r"\.muta-(?:[0-9a-f]{16}-)?[a-z0-9_]{8}", cale.name):
            continue
        st = cale.lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid():
            continue
        if not privat and not cale.name.startswith(prefixe):
            if not re.fullmatch(r"\.muta-[a-z0-9_]{8}", cale.name):
                continue
            date_posibile = [d for d in date_vechi if len(d) >= st.st_size]
            date = cale.read_bytes() if date_posibile else None
            if date is None or not any(d.startswith(date) for d in date_posibile):
                continue
        cale.unlink()
        schimbat = True
    if schimbat:
        fsync(dosar)


def salveaza(cale, obiect):
    scrie(cale, json.dumps(obiect, ensure_ascii=False).encode() + b"\n")


def citeste(cale):
    return json.loads(cale.read_text(encoding="utf-8"))


def fisier(cale):
    if not cale.exists() and not cale.is_symlink():
        return None
    mod = cale.lstat().st_mode
    cere(stat.S_ISREG(mod), f"Se așteaptă un fișier obișnuit: {cale}")
    return [stat.S_IMODE(mod), base64.b64encode(cale.read_bytes()).decode()]


def continut(f):
    return base64.b64decode(f[1]) if f else None


def pregateste_schimbare(cale, inainte, dupa):
    cere(fisier(cale) in (inainte, dupa), f"{cale} s-a schimbat după pregătire.")


def aplica(cale, inainte, dupa, depozit):
    pregateste_schimbare(cale, inainte, dupa)
    if fisier(cale) == dupa:
        return
    if dupa is None:
        muta(cale, Path(tempfile.mkdtemp(dir=depozit)) / cale.name)
    else:
        scrie(cale, continut(dupa), dupa[0])
    cere(fisier(cale) == dupa, f"Verificarea scrierii a eșuat: {cale}")


def regenerabil(rel):
    return (any(p == "__pycache__" or p.startswith(".muta-") for p in rel.parts)
            or rel.suffix == ".lock" or rel.name in (".DS_Store", MARCAJ)
            or rel.parts[:3] == ("Coada", "stare", "pueue")
            or rel.parent == STARE and rel.name in (
                "pueue.yml", "p.sock", "pueue.log", "automat", "veghe.json",
                "panou.json", "panou.log", "panou-oprit", "servicii-oprite", "banda_date.json", "tablou.json"))


def copiaza(sursa, tinta, pentru_atelier=False):
    def ignora(dosar, nume):
        rel = Path(dosar).relative_to(sursa)
        return [n for n in nume if regenerabil(rel / n)]
    shutil.copytree(sursa, tinta, symlinks=True, ignore=ignora if pentru_atelier else None)


def suma(cale):
    h = hashlib.sha256()
    with cale.open("rb") as f:
        for portiune in iter(lambda: f.read(1024 * 1024), b""):
            h.update(portiune)
    return h.hexdigest()


def amprenta_date(cale, scriibila=False):
    if cale.is_symlink():
        return ["legătură", os.readlink(cale)]
    if not cale.exists():
        return None
    mod = cale.stat().st_mode
    permisiuni = stat.S_IMODE(mod) | (stat.S_IWUSR if scriibila else 0)
    if stat.S_ISDIR(mod):
        return [permisiuni, {p.name: amprenta_date(p, scriibila) for p in cale.iterdir()}]
    return [permisiuni, suma(cale)] if stat.S_ISREG(mod) else [mod]


def amprente(echipa, toate=False):
    """Intrările operaționale pentru revenire sau întreaga copie la instalare."""
    rezultat = {}
    for cale in echipa.rglob("*"):
        rel = cale.relative_to(echipa)
        operational = (rel.parts[0] in ("Coada", "Predari", "Imagini", "Jurnal_arhiva")
                       and rel != Path("Coada/_comun.md")
                       or rel in (Path("De_facut.md"), Path("Consum.tsv"))
                       or rel.parent == Path(".") and rel.name.startswith("Jurnal") and rel.suffix == ".md")
        if (toate or operational) and not regenerabil(rel):
            if cale.is_symlink():
                rezultat[str(rel)] = ["legătură", os.readlink(cale)]
            elif cale.is_file():
                rezultat[str(rel)] = [stat.S_IMODE(cale.stat().st_mode), suma(cale)]
    return rezultat


def lacat_liber(cale):
    try:
        with descriptor(cale) as fd:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return False
    except FileNotFoundError:
        pass
    return True


def asteapta(test, mesaj, secunde=10):
    termen = time.monotonic() + secunde
    while not test():
        cere(time.monotonic() < termen, mesaj)
        time.sleep(0.1)


def pid_viu(cale):
    try:
        pid = int(cale.read_text())
    except FileNotFoundError:
        return False
    cere(pid > 1, f"PID nevalid în {cale}")
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def veghe_inactiva(job, echipa, faza):
    if job.get("label") != "veghe":
        return False
    comanda_job = shlex.split(job.get("command", ""))
    return (len(comanda_job) >= 3 and comanda_job[-1] == "_veghe"
            and str(echipa / "dirijor.py") in comanda_job
            and (faza in ("Queued", "Stashed", "Locked") or isinstance(faza, dict) and "Paused" in faza))


def pueue_repaus(echipa, opreste):
    stari = echipa / STARE
    config, cale_socket = stari / "pueue.yml", stari / "p.sock"
    pid = stari / "pueue/pueue.pid"
    if not config.exists():
        cere(not pid_viu(pid) and not cale_socket.exists(), f"Pueue fără configurare în {stari}")
        return
    cere(not config.is_symlink(), f"Configurare Pueue prin legătură: {config}")
    linii = config.read_text().splitlines()
    for cheie, valoare in (("pueue_directory", stari / "pueue"), ("unix_socket_path", cale_socket)):
        gasite = [l.strip().partition(":")[2].strip() for l in linii
                  if l.strip().startswith(cheie + ":")]
        cere(gasite == [json.dumps(str(valoare))], f"Pueue nu este dedicat lui {echipa}: {config}")
    if not cale_socket.exists() and not pid_viu(pid):
        return
    args = ("pueue", "--color", "never", "-c", config)
    r = comanda(*args, "status", "--json", ok=None)
    if r.returncode:
        mesaj = (r.stdout + r.stderr).decode(errors="replace").lower()
        cere(not pid_viu(pid) and ("connection refused" in mesaj or "no such file" in mesaj),
             f"Nu pot confirma starea lui Pueue în {stari}: {mesaj.strip()}")
        if opreste:
            asteapta(lambda: curata_socket_inactiv(cale_socket),
                     f"Socketul Pueue încă răspunde: {cale_socket}")
        return
    status = json.loads(r.stdout)
    for job in status["tasks"].values():
        faza = job["status"]
        cere(isinstance(faza, dict) and "Done" in faza
             or veghe_inactiva(job, echipa, faza),
             f"Pueue are o lucrare în {faza} la {echipa}: {job.get('label', '?')}")
    if opreste:
        comanda(*args, "shutdown")
        asteapta(lambda: not pid_viu(pid) and curata_socket_inactiv(cale_socket),
                 f"Pueue nu s-a oprit în 10 s: {cale_socket}")


def curata_socket_inactiv(cale):
    try:
        initial = cale.lstat()
    except FileNotFoundError:
        return True
    cere(stat.S_ISSOCK(initial.st_mode) and initial.st_uid == os.getuid(), f"Socket neașteptat: {cale}")
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        try:
            s.connect(str(cale))
        except FileNotFoundError:
            return True
        except ConnectionRefusedError:
            try:
                actual = cale.lstat()
                if (initial.st_dev, initial.st_ino) != (actual.st_dev, actual.st_ino):
                    return False
                cale.unlink()
            except FileNotFoundError:
                pass
            return True
        except socket.timeout:
            return False
    return False


def procese_servicii(echipa, cognito):
    """Include callbackul și panoul lui detașat, inclusiv înainte de scrierea lui panou.json."""
    script = echipa / "dirijor.py"
    pueue = echipa / STARE / "pueue.yml"
    final_panou = (f" {script} --dosar {cognito} _panou", f" {script} _panou")
    r = comanda("/bin/ps", "-axww", "-o", "pid=,uid=,stat=,command=", timeout=3)
    procese = {}
    for linie in r.stdout.decode(errors="replace").splitlines():
        campuri = linie.split(maxsplit=3)
        if len(campuri) != 4:
            continue
        pid, uid, stare, argv = campuri
        if uid != str(os.getuid()) or stare.startswith("Z"):
            continue
        if str(script) in argv or str(pueue) in argv:
            executabil = Path(argv.split(maxsplit=1)[0]).name.lower()
            procese[int(pid)] = ("panou" if executabil.startswith("python") and argv.endswith(final_panou)
                                 else argv)
    return procese


def opreste_servicii(echipa, cognito, punte):
    stari = echipa / STARE
    info = stari / "panou.json"
    if not any((stari / n).exists() for n in ("pueue.yml", "panou.lock", "panou.log", "panou.json")):
        # Fără urme ale serviciilor locale, puntea implicită poate aparține altui Cognito.
        return
    if stari.is_dir():
        (stari / "servicii-oprite").touch()
    # Daemonul nu mai poate genera callbackuri noi. Un callback deja pornit poate avea încă un panou de lansat.
    pueue_repaus(echipa, opreste=True)
    semnalate = set()
    termen = time.monotonic() + 15
    liber = False
    while True:
        procese = procese_servicii(echipa, cognito)
        for pid, proces in procese.items():
            if proces == "panou" and pid not in semnalate:
                try:
                    os.kill(pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                semnalate.add(pid)
        lacat = stari / "panou.lock"
        acum_liber = not procese and lacat_liber(lacat)
        if liber and acum_liber:
            break
        # Un callback poate ieși chiar când copilul detașat intră în lista de procese.
        liber = acum_liber
        cere(time.monotonic() < termen, f"Serviciile nu s-au oprit în 15 s în {echipa}: {procese or lacat}")
        time.sleep(0.1)
    info.unlink(missing_ok=True)
    if punte is not None:
        asteapta(lambda: curata_socket_inactiv(punte), f"Puntea MCP încă răspunde după 10 s: {punte}")


def repaus(echipa):
    stari = echipa / STARE
    cere(not (stari / "automat").exists(), f"Coada este pornită în {echipa}. Oprește-o întâi.")
    cere(not (stari / "banda_date.json").exists(), f"Banda de date cere verificare în {echipa}.")
    for cale in stari.rglob("*.lock"):
        if cale == stari / "coada.lock":
            asteapta(lambda: lacat_liber(cale), f"Lacătul cozii a rămas ocupat după 5 s: {cale}", secunde=5)
        elif cale != stari / "panou.lock":
            cere(lacat_liber(cale), f"Lacăt ocupat: {cale}")
    for cale in stari.glob("*/stare.json"):
        cere(citeste(cale).get("faza") not in ("in_lucru", "produs"),
             f"Lucrarea {cale.parent.name} cere încheiere sau recuperare în {echipa}.")
    pueue_repaus(echipa, opreste=False)


def lista_git(radacina, *args):
    return set(filter(None, git(radacina, *args, "-z").stdout.decode().split("\0")))


def verifica_index(radacina, permite):
    puse = lista_git(radacina, "diff", "--cached", "--no-renames", "--name-only")
    cere(not git(radacina, "ls-files", "-u").stdout, "Indexul Git are conflicte.")
    straine = sorted(p for p in puse if not permite(p))
    if straine:
        salveaza_indexul = shlex.join(["git", "-C", str(radacina), "stash", "push", "--staged", "--", *straine])
        raise RuntimeError("Indexul Git conține schimbări din afara mutării. "
                           f"Pune-le deoparte cu {salveaza_indexul}")


def comite(radacina, mesaj, permite):
    verifica_index(radacina, permite)
    if git(radacina, "diff", "--cached", "--quiet", ok=(0, 1)).returncode:
        git(radacina, "commit", "-m", mesaj)
    verifica_index(radacina, lambda _: False)


class Mutare:
    def __init__(self, a):
        self.a = a
        self.cognito = a.cognito.expanduser().resolve()
        self.veche = self.cognito / "Echipa"
        self.atelier = (a.atelier or self.cognito.parent / "Atelier").expanduser().resolve()
        self.echipa = self.atelier / "Echipa"
        self.sursa = Path(__file__).resolve().parent.parent
        self.git = Path(text_git(self.cognito, "rev-parse", "--absolute-git-dir"))
        cere(Path(text_git(self.cognito, "rev-parse", "--show-toplevel")) == self.cognito
             and self.git == self.cognito / ".git", "Cognito trebuie să fie rădăcina unui depozit Git propriu.")
        cere(self.cognito != self.sursa
             and not self.atelier.is_relative_to(self.cognito)
             and not self.cognito.is_relative_to(self.atelier)
             and (not self.atelier.is_relative_to(self.sursa) or
                  (a.actiune == "revino" and self.sursa == self.atelier)),
             "Cognito, atelierul și sursa trebuie să fie separate, cu excepția revenirii din atelier.")
        cere(self.git.stat().st_dev == self.atelier.parent.stat().st_dev,
             "Pentru mutări atomice, atelierul și Cognito trebuie să fie pe același volum.")
        cere(len(os.fsencode(self.echipa / STARE / "p.sock")) < (104 if sys.platform == "darwin" else 108),
             "Calea socketului Pueue din atelier este prea lungă.")
        self.control = self.git / "cognito-atelier"
        self.curent = self.control / "curent.json"

    def incarca(self):
        if not self.curent.exists():
            return False
        self.depozit = self.control / citeste(self.curent)
        self.stare = citeste(self.depozit / "stare.json")
        self.faza = self.stare["faza"]
        if self.faza != "revenit" or self.a.actiune == "revino":
            cere(self.stare["atelier"] == str(self.atelier),
                 f"Tranzacția existentă folosește {self.stare['atelier']}, folosește aceeași cale.")
        return True

    def trece(self, faza):
        self.stare["faza"] = faza
        salveaza(self.depozit / "stare.json", self.stare)
        self.faza = faza

    def mediu(self, atelier=True):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        for cheie in ("COGNITO_ROOT", "COGNITO_ECHIPA", "COGNITO_PUNTE"):
            env.pop(cheie, None)
        if atelier:
            env["COGNITO_ROOT"] = str(self.cognito)
        cheie = "punte" if atelier else "punte_veche"
        if self.stare.get(cheie):
            env["COGNITO_PUNTE"] = self.stare[cheie]
        return env

    def dosar_punte(self, echipa):
        if echipa == self.echipa:
            sufix = hashlib.sha256(os.fsencode(self.cognito)).hexdigest()[:16]
            return Path(self.stare.get("punte") or Path.home() / f".cognito-{sufix}")
        return Path(self.stare.get("punte_veche") or Path.home() / ".cognito")

    def opreste_servicii(self, echipa):
        opreste_servicii(echipa, self.cognito, self.dosar_punte(echipa) / "mcp.sock")

    def cli(self, echipa, script, *args, **optiuni):
        return comanda(sys.executable, "-B", echipa / script, "--dosar", self.cognito, *args,
                       env=self.mediu(echipa == self.echipa), **optiuni)

    def plan(self):
        cere(self.a.plan is not None, "Indică --plan cu înlocuirile aprobate pentru lansatoare și instrucțiuni.")
        document = self.a.plan.expanduser().resolve()
        mutari = {}
        for intrare in citeste(document)["fisiere"]:
            cale = Path(intrare["cale"]).expanduser()
            cere(cale.is_absolute() and cale == cale.resolve() and cale not in mutari,
                 f"Cale necanonică sau repetată în plan: {cale}")
            cere(not any(cale.is_relative_to(p) for p in (
                self.atelier, self.git, self.sursa, self.cognito / "Sistem",
                self.cognito / "Harta", self.cognito / "Materii")),
                 f"Planul nu poate înlocui {cale}.")
            cere(not cale.is_relative_to(self.veche) or cale.relative_to(self.veche).parts[0] in ("Coada",),
                 f"Planul poate adapta doar Coada din Echipa: {cale}")
            vechi = fisier(cale)
            cere(vechi is not None and suma(cale) == intrare["sha256"],
                 f"Versiunea actuală a lui {cale} diferă de planul aprobat.")
            nou = fisier((document.parent / intrare["nou"]).resolve())
            cere(nou is not None, f"Lipsește înlocuirea pentru {cale}.")
            mutari[cale] = [vechi, [vechi[0], nou[1]]]
        return mutari

    def incepe(self):
        cere(self.veche.is_dir() and not self.veche.is_symlink() and not (self.veche / MARCAJ).exists(),
             "Echipa inițială lipsește ori are deja marcaj de mutare.")
        cere(not self.atelier.exists(), f"Destinația există deja: {self.atelier}")
        verifica_index(self.cognito, lambda _: False)
        repaus(self.veche)
        plan = self.plan() if self.a.plan or not self.a.proba else {}
        varf = text_git(self.sursa, "rev-parse", "--verify", "--end-of-options", f"{self.a.ref}^{{commit}}")
        baza = text_git(self.sursa, "rev-parse", "--verify", "3a0ba12^{commit}")
        punti = {}
        for cheie in ("punte", "punte_veche"):
            optiune = getattr(self.a, cheie)
            if optiune:
                cale = optiune.expanduser().resolve()
                cere(not cale.is_relative_to(self.veche) and not cale.is_relative_to(self.echipa)
                     and len(os.fsencode(cale / "mcp.sock")) < (104 if sys.platform == "darwin" else 108),
                     f"Cale nevalidă pentru punte: {cale}")
                punti[cheie] = str(cale)
        cere(not punti.get("punte") or punti.get("punte") != punti.get("punte_veche"),
             "Punțile veche și nouă trebuie să aibă căi diferite.")
        if self.a.proba:
            print(f"{self.veche} → {self.echipa}. Cod din {varf[:12]}.")
            if not self.a.plan:
                print("Pentru execuție, indică și planul aprobat cu --plan.")
            for rand in (*PASI, *(f"Adaptează {cale}." for cale in plan)):
                print(rand)
            return
        self.control.mkdir(mode=0o700, exist_ok=True)
        curata_temporare(self.control, privat=True)
        self.depozit = Path(tempfile.mkdtemp(dir=self.control))
        lacat_panou = self.veche / STARE / "panou.lock"
        self.stare = dict(atelier=str(self.atelier), varf=varf, baza=baza,
                          panou_vechi=lacat_panou.exists() and not lacat_liber(lacat_panou),
                          original=text_git(self.cognito, "rev-parse", "HEAD"),
                          plan={str(p): v for p, v in plan.items()}, **punti)
        self.trece("inceput")
        salveaza(self.curent, self.depozit.name)

    def cod_git(self, ref, cale):
        r = git(self.sursa, "show", f"{ref}:{cale}", ok=(0, 128))
        if r.returncode:
            cere("does not exist" in r.stderr.decode() or "exists on disk" in r.stderr.decode(),
                 r.stderr.decode())
            return None
        return r.stdout

    def cod_cognito(self, cale):
        if not git(self.cognito, "ls-files", "--", cale).stdout:
            return None
        return git(self.cognito, "show", f"HEAD:{cale}").stdout

    def integreaza(self, cale, nume):
        """Aplică delta ramurii peste versiunea locală, cu refuz la conflict."""
        vechi = fisier(cale)
        baza = self.cod_git(self.stare["baza"], nume)
        tinta = self.cod_git(self.stare["varf"], nume)
        actual = continut(vechi)
        cere(tinta is not None, f"Lipsește {nume} din ramura atelier.")
        if actual == baza or actual == tinta:
            nou = tinta
        elif tinta == baza:
            return vechi, vechi
        else:
            cere(baza is not None and actual is not None, f"Conflict de existență în {cale}")
            with tempfile.TemporaryDirectory(dir=self.depozit) as tmp:
                parti = [Path(tmp) / s for s in ("local", "baza", "atelier")]
                for f, date in zip(parti, (actual, baza, tinta)):
                    f.write_bytes(date)
                r = git(self.sursa, "merge-file", "-p", *parti, ok=(0, 1))
            cere(r.returncode == 0, f"Conflict de conținut în {cale}")
            nou = r.stdout
        return vechi, [vechi[0] if vechi else 0o644, base64.b64encode(nou).decode()]

    def retrage(self, cale):
        if cale.exists() or cale.is_symlink():
            tinta = Path(tempfile.mkdtemp(dir=self.depozit)) / cale.name
            muta(cale, tinta)
            return tinta

    def curata_scrieri(self):
        for dosar in (self.control, self.depozit, self.depozit / "marcaj"):
            curata_temporare(dosar, privat=True)
        perechi = {Path(p): v for p, v in self.stare["plan"].items()
                   if not Path(p).is_relative_to(self.veche)}
        cod = self.depozit / "cod.json"
        if cod.exists():
            perechi.update({self.cognito / p: v for p, v in citeste(cod).items()})
        for dosar in {p.parent for p in perechi}:
            tinte = [p for p in perechi if p.parent == dosar]
            curata_temporare(dosar, tinte, [continut(f) for p in tinte for f in perechi[p] if f])

    def pregateste(self):
        self.opreste_servicii(self.veche)
        etapa = self.depozit / "atelier-in-pregatire"
        self.retrage(etapa)
        etapa.mkdir(mode=0o700)
        original = amprente(self.veche, toate=True)
        copiaza(self.veche, etapa / "Echipa", pentru_atelier=True)
        cere(original == amprente(etapa / "Echipa", toate=True),
             "Echipa s-a schimbat în timpul copierii.")
        salveaza(self.depozit / "echipa-initiala.json", original)
        for cale in sorted((etapa / "Echipa").rglob("*")) + [etapa / "Echipa"]:
            if not cale.is_symlink():
                cale.chmod(stat.S_IMODE(cale.stat().st_mode) | stat.S_IWUSR)
        arbore = lista_git(self.sursa, "ls-tree", "-r", "--name-only", self.stare["varf"], "Echipa")
        din_ramura = {"Echipa/" + n for n in COD_ECHIPA if n not in ("estimari.py", "impartire.py")}
        din_ramura.update(arbore & {"Echipa/estimari.py", "Echipa/impartire.py"})
        probe = {n for n in arbore if Path(n).parent == Path("Echipa")
                 and Path(n).name.startswith("test_") and n.endswith(".py")}
        probe.update(arbore & {"Echipa/proba_limita_claude.jsonl"})
        for nume in sorted(din_ramura | probe):
            cale = etapa / nume
            if nume in probe and not cale.exists() and not cale.is_symlink():
                inainte = None
                dupa = [0o644, base64.b64encode(self.cod_git(self.stare["varf"], nume)).decode()]
            else:
                inainte, dupa = self.integreaza(cale, nume)
            aplica(cale, inainte, dupa, self.depozit)
        cod = {n: self.integreaza(self.cognito / n, n) for n in COD_SISTEM}
        murdare = lista_git(self.cognito, "diff", "--name-only")
        for nume, (vechi, nou) in cod.items():
            if vechi != nou:
                cere(nume not in murdare and continut(vechi) == self.cod_cognito(nume),
                     f"Salvează separat editările locale din {nume} înaintea mutării.")
        salveaza(self.depozit / "cod.json", cod)
        for nume, (inainte, dupa) in self.stare["plan"].items():
            cale = Path(nume)
            if cale.is_relative_to(self.veche):
                tinta = etapa / "Echipa" / cale.relative_to(self.veche)
                aplica(tinta, [inainte[0] | stat.S_IWUSR, inainte[1]],
                       [dupa[0] | stat.S_IWUSR, dupa[1]], self.depozit)
        scrie(etapa / "ATELIER_COGNITO.md", (str(self.cognito) + "\n").encode())
        scrie(etapa / ".gitignore", IGNORA_GIT.encode(), 0o644)
        pauza_initiala = (etapa / "Echipa" / PAUZA).exists()
        if not pauza_initiala:
            scrie(etapa / "Echipa" / PAUZA, b"Mutare in curs.\n")
        git(etapa, "init", "-b", "main")
        for cheie in ("user.name", "user.email"):
            r = git(self.cognito, "config", cheie, ok=(0, 1))
            if r.returncode == 0:
                git(etapa, "config", cheie, r.stdout.decode().strip())
        # Pauza temporară nu intră în commitul de inițializare.
        exclude = [] if pauza_initiala else [":(exclude)Echipa/PAUZA"]
        git(etapa, "add", "-A", "--", ".", *exclude)
        comite(etapa, "Inițializează atelierul Cognito", lambda _: True)
        cere((etapa / "Echipa" / "dirijor.py").is_file() and (etapa / "Echipa" / PAUZA).is_file(),
             "Atelierul nu este pregătit.")
        # După instalare poate apărea un raport chiar dacă verificarea serviciilor eșuează.
        salveaza(self.depozit / "amprente.json", amprente(etapa / "Echipa"))
        self.stare["inode_atelier"] = etapa.stat().st_ino
        self.trece("pregatit")

    def salveaza_editarea(self, cale, actual, index=False):
        dosar = self.depozit / "editari-revenire"
        dosar.mkdir(mode=0o700, exist_ok=True)
        fsync(self.depozit)
        amprenta = hashlib.sha256(json.dumps([str(cale), actual, index]).encode()).hexdigest()
        nume = f"index-{cale.name}" if index else cale.name
        tinta = dosar / f"{amprenta[:20]}-{nume}"
        if actual is None:
            tinta = tinta.with_name(tinta.name + ".sters")
            scrie(tinta, f"Fișierul a fost șters: {cale}\n".encode())
        else:
            scrie(tinta, continut(actual), actual[0])
        print(f"Editarea din {cale} a fost păstrată în {tinta}", flush=True)

    def restaureaza(self, cale, vechi, nou):
        actual = fisier(cale)
        if actual not in (vechi, nou):
            self.salveaza_editarea(cale, actual)
        aplica(cale, actual, vechi, self.depozit)

    def schimba_cod(self, inapoi=False):
        if not (self.depozit / "cod.json").exists():
            return
        perechi = citeste(self.depozit / "cod.json")
        pentru_git = set(perechi) if inapoi else {n for n, (v, t) in perechi.items() if v != t}
        verifica_index(self.cognito, pentru_git.__contains__)
        for nume, (vechi, nou) in perechi.items():
            if nume not in pentru_git:
                continue
            cale = self.cognito / nume
            if inapoi:
                self.restaureaza(cale, vechi, nou)
            else:
                aplica(cale, vechi, nou, self.depozit)
        if pentru_git:
            if inapoi:
                # Compară cu indexul: după SIGKILL restaurarea poate fi deja pregătită.
                diferite = lista_git(self.cognito, "diff", "--cached", "--no-renames", "--name-only",
                                     self.stare["original"])
                de_restaurat = diferite.intersection(pentru_git)
                if de_restaurat:
                    git(self.cognito, "restore", "--source", self.stare["original"],
                        "--staged", "--", *sorted(de_restaurat))
            else:
                git(self.cognito, "add", "-A", "--", *sorted(pentru_git))
            comite(self.cognito, "Restaurează codul de dinaintea atelierului" if inapoi
                   else "Instalează codul de import al atelierului", lambda n: n in pentru_git)

    def pregateste_index_revenire(self):
        cod = lambda n: n in COD_SISTEM
        plan = lambda n: str(self.cognito / n) in self.stare["plan"]
        permite = {
            "pregatit": cod,
            "cod-instalat": lambda n: n.startswith("Echipa/"),
            "instalat": lambda n: cod(n) or plan(n),
            "mutat": lambda n: cod(n) or plan(n),
        }.get(self.faza, lambda _: False)
        verifica_index(self.cognito, permite)
        puse = lista_git(self.cognito, "diff", "--cached", "--no-renames", "--name-only")
        for nume in sorted(puse):
            if self.faza in ("instalat", "mutat"):
                r = git(self.cognito, "ls-files", "--stage", "-z", "--", nume).stdout
                intrare = None
                if r:
                    mod, blob, _ = r.split(b"\t", 1)[0].decode().split()
                    date = git(self.cognito, "cat-file", "blob", blob).stdout
                    intrare = [stat.S_IMODE(int(mod, 8)) or 0o644, base64.b64encode(date).decode()]
                self.salveaza_editarea(self.cognito / nume, intrare, index=True)
        if puse:
            git(self.cognito, "restore", "--staged", "--", *sorted(puse))

    def blocare(self):
        veche_salvata = self.depozit / "Echipa-initiala"
        if not veche_salvata.exists():
            repaus(self.veche)
            self.opreste_servicii(self.veche)
            cere(amprente(self.veche, toate=True) == citeste(self.depozit / "echipa-initiala.json"),
                 "Echipa veche a fost editată după copiere. Revino și repetă mutarea.")
            muta(self.veche, veche_salvata)
        stub = self.depozit / "marcaj"
        marcaj = (str(self.echipa) + "\n\nEchipa activă este în atelier.\n").encode()
        pauza = b"Echipa mutata in atelier.\n"
        if not self.veche.exists():
            stub.mkdir(exist_ok=True)
            stub.chmod(0o700)
            scrie(stub / MARCAJ, marcaj, 0o444)
            scrie(stub / PAUZA, pauza, 0o444)
            muta(stub, self.veche)
        if (self.veche / MARCAJ).read_bytes() == marcaj and os.access(self.veche, os.W_OK):
            curata_temporare(self.veche, (self.veche / MARCAJ, self.veche / PAUZA), (marcaj, pauza))
        cere((self.veche / MARCAJ).read_bytes() == marcaj
             and {p.name for p in self.veche.iterdir()} == {MARCAJ, PAUZA}, "Echipa veche are conținut neașteptat.")
        self.veche.chmod(0o555)
        cere(all(not os.access(p, os.W_OK) for p in
                 (self.veche, self.veche / MARCAJ, self.veche / PAUZA)), "Echipa veche nu este blocată.")
        permite = lambda n: n.startswith("Echipa/")
        verifica_index(self.cognito, permite)
        git(self.cognito, "rm", "--cached", "-f", "--ignore-unmatch", "--", "Echipa/PAUZA")
        git(self.cognito, "add", "-A", "--", "Echipa", ":(exclude)Echipa/PAUZA")
        comite(self.cognito, "Mută Echipa în atelier și păstrează marcajul", permite)
        cere(text_git(self.cognito, "ls-tree", "-r", "--name-only", "HEAD", "Echipa") == f"Echipa/{MARCAJ}",
             "Git nu păstrează doar marcajul.")
        if not self.atelier.exists():
            muta(self.depozit / "atelier-in-pregatire", self.atelier)
        cere((self.atelier / "ATELIER_COGNITO.md").read_text().strip() == str(self.cognito),
             "Atelierul nu corespunde destinației.")
        self.trece("instalat")

    def verifica_atelier(self):
        cere(os.access(self.echipa, os.W_OK), "Echipa din atelier nu se poate scrie.")
        sistem = self.cognito / "Sistem"
        baza = sistem / "cognito.db"
        if baza.is_file():
            with tempfile.TemporaryDirectory() as tmp:
                copie = Path(tmp) / "Sistem"
                copie.mkdir()
                comanda(sys.executable, "-B", sistem / "import_copie.py", "copiaza", baza,
                        copie / baza.name, timeout=90)
                comanda(sys.executable, "-B", sistem / "registru.py", "--dosar", copie.parent,
                        "verifica", timeout=90)
        self.cli(self.echipa, "dirijor.py", "stare")
        self.cli(self.echipa, "predare.py", "lista")
        raspuns = self.verifica_mcp(self.echipa / "mcp_cognito.py",
                                     "--dosar", self.cognito, "--doar-citire", doar_citire=True)
        citire, actiuni = self.unelte_mcp(self.echipa)
        oferite = {u["name"] for u in raspuns["tools"]}
        cere(citire and actiuni and oferite == citire and not oferite & actiuni,
             f"MCP nu este doar pentru citire (oferă {', '.join(sorted(oferite))}; "
             f"așteptat {', '.join(sorted(citire))}).")
        self.panou(self.echipa)

    def unelte_mcp(self, echipa):
        """Sarcina 336: uneltele legăturii doar pentru citire și cele de acțiune, luate chiar din mcp_cognito.py
        al echipei (nu dintr-o listă fixă, care rămâne în urmă când apare o unealtă nouă, ca jurnal_scrie)."""
        cod = ("import json, sys; sys.path.insert(0, sys.argv[1]); import mcp_cognito as m; "
               "print(json.dumps([[u['name'] for u in m.UNELTE_CITIRE], [u['name'] for u in m.UNELTE]]))")
        r = comanda(sys.executable, "-B", "-c", cod, echipa, env=self.mediu(), timeout=20)
        citire, toate = json.loads(r.stdout.decode().strip().splitlines()[-1])
        return set(citire), set(toate) - set(citire)

    def verifica_mcp(self, script, *args, doar_citire=False):
        cereri = [{"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                   "params": {"name": "jurnal", "arguments": {"n": 1}}}]
        if doar_citire:
            cereri.append({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        intrare = "".join(json.dumps(c) + "\n" for c in cereri).encode()
        r = comanda(sys.executable, "-B", script, *args, intrare=intrare, env=self.mediu(), timeout=20)
        raspuns = {mesaj["id"]: mesaj for mesaj in map(json.loads, r.stdout.splitlines())}
        rezultat = raspuns[1].get("result", {})
        cere(rezultat.get("content") and not rezultat.get("isError"), f"MCP nu poate citi jurnalul prin {script}.")
        return raspuns[2]["result"] if doar_citire else rezultat

    def panou(self, echipa):
        self.cli(echipa, "dirijor.py", "panou")
        stari = echipa / STARE
        opener = build_opener(ProxyHandler({}))

        def raspunde():
            try:
                info = citeste(stari / "panou.json")
                if lacat_liber(stari / "panou.lock"):
                    return False
                adresa = info["adresa"]
                cere(adresa.startswith("http://127.0.0.1:"), "Panoul trebuie să fie local.")
                with opener.open(adresa, timeout=1) as r:
                    return r.status == 200 and b"Cognito" in r.read()
            except OSError:
                return False
        asteapta(raspunde, f"Panoul nu răspunde în {echipa}.")
        if echipa == self.echipa:
            self.verifica_mcp(self.dosar_punte(echipa) / "punte_mcp.py")

    def configurari(self, inapoi):
        perechi = [(Path(p), *v) for p, v in self.stare["plan"].items() if not Path(p).is_relative_to(self.veche)]
        if not inapoi:
            for p, vechi, nou in perechi:
                pregateste_schimbare(p, vechi, nou)
        for p, vechi, nou in perechi:
            if inapoi:
                self.restaureaza(p, vechi, nou)
            else:
                aplica(p, vechi, nou, self.depozit)

    def inainte(self):
        if not self.incarca() or self.faza == "revenit":
            self.incepe()
            if self.a.proba:
                return
        if self.faza.startswith("revenire"):
            raise RuntimeError("Revenirea este în curs. Termin-o cu revino.")
        if self.faza in ("instalat", "mutat"):
            cere(self.este_atelier(self.atelier), f"Atelierul tranzacției trebuie să fie la {self.atelier}.")
        activa = self.echipa if self.atelier.exists() else self.veche
        repaus(activa)
        if self.a.proba:
            print(f"Faza curentă: {self.faza}. " + ("Atelierul este deja mutat." if self.faza == "mutat"
                  else "\n".join(PASI)))
            return
        self.curata_scrieri()
        if self.faza == "inceput":
            self.pregateste()
        if self.faza == "pregatit":
            self.schimba_cod()
            self.trece("cod-instalat")
        if self.faza == "cod-instalat":
            self.blocare()
        if self.faza == "instalat":
            self.verifica_atelier()
            self.configurari(inapoi=False)
            # `stare` înscrie citiri de cote în timpul verificării. Raportul și
            # celelalte fișiere păstrează baza de la instalare.
            cale_amprente = self.depozit / "amprente.json"
            baza = citeste(cale_amprente) if cale_amprente.exists() else amprente(self.depozit / "Echipa-initiala")
            for nume in ("agenti.json", "cote.jsonl", "liberi.json"):
                cale = self.echipa / STARE / nume
                if cale.is_file() and not cale.is_symlink():
                    baza[str(STARE / nume)] = [stat.S_IMODE(cale.stat().st_mode), suma(cale)]
            salveaza(cale_amprente, baza)
            if not (self.depozit / "Echipa-initiala" / PAUZA).exists():
                self.retrage(self.echipa / PAUZA)
            self.trece("mutat")
        if self.a.porneste:
            self.cli(self.echipa, "dirijor.py", "porneste")
            cere((self.echipa / STARE / "automat").is_file(), "Atelierul nu a pornit automat.")
        print(f"Atelierul este activ la {self.echipa}.")

    def atelier_retras(self):
        tinta = self.depozit / "atelier-retras"
        if tinta.is_dir():
            cere(self.este_atelier(tinta), f"Copia retrasă nu mai corespunde tranzacției: {tinta}")
            return tinta
        # Tranzacțiile lansate cu versiunea veche puteau retrage atelierul într-un tmp aleatoriu.
        copii = [d / self.atelier.name for d in self.depozit.glob("tmp*")
                 if self.este_atelier(d / self.atelier.name)]
        cere(len(copii) <= 1, f"Mai multe copii retrase în {self.depozit}. Verifică tranzacția.")
        return copii[0] if copii else None

    def este_atelier(self, cale):
        marcaj = cale / "ATELIER_COGNITO.md"
        if not (cale.is_dir() and not cale.is_symlink() and (cale / ".git").is_dir()
                and (cale / "Echipa").is_dir() and not (cale / "Echipa").is_symlink()
                and marcaj.is_file() and not marcaj.is_symlink()
                and marcaj.read_text().strip() == str(self.cognito)):
            return False
        return "inode_atelier" not in self.stare or self.stare["inode_atelier"] == cale.stat().st_ino

    def verifica_sursa_revenire(self):
        retras = self.atelier_retras()
        if self.atelier.exists() or self.atelier.is_symlink():
            cere(retras is None and self.este_atelier(self.atelier),
                 f"La {self.atelier} nu se află atelierul acestei tranzacții. Pune-l la loc și repetă revino.")
            return
        instalat = (self.faza in ("instalat", "mutat")
                    or ((self.depozit / "Echipa-initiala").exists()
                        and not (self.depozit / "atelier-in-pregatire").exists()))
        cere(retras is not None or not instalat,
             f"Atelierul lipsește de la {self.atelier}. Pune-l la loc ca să poată reveni și rezultatele lui.")

    def preia_date(self, original, etapa, echipa):
        for nume in ("modele.json", "Predare.md", "Import"):
            sursa = echipa / nume
            actual = amprenta_date(sursa)
            if actual == amprenta_date(original / nume, scriibila=True):
                continue
            tinta = etapa / nume
            if actual is None:
                self.retrage(tinta)
            elif nume == "Import" and sursa.is_dir() and not sursa.is_symlink():
                self.retrage(tinta)
                copiaza(sursa, tinta)
            elif nume != "Import" and sursa.is_file() and not sursa.is_symlink():
                self.retrage(tinta)
                shutil.copy2(sursa, tinta)

        # Dacă planul a schimbat instrucțiunile, inversează doar schimbarea aprobată.
        # O suprapunere rămâne în atelierul retras, cu instrucțiunile inițiale active.
        nume = Path("Coada/_comun.md")
        sursa, tinta = echipa / nume, etapa / nume
        cere(tinta.parent.resolve() == tinta.parent, f"Cale nesigură în revenire: {tinta}")
        curata_temporare(tinta.parent, (tinta,))
        if not sursa.is_symlink() and not (sursa.exists() and not sursa.is_file()):
            actual = fisier(sursa)
            plan = self.stare["plan"].get(str(self.veche / nume))
            if not plan:
                baza = fisier(original / nume) if not (original / nume).is_symlink() else None
                if baza:
                    baza[0] |= stat.S_IWUSR
                if actual != baza:
                    self.retrage(tinta)
                    if actual:
                        shutil.copy2(sursa, tinta)
            elif actual and fisier(tinta) == plan[0]:
                inainte, adaptat, editat = continut(plan[0]), continut(plan[1]), continut(actual)
                if editat == adaptat:
                    return
                if adaptat.endswith(b"\n") and inainte.endswith(b"\n") and editat.startswith(adaptat):
                    scrie(tinta, inainte + editat[len(adaptat):], plan[0][0])
                    return
                with tempfile.TemporaryDirectory(dir=self.depozit) as tmp:
                    baza = Path(tmp) / "_comun-adaptat.md"
                    baza.write_bytes(adaptat)
                    r = git(self.cognito, "merge-file", "-p", sursa, baza, tinta, ok=None)
                if r.returncode == 0:
                    scrie(tinta, r.stdout, plan[0][0])

    def pregateste_revenire(self):
        original = self.depozit / "Echipa-initiala"
        if not original.exists():
            return
        etapa = self.depozit / "Echipa-restaurata"
        self.retrage(etapa)
        copiaza(original, etapa)
        (etapa / STARE / "servicii-oprite").unlink(missing_ok=True)
        if not self.atelier.exists():
            return
        baza = self.depozit / "amprente.json"
        # Compatibil cu o mutare mai veche, întreruptă înainte de scrierea amprentelor.
        dupa = citeste(baza) if baza.exists() else amprente(original)
        acum = amprente(self.echipa)
        for nume in sorted(acum.keys() | dupa.keys()):
            if acum.get(nume) == dupa.get(nume):
                continue
            if str(self.veche / nume) in self.stare["plan"]:
                sursa = self.echipa / nume
                self.salveaza_editarea(sursa, fisier(sursa))
                continue
            tinta = etapa / nume
            cere(tinta.parent.resolve().is_relative_to(etapa), f"Cale nesigură în revenire: {tinta}")
            if nume not in acum:
                self.retrage(tinta)
            else:
                tinta.parent.mkdir(parents=True, exist_ok=True)
                sursa = self.echipa / nume
                if tinta.is_symlink():
                    self.retrage(tinta)
                if sursa.is_symlink():
                    self.retrage(tinta)
                    tinta.symlink_to(os.readlink(sursa))
                else:
                    shutil.copy2(sursa, tinta)
        for f in (etapa / "Coada").glob("[0-9]*-*.md"):
            stare = etapa / STARE / f.name.split("-", 1)[0] / "stare.json"
            if stare.exists() and citeste(stare).get("faza") == "publicat":
                continue
            antet = []
            for linie in f.read_text().splitlines():
                if linie.lstrip().startswith("#"):
                    break
                antet.append(linie)
            if any(l.startswith(("Date separate:", "Bază separată:")) or str(self.atelier) in l for l in antet):
                ciorna = f.parent / "ciorne" / f.name
                ciorna.parent.mkdir(exist_ok=True)
                cere(not ciorna.exists(), f"Ciornă deja prezentă: {ciorna}")
                muta(f, ciorna)

    def noteaza_atelierul_retras(self, etapa, retras):
        jurnal = etapa / "Jurnal.md"
        rand = f"- Atelierul retras, cu istoricul Git și fișierele păstrate: `{retras}`.\n".encode()
        if jurnal.is_file() and not jurnal.is_symlink():
            vechi = jurnal.read_bytes()
            mod = stat.S_IMODE(jurnal.stat().st_mode)
        else:
            self.retrage(jurnal)
            vechi, mod = b"", 0o644
        curata_temporare(etapa, (jurnal,))
        if rand not in vechi.splitlines(keepends=True):
            separator = b"\n" if not vechi or vechi.endswith(b"\n") else b"\n\n"
            titlu = time.strftime("## %Y-%m-%d %H:%M — Revenirea din atelier\n").encode()
            scrie(jurnal, vechi + separator + titlu + rand, mod)

    def inapoi(self):
        incarcata = self.incarca()
        if not incarcata or self.faza == "revenit":
            print("Echipa este deja în Cognito.")
            if incarcata:
                self.arata_revenirea()
            return
        self.verifica_sursa_revenire()
        if self.atelier.exists():
            repaus(self.echipa)
        elif not (self.depozit / "Echipa-initiala").exists():
            repaus(self.veche)
        if self.a.proba:
            print(f"Faza curentă: {self.faza}.\n" + "\n".join(PASI_REVENIRE))
            return
        self.curata_scrieri()
        if not self.faza.startswith("revenire"):
            self.pregateste_index_revenire()
            if self.atelier.exists():
                self.opreste_servicii(self.echipa)
            elif not (self.depozit / "Echipa-initiala").exists():
                # Mutarea s-a oprit înainte să retragă Echipa veche. Ea rămâne la locul ei.
                (self.veche / STARE / "servicii-oprite").unlink(missing_ok=True)
            self.pregateste_revenire()
            self.trece("revenire")
        if self.faza == "revenire":
            self.configurari(inapoi=True)
            if (self.depozit / "Echipa-initiala").exists():
                permite = lambda n: n.startswith("Echipa/")
                verifica_index(self.cognito, permite)
                git(self.cognito, "restore", "--source", self.stare["original"], "--staged", "--", "Echipa")
                comite(self.cognito, "Restaurează arborele Echipa din Cognito", permite)
            self.trece("revenire-cod")
        if self.faza == "revenire-cod":
            self.schimba_cod(inapoi=True)
            self.trece("revenire-git")
        if (self.depozit / "Echipa-restaurata").exists():
            if self.atelier.exists():
                repaus(self.echipa)
                self.opreste_servicii(self.echipa)
                muta(self.atelier, self.depozit / "atelier-retras")
            etapa = self.depozit / "Echipa-restaurata"
            retras = self.atelier_retras()
            if retras:
                self.preia_date(self.depozit / "Echipa-initiala", etapa, retras / "Echipa")
                self.noteaza_atelierul_retras(etapa, retras)
            if self.veche.is_dir() and not self.veche.is_symlink() and (self.veche / MARCAJ).exists():
                self.veche.chmod(0o700)
                self.retrage(self.veche)
            else:
                rezerva = self.retrage(self.veche)
                if rezerva:
                    print(f"Conținutul apărut în {self.veche} a fost păstrat în {rezerva}.", flush=True)
            muta(etapa, self.veche)
        self.cli(self.veche, "dirijor.py", "--help")
        if self.a.porneste or self.stare["panou_vechi"]:
            self.panou(self.veche)
        self.trece("revenit")
        if self.a.porneste:
            self.cli(self.veche, "dirijor.py", "porneste")
        print(f"Echipa a revenit în {self.veche}.")
        self.arata_revenirea()

    def arata_revenirea(self):
        editari = self.depozit / "editari-revenire"
        if editari.is_dir():
            print(f"Editările păstrate sunt în {editari}.")
        retras = self.atelier_retras()
        if retras:
            print(f"Atelierul retras, cu istoricul Git și fișierele păstrate: {retras}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("actiune", choices=("muta", "revino"))
    parser.add_argument("--cognito", type=Path, required=True, help="depozitul care deține Echipa veche")
    parser.add_argument("--atelier", type=Path, help="implicit, Atelier lângă Cognito")
    parser.add_argument("--plan", type=Path, help="înlocuirile aprobate pentru instrucțiuni, lansatoare și clienți")
    parser.add_argument("--ref", default="refs/heads/atelier", help="referința Git a codului de instalat")
    parser.add_argument("--punte", type=Path, help="director dedicat pentru puntea nouă")
    parser.add_argument("--punte-veche", type=Path, help="directorul personalizat al punții de dinainte")
    parser.add_argument("--porneste", action="store_true", help="pornește și lansarea automată la final")
    parser.add_argument("--proba", action="store_true", help="prezintă pașii fără scrieri")
    a = parser.parse_args()
    try:
        m = Mutare(a)
        with descriptor(m.git) as fd:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            (m.inainte if a.actiune == "muta" else m.inapoi)()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyError, TypeError) as e:
        print(f"Mutarea s-a oprit: {e}", file=sys.stderr)
        args = [sys.executable, "-B", str(Path(__file__).resolve())]
        revino = ["--cognito", str(a.cognito)]
        if a.atelier:
            revino += ["--atelier", str(a.atelier)]
        print(f"După remediere: {shlex.join(args + sys.argv[1:])}", file=sys.stderr)
        if a.actiune == "muta":
            print(f"Pentru revenire: {shlex.join(args + ['revino'] + revino)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
