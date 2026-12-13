Dosar: ~/Desktop/Medicina/Cognito
Efort: medium
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 229: Actualizările uneltelor (Claude Code, Codex CLI, Pueue, CodexBar, ccusage): probe de contract pe ce citește dirijorul și o comandă care le verifică

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, pe o ramură nouă `unelte`, pornită din `aplicare` dacă există, altfel din `final`. Nu actualizezi nicio unealtă.

**De ce (problemă anticipată).** Dirijorul citește ieșirea a cinci unelte care se actualizează singure. O schimbare de format (alt JSON la `pueue status`, alt text la limită, alt câmp în CodexBar) oprește coada sau dă cote greșite fără niciun semnal.

**Ce faci.**
1. Inventarul: fiecare loc din dirijor, panou și punte care citește ieșirea unei unelte, cu formatul presupus.
2. Probe de contract cu ieșiri reale salvate (din `Echipa/Coada/stare/` și din jurnale), plus variante modificate: dirijorul trebuie să spună clar „format necunoscut la X”, nu să ghicească.
3. Pe clonă: `dirijor.py unelte`, care arată versiunile instalate și dacă formatele se potrivesc, și un card în panou când nu.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
