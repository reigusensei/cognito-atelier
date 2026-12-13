Lucrător: claude
Efort: medium
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem

# Sarcina 54: copiile de lucru aduse pe `main` prin cherry-pick sau prin copiere se curăță singure

Citești: din `Echipa/dirijor.py`, `curata_copii` și locul care scrie „De decis” pentru copiile de lucru; `Echipa/Coada/stare/copii.json`; rapoartele sarcinilor 47, 47b și 49 din `Echipa/Jurnal.md` (rândurile „Fișiere” și „Deschis”).

**De ce.** `curata_copii` șterge o copie de lucru doar dacă ramura ei e în `main`. Sarcinile 47, 47b și 49 și-au adus munca pe `main` prin copiere sau cherry-pick, pentru că `main` se mișcase între timp. Munca e pe `main`, dar ramurile nu, așa că trei copii au rămas la „De decis de Andrei”, cu o comandă de lipit în Terminal. Firul 1 cere ca Andrei să nu mai lipească nimic.

1. **O copie al cărei conținut e deja pe `main` se curăță singură.** Pe lângă regula de acum, copia și ramura se șterg și când fiecare commit al ramurii are echivalent pe `main` (`git cherry` nu mai arată nimic de adus) sau când fiecare fișier schimbat pe ramură față de baza ei e identic cu cel de pe `main`. Rămân neschimbate celelalte condiții (fără fișiere noi sau modificate nesalvate, sesiunea care a blocat copia nu mai rulează).
2. **Cele trei copii rămase** (`sarcina-47`, `sarcina-47b`, `sarcina-49`) trec prin regula nouă la sfârșitul acestei sarcini și dispar de la „De decis”, dacă o îndeplinesc. Dacă una nu o îndeplinește, spui în raport ce fișier diferă.
3. **`_comun.md`:** munca se aduce pe `main` prin fast-forward; dacă `main` s-a mișcat, întâi `rebase` pe `main`, apoi fast-forward. Cherry-pick și copierea de fișiere, doar dacă rebase-ul nu se poate, cu motivul în raport.

Testele vechi trec; teste noi, pe un Git real: copie adusă prin cherry-pick, copie adusă prin copiere, copie cu un fișier care diferă (rămâne). Lucrezi într-un worktree și aduci schimbările pe `main` după regula de la punctul 3. Raportul în jurnal, după `_comun.md`.
