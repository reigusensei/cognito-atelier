Lucrător: claude
Efort: medium
Doar citire: da
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Atelier
Depinde de: 354
Schimbă: Echipa/Jurnal.md

# Sarcina 355: Verificarea de la alt furnizor a lotului de mărunte al dirijorului (354)

Lucrezi după `_comun.md`; modifici doar raportul. Cel mult 60 de minute. Regula „Verificările și livrările”: un defect oprește livrarea doar cu dovadă (reproducere și ce se pierde).

Pe commitul sarcinii 354, într-o copie, cu o coadă de test: (1) o lucrare al cărei commit nu poate ajunge pe `main` (conflict) nu devine „publicat”, ci „De decis”; cu `main` mișcat, merge-ul se face și `merge-base --is-ancestor` e adevărat înainte de „publicat”; la fel pe un worktree ca `Tyto-nou`; (2) o copie străină în `.claude/worktrees/` nu oprește publicarea; (3) mesajele importului numesc Cognito; (4) cu două ferestre de cotă (Codex 82 % expiră mai devreme, Claude 60 %), `Eligibili: codex, claude` dă Codex; cauza din raport e plauzibilă față de `stare.json` al lui 349/350; (5) comanda Codex are `-m` și la `Tip:`; (6) textul 429 din 12.12 e tratat ca supraîncărcare trecătoare, nu ca limită de cont; toate testele trec (`test_dirijor.py`, `test_atelier.py`, `test_import_json_copie.py`, `test_impartire.py`).

Raportul în `raport.md`, cel mult 8 rânduri, cu rândul final „se poate aplica: da / nu, din cauza …”. `PENTRU ANDREI: nimic nou`. Apoi `REZULTAT:`.
