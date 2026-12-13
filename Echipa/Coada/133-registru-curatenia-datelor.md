Lucrător: claude
Efort: medium
Scrie în Sistem: da
Depinde de: 127, 119, 130
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 133: registrul — curățenia datelor din Pașcanu (tipurile cerințelor, pagina din PDF, textul capitolelor V–XIII)

Citești: `Sistem/registru.py` (schema, migrările, `init`, inserarea în `texte`, `verifica_tot`), `Sistem/importa.py` (unde scrie în `texte`), `Texte/Pascanu 2005/README.md` (primul paragraf: pagina PDF = pagina cărții + 3), `Sistem/test_pregateste.py` pentru stil. Lucrezi întâi pe o copie a bazei în `/tmp`; pe baza reală scrii prin `registru.py`, cu Tyto și Tyto nou închise.

**Paza:** dacă intrarea „verificarea reparațiilor la date și la punte” (sarcina 119) lipsește din jurnal sau spune că scrierile nu sunt sigure, nu scrii nimic și închei cu `REZULTAT: nefăcut — așteaptă verificarea reparațiilor`.

1. **`cerinte.tip` n-are vocabular închis:** 30 de valori, cu dublete (aplicare/aplicație, diferentiere/diferențiere, memorare/memorie, intelegere, cunoastere). Migrarea 6: normalizează la o listă închisă (`definiție, mecanism, valoare, listă, ordine, clasificare, comparație, aplicare, excepție, metodă, formulă, eponim, interpretare, alt`), cu o tabelă de corespondență scrisă în raport, istoricul în `modificari` și un `CHECK` pe coloană. Importurile viitoare (`pregateste.py`, `importa.py`) refuză un tip din afara listei.
2. **`sectiuni.decalaj_pdf` e NULL la capitolele V–XIII** (3 la I–IV): completează 3 la toate secțiunile sursei `pascanu2005`, prin `registru.py sectiune corecteaza` (sau o comandă nouă, dacă lipsește), după ce confirmi pe două pagini din scan că decalajul e același și în a doua jumătate a cărții (`Sistem/randeaza_pagina.m` sau pachetele din `Lucru/`).
3. **Tabelul `texte` are doar paginile 7–50:** adaugă paginile 51–165 din `Texte/Pascanu 2005/p-NNN.txt`, pe drumul pe care îl folosește `importa.py`, fără dubluri; `registru.py cauta` (sau comanda de căutare existentă) găsește apoi un termen din capitolul XI.

După fiecare pas, `python3 Sistem/registru.py verifica` trece. Probe pentru 1 și 3. Raportul în jurnal, cu cifrele (câte cerințe pe fiecare tip, câte pagini în `texte`). `PENTRU ANDREI:` ce se schimbă pentru el (nimic vizibil în aplicație; căutarea în carte merge pe toată cartea).
