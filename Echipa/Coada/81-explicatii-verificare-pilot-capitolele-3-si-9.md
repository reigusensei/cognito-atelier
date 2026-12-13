Lucrător: agy
Efort: high
Depinde de: 80
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 81: explicațiile verificate de alt furnizor — pilot capitolele 3 si 9

Excepție de la regulile comune: modifici doar `Lucru/explicatii-verificare/` și `Echipa/Jurnal.md`; nu rulezi nimic care scrie în `Sistem/`.

Citești: `Echipa/Import/EXPLICATII.md` (întreg); `Lucru/explicatii/pascanu2005-c3.json` și `Lucru/explicatii/pascanu2005-c9.json`; grilele lor (`python3 Sistem/registru.py --dosar COPIE item arata ID`, pe o copie în `/tmp`, ca la sondajul tău din 11.12); paginile citate, din `Texte/Pascanu 2005/`.

**De ce.** Explicațiile le-a rescris Claude. Înainte să ajungă în aplicație, fiecare e verificată de alt furnizor.

1. Fiecărei explicații îi pui cele șase întrebări din `EXPLICATII.md`. Ești sever la 2, 3, 4 și 6: o explicație care doar repetă cheia pică.
2. Scrii, pentru fiecare fișier, `Lucru/explicatii-verificare/` + același nume: `[{"id", "trece": true|false, "pica": [numerele întrebărilor], "motiv": "ce lipsește sau ce e greșit, într-o frază, cu pagina dacă e o greșeală de fapt"}]`, cu toate id-urile din fișier.
3. Nu corectezi explicațiile.

Raportul: o intrare la sfârșitul `Echipa/Jurnal.md`, cu titlul `## [data și ora] — Gemini → Andrei și Octopus: verificarea explicațiilor, pilot capitolele 3 si 9`: câte trec toate șase, câte pică la fiecare întrebare, orice greșeală de fapt (întrebările 1 și 5) cu id-ul și pagina, și cele mai slabe trei. Apoi commit (`git add -f Lucru/explicatii-verificare`) și jurnalul.
