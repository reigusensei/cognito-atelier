#!/bin/bash
# Compatibilitate pentru comenzile existente. Execuția trece prin Pueue.
set -e
echipa=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
exec python3 "$echipa/dirijor.py" adauga "$@"
