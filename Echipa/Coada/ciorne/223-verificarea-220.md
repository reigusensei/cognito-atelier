Depinde de: 220
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 223: Verificarea de la alt furnizor a probei de rezistență (220)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic. Clonă nouă: `git clone Lucru/atelier-175/cognito Lucru/atelier-223/cognito`, pe ramura `rezistenta` (Git-ul în afara lui Cognito, dacă sandboxul o cere). Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Codex (220) a scris un simulator de Pueue și o probă de rezistență cu zeci de lucrări și opriri la întâmplare. Dacă simulatorul se poartă altfel decât Pueue real, proba poate trece fără să dovedească nimic.

**Ce verifici:** (1) simulatorul față de Pueue real, din documentația și codul lui și din ce folosește dirijorul: grupuri, dependențe, stări, `add`, `status --json`, `kill`, callbackul; ce diferă și ce ar putea ascunde; (2) proba chiar verifică ce spune (pierderi, dubluri, commituri amestecate, opriri false, progres); încerci să strici intenționat un punct din dirijor pe o copie și vezi dacă proba îl prinde; (3) eșecurile raportate de Codex se reproduc din sămânță.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
