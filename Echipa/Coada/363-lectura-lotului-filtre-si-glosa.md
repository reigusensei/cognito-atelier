Lucrător: claude
Fel: cod
Efort: high
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Cognito
Rezolvă: 78a21d2f, 988f215c

# Sarcina 363: Lectura lotului Apis: o singură listă în ordinea lui Apis, filele Piese / Definiții / Cifre / Nume / Liste ca filtre, fișa modulară pe element; „Glosă neclară” reparat

Citești: `../Tyto-nou/AGENTS.md` („Cum lucrăm”, „Testele”); în `../Tyto-nou/nou.html`, ecranul lotului (`#lotv`, „Lectură”), bara de sus a modurilor din Teste, caseta „Glosă neclară” (r. ~968–985) și fișa termenului din Dicționar; `Protocoale/Tyto_v1.36.md` §6 („Materialele deschise”, „Continuă lectura”). Lucrezi pe `../Tyto-nou` (`interfata-noua`), pe date reale dintr-o copie în `/tmp`; nu scrii în `Sistem/`; `fisiere.js` și `runde.js` doar dacă lipsește o citire. Instalarea o face dirijorul după verificarea 367; tu construiești doar cu `--fara-instalare`. **Nimeni altcineva nu scrie în `nou.html` cât rulează lanțul 363 → 365 → 366.**

**De ce (semnalările lui Andrei din aplicație, 14.12, 16:16–16:21, și hotărârea din 7.12).** „Dacă selectez de sus din meniu Piese, Definiții, Cifre etc. mă trimite la Grile; ideea ar fi să filtreze și să le citesc doar pe alea.” „Cititul pe secțiuni e oribil.” „La glosă neclară nu se deschide să scriu — e bug.” Pe 7.12 Andrei a hotărât: materialul deschis se citește ca o singură listă în ordinea lui Apis, fără grupuri.

1. **Lectura ca listă unică,** în ordinea lui Apis, fără secțiuni și fără grupare pe clase; „Continuă lectura” rămâne. Fiecare element e o fișă modulară scurtă, în stilul hotărât (14.12): **Sens** (bloc contrastant, glosa în cuvinte simple), **Structura cuvântului** (părțile ca „cărămizi”, clicabile), **Capcană** (dacă există), **Vecini de sens** (dacă există); datele de examen legate de termen, sub el. Paleta și fonturile din `nou.html` (tema Cognito): Atkinson 16–17 px pentru textul de citit, Cormorant pentru termen.
2. **Filtrele:** filele Piese / Definiții / Cifre / Nume / Liste de pe ecranul lotului filtrează lista (ce ar intra în acel mod de test), nu pornesc testul; un buton separat, clar, „Testează din lot” pornește testul pe filtrul ales. Din Teste, filele rămân ce sunt. Filtrul ales se păstrează între deschideri.
3. **„Glosă neclară”:** la apăsare se deschide câmpul de motiv și se poate scrie și trimite (Enter sau buton); semnalarea se scrie ca azi în harta lexicului (`motiv_neclar`). Găsești cauza (probabil câmpul e creat dar ascuns sau focusul nu ajunge la el) și o scrii în raport.
4. **Probe** în `test_nou.cjs`: lista în ordinea lui Apis; filtrul Definiții arată doar elementele cu definiție; „Testează din lot” pornește testul pe filtru; „Glosă neclară” deschide câmpul și salvează motivul. Testele vechi trec (`test_nou.cjs`, `test_grile.cjs`, `test_paritate.cjs` 3/3, `test_registru.py`, `test_electron_nou.cjs`); `./construieste-nou.sh --fara-instalare`.
5. **Commit** în `../Tyto-nou`: „Lectura lotului: listă unică, filtre pe moduri, fișa modulară; Glosă neclară reparat”.

**Ce nu intră:** ecranul de Grile (365), bibliografia (366), Dicționarul ca ecran (fișa modulară intră acolo odată cu 365), datele.

**Raportul:** fișierele, cauza defectului, testele înainte și după, commitul. `PENTRU ANDREI:` lectura lotului e o singură listă cu fișe scurte, filele de sus filtrează ce citești, „Glosă neclară” merge; apare după instalare. Apoi `REZULTAT:`.
