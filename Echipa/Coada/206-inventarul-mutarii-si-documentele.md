Depinde de: 202
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 206: Inventarul mutării (sarcini, legături ale panoului și ale MCP) și căile din documente, pregătite pentru după mutare

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, `Lucru/atelier-175/cognito`, pe o ramură nouă `inventar`, pornită din `final`. Fișierele reale (`~/.codex/config.toml`, `~/.claude.json`, `~/.cognito/`, configurarea lui Claude Desktop) doar le citești; nu le schimbi. Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Condițiile de mutare aprobate de Andrei (12.12, 23:32; propunerea ta de la 22:59): înainte de mutare se salvează inventarul sarcinilor în așteptare și al legăturilor panoului și MCP; după mutare se verifică același inventar, cu o singură coadă activă. După mutare, documentele care numesc `Echipa/` trebuie să trimită la atelier.

**Ce faci.**
1. **`muta_atelier.py inventar`** (nou, doar citește): sarcinile din coadă și din ciorne, cu starea fiecăreia; joburile Pueue; procesele dirijorului, ale panoului și ale punții; legăturile MCP din clienți (Codex, Claude Code, Claude Desktop) și unde trimit. `inventar --compara FIȘIER` spune ce diferă după mutare și semnalează două cozi active. Probă pe copii, fără socketuri.
2. **Documentele:** cauți toate trimiterile la `Echipa/` în `Protocoale/`, `AGENTS.md`, `Ghidul_sistemului_de_studiu.md`, `Protocoale/Octopus_instructiuni.md`, `Aplicatia/AGENTS.md`, `Tyto-nou/AGENTS.md` și scrii în clonă schimbările de după mutare, ca un singur commit (nu se aplică acum: protocoalele se schimbă doar cu acordul lui Andrei). Instrucțiunile proiectului claude.ai sunt o copie a lui `Octopus_instructiuni.md`: le treci separat, cu textul nou întreg.
3. **Clienții MCP:** pentru fiecare, rândul exact de schimbat după mutare și cum se revine.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
