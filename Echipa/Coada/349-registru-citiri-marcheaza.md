Eligibili: codex, claude
Fel: cod
Efort: medium
Scrie în Sistem: da
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Cognito
Schimbă: Sistem/registru.py, Sistem/test_registru.py

# Sarcina 349: `registru.py citiri marcheaza` — Corvus poate scrie în registru paginile predate

Lucrezi după `_comun.md`. Codul din `Sistem/` îl schimbi în copia ta; datele le probezi pe o copie a bazei în `/tmp`. Nu scrii în `cognito.db` real.

**De ce (Andrei, 14.12, 13:41–13:45; `Echipa/De_facut.md`, firul 3).** Progresul trece pe bibliografie (carte → capitol → cerințe). Azi marcajul „Am citit” se poate pune doar din aplicație (`fisiere.js`, „citiri” pe o secțiune); Corvus, la finalul unei sesiuni, n-are cum să scrie în registru ce pagini a predat, deci Progres arată doar ce s-a testat, nu și ce s-a învățat.

**Ce faci:** o comandă nouă, lângă `citiri lista` și `citiri anuleaza`:
`python3 Sistem/registru.py citiri marcheaza --sursa ID (--sectiune ID | --pagini DE-LA) [--data AAAA-LL-ZZTHH:MM:SS] [--motiv "…"]`
- marchează ca citite cerințele neexcluse ale sursei din secțiunea dată (cu subsecțiunile ei, ca în aplicație: `sectiuni_stramosi`) sau cu pagina în interval; cele deja citite rămân cu data veche (nu se rescriu, nu se dublează); data implicită e acum;
- tipărește câte a marcat, câte erau deja citite și, pe secțiune, câte cerințe au rămas necitite;
- scrie în `modificari` ca aplicația (tabel „citiri”), cu motivul, dacă așa fac celelalte scrieri ale registrului; altfel notezi în raport cum se înregistrează;
- copia de siguranță înainte de scriere, ca la orice scriere a registrului; `--sursa` inexistentă, secțiune din altă sursă sau interval invers → `EROARE: …` fără scriere;
- rândul de ajutor din capul scriptului (`citiri marcheaza …`) și proba în `test_registru.py`: marcare pe secțiune, pe pagini, a doua rulare nu schimbă nimic, erorile.

**Ce nu intră:** protocoalele (le schimbă Octopus), aplicația, orice scriere în date reale.

**Raportul:** comanda cu un exemplu de ieșire, testele înainte și după. `PENTRU ANDREI: nimic nou`. Apoi `REZULTAT:`.
