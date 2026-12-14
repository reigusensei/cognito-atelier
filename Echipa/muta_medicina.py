#!/usr/bin/env python3
"""Inventariază, mută și readuce dosarul Medicina din Desktop, pe același volum."""
import argparse
from collections import Counter
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import urllib.request
from uuid import uuid4

if __package__:
    from .muta_atelier import (asteapta, cere, citeste, comanda, curata_socket_inactiv, fsync,
                               git, lacat_liber, muta, pid_viu, procese_servicii, salveaza, scrie)
else:
    from muta_atelier import (asteapta, cere, citeste, comanda, curata_socket_inactiv, fsync,
                              git, lacat_liber, muta, pid_viu, procese_servicii, salveaza, scrie)

STARE = Path("Atelier/Echipa/Coada/stare")
CONTROL = Path("Cognito/.git/cognito-mutare")
MARCAJ_ATELIER = Path("Cognito/Echipa/MUTAT_IN_ATELIER.md")
REPOZITORII = ("Cognito", "Atelier", "Cognito/Aplicatia", "Tyto-nou", "Aplicatia")
AGENT = "ro.cognito.coada"
PLIST = Path(f"Library/LaunchAgents/{AGENT}.plist")
SUPORT = Path("Library/Application Support")
NEINCEPUTE = {"Queued", "Stashed", "Locked"}
NUMAR = re.compile(r"[0-9]+[a-z]?")
MANUAL = (
    "Tyto și Tyto nou: folderul salvat în Local Storage (LevelDB); alege-l din fiecare aplicație.",
    "Claude Desktop, proiectul Cognito din claude.ai și aplicația ChatGPT: leagă din nou folderul.",
    "agy: confirmă înregistrarea din profilul și proiectul folosite efectiv, cu agy mcp list.",
    "PDF-uri și alte fișiere binare: verifică legăturile în aplicația care le-a creat.",
)


def exista(cale):
    try:
        cale.lstat()
    except FileNotFoundError:
        return False
    return True


def amprenta(date):
    return hashlib.sha256(date).hexdigest()


def punte(acasa, radacina):
    return acasa / (".cognito-" + amprenta(os.fsencode(radacina / "Cognito"))[:16])


class Cai:
    def __init__(self, acasa, destinatie):
        self.acasa = acasa
        self.veche = acasa / "Desktop" / "Medicina"
        self.noua = destinatie
        cere(destinatie.is_relative_to(acasa) and destinatie != acasa
             and not destinatie.is_relative_to(acasa / "Desktop")
            ,
             "Folosește o cale simplă sub HOME, în afara Desktop (de exemplu ~/Medicina).")
        relativ = self.veche.relative_to(acasa).as_posix()
        forme = (str(self.veche), "~/" + relativ, "$HOME/" + relativ, relativ)
        self.forme = tuple(s.encode() for s in forme)
        veche, noua = punte(acasa, self.veche), punte(acasa, destinatie)
        punte_veche = (os.fsencode(veche), f"~/{veche.name}".encode(), f"$HOME/{veche.name}".encode())
        punte_noua = (os.fsencode(noua), f"~/{noua.name}".encode(), f"$HOME/{noua.name}".encode())
        chei = b"|".join(map(re.escape, (*self.forme, *punte_veche)))
        # Nu lua un sufix dintr-o altă cale și nu potrivi Medicina_copii, Medicina-veche etc.
        self.model = model_cai(chei)
        rel = destinatie.relative_to(acasa).as_posix()
        self.inlocuitori = dict(zip((*self.forme, *punte_veche),
                                  (os.fsencode(destinatie), f"~/{rel}".encode(), f"$HOME/{rel}".encode(),
                                   rel.encode(), *punte_noua)))

    def rescrie(self, date):
        return self.model.sub(lambda m: self.inlocuitori[m[0]], date)

    def dupa_mutare(self, cale):
        return self.noua / cale.relative_to(self.veche) if cale.is_relative_to(self.veche) else cale

    def mediu(self, radacina):
        mediu = dict(os.environ, HOME=str(self.acasa), COGNITO_ROOT=str(radacina / "Cognito"),
                     PYTHONDONTWRITEBYTECODE="1")
        if mediu.get("COGNITO_STARE"):
            date = os.fsencode(mediu["COGNITO_STARE"])
            mediu["COGNITO_STARE"] = os.fsdecode(self.rescrie(date) if radacina == self.noua
                                                  else inverseaza(self, date))
        if mediu.get("COGNITO_PUNTE"):
            date = os.fsencode(mediu["COGNITO_PUNTE"])
            date = self.rescrie(date) if radacina == self.noua else inverseaza(self, date)
            cere(Path(os.fsdecode(date)).expanduser().resolve() == punte(self.acasa, radacina),
                 "Punte MCP personalizată: verifică setarea și scoate COGNITO_PUNTE din acest Terminal.")
            mediu["COGNITO_PUNTE"] = str(punte(self.acasa, radacina))
        return mediu


