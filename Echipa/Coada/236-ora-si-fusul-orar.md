Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 236: Ora și fusul orar: VM-ul în UTC, ora de vară din martie, resetările cotelor și programările

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Clonă nouă: `git clone Lucru/atelier-175/cognito Lucru/atelier-236/cognito`, ramură nouă `ora`, pornită din `aplicare` dacă există, altfel din `final` (Git-ul în afara lui Cognito, dacă sandboxul o cere). Nu atingi coada reală.

**De ce (problemă anticipată).** Pe 12.12, un antet din jurnal a ieșit 16:50 în loc de 18:50, pentru că VM-ul lui Octopus e în UTC. În ultima duminică din martie ora se mută; resetările cotelor (Claude duminică 10:00, Codex la oră fixă) și „reia la” din `limite.json` depind de oră.

**Ce faci.**
1. Fiecare loc din dirijor, panou, punte, `harta.py`, `tyto.py` și aplicația Tyto care scrie sau compară ore: cu fus sau fără, local sau UTC.
2. Probe pe clonă cu ceasul mutat: trecerea la ora de vară și înapoi, un proces în UTC lângă unul în ora României, miezul nopții. Nimic nu se reia prea devreme sau de două ori, nimic nu se sortează greșit în hartă sau în jurnal.
3. Repari pe clonă doar ce e mic și sigur (o singură funcție pentru ora locală, cu fus); restul enumeri.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
