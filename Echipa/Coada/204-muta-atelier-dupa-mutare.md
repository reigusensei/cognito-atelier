Depinde de: 206
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 204: Scriptul de mutare: ce lasă în urmă `revino` (lista „pentru după mutare” din verificarea 197)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Clonă nouă: `git clone Lucru/atelier-175/cognito Lucru/atelier-204/cognito`, ramură nouă `muta-dupa` pornită din `dupa-mutare`, (spui în raport calea Git-ului). Ramura `final` nu o atingi. Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** În verificarea 197, Claude a trecut pe lista „pentru după mutare” trei defecte ale lui `Echipa/muta_atelier.py`: (1) `revino` nu aduce înapoi codul, `modele.json`, `Predare.md`, `Import/` și `_comun.md` schimbate în atelier și nu afișează unde au rămas; (2) cu atelierul redenumit ori lipsă, `revino` revine fără rezultatele noi și fără avertisment; (3) după SIGKILL rămân fișiere `.muta-*` în `Sistem/` și lângă lansatoare. Mutarea se face cu `final`; acestea intră după, ca prima schimbare în atelier.

**Ce faci**, fiecare cu proba care îl reproduce întâi:
1. `revino` păstrează tot ce s-a schimbat în atelier după mutare: ce se poate pune înapoi, pune; ce nu (cod nou), păstrează deoparte, cu calea afișată la sfârșit și scrisă în jurnal.
2. Atelier lipsă sau mutat: `revino` refuză cu un mesaj limpede, sau, cu o opțiune explicită, revine și spune ce s-a pierdut.
3. Fișierele `.muta-*` rămase după o oprire forțată se curăță la reluare; cele două puncte în care `muta` nu se mai reia („Echipa veche are conținut neașteptat”) se reiau.
4. Suita pe ambele versiuni și probele mutării; opririle forțate din 197 (uneltele lui Claude în `Lucru/atelier-197/proba/`) refăcute pe ramura ta.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
