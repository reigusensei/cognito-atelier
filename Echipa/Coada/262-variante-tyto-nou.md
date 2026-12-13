Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude

# Sarcina 262: Trei variante de organizare pentru Tyto nou (Start, Citire, Progres, Grila cu caseta de greșeală)

Lucrezi după `_comun.md`. Citești `../Tyto-nou/AGENTS.md` („Cum lucrăm”), `../Tyto-nou/INTERFATA.md` (§1, §2, §6) și semnalările din `Sistem/semnalari.jsonl` (11, toate deschise). Nu schimbi aplicația (`nou.html`, `index.html`, `fisiere.js`): faci doar prototipuri noi. Datele le citești dintr-o copie a bazei în `/tmp`.

**De ce.** Andrei a încercat Tyto nou și spune că nu vede nicio diferență: aspectul n-a fost refăcut. Ce cere:
1. **Progres:** acum e sec, liniar, citit în cascadă. Vrea parte vizuală, organizare și filtre de date (materie, carte, capitol, tip de test, rang), ca să se poată uita și analiza.
2. **Start:** acum e mic, înghesuit, greu de înțeles fără atenție, iar meniul nu-i place. Start trebuie să conțină cam tot (continuă de unde ai rămas, testele pe moduri, citirea, progresul pe scurt, reveniri, dicționarul, bibliografia), dar într-o formă lizibilă și plăcută vizual. Asta înlocuiește regula din §5.1 (Start cu o singură acțiune); notezi în raport ce reguli din `INTERFATA.md` contrazice cererea lui.
3. **Bibliografia:** filtrată și aleasă (căutare, materie, carte → capitole), nu câte o opțiune pe capitol: trebuie să meargă și la 50 de cărți.
4. **Citire:** moduri separate, cu filtre: definiții, date de examen (cifre, nume, liste), termeni și părți de cuvânt; nu doar dicționarul.
5. **Grila:** corect și greșit evidente dintr-o privire (verdele de acum e prea subtil). La greșeală se deschide singură o casetă bine organizată și vizuală (răspunsul corect față de al lui, de ce, capcana, termenii, pagina), pe care o citește înainte să meargă mai departe; se închide cu Enter și cu un buton.
6. **Tema:** se alege mai târziu. Păstrezi paleta și fonturile de acum (variabilele `--bg`, `--ink`, `--acc`… din `nou.html`), cu contrastul din §6; doar culorile de corect și greșit le faci evidente.

**Ce faci.** Trei variante, cu adevărat diferite ca organizare (nu doar ca culori), fiecare un singur fișier HTML static care merge deschis direct în browser, fără rețea, cu datele reale din copie (Pașcanu, Genetică) puse în el de un script: `../Tyto-nou/prototip/variante/A.html`, `B.html`, `C.html`, plus `index.html`, care le leagă, și scriptul care le generează. Fiecare are cele patru ecrane (Start, Citire, Progres, Grila cu caseta) și se poate da clic prin ele; caseta se deschide la o variantă greșită aleasă și se închide cu Enter. Pe primul ecran al fiecărei variante, în trei rânduri: ideea ei și ce sacrifică.

Gata când cele trei fișiere se deschid fără erori în consolă (proba cu jsdom, ca în `test_nou.cjs`), Enter închide caseta, iar cifrele sunt cele din copie. Commit doar cu aceste fișiere, după `../Tyto-nou/AGENTS.md`.

Raportul în jurnal, cel mult 8 rânduri: cele trei idei, regulile din `INTERFATA.md` pe care le contrazice cererea lui Andrei, unde sunt fișierele. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
