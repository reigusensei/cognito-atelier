Depinde de: 213
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 214: Verificarea de la alt furnizor a lucrărilor 212 (ramura de aplicare) și 213 (acțiunile native prin dirijor)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic. Clonă nouă: `git clone Lucru/atelier-175/cognito Lucru/atelier-214/cognito`, pe ramurile `aplicare` și `nativ` (Git-ul în afara lui Cognito, dacă sandboxul o cere). Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Codex a unit toate ramurile de după mutare (212) și a făcut proba nativă și `--proba` pentru mutare acțiuni fixe ale dirijorului, pornite de Octopus prin MCP (213). Prima intră în atelier imediat după mutare; a doua rulează programe pe Mac în afara sandboxului.

**Regula de triere:** „nu” doar pentru ce poate pierde date sau progres, bloca mutarea ori întoarcerea, împiedica lucrul în atelier sau lăsa o acțiune nativă să ruleze altceva decât comanda ei fixă.

**Ce verifici.**
1. `aplicare`: nimic pierdut din ramurile unite; condițiile verificărilor 199, 203, 205, 209 sunt făcute sau enumerate; suita și probele mutării trec.
2. `nativ`: nicio cale prin care o acțiune rulează altă comandă, alt fișier sau cu alte argumente (antet, stare, mediu, legături simbolice, cale cu spații); agenții din coadă nu ajung la ele; două cereri simultane nu pornesc două rulaje; `muta-proba` și `revino-proba` nu schimbă nimic.
3. Suita, pe ambele versiuni.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, lista „de reparat” și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
