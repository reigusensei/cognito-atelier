Depinde de: 204
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 205: Verificarea de la alt furnizor a lucrării 204 (ce lasă în urmă `revino`)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic. Clonă nouă: `git clone Lucru/atelier-204/cognito Lucru/atelier-205/cognito`, pe ramura `muta-dupa` (Git-ul în afara lui Cognito, dacă sandboxul o cere). Refolosești uneltele tale din `Lucru/atelier-197/proba/`. Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Codex (204) a schimbat `Echipa/muta_atelier.py` ca `revino` să nu mai lase în urmă cod, configurări sau fișiere temporare. E scriptul care mută și întoarce coada reală.

**Regula de triere:** „nu” doar pentru ce poate pierde date sau progres, bloca mutarea ori întoarcerea, sau împiedica lucrul în atelier; restul pe lista „de reparat”.

**Ce verifici**, pe copii: cele trei cazuri din 197 nu mai apar; opriri forțate la fiecare pas care scrie al lui `muta` și `revino`, apoi reluare sau întoarcere; nicio stare fără ieșire; datele (`Sistem/` în afara scripturilor, `Harta/`, `Materii/`, baza tabel cu tabel) identice după `muta`, o lucrare și `revino`. Suita, pe ambele versiuni.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, lista „de reparat” și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
