Lucrător: codex
Efort: medium
Dosar: ~/Desktop/Medicina/Cognito
Schimbă: Lucru/explicatii-corectitudine/

# Sarcina 164: explicațiile verificate la corectitudine de al doilea verificator — capitolele 7, 8 și 9

Excepție de la regulile comune: modifici doar `Lucru/explicatii-corectitudine/` și `Echipa/Jurnal.md`; nu rulezi nimic care scrie în `Sistem/`.

Citești: `Echipa/Import/EXPLICATII.md`, doar întrebările 1 (corectitudinea față de sursă) și 5 (erori de tipar sau OCR preluate); `Lucru/explicatii/pascanu2005-c7.json`, `Lucru/explicatii/pascanu2005-c8.json`, `Lucru/explicatii/pascanu2005-c9.json` (58 explicații); grilele lor, cu variantele, cheia și paginile (`python3 Sistem/registru.py --dosar COPIE item arata ID`, pe o copie în `/tmp`); paginile citate, din `Texte/Pascanu 2005/`, cu `Semnalari.tsv`, iar unde textul nu ajunge, scanul. **Nu deschizi** `Lucru/explicatii-verificare/` și nici rapoartele de verificare ale lui Gemini din jurnal: verdictul tău e independent.

**De ce.** Explicațiile acestea sunt deja în aplicație. Le-a verificat un singur furnizor (Gemini). La capitolul 5, pe același text, tu ai găsit 7 probleme de corectitudine, iar Gemini 2; arbitrajul cu pagina (sarcina 155) ți-a dat dreptate la toate cele cinci rămase. Erau erori fine: o restrângere („doar în linia normală”), o extrapolare (un exemplu al cărții făcut regulă), o cifră sau un prag schimbat.

1. Pentru fiecare explicație, cu grila și pagina în față: întrebarea 1 și întrebarea 5, la fel de sever ca în sarcina 152. Nu judeci stilul, lungimea sau celelalte patru întrebări.
2. Rezultatele: `Lucru/explicatii-corectitudine/pascanu2005-c7.json`, `Lucru/explicatii-corectitudine/pascanu2005-c8.json`, `Lucru/explicatii-corectitudine/pascanu2005-c9.json`, câte o intrare pe id, în aceeași ordine: `pica` (listă din 1 și 5, goală dacă trece), iar la cele picate `motiv` (o propoziție: ce spune explicația și ce spune pagina) și `pagina` (cea tipărită).

Raportul în jurnal: câte ai verificat, câte pică la 1 și câte la 5, lista id-urilor picate cu pagina. Lucrezi după `_comun.md`.
