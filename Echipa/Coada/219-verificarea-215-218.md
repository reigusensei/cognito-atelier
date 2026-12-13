Depinde de: 218
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 219: Verificarea de la alt furnizor a lucrărilor 215 (graficele din panou) și 218 (măruntele rămase)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic. Clonă nouă: `git clone Lucru/atelier-175/cognito Lucru/atelier-219/cognito`, pe ramurile `grafice` și `marunte-3` (Git-ul în afara lui Cognito, dacă sandboxul o cere). Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Codex a pus în panou graficele de consum și de cotă (215) și a unificat scrierea atomică, plus verificarea pornirii aplicației (218). Scrierea atomică e folosită de toate scripturile care scriu datele lui Andrei.

**Regula de triere:** „nu” doar pentru ce poate pierde date sau progres, bloca mutarea ori întoarcerea sau împiedica lucrul în atelier; restul pe lista „de reparat”.

**Ce verifici:** (1) graficele: cifrele afișate sunt cele din fișiere (refaci două–trei pe mână), pagina nu scrie nimic și merge cu fișiere lipsă; (2) scrierea atomică: opriri forțate în fiecare punct al scrierii nu lasă fișiere pe jumătate, pierdute sau dublate, pe ambele versiuni; probele tale din 181 și 192 trec pe `marunte-3`; (3) verificarea pornirii aplicației nu poate porni aplicația reală a lui Andrei sau scrie în datele lui; (4) suita.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, lista „de reparat” și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