def lucrari_git(radacina, probleme):
    """Înregistrează depozitul principal și fiecare copie de lucru existentă, fără a urma legături."""
    depozite = {}
    metadate = set()
    for nume in REPOZITORII:
        dosar = radacina / nume
        if not exista(dosar / ".git"):
            continue
        try:
            r = git(dosar, "worktree", "list", "--porcelain", "-z")
            copii = [Path(os.fsdecode(x[9:])) for x in r.stdout.split(b"\0") if x.startswith(b"worktree ")]
            cere(copii and copii[0].is_dir(), f"Lipsește depozitul principal pentru {dosar}.")
            comun = copii[0] / ".git"
            cere(comun.is_dir() and not comun.is_symlink(), f"Depozit Git separat: {comun}.")
            for copie in copii:
                if exista(copie / ".git") and (copie / ".git").is_file():
                    metadate.add(copie / ".git")
            depozite[copii[0]] = [c for c in copii[1:] if exista(c / ".git")]
            metadate.update(p for p in (comun / "config", comun / "config.worktree") if exista(p))
            metadate.update((comun / "worktrees").glob("*/gitdir"))
            metadate.update((comun / "worktrees").glob("*/commondir"))
            metadate.update((comun / "worktrees").glob("*/config.worktree"))
            for copie in copii[1:]:
                if not exista(copie / ".git"):
                    probleme.append(f"Copie de lucru Git absentă, de verificat pe Mac: {copie}")
        except (OSError, RuntimeError) as e:
            probleme.append(f"Git, de verificat pe Mac: {dosar}: {e}")
    for cale in (radacina / "Cognito/.claude/worktrees").glob("*/.git"):
        metadate.add(cale)
    return depozite, metadate


def configuratie_pueue(radacina):
    stare = radacina / STARE
    config = stare / "pueue.yml"
    date = {}
    if exista(config):
        cere(config.resolve() == config and config.is_file(), f"Configurare Pueue nesigură: {config}")
        for cheie in ("pueue_directory", "unix_socket_path"):
            valori = re.findall(r"^  " + cheie + r": (.+)$", config.read_text(), re.M)
            cere(len(valori) == 1, f"Verifică {cheie} în {config}.")
            cale = Path(json.loads(valori[0]))
            cere(cale.is_absolute() and cale == cale.resolve(), f"Cale Pueue nesigură: {cale}")
            date[cheie] = cale
        pueue, socket = date["pueue_directory"], date["unix_socket_path"]
        cere(pueue.name == "pueue" and socket == pueue.parent / "p.sock",
             f"Verifică perechea director/socket din {config}.")
        callback = re.findall(r"^  callback: (.+)$", config.read_text(), re.M)
        if callback:
            script = str(radacina / "Atelier/Echipa/dirijor.py")
            args = shlex.split(json.loads(callback[0]))
            cere(len(callback) == 1 and script in args and args[-1:] == ["_stare"],
                 f"Callbackul Pueue nu este al acestui atelier: {config}")
    return config, date.get("pueue_directory", stare / "pueue"), date.get("unix_socket_path", stare / "p.sock")



def surse_text(radacina, probleme):
    zone = ("Atelier", "Cognito/AGENTS.md", "Cognito/CLAUDE.md", str(MARCAJ_ATELIER), "Cognito/.claude",
            "Cognito/.codex", "Cognito/Protocoale", "Cognito/Sistem", "Cognito/Materii",
            "Cognito/Aplicatia", "Tyto-nou", "Aplicatia", ".claude")
    zone += tuple("Cognito/" + p.name for p in (radacina / "Cognito").glob("Ghid*"))
    exclude = (".git", "node_modules", "__pycache__", "Biblioteca", "Texte", "scans", "scanuri", ".copii",
               "Lucru", "Imagini", "Predari", "log", "worktrees", "stare")
    optiuni = [a for g in exclude for a in ("-g", "!" + g + "/**", "-g", "!**/" + g + "/**")]
    r = subprocess.run(["rg", "--files", "-0", "--hidden", "--no-ignore-vcs", *optiuni, "--",
                        *(z for z in zone if exista(radacina / z))], cwd=radacina, capture_output=True, timeout=60)
    if r.returncode not in (0, 1) or r.stderr:
        probleme.append("Căutare incompletă, de verificat pe Mac: " + r.stderr.decode(errors="replace").strip())
    return {radacina / os.fsdecode(p) for p in r.stdout.split(b"\0") if p}



def text_pdf(cale):
    if shutil.which("pdftotext"):
        return comanda("pdftotext", "-layout", cale, "-", timeout=15).stdout
    if shutil.which("gs"):
        return comanda("gs", "-q", "-dSAFER", "-dBATCH", "-dNOPAUSE", "-sDEVICE=txtwrite",
                       "-sOutputFile=-", cale, timeout=15).stdout
    raise RuntimeError("lipsește un extractor PDF (pdftotext sau gs)")



