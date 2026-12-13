Lucrător: agy
Efort: medium
Depinde de: 128
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 129: verificarea propunerii de remapare a băncii (alt furnizor)

Excepție de la regulile comune: modifici doar `Lucru/banca-remapare/` și `Echipa/Jurnal.md`; nu rulezi nimic care scrie în `Sistem/`.

Citești: `Lucru/banca-remapare/propunere.json` și `propunere.md`; `Materii/Genetica medicala/Harta materiei.md` (ramurile 10–18); itemii din `Sistem/date.json` (copie în `/tmp`); paginile citate, din `Texte/Pascanu 2005/` (`p-NNN.txt`, numerotarea cărții).

Pentru fiecare item din propunere verifici două lucruri: că pagina din `sursa` chiar conține data (întrebarea și răspunsul) și că modulul propus are subiectul ei (titlul modulului din hartă). Verdictul: `ok`, `alt_modul` (cu modulul tău și motivul) sau `nesigur` (cu motivul). Scrii `Lucru/banca-remapare/verdicte.json`: `{"verdicte": [{"id": "…", "verdict": "ok", "modul": "…", "motiv": "…"}]}`, cu toți itemii din propunere, și `verdicte.md` cu cifrele: câte `ok`, câte `alt_modul`, câte `nesigur`.

Raportul în jurnal, cel mult 12 rânduri. `PENTRU ANDREI:` câte mutări sunt sigure și câte au rămas în dubiu.
