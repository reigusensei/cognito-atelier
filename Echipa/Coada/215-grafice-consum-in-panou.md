Depinde de: 213
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 215: Graficele de consum și de cotă în panou (uPlot, local), pe ramura de după mutare

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, pe o ramură nouă `grafice`, pornită din `aplicare` (212). Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Andrei a cerut (12.12) panou fidel, cu statistici, și estimarea vie, care se vede doar în timp; Codex a propus uPlot (jurnal, 13.12, 03:29). Andrei vrea să vadă cum se consumă cotele și cât lucrează fiecare agent.

**Ce faci.**
1. În panou, o secțiune nouă, fără să schimbi restul aspectului: cota fiecărui agent în timp, pe fiecare fereastră (din `cote.jsonl`), cu resetările marcate; minutele de lucru și minutele libere cu lucrări la rând, pe agent și pe zi (din `Consum.tsv` și din așteptări); abaterea estimărilor în timp (din `estimari.jsonl`, dacă există).
2. uPlot inclus local (fără rețea, fără CDN), cu licența lui; pagina merge și cu fișiere lipsă sau goale.
3. Doar afișare: nimic nou nu pornește, nu oprește și nu scrie.
4. Probe pe date copiate (fără socket) și pe pagina generată; suita pe ambele versiuni.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