def inventar(cai):
    radacina, acasa = cai.veche, cai.acasa
    cere(radacina.is_dir() and radacina.resolve() == radacina, f"Lipsește dosarul obișnuit {radacina}.")
    probleme = []
    depozite, git_cai = lucrari_git(radacina, probleme)
    surse = dict.fromkeys(surse_text(radacina, probleme), "text")
    # Starea vie și legăturile Git sunt excepțiile cerute explicit față de .ignore.
    for cale in git_cai:
        surse[cale] = "text" if cale.name in ("config", "config.worktree") else "git"
    try:
        config, pueue, _ = configuratie_pueue(radacina)
        surse[config] = "text"
        surse[pueue / "state.json"] = "pueue"
    except (OSError, RuntimeError, ValueError) as e:
        probleme.append(f"Pueue, de verificat pe Mac: {e}")
    for rel in (".codex/config.toml", ".claude.json", ".claude/settings.json", ".claude/settings.local.json",
                SUPORT / "Claude/claude_desktop_config.json", ".gemini/config/mcp_config.json",
                ".gemini/antigravity/mcp_config.json", ".gemini/antigravity-cli/mcp_config.json",
                ".zshrc", ".zprofile", PLIST):
        surse[acasa / rel] = "text"
    for cale in [acasa / ".cognito", *acasa.glob(".cognito-*")]:
        for nume in ("punte_mcp.py", "unelte.json"):
            surse[cale / nume] = "text"
    for aplicatie in ("Tyto", "Tyto nou"):
        dosar = acasa / SUPORT / aplicatie
        for nume in ("Preferences", "Local State"):
            surse[dosar / nume] = "manual"
        try:
            for fisier in (dosar / "Local Storage/leveldb").iterdir():
                if fisier.suffix in (".ldb", ".log"):
                    surse[fisier] = "manual"
        except FileNotFoundError:
            pass
        except OSError as e:
            probleme.append(f"De verificat pe Mac: {e}")
    fisiere = []
    for cale, fel in sorted(surse.items()):
        try:
            if not exista(cale):
                continue
            if cale.is_symlink():
                tinte = cai.model.findall(os.fsencode(os.readlink(cale)))
                if tinte:
                    probleme.append(f"Legătură simbolică de verificat pe Mac: {cale}")
                continue
            if not stat.S_ISREG(cale.stat().st_mode):
                continue
            if cale.suffix.lower() == ".pdf" and cale.parent == radacina / "Cognito" and cale.name.startswith("Ghid"):
                try:
                    date, fel = text_pdf(cale), "manual"
                except (OSError, RuntimeError, subprocess.SubprocessError) as e:
                    probleme.append(f"PDF de verificat pe Mac: {cale}: {e}")
                    continue
            elif cale.suffix.lower() in (".pdf", ".db", ".sqlite", ".sqlite3", ".png", ".jpg", ".jpeg",
                                         ".gif", ".zip", ".woff", ".woff2", ".ttf", ".icns"):
                continue
            else:
                date = cale.read_bytes()
            aparitii = Counter(x.decode() for x in cai.model.findall(date))
            if fel == "manual" and cale.suffix in (".log", ".ldb"):
                for cheie in cai.forme:
                    sir = cheie.decode()
                    aparitii[sir] += date.count(sir.encode("utf-16-le"))
            if not any(aparitii.values()):
                continue
            if fel == "text":
                try:
                    date.decode("utf-8")
                except UnicodeDecodeError:
                    fel = "manual"
                if b"\0" in date:
                    fel = "manual"
            if fel == "text" and protejat(cale, radacina):
                fel = "manual"
                probleme.append(f"Cale în datele de studiu, prin scripturile Sistem/: {cale}")
            intrare = {"cale": str(cale), "fel": fel, "aparitii": dict(+aparitii), "total": sum(aparitii.values())}
            if fel == "text":
                intrare["sha256"] = amprenta(date)
            fisiere.append(intrare)
        except OSError as e:
            probleme.append(f"De verificat pe Mac: {e}")
    return {"sursa": str(radacina), "destinatie": str(cai.noua), "fisiere": fisiere,
            "git": {str(k): [str(c) for c in v] for k, v in depozite.items()},
            "de_verificat_pe_mac": [*probleme, *MANUAL],
            "total_fisiere": len(fisiere), "total_aparitii": sum(f["total"] for f in fisiere)}


def stare_job(job):
    stare = job["status"]
    return next(iter(stare)) if isinstance(stare, dict) else stare


