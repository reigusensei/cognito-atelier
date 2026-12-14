# Raport 393 — Panoul pentru Andrei

- `Echipa/panou.html` deschide Acum, Gata azi și De făcut de tine. Detalii păstrează controalele și afișează numerele, titlurile întregi, dependențele și cotele.
- `Echipa/dirijor.py` ordonează publicările zilei după ora Bucureștiului și afișează separat instrucțiunile pentru Andrei și deciziile lui Octopus în `Stare.md`.
- Instalările și deciziile de conținut ajung la Andrei. Punctele lui Octopus ajung și la Andrei după 24 de ore de așteptare și de inactivitate a lui Octopus ori prin `jurnal_scrie` către `andrei`, cu subiectul `Pentru Andrei COD`.
- Panoul poate copia o comandă pentru Terminal trimisă de Octopus. Folosirea panoului este descrisă în `Echipa/Atelier.md`.
- Probe actualizate în `Echipa/test_dirijor.py`, `Echipa/test_panou_oprire.py` și `Echipa/test_sfat_panou.py`.
- Înainte, suita pe copia inițială a raportat 430 de probe, cu 17 eșecuri, 24 de erori și 29 omise. Actualizarea stării eșua la calculul zilei pentru „Gata azi”.
- După, `python3 -B -m unittest discover -s Echipa -v` pe copia temporară cu scripturile Sistem a avut 436 de reușite și 4 probe omise din lipsa istoricului Cognito și a accesului la socketuri.
- La pornire existau deja diferențe în `Echipa/Consum.tsv`, `Echipa/Jurnal.md` și `Echipa/Stare.md`.
- Panoul trebuie repornit după publicare.
