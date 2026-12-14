Eligibili: codex, claude
Fel: cod
Efort: medium
Scrie în Sistem: da
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Cognito
Schimbă: Sistem/apis.py, Sistem/test_apis.py

# Sarcina 356: lotul Apis primește sursa și paginile în formă structurată (`--sursa ID --pagini DE-LA`), ca aplicația să lege lexicul de capitol

Lucrezi după `_comun.md`. Codul din `Sistem/` îl schimbi în copia ta; datele le probezi pe copii în `/tmp`; nu scrii în `registru_apis.json` real. Dacă `Sistem/test_apis.py` nu există, îl creezi.

**De ce (Nucleu v1.33 §1, Tyto v1.36 §6; verificarea 352).** Un capitol e „trecut” doar când și lotul Apis al lui e închis la ultima treaptă, dar lotul are azi doar `surse` ca text liber (`lot "MATERIE" --surse "…"`), deci aplicația nu poate spune ce capitol acoperă. Condiția a rămas în afara ecranului Progres (351) până aici.

**Ce faci** (`apis.py`, `lot_nou`, r. ~937, și comanda `lot`):
1. `apis.py lot "MATERIE" [--surse S] [--presupune P] --sursa ID --pagini DE-LA` — `--sursa` e un id din `surse` ale registrului SQLite (`Sistem/cognito.db`, tabelul `surse`; verifici că există), `--pagini` un interval de pagini tipărite (`51-57`; `51` = o pagină); se pot da mai multe perechi (`--sursa pascanu2005 --pagini 51-57 --sursa pascanu2005 --pagini 58-78`). Lotul primește câmpul `acoperire: [{"sursa": ID, "pagina_de": N, "pagina_la": M}, …]`; `surse` (textul) rămâne ca descriere. La un lot nou, lipsa perechii dă `EROARE` cu exemplul comenzii (Apis v1.36 o cere); `--reface` o păstrează dacă nu se dă alta.
2. `apis.py lot "MATERIE" --nr N --sursa ID --pagini DE-LA` — pune sau înlocuiește acoperirea unui lot existent, fără să-i atingă elementele (pentru loturile vechi: Genetică medicală #1 și #2, Farmacologie #1 — Octopus le completează după).
3. `apis.py loturi` arată acoperirea (`Pașcanu 2005, p. 51–57`), citind autorul și anul din `surse`.
4. Probe în `Sistem/test_apis.py`: lot nou cu acoperire; fără → eroare; sursă inexistentă → eroare; `--nr` pe lot existent; `loturi` o afișează; registrul vechi (loturi fără `acoperire`) se citește neschimbat.

**Ce nu intră:** protocolul Apis (Octopus), aplicația (Progres citește `acoperire` într-o lucrare următoare), loturile reale.

**Raportul:** comenzile cu exemple, testele înainte și după. `PENTRU ANDREI: nimic nou`. Apoi `REZULTAT:`.
