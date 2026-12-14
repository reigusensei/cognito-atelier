Lucrător: claude
Fel: cod
Efort: medium
Prioritate: sistem
Depinde de: 341
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 346: lista „Schimbă bibliografia” ordonată pe carte și pagină, grupată pe carte

Citești: `../Tyto-nou/AGENTS.md` („Cum lucrăm”, „Testele”); în `../Tyto-nou/fisiere.js`, `citesteRegistru` (rândul `profiluri`); în `../Tyto-nou/nou.html`, `showStart` (selectul `#profil`). Lucrezi pe `../Tyto-nou` (ramura `interfata-noua`), după publicarea lui 341 (numele „Cognito”). Nu scrii în `Sistem/`. Instalarea o face dirijorul după verificarea 344; tu construiești doar cu `--fara-instalare`.

**De ce (Andrei, 14.12, 13:11).** Lista de bibliografie are 23 de intrări sortate alfabetic după nume, deci capitolele cărților se amestecă, iar cu mai multe cărți lista devine de necitit. Numele uniforme le face sarcina 347 (date); aici ordinea și gruparea.

1. **`fisiere.js`, `citesteRegistru`:** profilurile ies ordonate pe sursă, apoi pe prima pagină a conținutului, apoi pe nume: `SELECT p.id, p.nume, p.punctaj FROM profiluri p ORDER BY (SELECT MIN(pc.sursa) FROM profil_continut pc WHERE pc.profil = p.id), (SELECT MIN(COALESCE(pc.pagina_de, s.pagina_de, 0)) FROM profil_continut pc LEFT JOIN sectiuni s ON s.id = pc.sectiune WHERE pc.profil = p.id), p.nume`. Fiecare profil primește și câmpul `sursa` (prima sursă din conținut) — doar citire, formatul bazei nu se schimbă.
2. **`nou.html`, `showStart`:** selectul `#profil` grupează profilurile pe carte cu `<optgroup label="…">` (eticheta: `autor_scurt an` din `surse`, de pildă „Pașcanu 2005”, „Bănescu 2015”; un profil fără sursă intră într-un grup „Alte”); „Toată bibliografia” rămâne prima opțiune, în afara grupurilor. Nimic altceva din Start nu se schimbă.
3. **Probă nouă** (în `test_grile.cjs` sau `test_nou.cjs`, pe o copie a bazei în `/tmp`): cu profiluri din două surse și pagini amestecate, ordinea întoarsă e sursă → pagină → nume, iar selectul are câte un grup pe sursă. Testele vechi trec (`test_nou.cjs`, `test_grile.cjs`, `test_paritate.cjs` 3/3, `test_registru.py`, `test_electron_nou.cjs`); `./construieste-nou.sh --fara-instalare` produce `Cognito.app`.
4. **Commit** în `../Tyto-nou`, mesajul „Ordonează și grupează bibliografia pe carte”.

**Ce nu intră:** filtre, căutare sau alt ecran de bibliografie (firul 2, pasul 4, după semnalările lui Andrei); `runde.js`; datele.

**Raportul:** fișierele, testele înainte și după, commitul. `PENTRU ANDREI:` odată cu Cognito, lista de bibliografie e grupată pe carte și în ordinea capitolelor. Apoi `REZULTAT:`.
