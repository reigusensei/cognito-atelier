Depinde de: 242
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 243: Verificarea de la alt furnizor a planului mutării (242)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic și nu rulezi `muta`. Citești `Lucru/atelier-175/plan-mutare/`.

**Ce verifici.** (1) Fiecare amprentă din `plan-mutare.json` se potrivește cu fișierul de acum, iar `muta --proba --plan` trece pe o copie. (2) Fiecare înlocuire schimbă doar căile spre `Echipa/`, niciun alt cuvânt (diferență linie cu linie față de fișierul curent). (3) Nu lipsește nicio cale veche: cauți tu, independent, în tot Cognito, `Aplicatia/`, `Tyto-nou/`, `.claude/`, `.codex/`, fiecare trimitere la `Cognito/Echipa` sau `../Echipa` și o compari cu planul și cu `Pasi_manuali.md`. (4) Pașii manuali pentru clienții din `~` sunt identici cu `Aplicare.md` din inventarul tău (206/207) și au rândurile de revenire. (5) `Comanda.md` folosește `--ref refs/heads/final` și dă „Cod din 297abb5” (sau commitul curent al lui `final`, dacă a avansat; atunci spui de ce).

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
