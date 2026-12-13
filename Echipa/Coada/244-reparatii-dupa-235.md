Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 244: Reparațiile după verificarea 235: proba de după mutare (230) și sănătatea Git-ului (231)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Continui pe clonele tale: `Lucru/atelier-230/cognito` (ramura `dupa-mutare-proba`) și `Lucru/atelier-231/cognito` (ramura `git-sanatate`), cu commituri noi. Nu atingi coada reală; în Git-ul real doar citești.

**De ce.** Verificarea 235 (Codex, jurnal 06:22) a dat „nu” la amândouă. Citește raportul întreg. Pe scurt: (230) proba de după mutare are căi neacoperite și scrie fișiere auxiliare lângă baza verificată — trebuie să fie strict doar citire; (231) refacerile Git au risc pentru operațiile Git active și pentru istoricul ramurilor, iar diagnosticul e incomplet.

**Ce faci.** Repari exact fiecare punct infirmat din 235, cu o probă care pica înainte și trece după. Pentru 230: proba deschide baza doar în citire (fără `-wal`/`-shm` noi lângă ea; o copie în `/tmp` dacă altfel nu se poate) și acoperă căile găsite de Codex. Pentru 231: nicio refacere nu atinge un `.lock` al unui proces viu sau o operație Git în curs (rebase, merge, cherry-pick), iar nimic nu rescrie istoricul.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și câte un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
