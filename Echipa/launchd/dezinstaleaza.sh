#!/bin/bash
set -euo pipefail

domeniu="gui/$(id -u)"
eticheta=ro.cognito.coada
if [[ $# -eq 2 && $1 == --proba ]]; then
    proba="$(cd -- "$(dirname -- "$2")" && pwd -P)"
    eticheta="$(/usr/libexec/PlistBuddy -c 'Print Label' "$2")"
    if [[ ! $eticheta =~ ^ro\.cognito\.coada\.proba\.[a-zA-Z0-9]+$ ]]; then
        echo 'Pentru probă folosește eticheta ro.cognito.coada.proba.<nume>.' >&2
        exit 2
    fi
    destinatie="$proba/LaunchAgents"
elif [[ $# -eq 0 ]]; then
    destinatie="$HOME/Library/LaunchAgents"
else
    echo "Utilizare: $0 [--proba fisier.plist]" >&2
    exit 2
fi

if /bin/launchctl print "$domeniu/$eticheta" >/dev/null 2>&1; then
    /bin/launchctl bootout "$domeniu/$eticheta"
fi
/bin/rm -f -- "$destinatie/$eticheta.plist"
