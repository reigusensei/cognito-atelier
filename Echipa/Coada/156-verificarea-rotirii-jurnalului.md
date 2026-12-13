Lucrător: codex
Fel: verificare-cod
Efort: medium
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem

# Sarcina 156: verificarea rotirii jurnalului (154), de la alt furnizor, înainte să pornească singură

Excepție de la regulile comune: modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic.

Citești: `Echipa/Coada/154-rotirea-jurnalului.md`; raportul sarcinii 154 din `Echipa/Jurnal.md` (12.12, 16:15); din `Echipa/dirijor.py`: `roteste_jurnalul`, `_roteste_jurnalul`, `ocupat_pentru_jurnal`, `roteste_la_veghe`, `comite_jurnalul`, `bucati_jurnal`, `mutabila`; probele `ProbeJurnal` din `Echipa/test_dirijor.py`.

**De ce.** Rotirea mută intrări din jurnalul echipei și va rula singură, o dată pe zi, din veghe. A scris-o Claude; înainte să fie pornită, o verifică alt furnizor. Cerința lui Andrei: nu se pierde nicio intrare, nici la trecerea duminică–luni, nici când un agent scrie în timpul rotirii.

**Ce verifici**, cu probe pe o copie a jurnalului adevărat (`--dosar` în `/tmp`, cu `--acum` pus în viitor), nu din citit:
1. După rotire, fiecare intrare dinainte e în jurnal sau într-o arhivă, o singură dată, cu textul neschimbat octet cu octet; capul jurnalului și „Rezumatul discuțiilor închise” sunt neatinse.
2. Pragul: o intrare cu ora exact la 7 zile, una cu un minut înainte și una cu un minut după; duminică 23:59 și luni 00:00; titlurile fără oră și cele fără dată citibilă.
3. O intrare adăugată în jurnal în timpul rotirii nu se pierde (rotirea renunță sau o păstrează).
4. Oprire forțată între scrierea arhivei și scrierea jurnalului, apoi rotire din nou: nimic pierdut, nimic dublat.
5. Două rotiri la rând și două rotiri pornite deodată: a doua nu schimbă nimic.
6. Cauți un caz în care se poate pierde sau dubla o intrare: titluri neobișnuite, o intrare care conține rânduri ce încep cu `## `, blocuri de cod cu `## ` în ele, sfârșit de fișier fără rând nou, arhivă existentă stricată.

Raportul în jurnal, pe puncte, cu „dovedit / infirmat / neverificat” și, la final, un singur rând: „e sigur să pornească singură: da / nu, din cauza …”. Pe jurnalul adevărat nu rulezi rotirea. Lucrezi după `_comun.md`.
