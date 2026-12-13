Lucrător: claude
Efort: medium
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Depinde de: 118

# Sarcina 120: defectele noi găsite de Gemini în verificarea reparațiilor

Citești: din `Echipa/Jurnal.md`, intrarea „Gemini → Andrei și Octopus: verificarea reparațiilor” (12.12, 02:42), partea „Defecte noi aduse de reparații” și rândurile „A rămas” de la defectele 3 și 12, cu rândurile din `Echipa/dirijor.py`, `Echipa/panou.html` și `Sistem/pachet_verificare.py` pe care le numește.

**De ce.** Importul explicațiilor (sarcinile 83 și următoarele) e o sarcină cu text liber care scrie în date. Defectul nou 1 o poate marca `publicat` înainte de paza datelor și îi deblochează dependentele. Repari înainte să pornească importurile.

Pentru fiecare: proba care pică, apoi reparația cea mai mică; dacă nu se reproduce, nu schimbi codul și spui de ce.

1. `publica()` scrie `faza="publicat"` înainte de `pazeste_datele()` la sarcinile cu text liber care scriu în date (`Scrie în Sistem: da`, sau `codex`/`agy` pe Cognito).
2. `lucrul_agentului()` arată „Lucrează la…” după `opreste` la sarcinile cu două joburi și poate alege o sarcină moartă în locul celei care ține lacătul.
3. `promoveaza()` pornește `pachet_verificare.py aplica` fără `-u` (partea din script a făcut-o sarcina 117: `flush` după COMMIT).
4. Mărunte: câmpul `"eroare"` rezidual în ramurile `commit`, `construire`, `pornire`, `promovare`/`aplicare` din `reia()`; `fara_scrieri=False` la o comparație; sarcina cu `Construiește:` ținută de Tyto deschis care nu apare la „De decis”; confirmarea „după control” afișată și pentru o eroare fără scrieri.

Raportul în jurnal, pe puncte. Lucrezi după `_comun.md`; dacă worktree-ul e refuzat, ca la 116–118, clonă în `$TMPDIR` și fast-forward pe `main`.
