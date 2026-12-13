Lucrător: claude
Model: sonnet
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem

# Sarcina 151: măsurătoare de model — explicațiile capitolului 5 scrise de Sonnet

Citești: `Echipa/Import/EXPLICATII.md` (întreg); explicațiile capitolului 5 dinaintea rescrierii (`git show 229a22c:Lucru/explicatii/pascanu2005-c5.json`); grilele lor, cu variantele, cheia, justificările și paginile (`python3 Sistem/registru.py --dosar COPIE item arata ID`, pe o copie a folderului făcută în `/tmp`); paginile citate, din `Texte/Pascanu 2005/`. **Nu citești** `Lucru/explicatii/pascanu2005-c5.json` de acum, `Lucru/explicatii-verificare/` și nici rapoartele sarcinilor 96 și 97 din jurnal: acolo e rescrierea făcută de Opus și verificarea ei.

**De ce.** Andrei vrea ca modelul să se aleagă după felul lucrării. Pentru scrierea explicațiilor nu avem nicio măsurătoare: aceeași lucrare a făcut-o Opus (sarcina 96, aceleași instrucțiuni, același efort). Tu o faci cu Sonnet, iar alt furnizor le compară orb (sarcina 152).

1. Rescrii fiecare dintre cele 32 de explicații după `EXPLICATII.md`, grilă cu grilă, cu pagina în față, pornind de la versiunea din `229a22c`. Rezultatul îl scrii în `Lucru/comparatii/explicatii-c5/sonnet.json`, în același format, cu aceleași id-uri în aceeași ordine. Nu atingi `Lucru/explicatii/`, `Sistem/` sau grilele.
2. Pregătești perechea oarbă, în `Lucru/comparatii/explicatii-c5/`: `A.json` și `B.json` sunt, în ordine trasă la întâmplare (`python3 -c "import secrets; print(secrets.randbelow(2))"`), fișierul tău și rescrierea lui Opus (`git show 8fdac14:Lucru/explicatii/pascanu2005-c5.json`). Care e care scrii doar în `cheie.txt`, în același dosar; nu în jurnal și nu în răspunsul final.
3. Verifici: JSON valid, 32 de id-uri în aceeași ordine în toate fișierele, ambele câmpuri nevide.

Raportul în jurnal: câte ai rescris, grilele la care pagina nu ți-a ajuns; fără să spui care fișier e A și care e B. Commit pe fișierele din `Lucru/comparatii/explicatii-c5/` (`git add -f`), fără `cheie.txt`, și pe jurnal. Lucrezi după `_comun.md`.
