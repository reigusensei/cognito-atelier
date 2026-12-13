Dosar: ~/Desktop/Medicina/Cognito
Efort: medium
Lucrător: claude
Scrie în Sistem: da

# Sarcina 272: Aplică predarea lucrării 265 (Bănescu în registru), rămasă în /tmp

Lucrezi după `_comun.md`. Nu refaci munca lui 265: o aduci la locul ei.

**De ce.** Lucrarea 265 a terminat tot, dar a rulat cu „Bază separată: da”, deci n-a putut scrie decât în copia bazei. Greșeala e a antetului scris de Octopus: sarcina cerea și fișiere în afara bazei. Registrul e gata în copie, iar `Semnalari.tsv`, reparația de cod, ciornele 266–271 și raportul așteaptă în `/private/tmp/cognito-db-dq8n5iqr/predare/` (`PREDARE.md`).

**Ce faci**, după `PREDARE.md`:
1. `Semnalari.tsv` în `Texte/Banescu 2015/`.
2. Reparația de cod: în worktree, apoi pe `main`, după `_comun.md`, cu testele zonei atinse.
3. Ciornele 266–271 în `Echipa/Coada/ciorne/` din atelier, nepornite; verifici că dirijorul le citește (unealta sau comanda `sarcina N`).
4. **Registrul:** aplici în registrul real aceleași comenzi `registru.py` care au construit copia (sursa `banescu2015`, secțiunile, textul paginilor). Nu copiezi baza. Apoi `python3 Sistem/registru.py verifica` și compari numărul de secțiuni și de pagini cu copia (`/private/tmp/cognito-db-dq8n5iqr/`, doar citire). Dacă `PREDARE.md` nu are comenzile, le reconstruiești din copie, cu comenzile de listare ale lui `registru.py`.
5. Raportul lui 265 (din predare) intră în jurnal, cu comanda `adauga-raport` din nota dirijorului, sub titlul „sarcina 265”; apoi raportul tău.

Raportul tău, cel mult 6 rânduri: ce ai adus, cifrele registrului (copie față de real), testele. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
