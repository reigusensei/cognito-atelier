Lucrător: claude
Fel: import
Efort: high
Scrie în Sistem: da
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 310

# Sarcina 311: explicațiile capitolului 5 din Bănescu 2015, îndreptate după verificare și importate

Citești: `Echipa/Import/EXPLICATII.md` („Drumul unui capitol”, pasul 3); `Lucru/explicatii/banescu2015-c5.json` și `Lucru/explicatii-verificare/banescu2015-c5.json`; grilele explicațiilor picate (`python3 Sistem/registru.py --dosar COPIE item arata ID`, pe o copie în `/tmp`); paginile lor, din `Texte/Banescu 2015/`, iar unde textul nu ajunge, scanul.

1. **Îndreptarea.** Pentru fiecare explicație cu `"trece": false`: dacă pică la 2, 3, 4 sau 6, o rescrii după motiv, cu pagina în față. Dacă pică la 1 sau 5, o corectezi doar dacă pagina lămurește fără dubiu; altfel o scoți din fișier (capitolul e nou, nu are o explicație veche) și o numești în raport. Dacă nu ești de acord cu verificatorul, lași explicația și spui de ce.
2. **Importul**, cu Tyto și Tyto nou închise: `python3 Sistem/registru.py explicatii importa Lucru/explicatii/banescu2015-c5.json`, apoi `python3 Sistem/registru.py verifica`. Grilele nu le atingi.

Raportul: câte au trecut din prima, câte ai îndreptat, câte au rămas fără explicație (cu id-urile), unde nu ești de acord cu verificatorul, ce au întors comenzile. Lucrezi după `_comun.md`.
