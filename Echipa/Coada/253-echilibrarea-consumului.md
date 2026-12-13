Dosar: ~/Desktop/Medicina/Atelier
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/dirijor.py, Echipa/panou.html, Echipa/estimari.py, Echipa/impartire.py, Echipa/test_sfat_panou.py, Echipa/test_estimari.py, Echipa/test_impartire.py, Echipa/test_echilibrare.py, Echipa/Atelier.md

# Sarcina 253: Echilibrarea consumului, estimarea vie și bara de progres

Lucrezi după `_comun.md`, în atelier. Nu atingi coada reală; probele le faci pe copii, ca în `Echipa/Atelier.md`, „Probe”. Nu schimbi `test_dirijor.py` (după tine urmează acolo alte reparații); probele noi le pui în `test_echilibrare.py` sau în fișierele de probă ale modulelor.

**De ce.** Andrei vrea ca cotele lui Claude și Codex să se consume într-un ritm apropiat, deși au reseturi diferite, și să vadă cât mai durează o lucrare și cât consumă, cu o estimare care se corectează singură. Azi `estimari.py` și `impartire.py` dau doar un sfat în panou, iar agentul unei lucrări cu `Eligibili:` îl confirmă Octopus (`confirma-agent`).

**Ce faci.**
1. **Împărțirea, pe bune.** O lucrare cu `Eligibili:` (de pildă `claude, codex`) pornește la agentul ales de `impartire.py` (cota care expiră prima, apoi cel mai mare buget pe oră pe fereastra cea mai strânsă), fără confirmarea lui Octopus, când estimarea există și încape în cotă. Fără estimare sau când nu încape, rămâne cum e azi (agentul propus, confirmat de Octopus la „De decis”). O verificare (`Verifică:`) merge mereu la alt furnizor decât autorul lucrării verificate. Alegerea și motivul ei, în cuvinte, apar în `Stare.md` și în panou.
2. **Resetul lui Claude.** Când CodexBar nu dă `resetsAt`, dirijorul citește `resetDescription` (de pildă „Resets 10:20pm (Europe/Bucharest)”), în fusul scris acolo, cu trecerea peste miezul nopții. Fără text citibil, resetul rămâne necunoscut, ca azi.
3. **Estimarea vie.** La pornirea fiecărei lucrări dirijorul scrie estimarea în `estimari.jsonl`, iar la final rezultatul, după formatul din capul `estimari.py`. În panou: pe lucrare, cât mai durează și cât din cotă consumă; pe agent, când ajunge la 0% în ritmul de acum și dacă îi ajunge până la reset; pe coadă, când se termină ce e la rând. Lângă fiecare, abaterea măsurată pe ultimele 20 de estimări de același fel; sub cinci exemple, interval, nu cifră.
4. **Bara de progres.** Pe fiecare lucrare care rulează: timpul scurs față de durata estimată pe felul ei, în procente, cu intervalul și abaterea alături și eticheta „estimat”. Peste estimare, bara rămâne plină și spune cu câte minute a trecut.

**Probe care pică înainte și trec după:** alegerea între doi agenți cu bugete diferite; lipsa estimării, care trimite la „De decis”; verificarea dată celuilalt furnizor; resetul citit din text, și peste miezul nopții; evenimentele `estimare` și `rezultat` scrise o singură dată pe încercare; bara și abaterea în răspunsul panoului. Apoi suitele întregi (`discover -s Echipa`, cu `COGNITO_ROOT` spre o copie; `test_estimari` și `test_impartire` din rădăcină). Cele cinci probe `test_208` din `ProbeJurnal` pică știut (reparația vine separat).

Raportul în jurnal, cel mult 10 rânduri: ce s-a schimbat, probele, ce a rămas neverificat. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
