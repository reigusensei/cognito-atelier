Depinde de: 212
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 213: Proba nativă și mutarea pornite de Octopus prin MCP: acțiuni fixe ale dirijorului, rulate pe Mac în afara sandboxului

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, pe o ramură nouă `nativ`, pornită din `aplicare` (212). Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Pe 12–13.12, proba nativă a trebuit rulată de Andrei în Terminal de trei ori, la ore târzii, iar mutarea îl așteaptă tot pe el: agenții și Octopus n-au voie la socketuri și nu pot rula programe pe Mac. Dirijorul rulează însă pe Mac, în afara sandboxului. Andrei a întrebat (13.12, 03:56) dacă Octopus nu poate rula singur proba și lua decizia.

**Ce faci.**
1. Acțiuni fixe ale dirijorului, fără parametri liberi: `proba-nativa` (rulează exact `Lucru/atelier-183/proba_nativa.py` cu interpretorul de sistem, cu Tyto verificat închis, și păstrează ieșirea și dovezile), `muta-proba` și `revino-proba` (doar `--proba`, nu schimbă nimic). Fiecare cu un singur rulaj odată și cu rezultatul în stare, la „De decis” și în panou.
2. Unelte MCP pentru ele, care cer acordul lui Andrei la fiecare apel, ca toate acțiunile; agenții din coadă nu le primesc.
3. `muta` și `revino` reale **nu** devin acțiuni: rămân comanda lui Andrei. Propui în raport, separat, dacă și cum ar putea deveni acțiuni cu acord explicit, cu riscurile.
4. Probe fără socket pentru partea de comandă și de stare; spui ce rămâne de probat nativ.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
