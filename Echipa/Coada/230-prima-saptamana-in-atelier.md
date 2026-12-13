Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 230: Prima săptămână în atelier: ce se poate rupe după mutare (căi scrise de mână, MCP, panou, Tyto, scripturi) și o probă de după mutare

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Clonă nouă: `git clone Lucru/atelier-175/cognito Lucru/atelier-230/cognito`, ramură nouă `dupa-mutare-proba`, pornită din `aplicare` dacă există, altfel din `final` (Git-ul în afara lui Cognito, dacă sandboxul o cere). Nu atingi coada reală.

**De ce (problemă anticipată).** Proba nativă dovedește mutarea, nu ce urmează. După mutare, orice cale scrisă de mână spre `Cognito/Echipa`, orice configurare MCP veche, orice script Tyto sau `Sistem/` care presupune vechiul loc se rupe abia când e folosit.

**Ce faci.**
1. Cauți în tot Cognito (cod, protocoale, configurări, `AGENTS.md`, `CLAUDE.md`, aplicația Tyto, `Tyto-nou/`, scripturile din `Sistem/`) fiecare cale sau presupunere despre locul lui `Echipa/`; o compari cu inventarul 206 și spui ce lipsește din el.
2. Lista lucrurilor pe care Andrei le folosește în prima săptămână (panoul, MCP din claude.ai, `stare`, Tyto, un import, o publicare, o verificare) și, pentru fiecare, cum se vede că merge după mutare.
3. Pe clonă: `proba_dupa_mutare.py`, doar citire, care trece prin lista de la 2 și spune clar ce nu merge. Se rulează după mutare, înainte de prima lucrare reală.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
