Lucrător: claude
Fel: explicatii
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 288
Schimbă: Lucru/explicatii/banescu2015-restante-c1-c2.json

# Sarcina 289: explicațiile grilelor corectate din capitolele 1 și 2 din Bănescu 2015 („De ce” și „Capcana”)

Citești: `Echipa/Import/EXPLICATII.md` (întreg); grilele cu stare „verificat” din profilurile `banescu2015-c1-profil` și `banescu2015-c2-profil` care nu au explicație în `Lucru/explicatii/banescu2015-c1.json`, respectiv `Lucru/explicatii/banescu2015-c2.json` (`python3 Sistem/registru.py --dosar COPIE item lista --profil PROFIL --stare verificat`, apoi `item arata ID`, pe o copie a folderului în `/tmp`); paginile citate, din `Texte/Banescu 2015/`, cu `Semnalari.tsv`, iar unde textul nu ajunge, scanul (pagina PDF = pagina tipărită + 6).

**De ce.** Zece grile (șase din capitolul 1, patru din capitolul 2) au fost corectate după verificarea oarbă și au intrat în bancă abia după reverificare (sarcinile 279–280 și 287–288), deci după ce explicațiile capitolelor lor erau scrise. Sunt singurele fără explicație.

1. Scrii `Lucru/explicatii/banescu2015-restante-c1-c2.json` (fișier nou): câte un obiect `{"id", "de_ce", "capcana"}` pentru fiecare dintre aceste grile, în ordinea id-urilor, după cele șase întrebări din `EXPLICATII.md`. Explici forma corectată a grilei (revizia de acum), nu pe cea veche.
2. Lucrezi grilă cu grilă, cu pagina în față; nu scrii din memorie ce spune cartea.
3. Nu atingi `Sistem/`, grilele și fișierele de explicații ale capitolelor. La sfârșit verifici că fișierul e JSON valid, cu ambele câmpuri nevide. Dacă numeri altceva decât zece grile, spui în raport care sunt.

Raportul: câte explicații ai scris, cu id-urile; grilele la care pagina nu ți-a ajuns. Lucrezi după `_comun.md`.
