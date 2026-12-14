Lucrător: codex
Fel: import
Efort: low
Scrie în Sistem: da
Date: sqlite
Prioritate: sistem
Depinde de: 342
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 345: profilul „Pașcanu 2005 · bibliografia examenului (până la p. 79)” în bibliografia aplicației

Lucrezi după `_comun.md`. Scrii doar în `cognito.db`, prin `registru.py`; Tyto și Tyto nou pot rămâne deschise. Nu schimbi nicio grilă și niciun profil existent.

**De ce (Andrei, 14.12, 13:05: „Am primit bibliografia. Până la pagina 79.”).** Examenul de miercuri are bibliografia din Pașcanu până la pagina 79 (capitolele I–VI și începutul lui VII). În registru, un interval de pagini pe o sursă înseamnă cerințele cu pagina în interval (vederea `profil_cerinte`); Octopus a numărat pe o copie: 287 de cerințe și 318 grile verificate cu toate cerințele până la p. 79.

**Ce faci:**
1. Scrii `/tmp/profil-pascanu-examen.json` cu exact acest conținut:
   `{"id": "pascanu2005-examen-p79", "nume": "Pașcanu 2005 · bibliografia examenului (până la p. 79, cap. I–VI)", "punctaj": {}, "continut": [{"sursa": "pascanu2005", "pagina_de": 1, "pagina_la": 79}]}`
2. `python3 Sistem/registru.py profil adauga /tmp/profil-pascanu-examen.json`
3. `python3 Sistem/registru.py profil arata pascanu2005-examen-p79` — în raport scrii câte cerințe și câți itemi are; aștept în jur de 287 de cerințe și 318 grile (abaterile le numești).
4. `python3 Sistem/registru.py verifica`
Dacă profilul există deja (comanda refuză id-ul), nu-l rescrii și raportezi.

**Raportul:** ce a întors fiecare comandă. `PENTRU ANDREI:` un rând: în aplicație, la „Schimbă bibliografia”, a apărut „Pașcanu 2005 · bibliografia examenului (până la p. 79)”, cu grilele din capitolele I–VI; dacă nu apare, închide și deschide din nou aplicația. Apoi `REZULTAT:`.
