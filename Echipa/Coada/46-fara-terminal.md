Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 44

# Sarcina 46: fără terminal — dirijorul instalează aplicația, veghea ia singură codul nou, rezultatul pe înțelesul lui Andrei

Citești: rapoartele sarcinilor 39, 40 și 43 din `Echipa/Jurnal.md`; din `Echipa/dirijor.py`, `veghe`, `porneste_veghe`, locul unde o sarcină cu text liber e publicată și generarea `Stare.md`; `../Tyto-nou/construieste-nou.sh` și `Aplicatia/construieste.sh`; `Echipa/Coada/_comun.md`.

**De ce.** Firul 1 din `Echipa/De_facut.md` se închide când Andrei nu mai lipește nimic în Terminal. Pe 11.12 a fost nevoie de el de trei ori: sandboxul n-a lăsat sarcina 40 să instaleze aplicațiile în `/Applications`, deci Tyto și Tyto nou n-au mai deschis baza; veghea a rămas pe codul vechi după sarcina 43; copia de lucru a sarcinii 39 a rămas neștearsă. În plus, rapoartele din jurnal sunt tehnice și adresate lui Octopus, iar Andrei nu vede ce a făcut fiecare agent.

1. **Construirea și instalarea le face dirijorul, nu agentul.** Câmp nou în antet: `Construiește: tyto-nou`, `tyto` sau `ambele`. După ce sarcina se încheie cu `REZULTAT: făcut`, dirijorul, care rulează în afara sandboxului, pornește scriptul de construire potrivit, cu Tyto și Tyto nou închise. Dacă o aplicație e deschisă, pasul așteaptă și apare în `Stare.md`, fără să oprească restul cozii. Dacă scriptul pică, sarcina ajunge la „De decis”, cu ultimele rânduri din ieșirea lui. Agentul construiește în continuare doar cu `--fara-instalare`, pentru teste.
2. **Veghea rulează mereu codul de pe disc.** O veghe pornită înaintea ultimei schimbări a lui `dirijor.py` e înlocuită automat, fără comandă de la Andrei. Alegi mecanismul (bucla ei sau apelul de la sfârșitul fiecărei sarcini) și îl probezi. La sfârșitul acestei sarcini, veghea care rulează acum trebuie să fie pe codul nou.
3. **Copiile de lucru se curăță singure.** După o sarcină de cod publicată, dirijorul șterge worktree-ul ei și ramura, dacă ramura e deja în `main`. Curăță și `.claude/worktrees/sarcina-39`. Dacă ramura nu e în `main`, nu șterge nimic și scrie asta la „De decis”.
4. **Două rânduri pentru Andrei.** `_comun.md` cere, înaintea liniei `REZULTAT:`, o linie `PENTRU ANDREI: …`: cel mult două propoziții, fără termeni de programare și fără numere de sarcini, cu ce s-a schimbat pentru el și dacă are ceva de făcut. Pentru verificare și producție, propoziția o compune dirijorul din cifre (câte grile produse, câte verificate automat, câte de arbitrat). `Stare.md` primește, sub tabelul agenților, secțiunea „Ultimele lucrări, pe scurt”: ultimele cinci, cu ora, agentul și aceste rânduri. În tabel, coloana „Acum” arată numele sarcinii în lucru, nu doar „lucrează”.
5. **Aceleași date, într-un fișier pentru afișare:** `Echipa/Coada/stare/tablou.json` (agenții cu sarcina în lucru și cotele, coada, ultimele lucrări cu rândurile pentru Andrei, ce așteaptă decizia lui), rescris de câte ori se rescrie `Stare.md`. Îl va citi panoul de control; panoul nu îl construiești acum.

**Ce nu intră:** panoul de control, alt orchestrator, schimbări în verificare sau în producție în afara propoziției de la punctul 4.

Probele se fac pe copii și cu lucrători simulați; în teste, scriptul de construire e înlocuit cu unul fals, deci nu instalezi nimic real în `/Applications`. Toate testele vechi trec; teste noi pentru fiecare punct. Lucrezi într-un worktree și aduci schimbările pe `main` când nu rulează altă sarcină (cele care așteaptă la rând nu contează). Raportul în jurnal, după `_comun.md`.
