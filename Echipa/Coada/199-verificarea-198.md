Depinde de: 197
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 199: Verificarea de la alt furnizor a lucrării 198 (sfatul în panou și greșelile estimării reparate)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic. Lucrezi într-o clonă nouă a clonei lui Codex: `git clone Lucru/atelier-175/cognito Lucru/atelier-199/cognito`, pe ramura `sfat` (commiturile `46fa433`, `ffc1e17`, `448692c`, `0cfb1db`, `52d76cf`, peste `final` la `39b287a`); Git-ul în afara lui Cognito, dacă sandboxul o cere. Refolosești probele tale din `Lucru/atelier-190/proba/`. Datele reale le citești din copii. Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** În verificarea 190 ai spus „nu” estimării: reset greșit cu 24 h la text vechi, „ajunge” dedus din 2 pp, felul „verificare” amestecat. Codex (198, jurnal 00:37) le-a reparat și a pus estimarea și împărțirea lucrărilor ca sfat în panou (doar afișare). Andrei a aprobat sfatul în panou ca prim pas după mutare; ce vede acolo trebuie să fie adevărat.

**Ce verifici**, cu probe, nu din citit:
1. Cele trei greșeli din 190 și cele două forme de reset care ieșeau greșit: nu mai apar. Textul de reset al lui Claude se păstrează în citiri, cu ora citirii.
2. **Sfatul e doar afișare:** nimic din ramură nu pornește, nu mută, nu oprește și nu reordonează lucrări; planificarea dirijorului e neschimbată față de `final`.
3. **Cinstea afișării:** unde datele nu ajung apare „prea puține date” și intervalul, nu o cifră; „când ajunge la 0%” apare doar unde citirile o susțin; recomandarea de agent respectă verificarea de către alt furnizor și agentul impus.
4. **`estimari.jsonl`:** estimarea de la pornire și rezultatul se leagă corect, inclusiv la lucrări reluate, amânate la limită sau oprite.
5. Ramura nu strică `final`: probele mutării și ale întoarcerii trec și pe `sfat`; suita, pe ambele versiuni de Python/SQLite.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
