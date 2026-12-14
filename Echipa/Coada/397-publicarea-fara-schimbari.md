Eligibili: claude, codex
Fel: cod
Efort: medium
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Atelier
Schimbă: Echipa/dirijor.py, Echipa/mcp_cognito.py, Echipa/punte_mcp.py, Echipa/test_dirijor.py, Echipa/test_mcp_cognito.py

# Sarcina 397: „nimic de comis” nu mai oprește publicarea; unealta MCP `reia` primește `fara_commit` și `forteaza`

Lucrezi după `_comun.md`, în atelier, în copia ta. Schimbare minimă.

**De ce (14.12, 17:35, lucrarea 370).** Fișierele copiei erau deja în dosarul comun și în Git (aduse de 360 și comise de Octopus), așa că `git commit` a întors „no changes added to commit”, iar dirijorul a trimis lucrarea la „De decis” ca și cum commitul ar fi picat; singura ieșire e butonul „Fără commit” din panou, pe care Octopus nu-l are în MCP (`reia` n-are opțiuni). Lanțul c1 al explicațiilor (371–373) a stat din cauza asta.

1. La publicare: dacă după `git add` nu e nimic de comis pentru fișierele lucrării (diff --cached gol), publicarea continuă ca reușită, cu un rând în raport („nimic nou de comis: fișierele erau deja în Git”). Probă.
2. Unealta MCP `reia` primește două câmpuri opționale: `fara_commit` (bool, = `reia N --fara-commit`) și `forteaza` (bool, = `--forteaza`); `reia_dupa_control` rămâne. `unelte.json` din puntea instalată se actualizează la pornirea panoului (cum face azi). Probe în `test_mcp_cognito.py`.
3. Nimic altceva.

Raportul: diff-ul pe scurt, testele înainte și după, „panoul trebuie repornit; Claude Desktop recitește lista uneltelor la repornire”. `PENTRU ANDREI: nimic nou`. Apoi `REZULTAT:`.
