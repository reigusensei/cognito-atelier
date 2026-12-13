Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 30: agenții lucrează singuri, fără ca Andrei să lipească comenzi

Citești: `Echipa/dirijor.py` (`adauga`, `ruleaza`, `publica`, `stare`, tratarea limitei), `Echipa/Coada/_comun.md` și, din `Echipa/De_facut.md`, „Deciziile din 11.12”.

**De ce.** Azi Andrei a pornit fiecare sarcină cu mâna, a relansat coada de trei ori și n-a știut ce face fiecare agent. O sarcină picată a rămas blocată până i-a șters Octopus starea. Scopul: Andrei pune (sau Octopus scrie) fișiere în `Coada/`, iar restul merge singur, fără scrieri duble în date și fără tokeni pierduți.

**Atenție: coada lucrează acum și pornește `dirijor.py` la fiecare sarcină.** Nu modifici fișierele din `Echipa/` și `Sistem/` cât rulează. Lucrezi într-un `git worktree` separat și aduci schimbările abia când `python3 Echipa/dirijor.py stare` arată că nu mai rulează și nu mai așteaptă nimic.

1. **Pornire fără numere.** `dirijor.py porneste` pune în coadă toate sarcinile din `Coada/` care n-au rezultat publicat, în ordinea numerelor și a lui „Depinde de”. O sarcină nouă, adăugată cât coada merge, e luată singură (la terminarea celei curente sau cu o verificare periodică).
2. **Eșecul nu blochează.** Un eșec fără nicio scriere (CLI oprit în primele secunde, fără fișiere schimbate) se poate relua cu `dirijor.py reia N`, fără șters stări cu mâna. Un eșec cu scrieri posibile rămâne oprit și apare în `Stare.md`, la „De decis de Andrei”, cu motivul.
3. **Limita unui agent.** Când un agent atinge limita, sarcinile lui așteaptă ora de reluare, iar sarcinile celorlalți agenți merg mai departe. La verificare, dacă verificatorul numit e la limită, o preia alt agent de la alt furnizor decât producătorul.
4. **Paza datelor.** După fiecare sarcină care scrie în date, dirijorul rulează `python3 Sistem/registru.py verifica`. Dacă pică, oprește coada, nu mai pornește nimic și scrie în `Stare.md` ce copie din `Sistem/.copii/` e ultima bună. Nu restaurează singur.
5. **Tabloul agenților, în `Stare.md`.** Pentru fiecare agent (Claude, GPT/Codex, Gemini/agy, modelul local): ce face acum, ultima sarcină terminată și rezultatul ei, tokenii de azi și din ultimele 7 zile și, dacă există o cale sigură de a-l citi (`ccusage`, starea CLI-ului), procentul de cotă rămas și ora resetării; altfel „necunoscut”. Spui în raport, pentru fiecare CLI, ce se poate citi și ce nu. Sus de tot: „De decis de Andrei” (gol, dacă nu e nimic).

**Ce nu intră:** MCP, alt orchestrator, schimbări în protocoale, `predare.py`.

Testele pe copii, cu lucrători simulați; toate testele vechi trec. Raportul în jurnal, după `_comun.md`, cu comenzile noi și cu textul propus pentru Nucleu §3, dacă e nevoie.
