Lucrător: claude
Fel: explicatii
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Schimbă: Lucru/explicatii/banescu2015-c5.json, Lucru/explicatii/banescu2015-c5-indreptate.json
Depinde de: 310

# Sarcina 311: explicațiile capitolului 5 din Bănescu 2015, îndreptate după verificare (importul vine după reverificare)

Citești: `Echipa/Import/EXPLICATII.md` („Drumul unui capitol”, pasul 3); `Lucru/explicatii/banescu2015-c5.json` și `Lucru/explicatii-verificare/banescu2015-c5.json`; grilele explicațiilor picate (`python3 Sistem/registru.py --dosar COPIE item arata ID`, pe o copie în `/tmp`); paginile lor, din `Texte/Banescu 2015/`, iar unde textul nu ajunge, scanul.

1. **Îndreptarea.** Pentru fiecare explicație cu `"trece": false`: dacă pică la 2, 3, 4 sau 6, o rescrii după motiv, cu pagina în față. Dacă pică la 1 sau 5, o corectezi doar dacă pagina lămurește fără dubiu; altfel o scoți din fișier (capitolul e nou, nu are o explicație veche) și o numești în raport. Dacă nu ești de acord cu verificatorul, lași explicația și spui de ce.
2. **Fără import.** Scrii fișierul `Lucru/explicatii/banescu2015-c5.json` cu explicațiile îndreptate și, alături, `Lucru/explicatii/banescu2015-c5-indreptate.json` cu lista id-urilor pe care le-ai schimbat (reverificarea de la alt furnizor le citește doar pe acestea). Nu scrii în date.

Raportul: câte au trecut din prima, câte ai îndreptat, câte au rămas fără explicație (cu id-urile), unde nu ești de acord cu verificatorul. Lucrezi după `_comun.md`.
