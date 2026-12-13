Lucrător: claude
Efort: low
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 39
Scrie în Sistem: da

# Sarcina 40: date — două corecturi în capitolul XI și importul explicațiilor

Rulezi doar comenzile de mai jos, cu Tyto și Tyto nou închise. Nu citești altceva.

**De ce.** Două grile verificate au într-o variantă corectă o eroare de tipar a cărții, confirmată de Octopus pe scan: p. 138 tipărește „hidroxialanină” (hidroxilamină), p. 142 tipărește „acid fumaric” (acid formic). Regula: exemplul greșit iese din variantă. Fișierele de corectură sunt probate pe o copie: grilele devin `nesigur`, revizia 2, cheia rămâne aceeași.

0. `python3 Sistem/registru.py init` (migrarea 5, tabelul `explicatii`, adăugată de sarcina 39; fără ea, comenzile de mai jos refuză baza la schema 4)
1. `python3 Sistem/registru.py item corecteaza Lucru/corecturi/pascanu2005-c11-g12.json`
2. `python3 Sistem/registru.py item corecteaza Lucru/corecturi/pascanu2005-c11-g20.json`
3. Importul explicațiilor din `Lucru/explicatii/`, cu comanda făcută de sarcina 39 (numele exact e în raportul ei din `Echipa/Jurnal.md`). Aștepți 456 de explicații și nicio grilă verificată fără explicație, în afara celor două de la pașii 1–2, care au explicație, dar sunt acum `nesigur`.
4. `python3 Sistem/registru.py verifica`
5. Dacă sarcina 39 a construit aplicația fără instalare: `(cd ../Tyto-nou && ./construieste-nou.sh)`. Apoi și Tyto vechi, care după pasul 0 refuză baza la schema 5 până e reconstruit: `(cd Aplicatia && ./construieste.sh)`.

Raportul în jurnal, după `_comun.md`, în cel mult 6 rânduri: ce a întors fiecare comandă.
