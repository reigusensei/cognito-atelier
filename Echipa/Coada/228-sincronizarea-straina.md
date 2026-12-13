Dosar: ~/Desktop/Medicina/Cognito
Efort: medium
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 228: Programe străine care ating fișierele (Drive, iCloud, Spotlight, Time Machine): detectarea lor pe calea Cognito/Atelier și avertismentul

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, pe o ramură nouă `sincronizare`, pornită din `aplicare` dacă există, altfel din `final`. Nu atingi setările Mac-ului.

**De ce (problemă anticipată).** Pe 13.12 s-a aflat că Google Drive sincroniza Desktopul cu Cognito cu tot (legăturile dure de pe `.git/logs/HEAD`, `.tmp.driveupload`). Andrei îl repornește cu Desktopul debifat; iCloud „Desktop și Documente” poate face același lucru.

**Ce faci.**
1. Cum se recunoaște, din fișiere și atribute (fără socketuri, fără `ps` dacă sandboxul nu le dă), că un dosar e sincronizat de Drive sau iCloud, indexat sau exclus din Time Machine; ce urme lasă fiecare (legături dure, atribute extinse, fișiere-substituent).
2. Ce poate strica fiecare: SQLite cu WAL sincronizat pe jumătate, `.git` copiat în timpul unui commit, fișiere „doar în nor”.
3. Pe clonă: o verificare la pornirea dirijorului și în proba nativă, cu card în panou dacă Cognito sau Atelierul e sub un dosar sincronizat. Fără schimbări de setări.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
