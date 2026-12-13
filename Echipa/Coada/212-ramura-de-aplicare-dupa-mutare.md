Depinde de: 208, 210, 211
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 212: Ramura de aplicare de după mutare: toate ramurile pregătite, unite într-una, cu suita întreagă

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, `Lucru/atelier-175/cognito`. Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** După mutare, atelierul primește într-o singură trecere tot ce s-a pregătit pentru după: `sfat` (198), `dupa-mutare` (200, 201), `dupa-mutare-2` (210), `muta-dupa` (204), `mcp-jurnal` (208), plus ce a schimbat 211 pe `final`. Andrei vrea viteză: aplicarea trebuie să fie o singură unire, deja probată, nu șase.

**Ce faci.**
1. Ramura `aplicare`, pornită din `final` (cu commitul lui 211, dacă a schimbat cod), în care uneşti ramurile de mai sus fără să rescrii commituri. Conflictele le rezolvi păstrând comportamentul ambelor; unde nu e limpede, te oprești și spui.
2. Suita întreagă pe `aplicare`, pe ambele versiuni de Python/SQLite, și probele mutării și ale întoarcerii.
3. Pentru fiecare ramură: verdictul verificării ei din jurnal (199, 203, 205, 209) și ce condiții a pus. Ce a cerut o verificare și n-a fost făcut, enumeri; nu repari aici.
4. Pașii de aplicare în atelierul mutat (o comandă, cu drum de întoarcere), pe un rând, pentru Octopus.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commitul final al ramurii `aplicare` și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
