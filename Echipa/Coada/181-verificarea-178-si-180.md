Depinde de: 179, 180
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Model: claude-fable-5-2
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 181: Verificarea de la alt furnizor a lucrărilor 178 și 180 (importul controlat pentru fișierele JSON, instantaneul fără -wal, starea pe jumătate)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic. Lucrezi într-o clonă nouă a clonei lui Codex: `git clone Lucru/atelier-175/cognito Lucru/atelier-181/cognito` (Git-ul în `$TMPDIR`, ca la 176), pe ramura `atelier-175`, la commiturile lucrărilor 178 (`d38880f`, `5636354`) și 180 (din raportul lui). Nu atingi coada reală, `Sistem/`, `Harta/`, `Materii/` și nici `Echipa/` din Cognito real.

**De ce.** Andrei vrea echipa paralelă fără să renunțe la verificări și la coerența datelor (`Echipa/De_facut.md`, „REGULA” și „Ordinea de acum”). Codex a adus în importul controlat `lexic.json`, registrul Apis și `date.json` (178, jurnal 20:33), apoi a reparat instantaneul fără `-wal`/`-shm` și starea pe jumătate din importul mixt (180). Le verifică alt furnizor.

**Ce verifici**, cu probe pe copii ale datelor actuale, nu din citit:
1. **Importul JSON:** lucrări simultane pe intrări diferite intră; aceeași intrare dă „De decis” cu identificatorul; progresul lui Andrei din `lexic.json` (răspunsuri, stări, istoric, rundă), scris de `Aplicatia/fisiere.js` real în timpul importului, nu se pierde; un import mixt (bază + JSON) care pică la o parte nu aplică nimic. Cauți un caz în care se pierde, se dublează sau se suprascrie o intrare.
2. **Instantaneul:** merge cu și fără `-wal`/`-shm`, cu `/usr/bin/python3` și cu 3.15, cu Tyto închis sau deschis; nu scrie în baza reală; erorile care nu sunt „ocupat” se spun imediat.
3. **Starea pe jumătate (Codex n-a reparat-o în 180; raportul lui, 20:52: cere schimbări în aplicații, în afara clonei).** Nu repari. Măsori fereastra: cât durează, ce combinație poate vedea Tyto, Tyto nou sau un script care citește la mijlocul unui import mixt, dacă o citire la mijloc poate duce la o scriere greșită sau doar la o afișare trecătoare, și ce vede un cititor după o oprire forțată, până la recuperare. Apoi recomanzi cea mai simplă soluție care o închide, cu costul și riscul fiecăreia: (a) importul mixt așteaptă Tyto și Tyto nou închise, fără cod în aplicații; (b) cititorii iau același lacăt sau citesc un marcaj de generație (cod în `Aplicatia/fisiere.js` și în Tyto nou); (c) alta, dacă e mai bună.
4. **Compatibilitatea cu lucrarea 179** (ramura `atelier-179` din `Lucru/atelier-176/cognito`, a lui Claude): spui dacă cele două ramuri se unesc fără conflicte și, dacă nu, ce se ciocnește.
5. Suita, pe ambele versiuni de Python/SQLite.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
