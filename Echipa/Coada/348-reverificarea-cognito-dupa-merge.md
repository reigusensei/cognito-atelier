Lucrător: codex
Efort: low
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 341, 343, 346
Construiește: tyto-nou

# Sarcina 348: Reverificarea lui 344 după aducerea lui 343 pe `main` în atelier; la „da”, dirijorul instalează Cognito.app

Lucrezi după `_comun.md`; e o verificare: nu schimbi niciun fișier în afară de raport. Cel mult 20 de minute. Verificarea 344 (raportul în `Echipa/Coada/stare/344/raport.md`) a găsit un singur motiv de „nu”: commitul lui 343 (`547f012`) era doar pe `worktree-sarcina-343`, nu pe `main`. Octopus l-a adus pe `main` la 13:40 (merge `175b626`). Restul verificării 344 (341, 346, testele) rămâne valabil; nu-l repeți.

1. În `~/Desktop/Medicina/Atelier`, pe `main`: `git log --oneline -3` conține merge-ul `175b626`; `grep -n "TYTO_PROCESE = " Echipa/dirijor.py` arată `("Tyto", "Tyto nou", "Cognito")`; `APLICATII["tyto-nou"][0]` e „Cognito”.
2. Pe o copie: `python3 Echipa/test_dirijor.py -k 343` (sau testul `test_343_dirijorul_cunoaste_cognito`) trece.
3. `git status` în atelier nu arată `Echipa/dirijor.py` modificat necomis.

Raportul în `raport.md`, cel mult 5 rânduri, cu rândul final „se poate instala: da / nu, din cauza …”. **Dacă verdictul e „nu”**, ultima linie e `REZULTAT: nefăcut — se poate instala: nu, …`. La „da”: `PENTRU ANDREI:` aplicația Cognito se instalează când închizi Tyto nou; după aceea o deschizi din Applications (Tyto nou rămâne și ea până la curățenie). Apoi `REZULTAT: făcut`.
