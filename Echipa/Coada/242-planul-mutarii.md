Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 242: Planul mutării pentru `muta --plan`: înlocuirile documentelor și ale agenților cititori, cu amprentele actuale, pregătite pentru aprobarea lui Andrei

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul); tot restul îl scrii în `Lucru/atelier-175/plan-mutare/` (dosar nou, ignorat de Git). Nu modifici niciun document real, nicio configurare din `~` și nu rulezi `muta`.

**De ce.** Proba nativă a trecut pe `final` = `297abb5` (`Lucru/atelier-183/rezultat-noapte.txt`, 13.12 06:29: „PROBA NATIVĂ: trece”, inclusiv suita din atelierul mutat cu puntea cap la cap). Pasul următor e planul pe care Andrei îl aprobă și îl dă lui `muta --plan`.

**Ce faci.**
1. Citești formatul cerut în `Echipa/muta_atelier.py` de pe `final` (`plan()`: `fisiere`, fiecare cu `cale` absolută canonică, `sha256` al fișierului actual, `nou` relativ la dosarul planului) și restricțiile lui (ce căi refuză).
2. Înlocuirile, pornind de la **versiunile actuale** ale fișierelor (nu din ramură), după `Lucru/atelier-207/cognito/Dupa_mutare/Aplicare.md` (inventarul 206, verificat de 207): `AGENTS.md`, `Ghidul_sistemului_de_studiu.md`, `Protocoale/Sistem_echipa.md`, `Protocoale/Octopus_instructiuni.md`, `Aplicatia/AGENTS.md`, `../Tyto-nou/AGENTS.md`. Plus cele patru găsite de 230 (jurnal 04:58): `.claude/agents/cititor.md`, `.codex/agents/cititor.toml`, `Aplicatia/CLAUDE.md`, `../Tyto-nou/CLAUDE.md` (aici calea e greșită încă de acum: o corectezi spre noul loc). Doar căile spre `Echipa/` se schimbă; niciun alt cuvânt.
3. `plan-mutare.json` cu amprentele de acum; un `Diferente.md` cu diferența fiecărui fișier (vechi → nou), ca Andrei să le citească înainte de aprobare; o probă: `muta --proba --plan …` din clona `Lucru/atelier-175/cognito` pe `final` (doar proba, fără `muta`), cu ieșirea salvată.
4. Configurările clienților din `~` (Codex, Claude Code, Claude Desktop) nu intră în plan dacă nu le poți citi sau dacă se rescriu singure (`~/.claude.json`); atunci le treci în `Pasi_manuali.md`, exact cum le dă `Aplicare.md`, cu rândurile de revenire.
5. Comanda finală de mutare, cu `--ref refs/heads/final`, `--plan` și calea planului, într-un `Comanda.md`, plus rularea `Lucru/atelier-230/cognito/Dupa_mutare/proba_dupa_mutare.py` imediat după.

Amprentele se strică dacă fișierele se schimbă după plan (de exemplu, Octopus modifică un protocol); spune asta în `Comanda.md` și dă comanda care le recalculează.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
