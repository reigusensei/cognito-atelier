Lucrător: codex
Efort: medium
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 363, 365, 366
Construiește: tyto-nou

# Sarcina 367: Verificarea de la alt furnizor a lotului de semnalări (363, 365, 366); la „da”, dirijorul instalează Cognito.app

Lucrezi după `_comun.md`; e o verificare: nu schimbi niciun fișier în afară de raport. Cel mult 60 de minute. Instalarea stă pe lucrarea asta: numai după `REZULTAT: făcut`, cu Cognito închisă. Nu construiești și nu instalezi.

Pe commiturile celor trei lucrări (`../Tyto-nou`, `interfata-noua`), într-o copie, cu o copie a bazei și a hărții lexicului în `/tmp`: (1) 363: lectura e o listă unică în ordinea lui Apis; filele filtrează, nu pornesc testul; „Testează din lot” pornește testul pe filtru; „Glosă neclară” deschide câmpul și salvează motivul; (2) 365: cele patru stări ale variantelor sunt distincte vizual (culoare și semn) și verdictul e vizibil fără scroll la 1280×800; explicația și justificările în ordinea cerută; „?” la rang; popoverul fișei; Enter închide caseta; (3) 366: treptele Materie → Carte → Capitol se restrâng corect și aplică profilul; (4) `fisiere.js` fără schimbare de format, `runde.js` neschimbat, nimic în `Sistem/`; (5) testele: `test_nou.cjs`, `test_grile.cjs`, `test_paritate.cjs` 3/3, `test_registru.py`; `test_electron_nou.cjs` o rulează dirijorul după instalare — nu e motiv de „nu”. Un „nu” cere dovadă (reproducere și ce pierde Andrei).

Raportul în `raport.md`, cel mult 10 rânduri, cu „se poate instala: da / nu, din cauza …”. La „nu”: ultima linie `REZULTAT: nefăcut — se poate instala: nu, …`. La „da”: `PENTRU ANDREI:` lectura lotului, grilele și alegerea bibliografiei noi se instalează când închizi Cognito; apoi o redeschizi. Apoi `REZULTAT: făcut`.
