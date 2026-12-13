Depinde de: 206
Dosar: ~/Desktop/Medicina/Cognito
Efort: medium
Lucrător: agy
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 207: Verificarea de la alt furnizor a lucrărilor 202 (proba nativă completă) și 206 (inventarul mutării și documentele)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic. Clonă nouă: `git clone Lucru/atelier-175/cognito Lucru/atelier-207/cognito` (dacă sandboxul tău nu lasă Git-ul în Cognito, îl pui în `/tmp` și spui calea). Citești `Lucru/atelier-183/proba_nativa.py`. Fișierele reale ale clienților MCP doar le citești. Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Codex a completat proba nativă (202) și a scris inventarul mutării și schimbările documentelor pentru după mutare (206). Proba e ultimul pas înainte de mutarea reală, iar inventarul e condiția aprobată de Andrei.

**Ce verifici.**
1. **Proba (202), din citit și cu sandboxul tău:** acoperă cele trei cazuri cerute de Claude în verificarea 197 (jurnal, 13.12, 00:59) (două publicări reale deodată, SIGKILL la `muta` după panoul nou, SIGKILL la `revino`); nu poate atinge `~/.cognito/mcp.sock` sau daemonul Pueue real pe nicio cale; prima linie arată `39b287a`; comanda mutării din raport e cea corectă (`--ref refs/heads/final`).
2. **Inventarul (206):** pe copii, prinde fiecare sarcină, job și legătură; `--compara` vede o a doua coadă activă și o legătură MCP rămasă pe vechiul drum; nu scrie nimic.
3. **Documentele (206):** nicio trimitere la `Echipa/` rămasă greșit; nicio schimbare de sens în protocoale în afara căilor.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat” și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
