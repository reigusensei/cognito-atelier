Lucrător: claude
Efort: high
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Atelier
Depinde de: 303
Schimbă: Echipa/dirijor.py, Echipa/test_dirijor.py, Echipa/mcp_cognito.py, Echipa/test_mcp_cognito.py, Echipa/punte_mcp.py, Echipa/test_punte_mcp.py, Echipa/panou.html, Echipa/Coada/_comun.md, Echipa/Atelier.md, Echipa/Jurnal.md

# Sarcina 318: Runda 2 — comunicarea (jurnalul în două, un singur punct de scriere, „Pentru Andrei” doar când contează, un singur Octopus)

Lucrezi după `_comun.md`, în atelier, în copia ta; probele pe copii (`Atelier.md`, „Probe”). Regula „Verificările și livrările”: un commit fix, probele de acceptare scrise înainte. Analiza: `De_facut.md`, „Firul 1 · Runda 2”. Reorganizarea planului (`De_facut.md` → plan + `Istoric.md`) o face Octopus de mână, nu tu.

**De ce.** `Jurnal.md` are 733 KB în cinci zile; 71% din intrări sunt rapoarte automate de sarcină către Octopus, nu mesaje între asistenți; 52 de titluri n-au formatul cerut, expeditorul apare sub 14 nume; fiecare agent scrie cu `cat >>`, fără lacăt comun, de aceea rotirea e oprită; „Pentru Andrei” spune aproape mereu „nu ai nimic de făcut”; nimic nu împiedică două sesiuni Octopus pe aceeași coadă.

## C1. Jurnalul se desparte în două
1. Raportul unei lucrări din coadă nu mai merge în `Echipa/Jurnal.md`: agentul îl scrie în `Coada/stare/N/raport.md` (în copia lui, dirijorul îl mută la publicare, ca azi `muta_jurnalul_copiei`), iar dirijorul adaugă un rând JSON în `Echipa/Rapoarte.jsonl` (`sarcina`, `agent`, `model`, `ora`, `titlu`, `pentru_andrei`, `cale`). Panoul, `Stare.md` („Ultimele lucrări”) și unealta MCP `sarcina` (câmp nou `raport`) citesc de acolo. `_comun.md`: „Raportul, la final, în `raport.md` din dosarul sarcinii, dat de dirijor în variabila `COGNITO_RAPORT`”; comiterea raportului în Git rămâne (`comite_raportul`, pe `Rapoarte.jsonl` și `raport.md`).
2. `Echipa/Jurnal.md` rămâne doar pentru mesajele între asistenți („tellhim”/„readit”, cel mult 8 rânduri). Capul jurnalului primește un rând: „Rapoartele lucrărilor sunt în `Coada/stare/N/raport.md` și în `Rapoarte.jsonl`; aici doar mesaje.” Nu muți nimic din jurnalul existent.

## C2. Un singur punct de scriere și de citire
1. Scrierea în jurnal se face numai prin `dirijor.py adauga-raport` (există; îl redenumești `adauga-mesaj`, cu alias vechi) sau prin unealta MCP nouă `jurnal_scrie` (`catre`, `subiect`, `text`), amândouă sub `jurnal.lock`. Unealta pune ea titlul: ora Bucureștiului și identitatea canonică a scriitorului (`octopus`, `codex`, `agy`, `claude-code`, din client sau din argument), în forma `## AAAA-LL-ZZ HH:MM — De → Către: subiect`; refuză un text de peste 8 rânduri și un titlu scris de mână în corp. Cu lacătul comun, rotirea jurnalului redevine sigură (varianta B din 12.12, 18:11): `roteste-jurnalul` ia același lacăt; arhivarea rămâne la cerere.
2. Citirea: unealta MCP `jurnal` primește `pentru` (destinatarul) și `de_la` (ultima intrare citită sau „ultima mea intrare”) și întoarce doar intrările noi pentru acel destinatar (și `toți`), întregi; MCP `--doar-citire` o permite. `readit` din capul jurnalului și din `AGENTS.md` trimite la ea; `cat >>` rămâne interzis prin regulă, iar paza de la publicare pune la „De decis” o lucrare care a scris direct în jurnal.

## C4. „Pentru Andrei” doar când contează
Rândul `PENTRU ANDREI:` intră în `Stare.md` și în panou doar când spune că Andrei are ceva de făcut sau că s-a schimbat ceva vizibil pentru el (regula în `_comun.md`: altfel agentul scrie `PENTRU ANDREI: nimic nou`). Lucrările cu „nimic nou” se adună pe capitol într-un singur rând în `Stare.md` („Bănescu, capitolul 5: 39 de grile cu explicații, în aplicație”), scris de dirijor din `Rapoarte.jsonl` la publicarea importului.

## C5. Un singur Octopus
Puntea și serverul MCP iau `Coada/stare/octopus.lock` (cu sesiunea și ora) la prima acțiune a unei sesiuni Octopus; o a doua sesiune primește doar citirea și mesajul „altă sesiune Octopus e activă din HH:MM; preia cu `preia_octopus`”; unealta `preia_octopus` (cu acordul lui Andrei) mută lacătul. Lacătul expiră după 30 de minute fără nicio acțiune. Panoul arată sesiunea activă.

## Probele de acceptare
- o lucrare simulată publică raportul în `raport.md` și în `Rapoarte.jsonl`; jurnalul nu se schimbă; `Stare.md` și panoul îl arată;
- `jurnal_scrie` pune titlul corect și refuză 9 rânduri; două scrieri simultane nu pierd nimic; `roteste-jurnalul --proba` pe copie nu pierde nicio intrare cu un scriitor concurent prin unealtă;
- `jurnal --pentru codex --de-la N` întoarce doar intrările noi pentru Codex și `toți`;
- „Pentru Andrei: nimic nou” nu apare în `Stare.md`; rândul pe capitol apare la import;
- două sesiuni: a doua nu poate porni o ciornă; după `preia_octopus`, da; lacătul expiră la 30 de minute.
Suitele întregi din copie, verzi.

Raportul: în `raport.md` dacă C1 e deja activ în copia ta, altfel în jurnal, cel mult 10 rânduri. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
