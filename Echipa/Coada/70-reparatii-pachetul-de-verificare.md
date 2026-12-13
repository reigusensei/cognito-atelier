Lucrător: claude
Efort: medium
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Scrie în Sistem: da
Depinde de: 69

# Sarcina 70: reparațiile din revizia lui Gemini — pachetul de verificare și reluarea (defectul 10)

Citești: din `Echipa/Jurnal.md`, intrarea „Gemini → Andrei și Octopus: revizia codului de coordonare” (11.12, 23:53), punctul 10; `Sistem/pachet_verificare.py` (`pregateste`, `dezvaluie`); din `Echipa/dirijor.py`, `reia`.

`Scrie în Sistem: da` e aici doar pentru scriptul `Sistem/pachet_verificare.py`. Nu atingi baza, `lexic.json`, banca sau registrul.

1. `pachet_verificare.py pregateste` verifică formatul doar pe ultima grilă (sau pe niciuna, fără `--verificator`). Proba care pică, apoi reparația.
2. `reia` cu `fara_scrieri` păstrează pachetul vechi, șablonul de verdicte și cheile fixate și după ce s-au schimbat `Profil`, `Pagini` sau `Lucrător`. Proba care pică, apoi reparația.

Testele vechi trec, inclusiv `Sistem/test_pregateste.py`. Raportul în jurnal. Lucrezi într-un worktree și aduci schimbările pe `main` după `_comun.md`.
