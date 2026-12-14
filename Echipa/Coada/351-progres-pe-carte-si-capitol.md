Lucrător: claude
Fel: cod
Efort: high
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 351: Progres pe carte → capitol → cerințe, cu starea capitolului (neînceput / în lucru / trecut / stăpânit)

Citești: `../Tyto-nou/AGENTS.md` („Cum lucrăm”, „Testele”); în `../Tyto-nou/nou.html`, `deschideProgres` (r. ~1639) și ce folosește; în `../Tyto-nou/fisiere.js`, `citesteRegistru` (câmpurile `cerinte`, `sectiuni`, `surse`, `stari`, `citiri`, `ranguri`, `ranguriProfil`); `Protocoale/Nucleu_v1.33.md` §1 (definițiile stărilor). Lucrezi pe `../Tyto-nou` (ramura `interfata-noua`), pe datele reale citite dintr-o copie în `/tmp`. Nu scrii în `Sistem/`, nu schimbi `fisiere.js` decât dacă lipsește un câmp (atunci doar citire, fără schimbarea formatului bazei), nu atingi `runde.js`. Instalarea o face dirijorul după verificarea 352; tu construiești doar cu `--fara-instalare`.

**De ce (Andrei, 14.12, 13:41–13:56: „învăț direct așa”).** Progresul se citește de azi pe bibliografie (Nucleu v1.33 §1). Ecranul Progres e azi o listă liniară pe secțiuni („se citește în cascadă”, semnalarea lui Andrei din 13.12); îi lipsește ierarhia carte → capitol și starea capitolului.

1. **Ierarhia.** Progres arată cărțile (din `surse`: „Pașcanu 2005 (LP)”, „Bănescu 2015 (curs)”, numele după `autor_scurt an (fel)` dacă există, altfel autorul și anul), sub fiecare capitolele (secțiunile fără părinte, în ordinea `pagina_de`), iar la deschiderea unui capitol secțiunile lui și cerințele (cum sunt azi). Bibliografia activă (profilul din Start) filtrează ce se vede, cu un comutator „Toată biblioteca”.
2. **Starea capitolului**, calculată pe cerințele neexcluse ale capitolului (cu subsecțiunile): **neînceput** = nicio cerință citită, nici testată; **în lucru** = altfel; **trecut** = toate verificate o dată (răspuns corect la o grilă a fiecărei cerințe; `ranguri`/`ranguriProfil`, câmpul `verificata`); **stăpânit** = toate confirmate la revenire (`confirmata`). Condiția lexicului („lotul Apis al capitolului închis la ultima treaptă”, Tyto §6) nu se poate calcula încă (loturile n-au sursa și paginile structurate): o lași deoparte și o notezi în raport; rândul capitolului arată separat, dacă există, câte elemente de lexic are materia la ultima treaptă din câte.
3. **Afișarea.** Pe rândul capitolului: numărul roman/arab cum e în `sectiuni.titlu`, titlul, paginile, starea ca etichetă cu culoarea semantică din `prototip/atlas.html` (neînceput: cerneală ștearsă `--mut`; în lucru: alamă `#9C7A43`; trecut: verde sobru `#2F5D46`; stăpânit: același verde, etichetă plină), și cifrele: cerințe citite / verificate / confirmate din total, grile greșite la ultima încercare. O bară subțire segmentată (cele patru categorii), fără cadrane, serii de zile sau estimări. Un buton „Grile din capitol” pornește o rundă din cerințele capitolului (reutilizezi ce face azi „Alege secțiunea” pe o secțiune; dacă rundele merg doar pe secțiune, pornești pe capitol ca secțiune-părinte).
4. **Tipografia și paleta** rămân cele din `nou.html` (tema Cognito); nicio imagine, niciun decor nou. Modul focus și restul ecranelor neschimbate.
5. **Probe** în `test_nou.cjs` (pe o copie a bazei): stările celor patru cazuri, calculate pe o cerință citită/verificată/confirmată și un capitol gol; filtrul pe profil; ordinea capitolelor. Testele vechi trec (`test_nou.cjs`, `test_grile.cjs`, `test_paritate.cjs` 3/3, `test_registru.py`, `test_electron_nou.cjs`); `./construieste-nou.sh --fara-instalare` produce `Cognito.app`.
6. **Commit** în `../Tyto-nou`: „Progres pe carte și capitol, cu starea capitolului”.

**Ce nu intră:** Acasă, Grile, Dicționar (le face GPT în chat cu Andrei, după instalarea acestei lucrări), condiția lexicului, orice scriere în date.

**Raportul:** fișierele, testele înainte și după, commitul, ce ai lăsat deoparte. `PENTRU ANDREI:` Progres arată acum cărțile, capitolele și starea fiecăruia (neînceput, în lucru, trecut, stăpânit), după ce închizi și redeschizi Cognito la instalare. Apoi `REZULTAT:`.
