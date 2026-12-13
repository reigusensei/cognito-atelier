# Explicațiile pentru student („De ce” și „Capcana”)

Scris de Octopus pe 12.12.2026, după sondajul lui Gemini din 11.12 (20 de explicații: toate corecte față de carte, dar doar 5 lămureau un student care a greșit grila).

**Pentru cine.** Andrei le citește în Tyto nou, pe ecranul de verdict, după ce a răspuns la grilă, corect sau greșit. Le citește ca să înțeleagă, nu ca să verifice cheia: cheia o vede deja.

## Cele șase întrebări
O explicație e bună dacă răspunsul e „da” la toate:
1. **E corectă față de pagina citată?** Textul paginilor e în `Texte/`; cifrele, formulele, tabelele și figurile se verifică pe imaginea paginii când textul OCR e trunchiat sau neclar.
2. **„De ce” spune de ce sunt adevărate variantele corecte?** Dă mecanismul, regula sau criteriul din care decurg. Nu repetă variantele cu alte cuvinte și nu le înșiră.
3. **Termenul de care depinde răspunsul e spus pe înțeles?** La prima apariție, într-o jumătate de frază: ce este, nu doar cum se numește.
4. **„Capcana” numește confuzia reală?** Pentru fiecare variantă greșită care poate păcăli: cu ce se confundă și de ce nu e adevărată. „Varianta e greșită” sau „schimbă un element” nu e o capcană.
5. **Nu repetă erorile de tipar sau de OCR ale cărții?** Cele cunoscute sunt în fișierul de semnalări al cărții din `Texte/`.
6. **Un student care a greșit grila înțelege din ea unde a greșit?**

## Cum se scrie
- **Relația directă dintre termeni.** Fără analogii, fără metafore, fără „gândește-te la…”.
- **Mecanismul urmează literatura de referință; valorile, listele și formulările urmează cartea** (Nucleu, §3, „Cursul și literatura”). Dacă diferă într-un punct care contează, un rând: forma din carte, pentru examen, și varianta din literatură.
- **Unde cartea dă doar o listă sau o valoare, nu inventezi un mecanism.** Spui criteriul după care se ține minte: ce au în comun elementele corecte și ce le deosebește de cele din variantele greșite.
- **Ce nu știi sigur nu scrii.**
- **Nu numești variantele prin literă** („A”, „varianta C”): le numești prin conținut.
- **Lungimea:** cât cere grila. De regulă, „De ce” are 2–5 propoziții, iar „Capcana” 1–3. O grilă de recunoaștere simplă poate avea mai puțin, dacă trece cele șase întrebări.
- **Forma:** același obiect `{"id", "de_ce", "capcana"}`, text simplu, fără Markdown, în fișierul capitolului din `Lucru/explicatii/`. Id-urile și ordinea nu se schimbă.

## Drumul unui capitol
1. **Scrierea** (un model): rescrie explicațiile capitolului după regulile de mai sus. Nu atinge `Sistem/`.
2. **Verificarea** (un model de la alt furnizor): pune cele șase întrebări fiecărei explicații și scrie rezultatul în `Lucru/explicatii-verificare/`, în fișierul cu același nume: `[{"id", "trece": true|false, "pica": [numerele întrebărilor], "motiv": "…"}]`.
3. **Îndreptarea** (un model): explicațiile picate la 2, 3, 4 sau 6 se rescriu după motiv. Cele picate la 1 sau 5 se corectează doar dacă pagina lămurește fără dubiu; altfel rămâne explicația veche, din Git (sau, la un capitol nou, explicația iese din fișier). Nu atinge `Sistem/`.
4. **Reverificarea celor îndreptate** (modelul de la alt furnizor; Andrei, 13.12, 23:59): doar explicațiile schimbate la pasul 3, doar întrebările 1 (corectitudinea) și 5 (termenul decisiv), cu pagina în față; rezultatul în `Lucru/explicatii-verificare/`, fișierul `…-reverificare.json`, același format.
5. **Importul:** intră explicațiile trecute la pasul 2 și cele îndreptate care trec la pasul 4; cele picate din nou rămân fără explicație nouă și se numesc în raport. Apoi `python3 Sistem/registru.py explicatii importa FIȘIER` și `python3 Sistem/registru.py verifica`. Importul scrie doar în `cognito.db` (`Date: sqlite`).
