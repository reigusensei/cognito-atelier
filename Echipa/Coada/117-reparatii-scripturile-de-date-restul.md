Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Scrie în Sistem: da
Depinde de: 116

# Sarcina 117: reparațiile din revizia scripturilor de date — defectele 5–12

Citești: din `Echipa/Jurnal.md`, intrarea „Gemini → Andrei și Octopus: revizia scripturilor de date” (12.12, 01:41), punctele 5–12, cu rândurile pe care le numește; raportul sarcinii 70 (defectul 12a poate fi deja reparat acolo).

`Scrie în Sistem: da` e aici doar pentru scripturile din `Sistem/`. Nu atingi datele; probele le faci pe copii în `/tmp`.

Pentru fiecare defect: proba care pică, apoi reparația cea mai mică; dacă nu se reproduce, nu schimbi codul și spui de ce.

- **5.** `uneste_itemii_bancii` contopește itemi din materii diferite doar după textul întrebării și un răspuns comun.
- **6.** `pachet_verificare.py aplica` confirmă fiecare verdict în tranzacție separată: o oprire la mijloc lasă lotul pe jumătate, iar reluarea amestecă refuzurile cu erorile reale.
- **7.** Deschiderea bazei cu `doar_citire=True` pică pe o bază WAL fără fișierele `-wal` și `-shm` (bază restaurată sau copiată curat).
- **8.** Scrieri directe, fără copie și fără lacăt, în harta cunoașterii și în chei; `tyto.py rezultat` scrie cheia înaintea lui `lexic.json`.
- **9.** `registru.py`: `sectiune corecteaza` poate lăsa baza într-o stare care pică `verifica`; o copie de siguranță ratată rămâne pe disc și poate scoate la rotație una bună; `ROLLBACK` fără tranzacție deschisă poate ascunde eroarea adevărată; `citeste_json` acceptă chei dublate.
- **10.** Reluarea dublează `completare` între loturi și textul din casete; `apis.py lot --reface` șterge ID-uri la care mai trimit cerințe sau date.
- **11.** Materiile se potrivesc prin subșir („Biologie” prinde și „Microbiologie”).
- **12.** b și c: `harta.py` și `tyto.py` leagă după nume, fără materie sau domeniu, elemente omonime. (12a doar dacă sarcina 70 n-a reparat-o.)

Unde reparația ar schimba ce vede sau ce scrie Andrei în chat (de exemplu un mesaj nou de eroare la `salvează`), spui în raport: protocolul îl schimbă Octopus.

**Ce nu intră:** schimbări de format ale datelor, aplicația.

Raportul în jurnal, pe defecte, ca la sarcina 116. Lucrezi într-un worktree și aduci schimbările pe `main` după `_comun.md`.
