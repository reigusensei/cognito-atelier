Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 44: două benzi în coadă, ca agenții să lucreze în paralel

Citești: din `Echipa/dirijor.py`, locul unde se pornește Pueue (`parallel 1`, grupurile), `porneste`, `veghe`, limita pe agent și paza datelor; raportul sarcinii 43 din `Echipa/Jurnal.md`.

**De ce.** Coada rulează o singură sarcină odată, ca să nu existe două scrieri în date deodată. Din cauza asta, o sarcină lungă de cod ține pe loc verificările și producția, iar agenții stau. Hotărârea lui Andrei (11.12): sarcini diferite în paralel, cu sistemul AI primul.

1. **Banda de date:** tot ce scrie în `Sistem/` (aplicarea unei producții, promovarea după verificare, sarcinile care își declară scrierile în antet). O singură sarcină odată, ca acum.
2. **Banda de lucru:** sarcinile de cod în worktree și apelurile fără unelte, până la pasul lor de scriere. Cel mult o sarcină pe agent (Claude, GPT, Gemini), deci până la trei deodată. Pasul de scriere al unei sarcini trece prin banda de date.
3. **Ordinea:** în fiecare bandă, sarcinile cu `Prioritate: sistem` în antet pornesc înaintea celorlalte; apoi numărul și dependențele, ca acum.
4. **Tabloul din `Stare.md`** arată, pe agent, sarcina în lucru și banda ei.

**Ce nu intră:** alt orchestrator, două sarcini ale aceluiași agent deodată.

Toate testele vechi trec; teste noi, cu lucrători simulați: două sarcini de lucru în paralel pe agenți diferiți, două scrieri puse la rând, prioritatea, o sarcină de date care așteaptă Tyto fără să oprească banda de lucru. Lucrezi într-un worktree și aduci schimbările pe `main` când nu rulează altă sarcină (cele care așteaptă la rând nu contează). Raportul în jurnal, după `_comun.md`.
