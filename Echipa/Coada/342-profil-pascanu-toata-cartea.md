Lucrător: codex
Fel: import
Efort: low
Scrie în Sistem: da
Date: sqlite
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 342: profilul „Pașcanu 2005 · toată cartea (LP)” în bibliografia aplicației

Lucrezi după `_comun.md`. Scrii doar în `cognito.db`, prin `registru.py`; Tyto și Tyto nou pot rămâne deschise. Nu schimbi nicio grilă și niciun profil existent.

**De ce (Andrei, 14.12: învață azi pe cartea de lucrări practice).** La „Schimbă bibliografia” aplicația oferă doar profilurile pe capitole din Pașcanu și „Toată bibliografia”, care amestecă și Bănescu. Lipsește un profil cu întreaga carte de LP. În registru, o intrare din `continut` cu doar `sursa` înseamnă toată sursa (vederea `profil_cerinte`).

**Ce faci:**
1. Scrii `/tmp/profil-pascanu-toata-cartea.json` cu exact acest conținut:
   `{"id": "pascanu2005-toata-cartea", "nume": "Pașcanu 2005 · toată cartea (LP, capitolele I–XIII)", "punctaj": {}, "continut": [{"sursa": "pascanu2005"}]}`
2. `python3 Sistem/registru.py profil adauga /tmp/profil-pascanu-toata-cartea.json`
3. `python3 Sistem/registru.py profil arata pascanu2005-toata-cartea` — în raport scrii câte cerințe și câți itemi are; aștept toate cele 456 de grile verificate din Pașcanu (și nicio grilă din Bănescu).
4. `python3 Sistem/registru.py verifica`
Dacă profilul există deja (comanda refuză id-ul), nu-l rescrii și raportezi.

**Raportul:** ce a întors fiecare comandă. `PENTRU ANDREI:` un rând: în aplicație, la „Schimbă bibliografia”, a apărut „Pașcanu 2005 · toată cartea”; dacă nu apare, închide și deschide din nou aplicația. Apoi `REZULTAT:`.
