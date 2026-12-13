Depinde de: 204
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 208: Accesul MCP limitat și rotirea jurnalului fără pierderi (defectele rămase din verificările 158 și 173), pentru după mutare

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Clona ta `Lucru/atelier-204/cognito`, ramură nouă `mcp-jurnal` pornită din `muta-dupa` (lucrarea 204), cu commituri separate. Fișierele reale ale clienților doar le citești. Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Verificările tale la 160 (173, jurnal 18:48) și la rotirea jurnalului (158) au lăsat deschise: (1) `~/.codex/config.toml` și intrarea din `~/.claude.json` pornesc serverul MCP cu acces întreg, iar filtrul „doar citire” al lui Codex lipsește la unele forme de TOML; (2) unealta `stare` scrie pe disc; (3) rotirea jurnalului poate pierde scrieri târzii, de aceea arhivarea automată e oprită, iar jurnalul are acum peste 2.500 de rânduri.

**Ce faci**, fiecare cu proba care îl reproduce întâi:
1. **Accesul MCP:** agenții din coadă primesc doar uneltele de citire, oricum ar fi scrisă configurarea; acțiunile rămân la Octopus și la Andrei. Scrii, pentru fiecare client, configurarea corectă (nu o aplici) și pașii de schimbare și de întoarcere.
2. **`stare` doar citește** când e cerută din MCP de un agent.
3. **Rotirea jurnalului** nu pierde nicio intrare, nici cu scrieri care vin în timpul rotirii, nici după o oprire forțată. Când trece, arhivarea automată se poate reporni (decide Andrei).

Suita pe ambele versiuni.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
