#!/bin/bash
set -euo pipefail
umask 077

launchd_dir="$(cd -- "$(dirname -- "$0")" && pwd -P)"
domeniu="gui/$(id -u)"
eticheta=ro.cognito.coada
if [[ $# -eq 2 && $1 == --proba ]]; then
    proba="$(cd -- "$(dirname -- "$2")" && pwd -P)"
    sursa="$proba/$(basename -- "$2")"
    eticheta="$(/usr/libexec/PlistBuddy -c 'Print Label' "$sursa")"
    if [[ ! $eticheta =~ ^ro\.cognito\.coada\.proba\.[a-zA-Z0-9]+$ ]]; then
        echo 'Pentru probă folosește eticheta ro.cognito.coada.proba.<nume>.' >&2
        exit 2
    fi
    destinatie="$proba/LaunchAgents"
elif [[ $# -eq 0 ]]; then
    sursa="$launchd_dir/$eticheta.plist"
    destinatie="$HOME/Library/LaunchAgents"
else
    echo "Utilizare: $0 [--proba fisier.plist]" >&2
    exit 2
fi
tinta="$destinatie/$eticheta.plist"

if /bin/launchctl print "$domeniu/$eticheta" >/dev/null 2>&1 || [[ -e "$tinta" || -L "$tinta" ]]; then
    echo "Agentul există deja. Folosește întâi dezinstaleaza.sh." >&2
    exit 1
fi

mkdir -p -- "$destinatie"
if [[ $# -eq 2 ]]; then
    /bin/cp -n -- "$sursa" "$tinta"
else
    atelier="$(cd -- "$launchd_dir/../.." && pwd -P)"
    /usr/bin/python3 -B - "$sursa" "$tinta" "$atelier" <<'PY'
import os
from pathlib import Path
import plistlib
import sys

sursa, tinta, atelier = map(Path, sys.argv[1:])
cognito = Path(os.environ.get("COGNITO_ROOT") or atelier.with_name("Cognito")).expanduser().resolve()
if not (cognito / "Sistem").is_dir():
    sys.exit(f"COGNITO_ROOT trebuie să ducă la Cognito: {cognito}")

agent = plistlib.loads(sursa.read_bytes())
agent["ProgramArguments"][2] = str(atelier / "Echipa/dirijor.py")
mediu = agent["EnvironmentVariables"]
mediu["COGNITO_ROOT"] = str(cognito)
cai = (*os.get_exec_path(), "/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin")
mediu["PATH"] = ":".join(dict.fromkeys(cale for cale in cai if Path(cale).is_absolute()))
if os.environ.get("COGNITO_STARE"):
    mediu["COGNITO_STARE"] = str(Path(os.environ["COGNITO_STARE"]).expanduser().resolve())
jurnal = atelier / "Echipa/Coada/stare/launchd.log"
jurnal.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
agent["StandardOutPath"] = agent["StandardErrorPath"] = str(jurnal)
with tinta.open("xb") as f:
    plistlib.dump(agent, f)
PY
fi

/usr/bin/plutil -lint "$tinta"
if ! /bin/launchctl bootstrap "$domeniu" "$tinta"; then
    echo "Încărcarea a eșuat. Fișierul este la $tinta." >&2
    exit 1
fi
/bin/launchctl print "$domeniu/$eticheta"
