Lucrător: claude
Efort: high
Depinde de: 70, 119
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 80: explicațiile rescrise — pilot capitolele 3 si 9

Citești: `Echipa/Import/EXPLICATII.md` (întreg); `Lucru/explicatii/pascanu2005-c3.json` și `Lucru/explicatii/pascanu2005-c9.json`; grilele acestor explicații, cu variantele, cheia, justificările și paginile lor (`python3 Sistem/registru.py --dosar COPIE item arata ID`, pe o copie a folderului făcută în `/tmp`, ca să nu deschizi baza reală); paginile citate, din `Texte/Pascanu 2005/`.

**De ce.** Explicațiile de acum sunt corecte, dar scurte: de cele mai multe ori repetă cheia și nu spun ce înseamnă termenul de care depinde răspunsul. Andrei a cerut explicații din care să înțeleagă.

1. Rescrii fiecare explicație din `Lucru/explicatii/pascanu2005-c3.json` și `Lucru/explicatii/pascanu2005-c9.json` după `EXPLICATII.md`, în același fișier. O explicație care trece deja cele șase întrebări poate rămâne cum e.
2. Lucrezi grilă cu grilă, cu pagina în față. Nu scrii din memorie ce spune cartea.
3. Nu atingi `Sistem/`, grilele sau alte fișiere. Id-urile și ordinea rămân.
4. La sfârșit verifici că fișierele sunt JSON valid, cu aceleași id-uri ca înainte și cu ambele câmpuri nevide.

Raportul în jurnal: câte ai rescris și câte ai lăsat, pe fișier; grilele la care pagina nu ți-a ajuns (text trunchiat, figură). Commit pe fișierele schimbate (`git add -f`, `Lucru/` e în `.gitignore`) și pe jurnal.
