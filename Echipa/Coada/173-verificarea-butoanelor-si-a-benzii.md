Lucrător: codex
Fel: verificare-cod
Efort: medium
Doar citire: da
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Depinde de: 160

# Sarcina 173: verificarea de la alt furnizor a lucrării 160 (oprirea unei lucrări, arhivarea la cerere, MCP doar citire)

Excepție de la regulile comune: modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic.

Citești: `Echipa/Coada/160-doua-actiuni-in-panou.md`; raportul ei din `Echipa/Jurnal.md`; `git show` pe commitul ei; din `Echipa/dirijor.py`, `Echipa/mcp_cognito.py` și `Echipa/panou.html`, părțile schimbate de ele; din `Echipa/De_facut.md`, la „Mărunte de sistem”, rândurile din 12.12, 18:14–18:20.

**De ce.** E cod scris de Claude care schimbă cine are voie să facă ce: oprește lucrări, pornește arhivarea jurnalului și restrânge acțiunile MCP la Octopus (regula „Pornirile” din `Protocoale/Sistem_echipa.md`). Îl verifică alt furnizor înainte ca Andrei să se bazeze pe el. Lucrarea 159 se verifică separat (sarcina 174).

**Ce verifici**, cu probe pe o copie (`--dosar` în `/tmp`), nu din citit:
1. **Oprirea unei lucrări (160):** oprește doar jobul numit, cu procesele lui copil; celelalte joburi și veghea rămân neatinse; lucrarea ajunge la „De decis”; dacă ținea banda de date, paza datelor se face înainte ca banda să fie dată altcuiva; `reia` merge după oprire. Cauți un caz în care oprirea lasă un proces orfan sau banda ținută.
2. **Arhivarea la cerere (160):** veghea nu rotește niciodată singură, nici după o rotire de mână reușită; rotirea refuză când rulează o lucrare și când jurnalul s-a schimbat în ultimele 2 minute; fișierele din `jurnal-vechi/` nu se șterg înaintea recuperării; `--proba` nu scrie nimic.
3. **MCP „doar citire” (160):** în acest mod serverul nu oferă uneltele de acțiune și le refuză și când sunt chemate direct, pe nume, inclusiv cele noi; spui exact ce legături au rămas cu acces întreg și dacă pașii lăsați pentru Andrei sau pentru `--leaga` sunt compleți. Cauți o cale prin care un client „doar citire” ajunge totuși la o acțiune (alt nume de unealtă, puntea, panoul).
4. Suita `test_dirijor.py`, `test_mcp_cognito.py` și `test_punte_mcp.py`.

Raportul în jurnal, pe puncte, cu „dovedit / infirmat / neverificat”; la 160, un rând final: „se poate folosi: da / nu, din cauza …”. Lucrezi după `_comun.md`.
