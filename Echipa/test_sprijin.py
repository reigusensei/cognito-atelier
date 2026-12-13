"""Căile și depozitele temporare folosite de probele Echipa."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import dirijor


ECHIPA_SURSA = Path(__file__).resolve().parent
COGNITO_SURSA = Path(os.environ.get("COGNITO_ROOT") or ECHIPA_SURSA.parent).expanduser().resolve()
SISTEM = ECHIPA_SURSA.parent / "Sistem"
if not SISTEM.is_dir():
    SISTEM = COGNITO_SURSA / "Sistem"
FARA_SISTEM = "Proba cere scripturile din Sistem/. Setează COGNITO_ROOT la Cognito."

ECHIPA_PROBA = ECHIPA_SURSA
if dirijor.in_atelier() and dirijor.SCRIPT.parent == ECHIPA_SURSA:
    # Comenzile și instanțele de test lucrează pe propriile copii, fără marcajul
    # operațional. Probele de rutare pun explicit marcajul în fixture-ul lor.
    _temporar = tempfile.TemporaryDirectory(prefix="cognito-cod-proba-")
    ECHIPA_PROBA = Path(_temporar.name) / "Echipa"
    ECHIPA_PROBA.mkdir()
    for nume in ("dirijor.py", "mcp_cognito.py", "predare.py", "punte_mcp.py", "panou.html", "modele.json",
                 "estimari.py", "impartire.py"):
        shutil.copyfile(ECHIPA_SURSA / nume, ECHIPA_PROBA / nume)
    dirijor.SCRIPT = ECHIPA_PROBA / "dirijor.py"


def executa(*args, cwd=None, env=None, ok=0):
    r = subprocess.run(args, cwd=cwd, env=env, text=True, capture_output=True, timeout=30)
    if r.returncode != ok:
        raise AssertionError(f"{args}: {r.returncode}\n{r.stdout}\n{r.stderr}")
    return r.stdout


def git(repo, *args):
    return executa("git", "-C", str(repo), *args).strip()


def init_git(repo):
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.name", "Probă Cognito")
    git(repo, "config", "user.email", "proba@cognito.invalid")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "Pornirea probei")
