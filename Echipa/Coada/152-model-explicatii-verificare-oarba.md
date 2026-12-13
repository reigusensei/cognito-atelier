Lucrător: codex
Efort: medium
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Depinde de: 151
Schimbă: Lucru/comparatii/explicatii-c5/

# Sarcina 152: măsurătoare de model — verificarea oarbă a două rescrieri ale capitolului 5

Excepție de la regulile comune: modifici doar `Lucru/comparatii/explicatii-c5/` și `Echipa/Jurnal.md`; nu rulezi nimic care scrie în `Sistem/`.

Citești: `Echipa/Import/EXPLICATII.md` (întreg, cu cele șase întrebări ale verificării); `Lucru/comparatii/explicatii-c5/A.json` și `B.json`; grilele lor (`python3 Sistem/registru.py --dosar COPIE item arata ID`, pe o copie în `/tmp`); paginile citate, din `Texte/Pascanu 2005/`, și `Semnalari.tsv`. **Nu deschizi** `cheie.txt`, `sonnet.json`, `Lucru/explicatii/`, `Lucru/explicatii-verificare/` și nici rapoartele sarcinilor 96, 97 și 151 din jurnal.

**De ce.** A și B sunt aceleași 32 de explicații, rescrise de două modele diferite după aceleași instrucțiuni. Nu știi care e care. Din verdictul tău se hotărăște ce model scrie explicațiile de acum înainte.

1. Verifici fiecare explicație din A și din B cu cele șase întrebări din `EXPLICATII.md`, cu grila și pagina în față, la fel de sever pentru amândouă. Rezultatele: `verificare-A.json` și `verificare-B.json`, câte o intrare pe id, cu întrebările picate și motivul într-o propoziție.
2. Pentru fiecare grilă spui și care explicație l-ar ajuta mai mult pe student: A, B sau la fel.

Raportul în jurnal, ca tabel: pentru A și pentru B, câte trec toate șase întrebările, câte pică pe fiecare întrebare, greșelile de fapt (întrebările 1 și 5) cu id-ul și pagina; apoi „mai bună: A de x ori, B de y ori, la fel de z ori”. Lucrezi după `_comun.md`.
