Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Scrie în Sistem: da
Depinde de: 

# Sarcina 116: reparațiile din revizia scripturilor de date — cele patru defecte grave

Citești: din `Echipa/Jurnal.md`, intrarea „Gemini → Andrei și Octopus: revizia scripturilor de date” (12.12, 01:41), punctele 1–4, cu rândurile din `Sistem/apis.py`, `Sistem/tyto.py`, `Sistem/harta.py` și `Sistem/importa.py` pe care le numește.

`Scrie în Sistem: da` e aici doar pentru scripturile din `Sistem/`. Nu atingi baza, registrul Apis, `lexic.json`, `date.json` sau cheile; toate probele le faci pe copii în `/tmp`.

**De ce.** Urmează producția cărții de curs (Bănescu 2015), care scrie mult în dicționar și în bancă. Gemini a găsit patru drumuri prin care aceste scrieri pot strica date fără niciun semn.

Pentru fiecare defect: întâi o probă care pică pe codul de acum; dacă nu se reproduce, nu schimbi codul și spui de ce; apoi reparația cea mai mică; proba trece, testele vechi rămân cum erau.

- **1.** `apis.py` și `tyto.py` ignoră tăcut `--dosar` când folderul dat n-are `Harta/Harta_cunoasterii.md` și scriu în Cognito real (la fel `COGNITO_DIR` în `harta.py`).
- **2.** Copia de siguranță ratată e înghițită (`except OSError: pass`), iar `registru_apis.json`, `lexic.json` și `date.json` se scriu cu nume temporare fixe, fără `fsync` și fără lacătul comun cu `importa.py`.
- **3.** `apis.py completeaza` suprascrie fișa termenului din altă materie când există un element cu `alt_sens`.
- **4.** `tyto.py banca --inlocuieste` lasă referințe `ref` rupte în alte module sau materii, iar `verifica_banca` acceptă `ref` cu ID dublat sau spre sine.

**Ce nu intră:** defectele 5–12 (sarcina următoare), schimbări de format ale datelor, aplicația.

Raportul în jurnal, pe defecte: „dovedit și reparat”, „dovedit, nereparat (de ce)” sau „nu se reproduce (de ce)”. Lucrezi într-un worktree și aduci schimbările pe `main` după `_comun.md`.
