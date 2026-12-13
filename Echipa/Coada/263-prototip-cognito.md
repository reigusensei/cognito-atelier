Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude

# Sarcina 263: Prototipul aplicației Cognito în stilul ales de Andrei (Acasă, Grile, Statistici, Dicționar)

Lucrezi după `_comun.md`. Citești `../Tyto-nou/AGENTS.md` („Cum lucrăm”), `../Tyto-nou/INTERFATA.md` (§1, §2, §6), imaginile din `../Tyto-nou/prototip/model/` (modelul lui Andrei) și `../Tyto-nou/prototip/decor/PROMPTURI.md` (numele fișierelor de decor). Nu schimbi aplicația (`nou.html`, `index.html`, `fisiere.js`): faci doar un prototip nou. Datele le citești din copii în `/tmp` (`Sistem/cognito.db`, `Sistem/lexic.json`; uzura agenților din `~/Desktop/Medicina/Atelier/Echipa/Coada/stare/tablou.json`). Poți refolosi ce a rămas în `../Tyto-nou/prototip/variante/` (scriptul început de o lucrare oprită).

**De ce.** Andrei a încercat Tyto nou și nu vede nicio diferență: aspectul n-a fost refăcut. A ales stilul din `prototip/model/`. Hotărârile lui:
- **O singură aplicație, „Cognito”**: sus sistemele (Apis, Corvus, Tyto, Statistici, Bibliotecă), în stânga meniul, în dreapta panoul de progres. Corvus e deocamdată un buton care deschide aplicația Claude de pe Mac, în chat normal.
- **Decorul e punctul forte**: rama închisă (lemn, alamă), conținutul pe pergament, desene în stilul lui Leonardo, obiecte vechi în colțuri. Imaginile de decor le generează Andrei, cu numele din `PROMPTURI.md`, în `../Tyto-nou/prototip/decor/`. Prototipul le ia după nume, iar când un fișier lipsește folosește un fundal neutru (pergament și ramă desenate în CSS), ca o imagine adăugată mai târziu să apară fără nicio schimbare de cod.
- **Fără albastru și fără cyan nicăieri**: nici graficele, nici accentele. Folosește paleta de pergament, cerneală, sanguină și alamă. Corect și greșit trebuie să se vadă dintr-o privire: verde închis cu ✓ și roșu-sanguină cu ✗, nu doar culoarea.
- **Modul focus** (tasta F și un buton) ascunde decorul și lasă doar conținutul.
- **Lizibilitatea:** textul de bază are cel puțin 16 px, contrastul pe pergament e de cel puțin 7:1, iar decorul nu stă niciodată sub text.
- **Cronometrul** apare doar în modul examen, nu în antrenament.
- **Zilele de studiu** (seria de zile) apar ca evidență a cât a învățat, din datele încercărilor.
- **Planul zilei și predicția pentru examen** apar pe Acasă, cu o regulă scrisă lângă ele. Planul conține reveniri, capitolul cel mai slab și capitolul neînceput. Predicția vine din rezultatele pe cerințele bibliografiei, cu interval, și e numită „estimare”. Fără examen ales, cardul cere alegerea examenului.

**Ecranele.**
1. **Acasă:** „Continuă” (ultima sesiune), planul zilei, predicția, materiile ca plăci (cele 8 din `~/Desktop/Medicina/Biblioteca/Anul II/`, cu progresul real doar unde există date), acces rapid, progresul general, zilele de studiu, uzura agenților.
2. **Grile (Tyto):**
   - filtre sus: materie, carte, capitol, rang D–SS, antrenament sau examen;
   - pătratele celor 20 de întrebări din sesiune, colorate după răspuns;
   - întrebarea mare;
   - „Vezi pagina”, cu titlul cărții;
   - la greșeală se deschide singură o casetă organizată (răspunsul corect față de al lui, de ce, capcana, termenii legați, pagina), care se închide cu Enter și cu un buton;
   - în dreapta, rezultatele pe ranguri.
3. **Statistici:**
   - file: General, Pe materii, Pe bibliografie, Pe niveluri;
   - filtre de perioadă, materie, carte, capitol și rang;
   - graficele: evoluția, corect / parțial / greșit, rezultatele pe ranguri, acoperirea pe capitole, zilele de studiu.
4. **Dicționar (Apis):** căutare și filtre, fișa termenului (definiție, etimologie, structura cuvântului din părțile lui, capcane dacă există, „Vezi și”).

Unde nu există date, un card gol cu o propoziție care spune de ce, nu cifre inventate. OSPE, cazurile clinice și hărțile Corvus apar doar ca intrări „în curând”.

**Forma.** `../Tyto-nou/prototip/cognito/index.html` static, care merge deschis direct în browser, fără rețea, cu datele reale puse în el de un script din același dosar; fonturile din `../Tyto-nou/fonturi/`; decorul din `../decor/`.

Gata când pagina se deschide fără erori în consolă (proba cu jsdom, ca în `test_nou.cjs`), Enter închide caseta, cronometrul apare doar în modul examen, F ascunde decorul, iar trei cifre luate la întâmplare coincid cu copia bazei (le scrii în raport). Commit doar cu fișierele prototipului, după `../Tyto-nou/AGENTS.md`.

Raportul în jurnal, cel mult 8 rânduri: ce ecrane sunt, ce date lipsesc și unde, regulile din `INTERFATA.md` pe care le schimbă hotărârile lui Andrei. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
