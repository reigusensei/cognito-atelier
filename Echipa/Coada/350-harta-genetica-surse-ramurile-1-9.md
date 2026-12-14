Eligibili: claude, codex
Fel: raport
Efort: medium
Dosar: ~/Desktop/Medicina/Cognito
Schimbă: Materii/Genetica medicala/Harta materiei.md

# Sarcina 350: Harta materiei (Genetică): rândul `Sursa:` cu paginile din carte pentru ramurile 1–9 (modulele 0–50)

Lucrezi după `_comun.md`. Schimbi un singur fișier: `Materii/Genetica medicala/Harta materiei.md`. Nu schimbi numerele, numele sau ordinea modulelor și nu scrii în `Sistem/`.

**De ce (Andrei, 14.12, 13:29: „capitolul III n-am idee să-l fi făcut”).** Ramurile 10–23 au rândul `Sursa: Pașcanu 2005, cap. V, p. 51–57 (PDF 54–60).`; ramurile 1–9 (modulele 0–50, predate din LP, caiet și curs) n-au niciuna, așa că nu se poate spune ce capitol din carte acoperă un modul predat.

**Ce faci:** sub titlul fiecărei ramuri 1–9 adaugi un rând `Sursa:` în același format ca la ramurile 10–23. Paginile le iei din registru, nu din memorie: `python3 Sistem/registru.py sectiune lista --sursa pascanu2005` (capitolele și paginile cărții de LP, cu `decalaj_pdf`) și `python3 Sistem/registru.py text cauta "cuvinte-cheie ale modulului" --sursa pascanu2005` (textul OCR, pentru paginile exacte); pentru caiet și curs, paginile sunt în capul hărții („Tematica LP…”) și în `Casete.md` (rândurile cu paginile casetelor), fără alte căutări. Când o ramură amestecă surse, rândul le pune pe toate, despărțite prin „;”: `Sursa: Pașcanu 2005, cap. I, p. 7–20 (PDF 10–23); caietul Csép 2021, p. 3–8; cursul 1.` Unde un modul anume iese din capitolul ramurii, adaugi în paranteză, pe rândul modulului, `(Pașcanu, p. 31–33)`. Ce nu poți stabili din registru sau din casete scrii ca `Sursa: de stabilit (…)` și numești în raport.

**Gata când:** ramurile 1–9 au `Sursa:`; `python3 Sistem/harta.py stare --materie "Genetică medicală"` și `harta.py verifica` nu dau erori; diff-ul atinge doar rândurile adăugate.

**Raportul:** cele nouă rânduri `Sursa:` și ce a rămas „de stabilit”. `PENTRU ANDREI:` un rând: harta Geneticii spune acum, la fiecare ramură, din ce capitol și pagini vine. Apoi `REZULTAT:`.
