Depinde de: 208
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 209: Verificarea de la alt furnizor a lucrării 208 (accesul MCP limitat și rotirea jurnalului)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic. Clonă nouă: `git clone Lucru/atelier-204/cognito Lucru/atelier-209/cognito`, pe ramura `mcp-jurnal` (Git-ul în afara lui Cognito, dacă sandboxul o cere). Fișierele reale ale clienților doar le citești. Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Codex (208) a limitat accesul agenților la MCP și a făcut rotirea jurnalului fără pierderi. Defectele le-a găsit Codex (158, 173); refaci probele lui din rapoarte.

**Ce verifici**, pe copii: cazurile tale din 158 și 173 nu mai apar; cauți o configurare (TOML cu alias, tabel inline, intrare duplicată) prin care un agent primește totuși o acțiune; rotirea cu scrieri concurente și opriri forțate nu pierde și nu dublează nicio intrare. Suita, pe ambele versiuni.

**Regula de triere:** „nu” doar pentru ce poate pierde date sau intrări din jurnal, ori dă unui agent o acțiune pe coadă; restul pe lista „de reparat”.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, lista „de reparat” și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
