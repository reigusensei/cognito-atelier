Depinde de: 179, 180
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 182: Verificarea de la alt furnizor a lucrării 179 (căile rămase, atelierul în Medicina/Atelier, drepturile agenților)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic. Lucrezi într-o clonă nouă a clonei lui Claude: `git clone Lucru/atelier-176/cognito Lucru/atelier-182/cognito` (Git-ul ei e în `/private/tmp/claude-501/c176.git`, după fișierul `.git` al clonei; commiturile lucrării 179: `f7811a3`, `00e2410`), pe ramura `atelier-179`. Nu atingi coada reală, `Sistem/`, `Harta/`, `Materii/` și nici `Echipa/` din Cognito real.

**De ce.** Andrei vrea echipa paralelă fără să renunțe la verificări (`Echipa/De_facut.md`, „REGULA” și „Ordinea de acum”). Claude (179) a mutat pe `COGNITO_ROOT` căile rămase în `Echipa/predare.py` și `Sistem/pregateste.py`, a pus atelierul în `~/Desktop/Medicina/Atelier`, a dat agenților drept de scriere acolo și a completat pașii mutării din `Echipa/Atelier.md`, cu blocarea vechiului `Cognito/Echipa`. Raportul lui e în jurnal.

**Ce verifici**, cu probe pe copii, nu din citit:
1. Nicio cale nu mai rămâne legată de `radacina/Echipa` când atelierul stă separat; fără `COGNITO_ROOT` totul merge ca acum; cu `--dosar` și fără setare, dirijorul nu mai lucrează în tăcere pe `Cognito/Echipa`.
2. Drepturile de scriere: fiecare agent (Claude, Codex, Gemini/agy) poate scrie în atelier și în ce îi permite sarcina, iar restrângerile la `Sistem/`, `Harta/`, `Materii/` rămân la fel de stricte. Cauți o cale prin care un agent scrie unde n-are voie.
3. Pașii mutării: compleți, în ordine, cu blocarea vechiului `Echipa/` și cu drum de întoarcere.
4. Ramura `atelier-179` și ramura `atelier-175` (178, 180, ale tale) se unesc fără conflicte; dacă nu, ce se ciocnește.
5. Suita.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
