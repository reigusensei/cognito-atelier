# Raport — Rezolvă în antet

- `Echipa/dirijor.py` validează ID-urile întregi și prefixele unice de 8 caractere. Afișează o eroare pentru ID-uri necunoscute sau ambigue.
- După instalarea reușită, mută toate rândurile vizate în `Sistem/semnalari-rezolvate.jsonl`, cu sarcina care le-a rezolvat, instalarea și data. Folosește lacătul comun cu aplicația și scrierea atomică din Sistem.
- Fără `Construiește:`, cererea se aplică la prima instalare reușită după publicare, inclusiv una făcută de o lucrare de verificare ulterioară. La `ambele`, așteaptă reușita ambelor instalări.
- Numărul de ID-uri scoase intră în rezultatul și raportul instalării și în rândul pentru Andrei. Istoricul păstrează și versiunile succesive ale aceluiași ID, fără dubluri la reluare.
- `Echipa/test_dirijor.py` acoperă validarea, o construire picată, instalarea directă și amânată, raportarea, istoricul și reluarea după o scriere întreruptă. Scenariul amânat a trecut și cu SQLite.
- Antetul este documentat în `Echipa/Coada/_comun.md` și `Echipa/Atelier.md`. Nicio comandă nouă și nicio schimbare de protocol necesară.
- Instalările și datele pentru probe au fost în `/tmp`. Modificările din `Consum.tsv`, `De_facut.md`, `Jurnal.md` și `Stare.md` erau prezente la pornire.
- Suita `test_dirijor.py` a trecut pe copii izolate în `/tmp`: 238 de teste înainte și 242 după. `git diff --check` a trecut pentru cele patru fișiere ale sarcinii.
