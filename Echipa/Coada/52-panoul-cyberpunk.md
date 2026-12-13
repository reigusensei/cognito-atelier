Lucrător: agy
Efort: high
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 52: panoul de control primește o interfață „cyberpunk”, modernă, de unealtă informatică

Excepție de la regulile comune: modifici un singur fișier, `Echipa/panou.html`, direct pe `main` (fără worktree), și scrii raportul în `Echipa/Jurnal.md`. Nu atingi `Echipa/dirijor.py` și niciun alt fișier.

Citești: `Echipa/panou.html` (întreg) și, din `Echipa/test_dirijor.py`, clasa `ProbePanou`, ca să vezi de ce elemente și identificatori depind probele.

**De ce.** Andrei a probat panoul (`http://127.0.0.1:8747/`) și merge, dar a spus despre aspectul de acum, cu hârtie crem și literă cu serife: „n-are rol aici designul ăsta”. Vrea „ceva pe stil cyberpunk modern, informatic”. Panoul e o unealtă de control pentru agenți AI, nu o pagină de studiu.

Schimbi doar înfățișarea (CSS-ul și, unde e nevoie, clase și elemente de prezentare). Nu schimbi ce date arată pagina, ordinea secțiunilor, textele în română, identificatorii, logica JavaScript, acțiunile butoanelor sau paza (codul de acces, CSP cu nonce). Fără fișiere, fonturi sau imagini din afară: pagina merge fără internet.

Direcția:
- fundal întunecat (aproape negru, cu o tentă albastră), panouri puțin mai deschise, cu margini subțiri;
- un accent neon principal (cyan) pentru ce e activ și cote, magenta sau chihlimbar pentru ce așteaptă decizia lui Andrei, roșu doar pentru erori și cote aproape goale;
- titlurile, etichetele și cifrele cu literă monospațiată de sistem (`ui-monospace`, `SF Mono`, `Menlo`); textul lung rămâne într-o literă fără serife, ușor de citit;
- cotele ca bare segmentate, cu procentul mare lângă ele; starea fiecărui agent ca un indicator luminos discret;
- strălucirea neon folosită cu măsură: pe indicatori și pe elementul activ, nu pe tot textul;
- lizibilitatea întâi: text de cel puțin 16 px, contrast bun, mult spațiu; Andrei s-a plâns în altă aplicație de text mic și greu de citit. Fără animații care distrag (cel mult un puls lent pe agentul care lucrează).

Verifici cu `python3 -B Echipa/test_dirijor.py ProbePanou`: toate probele panoului trec. Dacă una pică din cauza unui identificator, repari pagina, nu proba.

Raportul: o intrare la sfârșitul `Echipa/Jurnal.md`, cu titlul `## [data și ora] — Gemini → Andrei și Octopus: panoul, aspect nou`, în cel mult opt rânduri: paleta, literele, ce ai păstrat neschimbat. Apoi `git add Echipa/panou.html Echipa/Jurnal.md && git commit -m "Panoul de control: aspect cyberpunk (sarcina 52)"`.
