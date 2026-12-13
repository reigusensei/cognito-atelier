Depinde de: 191
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Model: claude-fable-5-2
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 192: Verificarea de la alt furnizor a lucrării 191 (reparațiile importului JSON)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic. Lucrezi într-o clonă nouă a clonei lui Codex: `git clone Lucru/atelier-175/cognito Lucru/atelier-192/cognito`, pe ramura `atelier-191` (Git-ul în afara lui Cognito, dacă sandboxul o cere; spui calea în raport). Refolosești probele tale din `Lucru/atelier-181/`. Nu atingi coada reală, `Sistem/`, `Harta/`, `Materii/` și nici `Echipa/` din Cognito real.

**De ce.** În verificarea 181 ai infirmat importul JSON (178): ștergeri neprotejate, scripturi care nu pornesc în copie, poziții dublate, reordonare pierdută, fereastra de citire și un răspuns rămas fără termen după o oprire forțată. Codex le-a reparat în 191 (șapte puncte, câte un commit). E codul care apără progresul lui Andrei din Tyto.

**Ce verifici**, cu probe pe copii ale datelor actuale, nu din citit:
1. Fiecare dintre cele șapte puncte din sarcina 191: cazul tău de atunci nu mai trece, pe ambele versiuni de Python/SQLite.
2. Cauți din nou o cale prin care o lucrare pierde, dublează sau suprascrie o intrare ori atinge progresul: ștergere mascată (un termen „redenumit”, un lot golit, un fișier înlocuit cu unul gol sau stricat), două lucrări simultane, Tyto care scrie în timpul importului doar-SQLite, oprire forțată în fiecare punct al publicării urmată de pornirea lui Tyto.
3. Regula „Tyto închis la importul cu JSON”: importul chiar așteaptă; cel doar-SQLite nu; lucrul pe copii nu așteaptă.
4. Ramura se unește cu `atelier-184` (Claude, 184) fără conflicte în `Echipa/dirijor.py`; dacă nu, ce se ciocnește.
5. Suita.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
