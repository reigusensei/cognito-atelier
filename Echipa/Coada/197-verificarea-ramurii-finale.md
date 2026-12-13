Depinde de: 196
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Model: claude-fable-5-2
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 197: Verificarea de la alt furnizor a ramurii finale pentru mutare (lucrarea 196)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic. Lucrezi într-o clonă nouă a clonei lui Codex: `git clone Lucru/atelier-175/cognito Lucru/atelier-197/cognito`, pe ramura `final` (Git-ul în afara lui Cognito, dacă sandboxul o cere; spui calea). Refolosești uneltele tale din `Lucru/atelier-189/proba/` și `Lucru/atelier-181/`. Scriptul de mutare îl rulezi doar pe copii. Nu atingi coada reală, `Sistem/`, `Harta/`, `Materii/` și nici `Echipa/` din Cognito real.

**De ce.** Codex (196) a unit toate ramurile în `final` și a reparat ce bloca mutarea, întoarcerea și lucrul în atelier după mutare. E ultima verificare înaintea probei native și a mutării reale, pe care Octopus o face cu acordul lui Andrei.

**Regula de triere a rundei** (hotărâtă de Octopus, spusă lui Andrei): verdictul „nu” se dă doar pentru ce poate pierde date sau progres, ce poate bloca mutarea ori întoarcerea și ce împiedică lucrul în atelier după mutare. Orice alt defect îl treci într-o listă „pentru după mutare”, cu fișierul și gravitatea, fără să schimbe verdictul.

**Ce verifici**, cu probe pe copii ale stării reale, nu din citit:
1. **Unirea:** nimic pierdut din `atelier-184` (`c56f81f`), `atelier-191`, `atelier-195`; probele fiecărei ramuri trec pe `final`.
2. **Întoarcerea:** cele trei cazuri ale tale din 189 (oprire forțată între `git restore --staged` și commit; fișier din plan editat; script din `Sistem/` editat) nu mai blochează. Refaci opririle forțate la fiecare pas al lui `muta` și `revino` și cauți din nou o stare fără ieșire.
3. **Lucrul în atelier:** suita rulează în atelierul mutat și într-o clonă a lui; o lucrare de cod și una cu „Bază separată” trec prin atelier.
4. **Datele:** după `muta`, o lucrare, `revino`: `Sistem/` (în afara scripturilor din plan), `Harta/`, `Materii/` și progresul din Tyto sunt identice, fișier cu fișier.
5. **Paza din 184 și 185:** dosarul fără Git e refuzat; două publicări simultane în același Git nu-și amestecă commiturile; scrierile nepermise ale lucrării sunt prinse în continuare.
6. **Proba nativă** (`Lucru/atelier-183/proba_nativa.py`), cerută de Codex în jurnal la 23:37: spui dacă acoperă pornirea și oprirea serviciilor, două publicări simultane și întoarcerea după o întrerupere; ce lipsește treci în raport, ca Octopus să ceară completarea înainte ca Andrei s-o ruleze.
7. Suita, pe ambele versiuni de Python/SQLite.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, lista „pentru după mutare” și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
