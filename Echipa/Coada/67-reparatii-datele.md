Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Depinde de: 75

# Sarcina 67: reparațiile din revizia lui Gemini — datele (defectele 1, 2, 3 și 6)

Citești: din `Echipa/Jurnal.md`, intrarea „Gemini → Andrei și Octopus: revizia codului de coordonare” (11.12, 23:53), punctele 1, 2, 3 și 6, cu rândurile din `Echipa/dirijor.py` pe care le numește.

**De ce.** Gemini a citit codul de coordonare scris pe 11.12 și a găsit douăsprezece defecte. Acestea patru pot strica sau lăsa neverificate datele din `Sistem/`. Se repară înaintea oricărei lucrări mari care scrie în date.

Pentru fiecare defect, în această ordine:
1. **Îl dovedești întâi** cu o probă care pică pe codul de acum. Dacă nu-l poți reproduce, nu schimbi codul: scrii în raport de ce nu se întâmplă (bănuiala lui Gemini e marcată ca atare la punctul 1, la `Write(//cale/**)`).
2. **Îl repari** cu schimbarea cea mai mică. Reparația propusă de Gemini e un punct de plecare, nu o obligație.
3. Proba trece, iar testele vechi rămân cum erau.

Defectele:
- **1.** Sarcinile `codex` și `agy` fără `Scrie în Sistem: da` pot scrie în `Sistem/` în paralel cu banda de date și cu Tyto deschis; paza de după sarcină vede abia după pagubă.
- **2.** O promovare sau un import întrerupt e marcat „publicat”, nu ajunge la „De decis de Andrei”, iar sarcinile dependente pornesc pe o bază neconfirmată.
- **3.** La timeout sau eroare în promovare, mesajul spune „niciuna n-a intrat”, deși o parte din grile au intrat deja.
- **6.** Pasul de scriere eliberează lacătul datelor și marchează „publicat” înainte de verificarea bazei.

**Ce nu intră:** celelalte opt defecte (au sarcinile lor), schimbări în aplicație, schimbări în `Sistem/`.

Raportul în jurnal: pentru fiecare defect, „dovedit și reparat”, „dovedit, nereparat (de ce)” sau „nu se reproduce (de ce)”. Lucrezi într-un worktree și aduci schimbările pe `main` după `_comun.md`.
