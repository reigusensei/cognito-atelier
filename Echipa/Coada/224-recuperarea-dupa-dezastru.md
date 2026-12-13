Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 224: Recuperarea după dezastru: copia de siguranță a întregului Cognito, refacerea ei într-un dosar gol și ce faci dacă cognito.db e stricat

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, pe o ramură nouă `recuperare`, pornită din `aplicare` dacă există, altfel din `final`. Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/` reale; lucrezi pe copii.

**De ce (problemă anticipată).** Tot progresul lui Andrei stă într-un singur Mac: `cognito.db`, fișierele JSON, harta și Git-ul local. Drive a sincronizat Desktopul fără să știm. Nimeni n-a încercat vreodată să refacă sistemul dintr-o copie.

**Ce faci.**
1. Un script `copie_siguranta.py` (pe clonă): copia consecventă a datelor (SQLite prin backup API, JSON-urile, harta, materiile, Git-ul ca bundle) într-un dosar dat, cu amprente și cu un fișier-manifest. Nu șterge nimic.
2. Refacerea: din copie, într-un dosar gol, apoi `registru.py verifica` și compararea tabel cu tabel și fișier cu fișier.
3. Cazurile rele, pe copii: `cognito.db` trunchiat, pagini stricate, WAL rămas fără bază, un JSON tăiat la jumătate. Pentru fiecare: ce observă scripturile, ce se poate salva, din ce copie.
4. Propunerea, doar scrisă: unde ar trebui să stea copiile (nu în Desktop dacă Drive revine), cât de des, și un card în panou când ultima copie e prea veche.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
