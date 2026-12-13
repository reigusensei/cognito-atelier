Lucrător: claude
Fel: import
Efort: medium
Scrie în Sistem: da
Date: sqlite
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 329

# Sarcina 330: importul explicațiilor capitolului 6 din Bănescu 2015, după reverificare

Citești: `Echipa/Import/EXPLICATII.md` (pasul 5); `Lucru/explicatii/banescu2015-c6.json`, `Lucru/explicatii-verificare/banescu2015-c6.json` și `Lucru/explicatii-verificare/banescu2015-c6-reverificare.json`.

1. Intră în import explicațiile trecute din prima la verificare și cele îndreptate care trec la reverificare. Pe cele îndreptate și picate din nou le scoți din fișierul de import (fără explicație nouă) și le numești în raport, cu motivul reverificării; nu le mai rescrii tu.
2. Importul: `python3 Sistem/registru.py explicatii importa Lucru/explicatii/banescu2015-c6.json`, apoi `python3 Sistem/registru.py verifica`. Grilele nu le atingi. Lucrarea scrie doar în `cognito.db`.

Raportul: câte au intrat, câte au rămas fără explicație (id-urile), ce au întors comenzile. Lucrezi după `_comun.md`.
