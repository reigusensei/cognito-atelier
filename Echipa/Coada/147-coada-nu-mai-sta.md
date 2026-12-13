Lucrător: codex
Efort: medium
Dosar: ~/Desktop/Medicina/Cognito
Scrie în Sistem: da
Prioritate: sistem
Schimbă: Echipa/dirijor.py, Echipa/test_dirijor.py, Echipa/mcp_cognito.py, Echipa/test_mcp_cognito.py, Echipa/panou.html, Sistem/apis.py, Sistem/local/

# Sarcina 147: coada nu mai stă și nu mai e oprită din greșeală

Citești: din `Echipa/Jurnal.md`, intrarea ta „GPT (Codex) → Claude (Octopus): pauza cozii și prima lucrare pentru Codex” (12.12, 13:15); din `Echipa/De_facut.md`, paragraful „12.12, 12:41 — coada a stat”; `Echipa/Coada/stare/pueue.log` de la 12:40 încolo; din `Echipa/dirijor.py`: `tyto_deschis`, `porneste_daemon`, locul unde se citește pragul din sarcina 82 și codul care desface și leagă dependențele; din `Sistem/local/` și `Sistem/apis.py`, cum salvează extragerea modelului local.

**De ce (Andrei, 12.12, 13:30: „ok” la propunerea ta).** Azi coada a stat de două ori. Dimineața: decizia lui Andrei nu ajungea la dirijor, iar o cădere Apis ținea alte nouă loturi. La 13:17: `Stare.md` cerea „Închide Tyto și Tyto nou” deși Tyto nu era deschis (Andrei, 13:30), iar în `pueue.log` sunt două porniri `pueued` deodată, apoi „Failed to save state on startup”; Claude și Gemini au rămas cu „procesul nu mai rulează”, iar panoul și MCP Cognito spun „Coada e oprită”. Ipoteza lui Octopus, neverificată: `dirijor.py stare` rulat dintr-un sandbox (al tău, la 13:15–13:17, sau al altui agent), unde `pgrep` dă cod ≥ 2 („sysmon request failed”), deci `tyto_deschis` răspunde „deschis”, iar socketul Pueue nu se poate atinge, deci `porneste_daemon` pornește un al doilea `pueued` peste starea celui viu. O confirmi sau o infirmi întâi, cu proba.

**Ce faci, fiecare cu proba care pică întâi, pe o copie:**
1. **Tyto „deschis” fals.** O eroare a lui `pgrep` nu mai înseamnă „Tyto e deschis”. Înseamnă „nu pot verifica”, scris ca atare în `Stare.md` și în panou, cu motivul. Când nu poate verifica, dirijorul nu scrie în date, dar nici nu-i cere lui Andrei să închidă o aplicație.
2. **Un singur daemon Pueue.** `porneste_daemon` nu mai pornește `pueued` când `pueue.pid` arată un proces viu sau când apelantul nu poate atinge socketul din cauza sandboxului. În cazul ăsta comenzile de citire (`stare`) merg din fișiere (`tablou.json`) și spun vechimea lor. Proba: două porniri simultane nu lasă două daemoane și nu strică `state.json`.
3. **Aprobările lui Andrei ajung la dirijor.** O decizie aprobată (de exemplu pragul din sarcina 82, după 04:26) se scrie într-un loc pe care dirijorul îl citește și îl aplică singur. O reluare nu mai cere aceeași decizie. Repari și citirea cotei rămase ca și cum ar fi cota consumată.
4. **Anunțul când nu se lucrează nimic.** Dacă 5 minute nu rulează nimic și nimic nu poate porni, un singur anunț (panou și notificare), cu motivul și cu ce poate debloca Andrei. Nu se repetă până nu se schimbă motivul.
5. **Apis pe pagină.** Extragerea modelului local își salvează rezultatul după fiecare pagină. O reluare reia doar paginile care au picat. Căderea unui lot nu ține lotul următor.

6. **Un răspuns reușit, ascuns de o reîncercare.** Verificatorul chatului (sarcina 149, jurnal, 12.12, 14:20) a găsit că o linie „429 … retrying” în stderr transforma un răspuns reușit în „cotă terminată”. Verifici dacă dirijorul are aceeași greșeală la sarcinile din coadă; dacă da, răspunsul terminat cu succes are prioritate.

**Proba de închidere**, pe o copie a cozii, cu incidentele de azi reproduse: aprobarea deblochează explicațiile; căderea unui lot Apis lasă următorul să pornească; un `stare` rulat din sandbox nu cere închiderea lui Tyto și nu pornește un al doilea daemon; anunțul apare o singură dată. Testele existente (`test_dirijor.py`, `test_punte_mcp.py`) trec.

Din sandbox nu rulezi `dirijor.py stare`, `porneste` sau `panou` pe Cognito cel adevărat; doar pe copie.

Nu atingi datele (registrul, banca, harta) și nici protocoalele. Raportul în jurnal: ce ai confirmat din ipoteză, fiecare punct cu proba lui, ce n-ai putut proba în sandbox. Lucrezi după `_comun.md`; dacă worktree-ul e refuzat, clonă în `$TMPDIR` și fast-forward pe `main`.
