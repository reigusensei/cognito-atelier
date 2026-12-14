Lucrător: claude
Fel: cod
Efort: high
Prioritate: sistem
Depinde de: 363
Dosar: ~/Desktop/Medicina/Cognito
Rezolvă: 6ec4b0c8, 9590ca42, 7c91069c, 188c6b81, ba9bacf5, 358ada63, 38d01e5f, 83f2dead

# Sarcina 365: Ecranul de Grile: cele patru stări vizibile fără scroll, verdict clar, explicația sub verdict, rangul explicat, fișa Apis ca popover și ca ecran de Dicționar

Citești: `../Tyto-nou/AGENTS.md`; în `../Tyto-nou/nou.html`, ecranul de grile (întrebarea, variantele, verdictul, explicația, „Vezi pagina”, modul focus, caseta de dicționar deschisă dintr-un termen) și ecranul Dicționar; `prototip/atlas.html` (paleta de referință: hârtie #ECE7DB/#F3EFE5/#FAF8F2, cerneală #1E2228, sanguină #A3472B, verde sobru #2F5D46, alamă #9C7A43). Lucrezi pe `../Tyto-nou`, după publicarea lui 363; nu scrii în `Sistem/`; `runde.js` neschimbat. Instalarea după 367.

**De ce (semnalările lui Andrei, 10–11.12, toate încă deschise):** „stai mult să vezi dacă e corect sau greșit; totul pe verde și nu știi; greșit și corect în același context”; „totul e liniar, trebuie să cobori ca să vezi rezultatul”; „e greu de citit, meniul greu de procesat, nu vezi ce ai selectat”; „la grilele greșite nu-ți dai seama în ce ai greșit”; „aici mi-ar fi plăcut o explicație legată de grilă”; „de ce e pe rang B și care cum e?”; caseta de dicționar: „aranjarea e greu de citit, nu știi unde ești”; „tipografia se citește greu”.

1. **Verdictul fără scroll:** după răspuns, pe aceeași înălțime de ecran: enunțul (Atkinson 16–17 px), variantele cu cele patru stări separate clar prin culoare și semn — bifat corect (verde sobru, ✓), omis (verde, contur, „trebuia bifat”), bifat greșit (sanguină, ✗), nebifat corect (fără marcaj) — și verdictul mare (Corect / Greșit) imediat sub variante. Caseta de greșeală se închide cu Enter.
2. **Explicația sub verdict,** în ordinea: de ce e cheia așa (`explicatie.de_ce`), capcana (`capcana`), apoi justificarea fiecărei variante bifate greșit sau omise (din `variante.justificare`), apoi „Vezi pagina” (în dreapta, la cerere). Când explicația lipsește, scrii „fără explicație încă” și arăți justificările.
3. **Rangul:** eticheta rangului (D/C/B/A, cu numele din Tyto §2: Nivelul de promovare, Nivelul academic, Excelența academică, Standardul internațional) cu un „?” care deschide, într-un rând, ce înseamnă; nimic tehnic la vedere.
4. **Fișa Apis** (termenul din grilă, clicabil): popover cu fișa modulară din 363 (Sens / Structura cuvântului / Capcană / Vecini), termenul rămâne marcat în grilă; aceeași fișă devine fișa din ecranul Dicționar.
5. **Progresul rundei** (1–10) sus, subțire; modul focus păstrat.
6. **Probe** în `test_nou.cjs`: cele patru stări pe o grilă cu 2 corecte; explicația și justificările în ordinea cerută; „?” la rang; popoverul; Enter închide caseta. Testele vechi trec; `./construieste-nou.sh --fara-instalare`.
7. **Commit**: „Grile: verdict cu patru stări, explicația sub verdict, rangul explicat, fișa Apis”.

**Ce nu intră:** Start, Acasă, bibliografia (366), conținutul explicațiilor (firul 3).

**Raportul:** fișierele, testele, commitul. `PENTRU ANDREI:` la grile vezi dintr-o privire ce ai bifat bine, ce ai omis și ce ai greșit, cu explicația sub verdict și rangul explicat la „?”; apare după instalare. Apoi `REZULTAT:`.
