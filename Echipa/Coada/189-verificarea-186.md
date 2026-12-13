Depinde de: 186
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Model: claude-fable-5-2
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 189: Verificarea de la alt furnizor a lucrării 186 (ramura unită și scriptul de mutare și de revenire)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic. Lucrezi într-o clonă nouă a clonei lui Codex: `git clone Lucru/atelier-175/cognito Lucru/atelier-189/cognito`, pe ramura `atelier` (Git-ul în afara lui Cognito, dacă sandboxul o cere; spui calea în raport). Nu atingi coada reală, `Sistem/`, `Harta/`, `Materii/` și nici `Echipa/` din Cognito real. Scriptul de mutare îl rulezi doar pe copii.

**De ce.** Codex (186) a unit ramurile `atelier-175` și `atelier-179` și a scris mutarea atelierului ca script (`Echipa/muta_atelier.py`: `muta`, `revino`, `--proba`). E pasul care schimbă locul cozii reale, deci îl verifică alt furnizor înainte ca Octopus să-l ruleze cu acordul lui Andrei.

**Ce verifici**, cu probe pe copii, nu din citit:
1. **Unirea:** nimic din `atelier-179` (`f7811a3`, `00e2410`) și nimic din `atelier-175` (până la `8ecb45c`) nu s-a pierdut; probele fiecărei ramuri trec pe ramura unită.
2. **Mutarea:** după `muta`, atelierul se poate scrie, are codul nou, vechea `Echipa/` e blocată, o lucrare trece prin atelier, iar `Sistem/`, `Harta/`, `Materii/` sunt neatinse (comparate fișier cu fișier).
3. **Revenirea:** după `revino`, totul e identic cu starea dinainte și o lucrare trece prin vechea `Echipa/`.
4. **Stricăciuni căutate:** `muta` de două ori; oprire forțată la fiecare pas, apoi `muta` din nou sau `revino`; coadă sau lucrare pornită în timpul mutării; cale cu spații; drepturi lipsă. Cauți o stare din care nu se mai poate nici înainta, nici întoarce.
5. Suita.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
