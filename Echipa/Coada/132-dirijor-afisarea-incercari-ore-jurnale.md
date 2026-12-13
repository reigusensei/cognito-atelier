Lucrător: claude
Efort: medium
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Depinde de: 131

# Sarcina 132: dirijorul — afișarea: încercările lui Andrei în Stare și panou, orele din jurnal, sarcinile închise, jurnalele mari

Citești: din `Echipa/dirijor.py`, `stare`, `tablou_agenti`, `rand_pentru_andrei`, `publica`, locul unde se scrie `tablou.json`; `Echipa/panou.html` (tabelul agenților și „Ultimele lucrări”); primele 30 de rânduri din `Echipa/Jurnal.md`; `Sistem/incercari.jsonl` (format) și tabelul `incercari` din `Sistem/cognito.db` (doar citire, pe o copie). Nu atingi `Sistem/`.

1. **Încercările lui Andrei.** `Stare.md` și panoul arată tokenii agenților, dar nu arată dacă Andrei a învățat ceva. Adaugă, lângă rândul „Grile”, „Încercări: X azi · Y în 7 zile” (din `incercari.jsonl` și din tabelul `incercari`, fără dubluri după id), și același număr în antetul panoului. Doar afișare; fără ținte și fără culori de alarmă.
2. **Orele din jurnal.** Ora din titlul intrării o scrie agentul și e uneori greșită (sarcina 70 e datată 03:10 și stă înaintea intrărilor de 02:42), iar regula „intrările de după ultima ta, după oră” se rupe. La publicare, dirijorul verifică ultima intrare adăugată de sarcină în `Echipa/Jurnal.md`: dacă ora din titlu nu e între începutul și sfârșitul încercării, o înlocuiește cu ora sfârșitului și notează în raportul sarcinii că a îndreptat-o. Proba cu o intrare cu oră greșită.
3. **Sarcina închisă de Andrei** apare la „Ultimele lucrări” ca „02:34 · ? · 115”. Arată „închisă de Andrei” și numele sarcinii, fără lucrător.
4. **Jurnalele mari.** `Echipa/Coada/stare/` are 71 MB, cu jurnale de încercare de până la 12,7 MB. La publicare, pentru sarcinile publicate de peste 7 zile, dirijorul păstrează `stare.json`, `rezultat.md` și ultimele 200 de rânduri din fiecare jurnal de încercare, într-un fișier `*.coada.log`, și șterge restul; `copii.json` și stările nu se ating. Proba pe o coadă simulată.

Testele vechi trec. Raportul în jurnal. `PENTRU ANDREI:` ce vede nou în panou și în Stare.
