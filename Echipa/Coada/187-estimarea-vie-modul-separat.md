Depinde de: 186
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 187: Estimarea vie a duratei și a consumului, ca modul separat care își măsoară singur abaterea

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, `Lucru/atelier-175/cognito`, pe o ramură nouă `estimari`, pornită din `atelier`. Scrii doar fișiere noi (`Echipa/estimari.py`, `Echipa/test_estimari.py`); nu schimbi `dirijor.py`, `panou.html` sau alt fișier existent (legarea de dirijor și de panou se face după mutare). Datele reale le citești din copii luate la început (`Echipa/Consum.tsv`, `Echipa/Coada/stare/cote.jsonl`); nu scrii nimic în Cognito real în afara raportului.

**De ce.** Andrei (12.12, 20:38 și 20:51, în `Echipa/De_facut.md`, „Echilibrarea consumului” și „Estimarea vie”) vrea să vadă în panou, în timp real: pe lucrare, cât mai durează și cât din cotă consumă; pe agent, când ajunge la 0% în ritmul de acum și dacă îi ajunge cota până la reset; pe coadă, când se termină ce e la rând. Estimarea trebuie să devină mai precisă cu fiecare lucrare și să-și arate abaterea măsurată. Tot ea va hotărî cui îi dă dirijorul o lucrare.

**Ce faci.**
1. **Estimarea:** din rulările trecute, pe (lucrător, model, fel sau tip, efort): minute, tokeni și procent de cotă (fereastra de 5 ore și cea săptămânală, din diferențele citirilor de cotă din jurul rulării). Cu puține rulări dai interval, nu cifră, și cobori pe o grupare mai largă (de pildă fără efort), spunând pe ce te-ai sprijinit. Rândurile cu `?` și rulările `neconfirmat`, `limita` sau `eroare` le tratezi explicit și spui cum.
2. **Pe agent și pe coadă:** din ultima citire de cotă și din ritmul recent, când ajunge agentul la 0% și dacă îi ajunge până la reset; pentru o listă de lucrări la rând, când se termină.
3. **Abaterea, măsurată:** probă mergând înainte pe istoric: pentru fiecare rulare trecută estimezi doar din rulările dinaintea ei și compari cu ce a ieșit. Raportezi abaterea mediană pe tot istoricul și pe ultimele 20 de estimări, pe fiecare mărime. Definești formatul în care, de acum, fiecare estimare și rezultatul ei se vor scrie într-un fișier (`estimari.jsonl`), ca precizia să se vadă în timp.
4. **Resetul lui Claude:** CodexBar îl dă doar ca text (`resetDescription`), fără `resetsAt`. Scrii funcția care scoate ora din text, cu probe pe cele două forme văzute azi: „Resets 10:20pm (Europe/Bucharest) · 3h 20m of 5h” și „Resets Dec 13 at 10am (Europe/Bucharest) · day 7 of 7”, plus miezul nopții, amiaza și trecerea în ziua următoare.
5. **Comanda:** `python3 Echipa/estimari.py arata` (tabel, pe înțelesul lui Andrei) și `--json` (pentru panou, mai târziu).

Spui cinstit unde datele nu ajung pentru o estimare.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, abaterile măsurate, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
