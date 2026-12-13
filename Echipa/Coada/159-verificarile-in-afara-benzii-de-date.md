Lucrător: claude
Fel: cod
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Depinde de: 157

# Sarcina 159: lucrările care doar citesc nu mai țin banda de date; timpul de așteptare, separat de timpul de lucru

Citești: din `Echipa/dirijor.py`: `scrie_in_date`, `scrieri_nepazite`, `banda_date`, `cli` (variantele doar pentru citire ale lui `codex` și `agy`), paza de după sarcină (`permise_codex`, `FARA_AMPRENTA`), `pazeste_datele` și scrierea în `Consum.tsv`; din `Echipa/De_facut.md`, rândul de la „Mărunte de sistem” din 12.12, 14:30, și paragraful „Pentru etapa de monitorizare” (GPT, 17:20), punctul 1; `Protocoale/Sistem_echipa.md`, punctul „Coada”.

**De ce (Andrei, 12.12, 17:22).** Orice lucrare a lui Codex sau a lui Gemini intră azi în banda de date, pentru că scrierile lor nu se pot îngrădi. Pe 12.12, o verificare a lui Codex (152) a ținut banda 35 de minute și toate importurile au așteptat după ea, deși verificarea doar citea și scria un raport. Iar timpul pierdut așa nu se vede nicăieri: `Consum.tsv` are doar durata lucrului.

1. **Câmp nou în antet, `Doar citire: da`.** O astfel de lucrare are voie să schimbe doar `Echipa/Jurnal.md` și fișierele din `Schimbă:`, iar `Schimbă:` nu poate numi nimic din `Sistem/`, `Harta/` sau `Materii/` (altfel antetul e refuzat, cu mesaj). Ea nu intră în banda de date: rulează în banda agentului, în paralel cu scrierile.
2. **Paza rămâne.** După lucrare, dirijorul compară datele (`FISIERE_DATE`) cu starea dinainte, ca azi. Dacă o lucrare „doar citire” a schimbat date sau alt fișier decât cele permise, nu se publică: ajunge la „De decis”, cu fișierele numite. Dacă între timp o scriere din banda de date a schimbat datele, asta nu se pune în seama ei (verifici cum deosebești cele două cazuri și spui în raport ce garantezi).
3. Unde CLI-ul o permite fără să strice raportul din jurnal, lucrarea „doar citire” pornește cu scrierea restrânsă la dosarele permise; unde nu, rămâne paza de la punctul 2. Spui în raport ce ai putut restrânge la `codex` și la `agy`.
4. **Așteptarea.** Pentru fiecare rulare, dirijorul ține minte cât a așteptat lucrarea de când putea porni până a pornit și de ce (banda de date ținută de cine, agentul ocupat cu ce, limita, Tyto deschis, dependențe). În `Consum.tsv`: două coloane noi la sfârșit, `asteptare_min` și `motiv_asteptare`, fără să strice citirea rândurilor vechi. În `Stare.md`, la lucrările care așteaptă acum: de cât timp și de ce.

Probele, pe o copie (`--dosar` în `/tmp`): o lucrare „doar citire” a lui `codex` rulează cât banda de date e ținută de alta; una care atinge `Sistem/` e oprită la „De decis”; antetul cu `Schimbă:` în `Sistem/` e refuzat; fără câmp, nimic nu se schimbă; coloanele noi apar și rândurile vechi se citesc. Testele vechi trec. Nu atingi datele și nici protocoalele; rândul de adăugat la „Coada” în `Sistem_echipa.md` îl descrii în raport. Lucrezi după `_comun.md`.
