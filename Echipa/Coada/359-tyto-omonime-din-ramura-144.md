Eligibili: codex, claude
Fel: cod
Efort: low
Scrie în Sistem: da
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Cognito
Schimbă: Sistem/tyto.py, Sistem/test_scripturi_date.py

# Sarcina 359: reparația din ramura `sarcina-144` (unirea băncii la omonime) adusă pe `main`, cu testul ei

Lucrezi după `_comun.md`, în copia ta; nu scrii în date. Ramura `sarcina-144` din depozitul Cognito (commit `ca91dd7`, 12.12) n-a fost adusă pe `main`; din ea contează doar `Sistem/tyto.py` (în `cmd_banca`/unirea băncii: la o întrebare cu aceeași formă legată de alt termen, căutarea continuă — poate mai jos e una cu același `leg` — iar cele „separate” intră în `posibile` doar dacă nu s-a găsit nimic) și proba ei din `Sistem/test_scripturi_date.py`. Restul ramurii (`Echipa/` din Cognito) e depășit: atelierul s-a mutat în `Medicina/Atelier`.

Ce faci: `git cherry-pick -n ca91dd7` doar pentru cele două fișiere (sau aplici manual acel diff, dacă nu se potrivește), verifici că logica de mai sus e cea din diff, rulezi `python3 -B -m unittest discover -s Sistem` (toate trec, inclusiv proba nouă). Nimic altceva din ramură.

Raportul: diff-ul pe scurt, testele înainte și după. `PENTRU ANDREI: nimic nou`. Apoi `REZULTAT:`.
