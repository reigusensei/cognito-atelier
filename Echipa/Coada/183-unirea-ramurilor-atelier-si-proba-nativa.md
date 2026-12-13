Depinde de: 181, 182
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 183: Unirea ramurilor atelier-175 și atelier-179 într-o singură ramură și proba nativă adusă la zi

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, `Lucru/atelier-175/cognito`. Nu atingi coada reală, `Sistem/`, `Harta/`, `Materii/` și nici `Echipa/` din Cognito real.

**De ce.** Lucrul pentru echipa paralelă stă pe două ramuri: `atelier-175` (a ta: 175, 177, 178, 180, până la `8ecb45c`) și `atelier-179` (a lui Claude: `f7811a3`, `00e2410`), în clona `Lucru/atelier-176/cognito`, al cărei Git e în `/private/tmp/claude-501/c176.git`, deci se poate pierde la o repornire a Mac-ului. Mutarea atelierului se face dintr-o singură ramură, probată întreagă. Citești rapoartele verificărilor 181 și 182 din `Echipa/Jurnal.md` înainte să începi.

**Ce faci.**
1. Unirea o face lucrarea 186 (ramura `atelier`, cu scriptul `Echipa/muta_atelier.py`); dacă ramura există, treci la pasul 2. Doar dacă lipsește: aduci `atelier-179` în clona ta cu `git fetch` (ca să nu mai stea doar în `/tmp`) și faci ramura `atelier`, din `atelier-175` unită cu `atelier-179`. Nu rescrii commiturile existente. Conflictele le rezolvi păstrând ambele comportamente; unde nu e limpede care e cel bun, te oprești la acel fișier și spui în raport.
2. Suita întreagă pe ramura unită, pe ambele versiuni de Python/SQLite.
3. Proba nativă la zi: pornind de la `Lucru/atelier-176/proba_nativa.py`, scrii `Lucru/atelier-183/proba_nativa.py`, pe ramura unită. Pe lângă ce probează deja, adaugă: o lucrare cu `Date separate:` (un fișier JSON), un import mixt (bază + JSON), o a doua trecere fără `-wal`/`-shm`, atelierul marcat cu `ATELIER_COGNITO.md` și refuzul dirijorului fără `COGNITO_ROOT`. Dacă scriptul `Echipa/muta_atelier.py` există, proba îl rulează pe copii: `muta`, o lucrare prin atelierul mutat, `revino`, o lucrare prin vechea `Echipa/`. Scriptul lucrează doar pe copii în `/tmp`, cu Pueue, panou și punte proprii, niciodată cu daemonul real; la sfârșit oprește doar ce a pornit și șterge copiile. Ultimul rând: `PROBA NATIVĂ: trece` sau `PROBA NATIVĂ: NU trece — …`.
4. Sandboxul tău refuză socketurile, deci proba o rulează Andrei: dai în raport comanda unică, pe un rând.

**Limite.** Defectele găsite de 181 și 182 nu le repari aici; le enumeri în raport, cu fișierul fiecăruia. Fără schimbări de protocol.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commitul unirii și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
