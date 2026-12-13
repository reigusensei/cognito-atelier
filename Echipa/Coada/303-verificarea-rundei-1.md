Lucrător: claude
Efort: medium
Doar citire: da
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Atelier
Depinde de: 302
Schimbă: Echipa/Jurnal.md

# Sarcina 303: Verificarea de la alt furnizor a Rundei 1 (302)

Lucrezi după `_comun.md`. În atelier modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic. Cel mult 60 de minute. Regula „Verificările și livrările”: o singură verificare; un defect oprește livrarea doar cu dovadă (pașii de reproducere și ce se pierde în folosirea normală).

**Ce verifici**, pe commitul sarcinii 302, într-o copie a lui `Echipa/` fără `Coada/`, cu `COGNITO_ROOT` spre un dosar de probă și agenți simulați în `PATH`:
1. R1: un CLI care nu se mai termină e oprit la `T`, împreună cu descendenții (niciun proces orfan după); lucrarea reluată o dată, apoi „De decis”; semnalul `intepenita` apare cât rulează.
2. R2: eroarea trecătoare se reia de cel mult două ori și doar la lucrările fără scrieri; o lucrare cu scrieri sau cu `REZULTAT: nefăcut` stă din prima; nicio scriere nu se dublează.
3. R3: producția `codex` → verificare `claude`; `impartire` nu alege același furnizor; promovarea merge.
4. R4: o lucrare `Date: sqlite` pornește cu Tyto simulat deschis și scrie corect în baza de probă; una cu JSON așteaptă; `pgrep` cu cod 3 nu blochează SQLite.
5. R5: cele cinci probleme de antet sunt prinse înainte de pornire și mesajul spune ce e greșit; o sarcină corectă nu e oprită degeaba.
6. Suitele întregi trec; nicio regresie în `test_opriri_false`, `test_echilibrare`, `test_punte_mcp`.

Raportul în jurnal, cel mult 8 rânduri, cu un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
