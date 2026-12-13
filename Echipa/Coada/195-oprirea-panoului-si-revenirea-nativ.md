Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 195: Proba nativă a picat în trei locuri: oprirea panoului și revenirea din mutare (`revino`)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, `Lucru/atelier-175/cognito`, pe o ramură nouă `atelier-195`, pornită din `atelier` (`e5e09af`), și în `Lucru/atelier-183/proba_nativa.py` (rămâne la aceeași cale și cu aceeași comandă). Nu atingi coada reală, `Sistem/`, `Harta/`, `Materii/` și nici `Echipa/` din Cognito real.

**De ce.** Andrei a rulat proba nativă pe Mac (12.12, 22:29, `Atelier e5e09af | Python 3.9.6 / SQLite 3.51.0`). Au trecut toate punctele de import, conflict, JSON, mixt, progres, panou, punte și `muta`. Au picat trei:
- „cu WAL/SHM: Panoul probei nu s-a oprit: /private/tmp/c183-…/1/A/Echipa”;
- „fără WAL/SHM: Panoul probei nu s-a oprit: /private/tmp/c183-…/2/A/Echipa”;
- „mutare și revenire: revino restaurează Echipa veche, păstrează starea și oprește atelierul mutat”.

După probă, `pgrep -fl c183-` n-a găsit niciun proces, iar dosarul probei era șters. Deci panourile au murit, dar `Coada/stare/panou.json` n-a dispărut în cele 12 s de după SIGTERM (`opreste_panou` din probă așteaptă fișierul). La `revino`, una dintre cele patru condiții legate cu „and” a fost falsă; proba nu spune care. Sandboxul tău nu pornește socketuri, deci nu poți reproduce: lucrezi din cod și faci proba să-și aducă singură dovezile.

**Ce faci.**
1. **Panoul:** citești cum pornește (și din callbackul Pueue, ca proces detașat) și cum se oprește. La oprire, prin orice semnal obișnuit (TERM, INT, HUP) și la `opreste`, panoul își șterge `panou.json` și eliberează portul; un `panou.json` rămas de la un proces mort e recunoscut și curățat la pornirea următoare. Probă fără socket pentru partea de semnal și de fișier.
2. **`revino`:** oprește panoul, daemonul Pueue și puntea atelierului mutat și așteaptă să se închidă (cu termen și mesaj limpede) înainte să șteargă atelierul; nimic pornit din atelier nu-l mai poate recrea după aceea. La fel `muta`, pentru serviciile vechii `Echipa/`. Cauți în cod care dintre cele patru condiții din probă (atelierul șters, `mcp.sock` dispărut, marcajul `MUTAT_IN_ATELIER.md` scos, starea lucrării 6 păstrată) poate pica nativ și repari cauza.
3. **Proba își aduce dovezile:** fiecare condiție se verifică și se afișează separat. La orice „INFIRMAT”, înainte de curățenie, scrie în `Lucru/atelier-183/diagnostic/` (în afara `/tmp`): procesele rămase (`ps`), conținutul dosarului de stări, `panou.json`, jurnalul panoului și al punții, ieșirea lui `muta`/`revino`. Ultimul rând rămâne `PROBA NATIVĂ: trece` sau `PROBA NATIVĂ: NU trece — …`.
4. Suita pe ambele versiuni de Python/SQLite.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile, ce presupui și n-ai putut proba fără socketuri, și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` (cu comanda probei, pe un rând) și `REZULTAT:`.
