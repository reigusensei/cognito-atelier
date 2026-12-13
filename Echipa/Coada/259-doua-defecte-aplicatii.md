Dosar: ~/Desktop/Medicina/Cognito
Efort: medium
Lucrător: claude
Construiește: ambele

# Sarcina 259: Două defecte în aplicații: revizia veche pe SQLite 3.55 și titlul cărții în locul „autor an”

Lucrezi după `_comun.md`. Citești: `../Tyto-nou/AGENTS.md` și `Aplicatia/AGENTS.md` („Cum lucrăm”, „Testele”). Instalarea o face dirijorul după `REZULTAT: făcut`; tu construiești doar cu `--fara-instalare`. Datele le citești dintr-o copie în `/tmp`.

1. **Revizia veche pe SQLite 3.55.** Verificarea 177 (Codex) a dovedit că expresia folosită de Tyto și Tyto nou pentru o încercare pe o revizie veche dă `TypeError` dacă SQLite 3.55 a salvat variantele ca text. Locul: citirea din `item_revizii` în `../Tyto-nou/fisiere.js` (în jur de r. 314) și în `Aplicatia/fisiere.js` (în jur de r. 310). Repari în ambele, cu o probă care pică înainte: o copie a bazei în care variantele unei revizii vechi sunt salvate ca text, ca la SQLite 3.55, și o încercare pe acea revizie. Istoricul se citește fără eroare, iar cheia e aceeași.
2. **Titlul cărții** (hotărât de Andrei: doar afișarea, datele rămân neschimbate). În Tyto nou, oriunde apare trimiterea la carte după autor și an („Pascanu 2005, p. 34”), se arată titlul din `surse.titlu` („Aplicații practice în genetica umană, p. 34”). Dacă sursa nu se găsește în registru, rămâne textul de acum. Probă nouă în `test_nou.cjs`.

Gata când `test_nou.cjs`, `test_paritate.cjs` (3/3) și testele registrului din ambele aplicații trec; în raport dai testele înainte și după.

Raportul în jurnal, cel mult 8 rânduri. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
