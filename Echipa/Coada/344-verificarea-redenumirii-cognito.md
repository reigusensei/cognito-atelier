Lucrător: codex
Efort: medium
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 341, 343, 346
Construiește: tyto-nou

# Sarcina 344: Verificarea de la alt furnizor a redenumirii în Cognito (341), a dirijorului (343) și a ordinii bibliografiei (346); la „da”, dirijorul instalează Cognito.app

Lucrezi după `_comun.md`; e o verificare: nu schimbi niciun fișier în afară de raport (antetul n-are „Doar citire” pentru că „Construiește:” nu merge cu el). Cel mult 45 de minute. Regula lui Andrei (14.12): ce schimbă aplicația pe care învață rulează doar când amândoi asistenții sunt de acord; de aceea instalarea stă pe lucrarea asta: dirijorul construiește și instalează Cognito.app numai după `REZULTAT: făcut`, cu aplicațiile închise. Tu nu construiești și nu instalezi nimic: dacă construirea reală pică, dirijorul oprește lucrarea la „De decis”.

Pe commitul sarcinii 341 (`../Tyto-nou`, ramura `interfata-noua`) și pe cel al sarcinii 343 (`~/Desktop/Medicina/Atelier`), în copii:
1. **Nicio funcție schimbată de 341:** diff-ul atinge doar nume și texte (`construieste-nou.sh`, `main.js`, `nou.html`, documentele, testele); `fisiere.js` și `runde.js` sunt neschimbate; `NOU` din `main.js` rămâne adevărat pentru aplicația construită din `nou.html` (numele „Cognito”) și fals pentru „Tyto”.
2. **Scriptul:** `construieste-nou.sh` produce un pachet numit `Cognito.app`, cu identificatorul `ro.cognito.app`, și tipărește `construit: …/Cognito.app` (forma citită de dirijor: `^construit: (.+\.app)$`); folderul de construcție e tot `~/.tyto-nou-build/app`.
3. **Testele** lui `../Tyto-nou` trec pe copia ta: `test_nou.cjs`, `test_grile.cjs`, `test_paritate.cjs` (3/3), `test_registru.py`; `test_electron_nou.cjs` caută numele „Cognito”.
4. **Dirijorul (343):** `tyto_deschis` vede procesul `Cognito`; `APLICATII["tyto-nou"]` se numește „Cognito”; mesajele numesc Cognito; `test_dirijor.py` și `test_atelier.py` trec.
5. **Ordinea bibliografiei (346):** profilurile ies din `citesteRegistru` ordonate sursă → prima pagină → nume (proba nouă trece), selectul din Start are un grup pe carte, „Toată bibliografia” rămâne prima; `runde.js` neschimbat.
6. Nimic din `Sistem/` sau din date nu s-a schimbat în 341, 343 și 346.

Raportul în `raport.md`, cel mult 8 rânduri, cu rândul final „se poate instala: da / nu, din cauza …”. **Dacă verdictul e „nu”**, ultima linie e `REZULTAT: nefăcut — se poate instala: nu, …`, ca instalarea să nu pornească. La „da”: `PENTRU ANDREI:` aplicația Cognito se instalează când închizi Tyto nou; după aceea o deschizi din Applications (Tyto nou rămâne și ea până la curățenie). Apoi `REZULTAT: făcut`.
