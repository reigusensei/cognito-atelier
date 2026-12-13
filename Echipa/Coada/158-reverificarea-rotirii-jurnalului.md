Lucrător: codex
Fel: verificare-cod
Efort: medium
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Depinde de: 157

# Sarcina 158: reverificarea rotirii jurnalului după reparație (157)

Excepție de la regulile comune: modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic.

Citești: raportul tău din sarcina 156 (jurnal, 12.12, 17:09); `Echipa/Coada/157-repara-rotirea-jurnalului.md` și raportul ei din jurnal; `git show` pe commitul ei; codul de rotire din `Echipa/dirijor.py` și probele lui din `Echipa/test_dirijor.py`.

**De ce.** În 156 ai arătat că rotirea poate pierde un raport scris în timpul ei și că schimbă textul arhivat. Claude a reparat-o (157). Rotirea pornește singură doar dacă reverificarea ta spune „da”.

**Ce verifici**, pe copii ale jurnalului adevărat (`--dosar` în `/tmp`, `--acum` în viitor), cu aceleași probe ca în 156 și cu cele noi care ți se par necesare:
1. Fiecare caz infirmat în 156 (punctele 1, 3, 4 și 6), reluat întocmai: scriitorul care ține jurnalul vechi deschis și scrie spre finalul rotirii; textul octet cu octet, cu finalul fără rând nou și spațiile de la sfârșit; titlul datat dintr-un bloc de cod și subtitlul datat din corp; arhiva cu finalul tăiat; intrările care diferă doar prin spații.
2. Cazurile dovedite în 156 (pragul duminică–luni, oprirea la mijloc, rotirile repetate și simultane) nu s-au stricat.
3. Dacă 157 a lăsat rotirea dezactivată pentru că nu poate garanta păstrarea unei intrări, spui dacă motivul e întemeiat și ce ar trebui schimbat la scriitori.
4. Suita `test_dirijor.py` întreagă, inclusiv proba `test_153_…`.

Raportul în jurnal, pe puncte, cu „dovedit / infirmat / neverificat” și, la final, un singur rând: „e sigur să pornească singură: da / nu, din cauza …”. Pe jurnalul adevărat nu rulezi rotirea. Lucrezi după `_comun.md`.
