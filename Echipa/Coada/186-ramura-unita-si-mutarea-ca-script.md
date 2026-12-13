Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 186: Ramura unită a atelierului și mutarea cu drum de întoarcere, ca script probat pe copii

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, `Lucru/atelier-175/cognito`. Nu atingi coada reală, `Sistem/`, `Harta/`, `Materii/` și nici `Echipa/` din Cognito real. Nu muți nimic real.

**De ce.** Verificarea ta (182, jurnal 21:04) a infirmat pașii de mutare și de revenire scriși de mână în `Echipa/Atelier.md` (ramura `atelier-179`): la pasul 4, al doilea `rsync -a` readuce dirijorul vechi și copiază drepturile fără scriere peste atelier; la revenire, copierea dinaintea lui `git revert` împiedică restaurarea. Ai găsit și singurul conflict dintre ramuri, în `Echipa/Atelier.md`, pașii 2–4. Mutarea reală o face Octopus, cu acordul lui Andrei; trebuie să fie o singură comandă, probată, cu întoarcere sigură.

**Ce faci.**
1. **Ramura unită.** Aduci `atelier-179` (`f7811a3`, `00e2410`; clona `Lucru/atelier-176/cognito`, Git-ul în `/private/tmp/claude-501/c176.git`) în clona ta cu `git fetch`, ca să nu mai stea doar în `/tmp`, și faci ramura `atelier` din `atelier-175` (`8ecb45c`) unită cu ea, fără să rescrii commituri. În `Atelier.md` reunești lista fișierelor de import JSON, `predare.py`, `pregateste.py` și blocarea vechii `Echipa/`.
2. **Mutarea ca script:** `Echipa/muta_atelier.py`, cu `muta`, `revino` și `--proba` (spune ce ar face, fără să scrie). Face tot ce cer pașii din `Atelier.md`, în ordinea corectă, și repară cele două defecte de mai sus. Refuză dacă rulează coada sau o lucrare. Fiecare pas verifică rezultatul înainte de următorul; la o eroare se oprește și spune cum se revine. `Atelier.md` rămâne scurt și trimite la script.
3. **Probe pe copii**, cu agenți simulați: după `muta`, atelierul se poate scrie, are codul nou, vechea `Echipa/` e blocată și o lucrare trece prin atelier; după `revino`, vechea `Echipa/` merge și o lucrare trece prin ea, iar fișierele sunt identice cu cele dinainte; `muta` de două ori la rând nu strică nimic; `muta` întrerupt la mijloc (oprire forțată) se poate termina sau întoarce. Suita, pe ambele versiuni de Python/SQLite.

**Limite.** Fără alte schimbări în dirijor. Defectul de publicare din raportul tău (fișier nedeclarat scris în atelier, jurnalul atelierului necomis) îl repară Claude în lucrarea 184; nu-l atingi.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