class Coada:
    def __init__(self, radacina):
        self.stari = radacina / STARE
        self.echipa = self.stari.parent.parent
        self.cognito = radacina / "Cognito"
        self.config, self.pueue, self.socket = configuratie_pueue(radacina)
        self.pid = self.pueue / "pueue.pid"
        self.servicii = self.stari / "servicii-oprite"

    def comanda(self, *args, **optiuni):
        return comanda("pueue", "--color", "never", "-c", self.config, *args, **optiuni)

    def stare(self):
        if self.config.is_file():
            r = self.comanda("status", "--json", ok=None, timeout=5)
            if r.returncode == 0:
                return json.loads(r.stdout), True
            mesaj = (r.stderr + r.stdout).decode(errors="replace").strip()
            cere(not pid_viu(self.pid) and
                 (not exista(self.socket) or "connection refused" in mesaj.lower()) and
                 not any(x in mesaj.lower() for x in ("permission denied", "operation not permitted")),
                 f"Nu pot confirma starea Pueue: {mesaj}")
        else:
            cere(not exista(self.socket) and not pid_viu(self.pid), "Pueue fără configurare.")
        stare = self.pueue / "state.json"
        return (citeste(stare) if stare.is_file() else {"tasks": {}, "groups": {}}), False

    def veghe(self, job):
        return (job.get("label") == "veghe" and
                str(self.echipa / "dirijor.py") in shlex.split(job["command"]) and
                shlex.split(job["command"])[-1:] == ["_veghe"])

    def repaus(self):
        cere(not (self.stari / "automat").exists(), "Coada este pornită. Oprește-o întâi.")
        for nume in ("banda_date.json", "import_recuperare.json"):
            cere(not (self.stari / nume).exists(), f"Verifică importul sau banda de date: {nume}.")
        for cale in self.stari.glob("*.lock"):
            if cale.name in ("coada.lock", "pueue_pornire.lock", "stare.lock"):
                asteapta(lambda: lacat_liber(cale), f"Lacăt al cozii ocupat: {cale}.", secunde=5)
            elif cale.name not in ("panou.lock", "veghe-serviciu.lock", "veghe.lock"):
                cere(lacat_liber(cale), f"Lacăt al cozii ocupat: {cale}.")
        for cale in self.stari.glob("*/stare.json"):
            if NUMAR.fullmatch(cale.parent.name):
                cere(citeste(cale).get("faza") not in ("in_lucru", "produs"),
                     f"Lucrarea {cale.parent.name} cere încheiere sau recuperare.")
        stare, viu = self.stare()
        tinte = {}
        for id_, job in stare["tasks"].items():
            faza = stare_job(job)
            if faza == "Done":
                continue
            eticheta = job.get("label") or ""
            e_veghe = self.veghe(job)
            if e_veghe and faza in ("Running", "Paused"):
                continue  # Este serviciul cozii. Îl va opri shutdown, după scoaterea joburilor neîncepute.
            cere(faza in NEINCEPUTE, f"Lucrare pornită sau în stare necunoscută: {id_} {eticheta} ({faza}).")
            definitie = self.echipa / "Coada" / (eticheta.removesuffix(" · scriere") + ".md")
            cere(e_veghe or (definitie.parent == self.echipa / "Coada" and definitie.is_file()
                             and re.match(r"[0-9]+[a-z]?-", eticheta)
                             and str(self.echipa / "dirijor.py") in shlex.split(job["command"])
                             and "_ruleaza" in shlex.split(job["command"])),
                 f"Jobul {id_} ({eticheta}) nu poate fi refăcut din Coada/.")
            cere(stare["groups"].get(job.get("group"), {}).get("status") == "Paused",
                 f"Banda jobului {id_} trebuie pusă pe pauză înainte de scoatere.")
            tinte[id_] = eticheta
        return tinte, viu

    def opreste(self, lansare, control, nume):
        tinte, viu = self.repaus()
        fisier = control / f"joburi-{nume}.json"
        if not fisier.exists():
            salveaza(fisier, tinte)
        salvate = citeste(fisier)
        cere(all(salvate.get(i) == et for i, et in tinte.items()), "Au apărut joburi după pregătirea mutării.")
        if not self.servicii.exists():
            scrie(self.servicii, b"muta_medicina\n")
        lansare.opreste()
        tinte, viu = self.repaus()
        cere(all(salvate.get(i) == et for i, et in tinte.items()), "Au apărut joburi la oprirea agentului.")
        if tinte and not viu:
            cere(self.config.is_file(), "Lipsește configurația necesară pentru scoaterea joburilor Pueue.")
            cere(curata_socket_inactiv(self.socket), f"Socketul Pueue încă răspunde: {self.socket}")
            comanda("pueued", "-c", self.config, "-d", timeout=10)
            asteapta(lambda: self.stare()[1], "Daemonul Pueue nu a pornit pentru scoaterea joburilor.")
        if tinte:
            din_nou, viu = self.repaus()
            cere(din_nou == tinte and viu, "Starea Pueue s-a schimbat înainte de scoaterea joburilor.")
            self.comanda("remove", *tinte)
            cere(not self.repaus()[0], "Pueue mai are joburi neîncepute.")
        if viu:
            try:
                self.comanda("shutdown")
            except RuntimeError:
                if self.stare()[1]:
                    raise
            asteapta(lambda: not self.stare()[1] and not pid_viu(self.pid), "Pueue nu s-a oprit.")
        asteapta(lambda: curata_socket_inactiv(self.socket), f"Socketul Pueue încă răspunde: {self.socket}")
        script = str(self.echipa / "dirijor.py")
        for pid, proc in procese_servicii(self.echipa, self.cognito).items():
            if proc == "panou" or (script in proc and proc.endswith(" porneste --fara-planificare")
                                    and Path(proc.split(maxsplit=1)[0]).name.lower().startswith("python")):
                try:
                    os.kill(pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
        asteapta(lambda: not procese_servicii(self.echipa, self.cognito)
                 and all(lacat_liber(self.stari / n) for n in ("panou.lock", "veghe-serviciu.lock")),
                 "Veghea, panoul sau un proces al cozii încă rulează.")

    def elibereaza(self, control, nume):
        if self.servicii.exists():
            cere(self.servicii.read_bytes() == b"muta_medicina\n", f"Marcaj străin: {self.servicii}")
            muta(self.servicii, control / f"servicii-{nume}")
        oprit = self.stari / "panou-oprit"
        if oprit.exists():
            muta(oprit, control / f"panou-oprit-{nume}")


class Lansare:
    def __init__(self, cai, radacina):
        self.plist = cai.acasa / PLIST
        self.domeniu = f"gui/{os.getuid()}"
        self.serviciu = f"{self.domeniu}/{AGENT}"
        self.coada = Coada(radacina)
        self.mediu = cai.mediu(radacina)
        self.dirijor = self.coada.echipa / "dirijor.py"

    def incarcata(self):
        if sys.platform != "darwin" and not self.plist.exists():
            return False
        r = comanda("launchctl", "print", self.serviciu, ok=None)
        if r.returncode:
            mesaj = (r.stderr + r.stdout).decode(errors="replace").lower()
            cere("could not find service" in mesaj or "could not find domain" in mesaj,
                 "Nu pot confirma încărcarea agentului launchd: " + mesaj.strip())
        return r.returncode == 0

    def verifica(self):
        if exista(self.plist):
            cere(self.plist.resolve() == self.plist and self.plist.is_file(), f"Agent nesigur: {self.plist}")
            date = plistlib.loads(self.plist.read_bytes())
            args = date.get("ProgramArguments", [])
            cere(date.get("Label") == AGENT and str(self.dirijor) in args and
                 args[-2:] == ["porneste", "--fara-planificare"],
                 f"Agentul instalat nu pornește coada de aici: {self.plist}")
            cere(date.get("EnvironmentVariables", {}).get("COGNITO_ROOT") == self.mediu["COGNITO_ROOT"],
                 f"COGNITO_ROOT greșit în {self.plist}.")
        elif self.incarcata():
            raise RuntimeError(f"Agentul launchd este încărcat fără {self.plist}.")

    def opreste(self):
        self.verifica()
        if self.incarcata():
            comanda("launchctl", "bootout", self.serviciu)
            asteapta(lambda: not self.incarcata(), f"Agentul {AGENT} nu s-a descărcat.")

    def porneste(self):
        self.verifica()
        lacat = self.coada.stari / "veghe-serviciu.lock"
        copil = None
        if self.plist.is_file():
            if not self.incarcata():
                comanda("launchctl", "bootstrap", self.domeniu, self.plist)
        elif lacat_liber(lacat):
            with (self.coada.stari / "mutare-veghe.log").open("ab") as log:
                copil = subprocess.Popen([sys.executable, "-B", str(self.dirijor), "porneste", "--fara-planificare"],
                                         cwd=self.coada.cognito, env=self.mediu, start_new_session=True,
                                         stdin=subprocess.DEVNULL, stdout=log, stderr=log)
        mesaj = "Veghea sau Pueue nu a pornit. Vezi mutare-veghe.log ori launchd.log."

        def pornita():
            cere(copil is None or copil.poll() is None, mesaj)
            try:
                veghe = (self.coada.stari / "veghe.json").stat().st_mtime_ns
                tablou = (self.coada.stari / "tablou.json").stat().st_mtime_ns
            except FileNotFoundError:
                return False
            return tablou >= veghe and not lacat_liber(lacat) and self.coada.stare()[1]

        asteapta(pornita, mesaj, secunde=20)


def model_cai(chei):
    return re.compile(rb"(?:(?<![\w/.$~%-])|(?<=file://)(?=/)|(?<=file://localhost)(?=/))(?:" + chei +
                      rb")(?=$|[/\s\\'\"\x00<>:),;!?\]}]|\.(?![\w.]))")


def inverseaza(cai, date):
    # Nu interpreta cuvântul «Medicina» din starea nouă ca o cale relativă.
    perechi = {nou: vechi for vechi, nou in cai.inlocuitori.items() if vechi.startswith((b"/", b"~", b"$"))}
    return model_cai(b"|".join(map(re.escape, perechi))).sub(lambda m: perechi[m[0]], date)


def stare_generata(cale, radacina):
    if cale.is_relative_to(radacina / STARE):
        return cale.name == "stare.json"
    return cale.parent == radacina / "Atelier/Echipa" and cale.name in {
        "Stare.md", "De_facut.md", "Rapoarte.jsonl", "Consum.tsv", "modele.json"
    }


def protejat(cale, radacina):
    return cale.parent == radacina / "Cognito/Sistem" and cale.name in {
        "registru_apis.json", "date.json", "lexic.json", "cognito.db"
    }


class Mutare:
    def __init__(self, cai):
        self.cai = cai
        self.veche, self.noua = cai.veche, cai.noua

    def radacina(self):
        cere(exista(self.veche) != exista(self.noua), "Trebuie să existe exact unul dintre cele două dosare.")
        radacina = self.veche if exista(self.veche) else self.noua
        cere(radacina.resolve() == radacina and radacina.is_dir(), f"Dosar nesigur: {radacina}")
        git_dir = radacina / CONTROL.parent
        cere(git_dir.is_dir() and git_dir.resolve() == git_dir, f"Lipsește depozitul principal: {git_dir}")
        return radacina

    @property
    def control(self):
        return self.radacina() / CONTROL

    def verifica_dosare(self, radacina):
        tinta = self.noua if radacina == self.veche else self.veche
        cere(tinta.parent.is_dir() and tinta.parent.resolve() == tinta.parent,
             f"Dosarul părinte al destinației trebuie să existe și să fie canonic: {tinta.parent}")
        cere(radacina.stat().st_dev == tinta.parent.stat().st_dev, "Sursa și destinația sunt pe volume diferite.")
        cere(not Path.cwd().is_relative_to(radacina), f"Pornește scriptul din HOME, în afara {radacina}.")
        cere((radacina / "Atelier/Echipa/dirijor.py").is_file(), "Lipsește dirijorul din Atelier.")

    def proba(self, raport):
        self.radacina()
        self.verifica_dosare(self.veche)
        coada = Coada(self.veche)
        joburi, _ = coada.repaus()
        Lansare(self.cai, self.veche).verifica()
        self.verifica_inventar(raport)
        for f in raport["fisiere"]:
            if f["fel"] == "text":
                cale = Path(f["cale"])
                citeste_fisier(cale)
                cere(os.access(cale.parent, os.W_OK) or
                     (cale == self.veche / MARCAJ_ATELIER and cale.parent.stat().st_uid == os.getuid()),
                     f"Nu se poate rescrie din dosarul {cale.parent}.")
        return joburi

    def verifica_inventar(self, raport):
        cere(not any(text.startswith(("Git, de verificat", "Căutare incompletă", "Pueue, de verificat",
                                      "De verificat pe Mac:"))
                     for text in raport["de_verificat_pe_mac"]),
             "Inventarul are erori de acces. Verifică raportul comenzii inventar pe Mac.")
        cere({str(self.veche / "Cognito"), str(self.veche / "Atelier")} <= raport["git"].keys(),
             "Nu pot confirma depozitele Cognito și Atelier.")
        for principal, copii in raport["git"].items():
            cere(Path(principal).is_relative_to(self.veche) and
                 all(Path(c).is_relative_to(self.veche) and Path(c).resolve() == Path(c) for c in copii),
                 f"Verifică separat copiile Git din afara folderului ori prin legături: {principal}")

    @contextmanager
    def lacat(self):
        control = self.control
        control.mkdir(mode=0o700, exist_ok=True)
        fsync(control.parent)
        cere(control.resolve() == control and stat.S_IMODE(control.stat().st_mode) == 0o700,
             f"Jurnalul mutării trebuie să fie privat: {control}")
        fd = os.open(control / "mutare.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise RuntimeError("Rulează deja o comandă de mutare sau revenire.") from None
            yield
        finally:
            os.close(fd)

    @property
    def jurnal(self):
        return self.control / "curent.json"

    def pas(self, stare, nume, operatie):
        if nume not in stare["pasi"]:
            print(nume, flush=True)
            operatie()
            stare["pasi"].append(nume)
            salveaza(self.jurnal, stare)

    def operatiune(self, inapoi):
        radacina = self.radacina()
        self.verifica_dosare(radacina)
        if not inapoi and radacina == self.veche and not self.jurnal.is_file():
            self.proba(inventar(self.cai))
        with self.lacat():
            if self.jurnal.is_file():
                stare = citeste(self.jurnal)
                cere((stare["sursa"], stare["destinatie"], stare["inode"]) ==
                     (str(self.veche), str(self.noua), radacina.stat().st_ino), "Jurnal pentru alte dosare.")
            else:
                cere(not inapoi and radacina == self.veche, "Nu există o mutare de reluat.")
                cere(not Coada(self.veche).servicii.exists(), "Există deja un marcaj de mutare al altei comenzi.")
                cere(not exista(punte(self.cai.acasa, self.noua)), "Există deja puntea pentru noua cale; verific-o.")
                nume = uuid4().hex
                stare = {"sursa": str(self.veche), "destinatie": str(self.noua),
                         "inode": radacina.stat().st_ino, "dosar": nume, "pasi": [], "sens": "muta"}
                salveaza(self.jurnal, stare)
            if inapoi:
                if stare["sens"] != "revino":
                    stare["sens"] = "revino"
                    salveaza(self.jurnal, stare)
                self.revino(stare)
            else:
                cere(stare["sens"] == "muta", "Revenirea este începută. Continuă cu revino.")
                self.inainte(stare)

    def dosar_plan(self, stare):
        cale = self.control / stare["dosar"]
        if not cale.exists():
            cale.mkdir(mode=0o700)
            fsync(cale.parent)
        return cale

    def salveaza_inventarul(self, stare):
        dosar = self.dosar_plan(stare)
        raport = inventar(self.cai)
        self.verifica_inventar(raport)
        for f in raport["fisiere"]:
            cale = Path(f["cale"])
            if f["fel"] in ("text", "pueue") and not cale.is_relative_to(self.veche):
                date, _ = citeste_fisier(cale)
                cere(amprenta(date) == f.get("sha256", amprenta(date)), f"S-a schimbat în timpul inventarului: {cale}")
                scrie(dosar / (amprenta(os.fsencode(cale)) + ".inainte-de-mutare"), date)
        salveaza(dosar / "inventar-initial.json", raport)

    def pregateste(self, stare):
        dosar = self.dosar_plan(stare)
        raport = inventar(self.cai)
        self.verifica_inventar(raport)
        _, pueue, _ = configuratie_pueue(self.veche)
        dinamice = {pueue / "state.json", *(self.veche / STARE).glob("*/stare.json")}
        fisiere = {Path(f["cale"]): f for f in raport["fisiere"] if f["fel"] == "text"}
        for cale in dinamice:
            if cale.is_file() and cai_text(self.cai, cale):
                fisiere[cale] = {}
        initial = citeste(dosar / "inventar-initial.json")
        externe = {Path(f["cale"]): f["sha256"] for f in initial["fisiere"]
                  if f["fel"] == "text" and not Path(f["cale"]).is_relative_to(self.veche)}
        cere(externe == {p: f["sha256"] for p, f in fisiere.items() if not p.is_relative_to(self.veche)},
             "Configurările externe s-au schimbat după inventarul inițial. Rulează revino și închide clienții.")
        schimbari = []
        for cale, f in sorted(fisiere.items()):
            date, mod = citeste_fisier(cale)
            cere(amprenta(date) == f.get("sha256", amprenta(date)), f"S-a schimbat în timpul inventarului: {cale}")
            nou = self.cai.rescrie(date)
            if cale.suffix == ".json":
                json.loads(nou)
            if cale == self.cai.acasa / PLIST:
                plistlib.loads(nou)
            nume = amprenta(os.fsencode(cale)) + ".inainte-de-mutare"
            if cale == pueue / "state.json" and not cale.is_relative_to(self.veche):
                nume = nume.replace(".inainte-de-mutare", ".dupa-oprirea-pueue")
            if cale not in externe:
                scrie(dosar / nume, date)
            mod_parinte = stat.S_IMODE(cale.parent.stat().st_mode) if cale == self.veche / MARCAJ_ATELIER else None
            schimbari.append({"cale": str(cale), "copie": nume, "mod": mod,
                              "inainte": amprenta(date), "dupa": amprenta(nou), "mod_parinte": mod_parinte,
                              "dinamic": cale in dinamice or stare_generata(cale, self.veche)})
        salveaza(dosar / "inventar.json", raport)
        salveaza(dosar / "plan.json", {"fisiere": schimbari, "git": raport["git"]})

    def muta_dosar(self, tinta):
        radacina = self.radacina()
        if radacina != tinta:
            self.verifica_dosare(radacina)
            # rename(2) face mutarea lui mv pe același volum într-o singură operație.
            muta(radacina, tinta)

    def schimba(self, plan, stare, inapoi):
        dosar = self.dosar_plan(stare)
        for f in plan["fisiere"]:
            cale = Path(f["cale"])
            if not inapoi:
                cale = self.cai.dupa_mutare(cale)
            vechi = (dosar / f["copie"]).read_bytes()
            cere(amprenta(vechi) == f["inainte"], f"Copie de siguranță alterată pentru {cale}.")
            extern = not Path(f["cale"]).is_relative_to(self.veche)
            date, mod = citeste_fisier(cale) if not extern or exista(cale) else (b"", f["mod"])
            sha = amprenta(date)
            deviat = sha not in (f["inainte"], f["dupa"])
            if deviat and inapoi and extern and exista(cale):
                scrie(dosar / (f["copie"].removesuffix(".inainte-de-mutare") + ".dupa-mutare"), date)
            cere(not deviat or (inapoi and (f["dinamic"] or extern)), f"Fișier editat între timp: {cale}")
            nou = (inverseaza(self.cai, date) if deviat and f["dinamic"] else vechi) if inapoi else self.cai.rescrie(vechi)
            mod_parinte = f["mod_parinte"]
            try:
                if date != nou or not exista(cale):
                    if mod_parinte is not None:
                        cale.parent.chmod(mod_parinte | stat.S_IWUSR)
                    scrie(cale, nou, mod if deviat and f["dinamic"] else f["mod"])
            finally:
                # Se aplică și la reluare dacă procesul a murit între scriere și chmod.
                if mod_parinte is not None:
                    cale.parent.chmod(mod_parinte)

    def repara(self, plan, inapoi):
        def loc(cale):
            return Path(cale) if inapoi else self.cai.dupa_mutare(Path(cale))

        for principal, copii in plan["git"].items():
            git(loc(principal), "worktree", "repair", *(loc(copie) for copie in copii))
            for copie in copii:
                r = git(loc(copie), "rev-parse", "--show-toplevel")
                cere(Path(os.fsdecode(r.stdout.rstrip(b"\n"))) == loc(copie), f"Git nu vede copia {loc(copie)}.")

    def porneste(self, radacina, stare, sens):
        lansare = Lansare(self.cai, radacina)
        lansare.coada.elibereaza(self.dosar_plan(stare), sens)
        lansare.porneste()

    def inainte(self, stare):
        dosar = self.dosar_plan(stare)
        self.pas(stare, "salveaza-inventarul", lambda: self.salveaza_inventarul(stare))
        self.pas(stare, "opreste-vechi", lambda: Coada(self.veche).opreste(
            Lansare(self.cai, self.veche), dosar, "muta"))
        self.pas(stare, "pregateste", lambda: self.pregateste(stare))
        plan = citeste(self.dosar_plan(stare) / "plan.json")
        self.pas(stare, "muta-dosarul", lambda: self.muta_dosar(self.noua))
        self.pas(stare, "rescrie", lambda: self.schimba(plan, stare, inapoi=False))
        self.pas(stare, "repara-git", lambda: self.repara(plan, inapoi=False))
        self.pas(stare, "pregateste-pornirea", lambda: None)
        self.pas(stare, "porneste-nou", lambda: self.porneste(self.noua, stare, "muta"))
        print(f"Dosarul este la {self.noua}. Coada a pornit fără planificare. Urmează proba din Atelier.md.")

    def pregateste_revenirea(self, plan, stare):
        radacina = self.radacina()
        for f in plan["fisiere"]:
            cale = Path(f["cale"])
            if radacina == self.noua:
                cale = self.cai.dupa_mutare(cale)
            if not Path(f["cale"]).is_relative_to(self.veche) or f["dinamic"]:
                continue
            date, _ = citeste_fisier(cale)
            cere(amprenta(date) in (f["inainte"], f["dupa"]),
                 f"Salvează și reconciliază editările înainte de revenire: {cale}")
        if radacina == self.veche or "pregateste-pornirea" in stare["pasi"]:
            Coada(radacina).opreste(Lansare(self.cai, radacina), self.dosar_plan(stare), "revino")
        punte_noua = punte(self.cai.acasa, self.noua)
        if "pregateste-pornirea" in stare["pasi"] and exista(punte_noua):
            cere(punte_noua.is_dir() and not punte_noua.is_symlink(), f"Dosar de punte nesigur: {punte_noua}")
            copie = self.dosar_plan(stare) / "punte-dupa-mutare"
            # Git poate fi pe alt volum decât HOME în configurații neobișnuite.
            cere(not exista(copie) and punte_noua.stat().st_dev == copie.parent.stat().st_dev,
                 f"Nu pot arhiva puntea {punte_noua}.")
            muta(punte_noua, copie)

    def stare_noua(self, plan):
        _, pueue, _ = configuratie_pueue(self.veche)
        deja = {Path(f["cale"]) for f in plan["fisiere"]}
        cai = [pueue / "state.json", *(self.veche / STARE).glob("*/stare.json")]
        for cale in cai:
            if cale not in deja and cale.is_file():
                date, mod = citeste_fisier(cale)
                nou = inverseaza(self.cai, date)
                if date != nou:
                    scrie(cale, nou, mod)

    def revino(self, stare):
        fisier = self.dosar_plan(stare) / "plan.json"
        plan = citeste(fisier) if "pregateste" in stare["pasi"] else {"git": {}, "fisiere": []}
        self.pas(stare, "opreste-pentru-revenire", lambda: self.pregateste_revenirea(plan, stare))
        self.pas(stare, "readuce-dosarul", lambda: self.muta_dosar(self.veche))
        self.pas(stare, "restaureaza-fisierele", lambda: self.schimba(plan, stare, inapoi=True))
        self.pas(stare, "restaureaza-caile-din-stare", lambda: self.stare_noua(plan))
        self.pas(stare, "repara-git-la-revenire", lambda: self.repara(plan, inapoi=True))
        self.pas(stare, "porneste-vechi", lambda: self.porneste(self.veche, stare, "revino"))
        dosar = self.dosar_plan(stare)
        muta(self.jurnal, dosar / "incheiat.json")
        print(f"Dosarul a revenit la {self.veche}. Coada a pornit fără planificare.")


def citeste_fisier(cale):
    st = cale.lstat()
    cere(stat.S_ISREG(st.st_mode) and cale.resolve() == cale and st.st_nlink == 1
         and st.st_uid == os.getuid(), f"Fișier nesigur pentru rescriere: {cale}")
    return cale.read_bytes(), stat.S_IMODE(st.st_mode)


def cai_text(cai, cale):
    return cai.model.search(citeste_fisier(cale)[0]) is not None


def verifica(cai, numar_ciorna, numar_rezultat, numar_publicat):
    radacina = Mutare(cai).radacina()
    lansare = Lansare(cai, radacina)
    stari = radacina / STARE
    adresa = citeste(stari / "panou.json")["adresa"]
    cere(re.fullmatch(r"http://127\.0\.0\.1:[0-9]+/?", adresa), f"Adresă neașteptată pentru panou: {adresa}")
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with client.open(adresa.rstrip("/") + "/date", timeout=10) as r:
        panou = json.load(r)
    cere(any(str(c["sarcina"]) == numar_ciorna for c in panou["ciorne"]),
         f"Ciorna {numar_ciorna} lipsește din panou.")
    apeluri = [
        {"id": 0, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}},
        {"id": 1, "method": "tools/call", "params": {"name": "stare", "arguments": {}}},
    ]
    numere = [numar_rezultat] if numar_publicat is None else [numar_rezultat, numar_publicat]
    for nr in numere:
        apeluri.append({"id": len(apeluri), "method": "tools/call",
                       "params": {"name": "sarcina", "arguments": {"numar": nr}}})
    intrare = "".join(json.dumps(dict(a, jsonrpc="2.0")) + "\n" for a in apeluri).encode()
    r = comanda(sys.executable, "-B", lansare.dirijor.with_name("mcp_cognito.py"), "--doar-citire",
                env=lansare.mediu, intrare=intrare)
    raspunsuri = {r["id"]: r for r in map(json.loads, r.stdout.splitlines())}
    for apel in apeluri:
        raspuns = raspunsuri.get(apel["id"], {})
        cere("result" in raspuns and not raspuns["result"].get("isError"), f"Citirea MCP a eșuat: {apel}.")
    for id_, nr in enumerate(numere, start=2):
        sarcina = json.loads(raspunsuri[id_]["result"]["content"][0]["text"])
        rezultat = stari / nr / "rezultat.md"
        cere((sarcina.get("stare") or {}).get("faza") == "publicat" and rezultat.stat().st_size > 0,
             f"Rezultatul {nr} nu este publicat.")
    print("Panoul, ciorna și citirea MCP răspund. Rezultate publicate și lizibile: " + ", ".join(numere) + ".")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("actiune", choices=("inventar", "muta", "revino", "verifica"))
    parser.add_argument("--destinatie", type=Path, default=Path.home() / "Medicina")
    parser.add_argument("--proba", action="store_true", help="verifică mutarea și afișează planul fără scrieri")
    parser.add_argument("--ciorna", help="numărul unei ciorne vizibile în panou")
    parser.add_argument("--rezultat", help="numărul unui rezultat publicat înainte de mutare")
    parser.add_argument("--publicata", help="numărul lucrării de probă publicate după mutare")
    args = parser.parse_args()
    numere = (args.ciorna, args.rezultat, args.publicata)
    if args.actiune == "verifica":
        if not (args.ciorna and args.rezultat and all(n is None or NUMAR.fullmatch(n) for n in numere)):
            parser.error("verifica cere --ciorna și --rezultat; acceptă și --publicata.")
    elif any(numere):
        parser.error("--ciorna, --rezultat și --publicata se folosesc cu verifica.")
    if args.proba and args.actiune != "muta":
        parser.error("--proba se folosește cu muta.")
    acasa = Path.home().resolve()
    destinatie = args.destinatie.expanduser().absolute()
    try:
        cere(destinatie == destinatie.resolve(), f"Destinația trebuie să fie o cale canonică: {destinatie}")
        cai = Cai(acasa, destinatie)
        mutare = Mutare(cai)
        if args.actiune == "inventar" or args.proba:
            raport = inventar(cai)
            if args.proba:
                raport["joburi_neincepute"] = mutare.proba(raport)
            print(json.dumps(raport, ensure_ascii=False, indent=2))
        elif args.actiune == "verifica":
            verifica(cai, *numere)
        else:
            mutare.operatiune(inapoi=args.actiune == "revino")
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as e:
        print(f"Mutare Medicina: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
