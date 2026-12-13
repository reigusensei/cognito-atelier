Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 39: explicațiile pentru student, în registru și pe ecranul de verdict din Tyto nou

Citești: din `Sistem/registru.py`, migrările, comenzile `item` și `verifica`; `Aplicatia/REGISTRU.md`; `../Tyto-nou/AGENTS.md` („Cum lucrăm”, „Testele”); din `../Tyto-nou/fisiere.js` citirea grilelor; din `../Tyto-nou/nou.html` ecranul de verdict al grilelor.

**De ce.** Semnalarea lui Andrei din 11.12, la `pascanu2005:c1:g024`: „Aici mi-ar fi plăcut o explicație legată de grilă.” Explicațiile sunt scrise: `Lucru/explicatii/*.json`, 456 de obiecte `{"id", "de_ce", "capcana"}`, câte unul pentru fiecare grilă verificată. Fișierele rămân sursa din Git; baza ține copia pe care o citește aplicația.

1. **Registru.** Migrare nouă: tabelul `explicatii` (`item` cheie primară către `itemi`, `de_ce`, `capcana`, `revizie_item`, `creat`, `modificat`). Explicația stă în afara grilei: scrierea ei nu schimbă starea, revizia, amprenta sau `modificat` ale grilei.
2. **Comenzi.** `registru.py explicatii importa FIȘIER.json|DOSAR` (verifică id-ul și câmpurile nevide; a doua rulare nu schimbă nimic; raportează câte sunt noi, schimbate, neschimbate) și `registru.py explicatii lipsa` (grilele verificate fără explicație). `verifica` avertizează când grila a fost corectată după explicație (`revizie_item` mai mică decât revizia grilei): explicația trebuie recitită.
3. **Aplicația.** `fisiere.js` întoarce explicația odată cu grila (doar citire). În `nou.html`, pe ecranul de verdict, după corectarea variantelor: „De ce” și „Capcana”, cu tipografia textului de citit, la răspuns corect și la răspuns greșit. Grila fără explicație nu lasă loc gol. `runde.js` nu se schimbă; `test_paritate.cjs` trebuie să treacă.
4. **Datele reale nu le atingi.** Importul real îl face sarcina 40. Construiești cu `./construieste-nou.sh --fara-instalare`.

**Ce nu intră:** textul grilelor sau al explicațiilor, altă aranjare a ecranului (ciorna 42).

Teste noi: migrarea pe o bază veche; importul repetat; explicația nu schimbă amprenta și starea grilei; avertismentul din `verifica`; blocul apare și lipsește corect în `test_nou.cjs`. Toate testele vechi trec. Lucrezi într-un `git worktree` și aduci schimbările când coada e goală. În raport pui numele exact al comenzilor și o imagine a ecranului de verdict în `Echipa/Imagini/`.
