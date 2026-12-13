Lucrător: claude
Fel: explicatii
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 275
Schimbă: Lucru/explicatii/banescu2015-c2.json

# Sarcina 276: explicațiile capitolului 2 din Bănescu 2015 („De ce” și „Capcana”)

Citești: `Echipa/Import/EXPLICATII.md` (întreg); grilele profilului `banescu2015-c2-profil` cu stare „verificat”, cu variantele, cheia, justificările și paginile (`python3 Sistem/registru.py --dosar COPIE item lista --profil banescu2015-c2-profil --stare verificat`, apoi `item arata ID`, pe o copie a folderului în `/tmp`); paginile citate, din `Texte/Banescu 2015/`, cu `Semnalari.tsv`, iar unde textul nu ajunge, scanul (pagina PDF = pagina tipărită + 6).

**De ce.** Capitolul e nou: grilele lui nu au încă explicații. Andrei le citește în Tyto nou, după ce răspunde.

1. Scrii `Lucru/explicatii/banescu2015-c2.json` (fișier nou): câte un obiect `{"id", "de_ce", "capcana"}` pentru fiecare grilă verificată a profilului, în ordinea id-urilor, după cele șase întrebări din `EXPLICATII.md`.
2. Lucrezi grilă cu grilă, cu pagina în față; nu scrii din memorie ce spune cartea. Cartea e un curs: unde textul e doar o listă, dai criteriul după care se ține minte.
3. Nu atingi `Sistem/` și grilele. La sfârșit verifici că fișierul e JSON valid, cu toate id-urile și cu ambele câmpuri nevide.

Raportul: câte explicații ai scris; grilele la care pagina nu ți-a ajuns (text trunchiat, figură, tabel). Lucrezi după `_comun.md`.
