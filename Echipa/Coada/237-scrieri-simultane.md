Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 237: Scrieri simultane în același fișier (Octopus din claude.ai, panoul, dirijorul, agenții): fără pierderi și fără opriri false

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Clonă nouă: `git clone Lucru/atelier-175/cognito Lucru/atelier-237/cognito`, ramură nouă `scrieri`, pornită din `aplicare` dacă există, altfel din `final`. Nu atingi coada reală.

**De ce (problemă anticipată).** Pe 12–13.12, scrierile lui Octopus în `De_facut.md` și în `Echipa/Coada/` au oprit fals cel puțin zece publicări (ultima: 204, la 04:16). Ramura 184 rezolvă publicarea pentru Codex. Rămâne întrebarea: ce se întâmplă când doi scriu în același fișier în aceeași secundă (jurnalul, `tablou.json`, `limite.json`, `stare.json`, `De_facut.md`)?

**Ce faci.**
1. Fiecare fișier scris de mai mulți actori: cine scrie, cum (atomic sau nu, cu blocare sau nu).
2. Probe pe clonă cu scrieri simultane (procese paralele, mii de repetări): ce se pierde, ce se strică, ce oprire falsă apare.
3. Repari pe clonă scrierea atomică și blocarea unde lipsesc; pentru opririle false din cauza lui Octopus, verifici că ramura 184 le acoperă pe toate (și pentru Claude, nu doar pentru Codex) și spui ce mai lipsește.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
