Lucrător: codex
Efort: high
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Atelier
Depinde de: 319
Schimbă: Echipa/atelier_db.py, Echipa/test_atelier_db.py, Echipa/dirijor.py, Echipa/test_dirijor.py, Echipa/mcp_cognito.py, Echipa/test_mcp_cognito.py, Echipa/panou.html, Echipa/Atelier.md

# Sarcina 322: Runda 3 — o singură sursă de adevăr: baza de coordonare `atelier.db`, pregătită și probată pe copie (nu se pune în funcțiune)

Lucrezi după `_comun.md`, în atelier, în copia ta. **Nimic nu se schimbă pe coada reală:** livrarea e codul, migrarea și proba pe copie; trecerea o face Octopus cu acordul lui Andrei, după verificarea 323, cu coada oprită.

**De ce.** Starea cozii e împrăștiată în ~300 de `stare.json`, `tablou.json`, `Consum.tsv`, `liberi/limite/repaus/copii/anuntate/date_ok.json`, `estimari.jsonl`, `cote.jsonl` și în starea Pueue; dependențele trăiesc și în antete și în Pueue, de aceea dirijorul scoate și repune joburi, id-urile se schimbă (sarcina 268 a avut patru), apar `DependencyFailed` fantomă și joburi `Failed` rămase; panoul nu poate da statistici fidele. Ideea e a lui Andrei (12.12, 04:13).

## Ce faci
1. `Echipa/atelier_db.py`: SQLite în WAL, `busy_timeout` 5 s, un singur scriitor pe tranzacții scurte; tabelele `sarcini` (nr, fișier, antet, faza, lucrător, model, efort, depinde_de, banda, creat, publicat), `incercari` (tot ce e azi în `incercari` din `stare.json` și în `Consum.tsv`), `asteptari` (motiv, de la, până la), `cote` (citirile), `limite`, `rapoarte` (din 318), `decizii` („De decis”, cu rezolvarea), `evenimente` (jurnal de operații, append-only). Scrierile trec printr-un singur modul; citirile sunt libere.
2. Migrarea: `atelier_db.py importa --din Coada/stare --consum Consum.tsv` umple baza din fișierele de azi, idempotent (a doua rulare nu schimbă nimic), cu un raport al diferențelor.
3. Dirijorul citește și scrie prin modul, în spatele acelorași funcții (`citeste_stare`, `salveaza`, `noteaza_asteptarea`, `inregistreaza_consum`, `limite`, `de_decis`, `tablou`), cu un comutator `COGNITO_ATELIER_DB=1`; fără comutator, codul de azi rămâne neschimbat. Pueue devine doar executor: un job pe rulare, fără `--after`; dirijorul hotărăște din bază ce pornește (`gata_de_pornire` pe bază), deci dispar `joburi_moarte`, scoaterile și repunerile. `tablou.json` și `Stare.md` se generează din bază.
4. Panoul primește, din bază, pagina „Statistici”: durata și așteptarea pe fel de lucrare (mediana și p95), reușita pe agent, tokenii pe rezultat acceptat, cât găsește verificatorul.
5. Proba de echivalență: aceeași zi de rulări simulate (agenți falși, cu limite, amânări, o supraîncărcare, o oprire) rulată cu și fără comutator dă aceleași faze, aceleași așteptări și același consum; o oprire forțată (SIGKILL) în orice punct nu lasă baza inconsistentă (`PRAGMA integrity_check`, tranzacții).

Raportul: schema, raportul migrării pe o copie a stărilor reale, rezultatul probei de echivalență, ce rămâne de făcut la trecere (pașii pentru Octopus). Cel mult 10 rânduri. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
