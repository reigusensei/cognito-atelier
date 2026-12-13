Lucrător: claude
Fel: import
Efort: high
Scrie în Sistem: da
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 164

# Sarcina 170: explicațiile semnalate la corectitudine, confruntate cu pagina și îndreptate — capitolele 7, 8 și 9

Citești: `Echipa/Import/EXPLICATII.md` (întrebările 1 și 5); din `Lucru/explicatii-corectitudine/pascanu2005-c7.json`, `Lucru/explicatii-corectitudine/pascanu2005-c8.json`, `Lucru/explicatii-corectitudine/pascanu2005-c9.json`, doar intrările cu `pica` nevid; explicațiile lor de acum, din `Lucru/explicatii/pascanu2005-c7.json`, `Lucru/explicatii/pascanu2005-c8.json`, `Lucru/explicatii/pascanu2005-c9.json`; grilele lor (`python3 Sistem/registru.py --dosar COPIE item arata ID`, pe o copie în `/tmp`); paginile citate, din `Texte/Pascanu 2005/`, iar unde textul nu ajunge, scanul paginii.

**De ce.** Al doilea verificator (Codex, sarcina 164) a recitit aceste explicații doar la corectitudine. Tu arbitrezi fiecare semnalare cu pagina în față, ca în sarcina 155.

1. Pentru fiecare explicație semnalată: verdictul „Codex are dreptate”, „explicația e corectă” (cu rândul din pagină care o susține) sau „pagina nu lămurește”.
2. Îndrepți doar explicațiile la care pagina lămurește fără dubiu, după `EXPLICATII.md`; celelalte rămân cum sunt și le numești în raport. Dacă nimic nu e semnalat, nu schimbi nimic și spui asta.
3. Importul fiecărui fișier schimbat: `python3 Sistem/registru.py explicatii importa FIȘIER`, apoi `registru.py verifica`. Grilele nu le atingi.

Raportul în jurnal: verdictul pe fiecare explicație semnalată, cu pagina; câte ai îndreptat; de câte ori a avut dreptate Codex. Commit pe fișierele de explicații schimbate (`git add -f`) și pe jurnal. Lucrezi după `_comun.md`.
