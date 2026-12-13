Lucrător: claude
Efort: medium
Scrie în Sistem: da
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Depinde de: 130

# Sarcina 144: defectele noi din verificarea reparațiilor la date și la punte

Citești: din `Echipa/Jurnal.md`, intrarea „Gemini → Andrei și Octopus: verificarea reparațiilor la date și la punte” (12.12, 03:24), partea „Defecte noi aduse de reparații”, cu rândurile din `Sistem/tyto.py`, `Echipa/mcp_cognito.py`, `Echipa/punte_mcp.py` și `Echipa/test_punte_mcp.py` pe care le numește.

Defectul nou 1 (`.copii/` lângă hartă și chei, neignorate de Git) l-a reparat Octopus în `.gitignore` (12.12, 04:05): `.copii/` e acum ignorat oriunde. Verifici doar cu `git check-ignore` pe `Harta/.copii/x` și `Sistem/chei/.copii/x`.

Pentru celelalte: proba care pică, apoi reparația cea mai mică; dacă nu se reproduce, nu schimbi codul și spui de ce.

2. `tyto.uneste_itemii_bancii` face `break` după ramura cu `leg` diferit și ratează unirea cu un item de mai jos care are același `leg`.
3. (a) Un symlink sau un fișier obișnuit la `mcp.sock` face `porneste_punte(..., inlocuieste=True)` să arunce `OSError` și lasă panoul fără punte; (b) `problema_socket()` nu verifică drepturile socketului, iar `problema_json()` lasă `1e999` în `params`; (c) `poate_asculta()` testează doar `bind()`, deci în sandboxurile unde `connect()` dă `EPERM` două probe nu sunt sărite și pică.

Pornește după aplicarea remapării băncii (130), ca să nu schimbe `tyto.py` sub ea. Raportul în jurnal, pe puncte. Lucrezi după `_comun.md`; dacă worktree-ul e refuzat, clonă în `$TMPDIR` și fast-forward pe `main`.
