Eligibili: claude, codex
Fel: import
Efort: medium
Scrie în Sistem: da
Date: sqlite
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 372

# Sarcina 373: importul explicațiilor rescrise din Pașcanu 2005, capitolul I (p. 7–20), după reverificare

Lucrezi după `_comun.md`. Citești: `Echipa/Import/EXPLICATII.md` (pasul 5); `Lucru/explicatii/pascanu2005-c1-g001-g045.json`, `Lucru/explicatii/pascanu2005-c1-g046-g090.json`; `Lucru/explicatii-verificare/pascanu2005-c1-g001-g045.json`, `Lucru/explicatii-verificare/pascanu2005-c1-g046-g090.json`; `Lucru/explicatii-verificare/pascanu2005-c1-g001-g045-reverificare.json`, `Lucru/explicatii-verificare/pascanu2005-c1-g046-g090-reverificare.json`.

1. Intră explicațiile trecute din prima la verificare și cele îndreptate care trec la reverificare. Pe cele îndreptate și picate din nou le readuci în fișier la forma dinainte de rescriere (din Git, commitul de dinaintea sarcinii 369) și le numești în raport: grila păstrează explicația veche, nu rămâne fără.
2. Importul: `python3 Sistem/registru.py explicatii importa FIȘIER` pentru fiecare fișier, apoi `python3 Sistem/registru.py verifica`. Grilele nu le atingi. Lucrarea scrie doar în `cognito.db`; Cognito poate rămâne deschisă.

Raportul: câte au intrat noi, câte au rămas cele vechi (id-urile), ce au întors comenzile. `PENTRU ANDREI:` explicațiile grilelor din Pașcanu, capitolul I (p. 7–20), sunt rescrise în aplicație (mecanismul și capcana, nu doar cheia). Apoi `REZULTAT:`.
