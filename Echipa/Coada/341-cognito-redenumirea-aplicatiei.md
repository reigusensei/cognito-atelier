Lucrător: claude
Fel: cod
Efort: high
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 341: Aplicația definitivă se numește Cognito: redenumirea lui „Tyto nou” (pachet, cod, texte), fără nicio schimbare de funcție

Citești: `../Tyto-nou/AGENTS.md` („Cum lucrăm”, „Testele”). Hotărârea lui Andrei (14.12, 02:47; `Echipa/De_facut.md`, firul 2): aplicația definitivă e Tyto nou, redenumită **Cognito**; învață pe ea și semnalează din ea. Lucrarea nu scrie în `Sistem/`, nu atinge `Aplicatia/` (Tyto vechi, pe `main`) și nu schimbă nicio funcție: doar numele. Curățenia (prototipuri, aplicațiile vechi) e altă lucrare, după examen, cu Andrei la calculator. Defectul SQLite 3.55 e reparat din sarcina 259 (proba e în `test_grile.cjs`, r. ~303); nu-l atingi. Instalarea o face dirijorul după verificarea 344; tu construiești doar cu `--fara-instalare`.

1. **`../Tyto-nou/construieste-nou.sh`:** construiește „Cognito.app”: `productName` „Cognito”, `name` „cognito”, `description` „Cognito: aplicația de studiu (INTERFATA.md), pe aceleași date.”, identificatorul `ro.cognito.app`, iconița cea existentă (`icon/Tyto.icns`), instalarea în `/Applications/Cognito.app`; comentariile din cap spun „Cognito”; rândul final rămâne în forma `construit: …/Cognito.app` (îl citește dirijorul). **Folderul de construcție rămâne `~/.tyto-nou-build/app`** (are modulele și Electronul descărcate; fără rețea, un folder nou n-ar putea fi umplut); scrii asta într-un comentariu.
2. **`../Tyto-nou/main.js`:** `NOU` se decide azi după `NUME === "Tyto nou"` (r. 11); după redenumire numele e „Cognito”, deci `const NOU = NUME !== "Tyto";` (sau o verificare echivalentă care nu depinde de numele nou), ca „Discută grila” și restul comportamentului interfeței noi să rămână. Comentariul de la r. 8 numește aplicațiile de acum.
3. **`../Tyto-nou/nou.html`:** `<title>`, `<meta name="description">`, cele două `<h1>Tyto nou</h1>` (r. ~393 și ~398), textul „deschide „Tyto nou” din Applications” și orice alt „Tyto nou” care numește aplicația (`grep -n "Tyto nou" nou.html`) → „Cognito”. „Tyto” ca nume al sistemului de verificare (modurile de test, protocolul, `Tyto.app` cea veche) nu se schimbă.
4. **Documentele din `../Tyto-nou/`:** `INTERFATA.md`, `AGENTS.md`, `REGISTRU.md`, `CLAUDE.md`: „Tyto nou” → „Cognito” acolo unde e vorba de aplicație; nu rescrii altceva. În `AGENTS.md` adaugi un rând: „Aplicația se numește Cognito (14.12, fost „Tyto nou”); „Tyto” rămâne numele sistemului de verificare și al aplicației vechi din `Aplicatia/`.”
5. **Testele:** `test_electron_nou.cjs` dă azi `productName: "Tyto nou"` și verifică titlul cu `startsWith("Tyto")` (r. 19–21, 81): îl aduci la „Cognito”; la fel orice altă probă care caută numele (`grep -n "Tyto nou" test_*.cjs test_registru.py`). Rulezi `test_nou.cjs`, `test_grile.cjs`, `test_paritate.cjs` (3/3), `test_registru.py`, `test_electron_nou.cjs`: toate trec. Apoi `./construieste-nou.sh --fara-instalare`: scriptul spune `construit: …/Cognito.app`, pachetul există, `codesign --verify --deep` trece.
6. **Commit** în `../Tyto-nou` (ramura `interfata-noua`), doar fișierele atinse, cu mesajul „Redenumește aplicația în Cognito”.

**Ce nu intră:** localStorage (identificatorul nou pornește cu setările goale: modul focus și aplicația de chat se aleg din nou — spui asta în rândul pentru Andrei), ștergerea lui „Tyto nou.app”, prototipurile din `prototip/`, dirijorul (lucrarea 343), `fisiere.js` și `runde.js` (neschimbate).

**Gata când:** testele trec; `construieste-nou.sh --fara-instalare` produce `Cognito.app`; `grep -rn "Tyto nou" ../Tyto-nou --include=*.js --include=*.html --include=*.sh --include=*.cjs --include=*.md` nu mai găsește aplicația numită așa (rămân doar istoricul din `REGISTRU.md` și mențiunile „fost Tyto nou”); `git status` curat în `../Tyto-nou`.

**Raportul:** fișierele schimbate, testele înainte și după, numele aplicației construite, commitul. `PENTRU ANDREI:` după instalare aplicația se numește Cognito și o deschizi din Applications; prima dată alegi din nou modul focus și aplicația de chat; „Tyto nou” și „Tyto” rămân în Applications până la curățenie. Apoi `REZULTAT:`.
