Lucrător: claude
Efort: high
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Atelier
Schimbă: Echipa/dirijor.py, Echipa/test_dirijor.py, Echipa/mcp_cognito.py, Echipa/test_mcp_cognito.py, Echipa/punte_mcp.py, Echipa/test_punte_mcp.py, Echipa/muta_atelier.py, Echipa/test_muta_atelier.py, Echipa/Atelier.md

# Sarcina 336: Remediul unic după verificarea Rundei 2 (319): numerotarea jurnalului stabilă peste rotire, lista MCP în `muta_atelier.py`, identitatea Octopus doar cu lacăt

Lucrezi după `_comun.md`, în atelier, în copia ta; probele pe copii. Regula „Verificările și livrările”: un singur remediu, cu probele care au picat în 319 (`Coada/stare/319/raport.md`) și testele zonei atinse; nu reiei verificarea întreagă.

**Defectele cu dovadă (Codex, 319):**
1. **„readit” după rotire.** Unealta `jurnal` și `dirijor.py jurnal --de-la N` numără intrările după poziția lor în fișier; după o rotire care arhivează intrări vechi, un mesaj nou primește același număr ca unul deja citit și e omis la `de_la`. Remediu: fiecare intrare primește un identificator stabil, pus de `jurnal_scrie`/`adauga-mesaj` (contor monoton în `Coada/stare/jurnal.json`, scris în titlu sau într-un rând de marcaj al intrării, la alegerea ta, dar vizibil și în arhive); `de_la` și răspunsul uneltei folosesc identificatorul, nu poziția; intrările vechi fără identificator primesc unul la prima rotire sau la prima citire, o singură dată. Proba lui Codex (citește 3, rotește doar intrarea 1, scrie un mesaj nou, citește cu `de_la` = ultimul citit) trebuie să întoarcă mesajul nou.
2. **Mutarea atelierului.** `muta_atelier.py` respinge lista uneltelor MCP pentru că include acum `jurnal_scrie` (și `preia_octopus`), deci `muta`/`revino` se opresc la verificarea MCP. Remediu: lista așteptată se derivă din `mcp_cognito.py` (uneltele de citire și cele de acțiune), nu dintr-o listă fixă; `test_proba_si_revenire_identica` și cele 11 probe de mutare trec pe candidat.
3. **Identitatea `octopus` fără lacăt.** O sesiune care nu ține `octopus.lock` poate scrie în jurnal ca `octopus`. Remediu: `jurnal_scrie` acceptă identitatea `octopus` doar de la sesiunea care ține lacătul; altfel refuză cu mesajul „altă sesiune Octopus e activă” (nu scrie sub alt nume).
4. `test_atelier_separat_si_doua_publicari`: aserțiunea pe poziția commitului lucrării se aduce la ordinea nouă (commitul raportului e ultimul).

Suitele întregi din copie (`Echipa` fără `Coada/`, cu `_comun.md` pus, și `Sistem`), verzi. Raportul în `raport.md`, cel mult 8 rânduri. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
