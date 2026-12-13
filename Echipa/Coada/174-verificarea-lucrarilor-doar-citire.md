Lucrător: codex
Fel: verificare-cod
Efort: medium
Doar citire: da
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem

# Sarcina 174: verificarea de la alt furnizor a lucrării 159 (lucrările „doar citire” în afara benzii de date, așteptarea)

Excepție de la regulile comune: modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic.

Citești: `Echipa/Coada/159-verificarile-in-afara-benzii-de-date.md`; raportul ei din `Echipa/Jurnal.md` (12.12, 18:17); `git show 6c9ac2e`; din `Echipa/dirijor.py`, părțile schimbate de ea; din `Echipa/De_facut.md`, la „Mărunte de sistem”, rândurile din 12.12, 18:14–18:20.

**De ce.** Lucrarea 159, scrisă de Claude, lasă lucrările „doar citire” să ruleze în afara benzii de date și e deja folosită (chiar de sarcina aceasta). O verifică alt furnizor.

**Ce verifici**, cu probe pe o copie (`--dosar` în `/tmp`), nu din citit:
1. **„Doar citire: da”:** o lucrare cu acest câmp care atinge `Sistem/`, `Harta/`, `Materii/` sau alt fișier nepermis nu se publică; una care nu atinge nimic rulează cât banda de date e ținută de alta; o scriere făcută de altă lucrare în bandă nu e pusă în seama ei, iar una făcută de ea în afara benzii e prinsă. Cauți un caz în care o scriere în date trece neobservată.
2. **Așteptarea:** motivele afișate sunt cele adevărate. Reproduci defectul din `De_facut.md` (lucrare care scrie în date, cu agentul ocupat, afișată cu „Tyto deschis”) și spui dacă mai sunt și alte motive puse greșit.
3. Cele trei opriri false de la „De decis” din 12.12, 18:14–18:19 (descrise în `De_facut.md`): spui care vin din 159 și care erau dinainte, și ce ar trebui schimbat.
4. Suita `test_dirijor.py`.

Raportul în jurnal, pe puncte, cu „dovedit / infirmat / neverificat” și un rând final: „se poate folosi: da / nu, din cauza …”. Lucrezi după `_comun.md`.
