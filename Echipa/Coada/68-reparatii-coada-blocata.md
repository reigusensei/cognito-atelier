Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Depinde de: 67

# Sarcina 68: reparațiile din revizia lui Gemini — coada blocată fără semn și curățarea copiilor (defectele 4, 5, 7, 8 și 9)

Citești: din `Echipa/Jurnal.md`, intrarea „Gemini → Andrei și Octopus: revizia codului de coordonare” (11.12, 23:53), punctele 4, 5, 7, 8 și 9, cu rândurile din `Echipa/dirijor.py` și `Echipa/panou.html` pe care le numește.

**De ce.** Sunt stări în care coada stă pe loc, iar panoul îi spune lui Andrei că merge. Pentru el, asta e mai rău decât o eroare vizibilă.

Pentru fiecare defect: întâi o probă care pică pe codul de acum; dacă nu se reproduce, nu schimbi codul și spui de ce; apoi reparația cea mai mică; proba trece, testele vechi rămân cum erau.

Defectele:
- **4.** `opreste`, apoi `porneste` fără nicio sarcină gata de start lasă Pueue și veghea pe pauză, iar panoul arată „Coada e pornită”.
- **5.** Lipsa programului unui agent sau o eroare permanentă de configurare repornește sarcina la nesfârșit, fără să ajungă la „De decis de Andrei”.
- **7.** Veghea poate muri fără urmă, iar lipsa ei nu apare nicăieri.
- **8.** Curățarea copiilor de lucru poate șterge lista copiilor neaduse la o eroare Git și compară cu ramura curentă, nu cu `main`.
- **9.** Sarcinile oprite de Tyto deschis și fișierele din `Coada/` cu antet greșit nu apar la „De decis de Andrei”.

Tot ce apare nou la „De decis de Andrei” are un text pe înțelesul lui și, unde se poate, un buton în panou, nu o comandă de lipit.

**Ce nu intră:** defectele 1–3, 6 și 10–12, schimbări în aplicație.

Raportul în jurnal, pe defecte, ca la sarcina 67. Lucrezi într-un worktree și aduci schimbările pe `main` după `_comun.md`.
