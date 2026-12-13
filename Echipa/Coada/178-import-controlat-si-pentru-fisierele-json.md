Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 178: Importul controlat extins la lexic.json, registrul Apis și date.json — pe clona lucrării 175

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, `Lucru/atelier-175/cognito`, pe ramura `atelier-175`, cu commituri noi, separate. Nu rescrii commiturile existente (`ae114ef`, `ab486b2`, `3b770ae`, `4d99b9a`): Claude le verifică în paralel (sarcina 176), în clona lui. Nu atingi `Sistem/` din Cognito real și nici coada care rulează.

**De ce.** Andrei vrea ca lucrările cu date să meargă în paralel, fără să piardă verificările și coerența (`Echipa/De_facut.md`, „REGULA” și „Ordinea de acum”). Lucrarea 175 a dat fiecărei lucrări copia ei de `cognito.db`, cu import controlat; în raportul tău de la 19:19 ai lăsat în afara mecanismului `Sistem/lexic.json`, `Sistem/registru_apis.json`, `Sistem/date.json` și `.copii/`. Cât timp acestea se scriu direct, lucrările care le ating țin banda de date și se așteaptă una pe alta. Tyto scrie și el `lexic.json` (progresul lui Andrei).

**Ce faci.**
1. Același model ca la baza SQLite: la pornire, lucrarea primește copia coerentă a fișierelor pe care le declară; lucrează doar pe ele; predă diferența față de instantaneu, la nivel de intrare (termen, dată, lot), nu de fișier întreg.
2. Importul, în același pas scurt din banda de date: verifică întâi că intrările atinse n-au fost schimbate în real după instantaneu (de altă lucrare sau de Tyto). Fără conflict, scrie atomic (fișier temporar, `fsync`, înlocuire) și rulează verificările existente ale fiecărui fișier. Cu conflict, nu scrie nimic, iar lucrarea ajunge la „De decis”, cu intrările numite. Dacă o lucrare atinge și baza, și fișierele, ori trece totul, ori nimic.
3. Progresul lui Andrei din `lexic.json` (răspunsuri, stări, rundă) nu se pierde și nu se suprascrie niciodată, nici când lucrarea atinge alte părți ale aceluiași fișier.
4. `.copii/`: spui dacă trebuie să intre în mecanism sau rămâne în grija dirijorului, cu argumentul.

**Probe** pe copii ale datelor actuale: două lucrări simultane pe intrări diferite din același fișier (ambele intră); două pe aceeași intrare (a doua ajunge la „De decis”); Tyto care scrie progres cât lucrează o lucrare (progresul rămâne); o lucrare cu bază + fișier care pică la fișier (nu se aplică nici baza). Suita existentă trece.

**Limite.** Fără alte schimbări în dirijor sau în aplicație. Defectele văzute în trecere le treci doar în raport. Dacă atingi limita cotei, lucrarea se amână singură și se reia.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile noi și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
