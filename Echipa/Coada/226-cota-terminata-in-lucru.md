Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 226: Cota se termină în mijlocul lucrării (la unul sau la amândoi agenții): reluarea fără dublări, clona pe jumătate și 429 nerecunoscut

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, pe o ramură nouă `cota`, pornită din `aplicare` dacă există, altfel din `final`. Nu atingi coada reală.

**De ce (problemă anticipată).** După mutare, coada va consuma cotele până aproape de zero (echilibrarea consumului). Pe 12.12 s-au văzut: „exceeded retry limit, last status: 429” nerecunoscut ca limită; o limită doar pe Fable tratată ca limită pe tot agentul (210 o repară).

**Ce faci.**
1. Toate felurile în care Claude Code și Codex CLI spun că s-a terminat cota sau că serverul e supraîncărcat (din documentație și din jurnalele reale din `Echipa/Coada/stare/`), cu textul exact; regex-ul dirijorului față de ele.
2. Lucrarea oprită de limită la jumătate: ce se întâmplă cu clona, cu commiturile parțiale, cu raportul lipsă; reluarea pornește de unde a rămas sau de la zero, și e sigur?
3. Amândoi agenții la limită în același timp: coada stă corect, panoul spune până când, nimic nu se pierde.
4. Repari pe clonă recunoașterea (cu probe pentru fiecare text); restul enumeri.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
