Depinde de: 206
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 211: Proba nativă pe `final`: ultimul punct picat, `test_cap_la_cap` al punții rulat din atelierul mutat („Cod lipsă sau greșit”)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, `Lucru/atelier-175/cognito`, pe `final`, și în `Lucru/atelier-183/proba_nativa.py`. Dacă schimbi cod, faci un commit nou pe `final` și muți și `atelier` pe el. Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Andrei a rulat proba nativă completă pe `39b287a` (13.12, 03:47). A trecut tot: importurile cu și fără WAL, conflictul, progresul, panoul și puntea, oprirea panoului la TERM/HUP/INT/`opreste`, `muta --proba`, două publicări simultane reale prin Pueue (commituri separate, rapoarte separate), SIGKILL la `muta` și la `revino` (totul revine identic, niciun proces rămas). A picat un singur punct: „Suita din atelierul mutat trece și include revenirea și publicările simultane”. Diagnosticul e în `Lucru/atelier-183/diagnostic/proba-tcflm7tv/`: din 320 de teste a picat doar `test_cap_la_cap (test_punte_mcp.ProbePunte)`, la `test_punte_mcp.py:448`, cu „Panoul a refuzat cererea: Cod lipsă sau greșit”; înainte, un `BrokenPipeError` în `mcp_cognito.py:815`. Testul acesta a fost mereu sărit în sandbox, deci rulează nativ pentru prima dată.

**Ce faci.**
1. Afli cauza: izolarea testului (moștenește `COGNITO_PUNTE`, `COGNITO_PANOU_PORT`, `HOME` sau codul panoului probei care rula în paralel) sau un defect real al punții în atelier (codul citit din alt loc decât cel scris de panou după mutare). Spui limpede care și cu ce dovadă.
2. Dacă e defect real: îl repari pe `final`, fiindcă după mutare MCP-ul lui Octopus din Claude Desktop trece prin punte. Dacă e izolarea testului: testul își face mediul propriu, fără să poată atinge panoul sau puntea altcuiva.
3. Cât timp un test poate vorbi cu un panou care nu e al lui, pornit pe Mac, îl blochezi: trebuie să fie imposibil ca suita rulată pe Mac să trimită ceva panoului real.
4. Suita pe ambele versiuni; comanda probei, pe un rând, pentru Andrei.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commitul și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
