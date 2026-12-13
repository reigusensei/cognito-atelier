Depinde de: 199
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 203: Verificarea de la alt furnizor a lucrărilor 200 și 201 (mărunte de după mutare; sarcini fără agent impus)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic. Clonă nouă: `git clone Lucru/atelier-175/cognito Lucru/atelier-203/cognito`, pe ramura `dupa-mutare` (`72deafb`; commiturile 200: `e192985`, `c77bb57`, `5dbd7fc`, `e2be3a5`, `97dfd08`; 201: `943068a`, `72deafb`). Git-ul în afara lui Cognito, dacă sandboxul o cere. Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Codex a pregătit pentru după mutare (rapoarte în jurnal, 01:11 și 01:27): motivul adevărat al așteptării în loc de „Tyto deschis” fals; textul cardurilor de la „De decis”; recuperarea importului care nu mai cade; oprirea care prinde și procesele desprinse; scrierile în `.claude/`; sarcinile cu `Eligibili:` și `Verifică:`, cu agentul propus și confirmat de Octopus. Sunt schimbări în oprire, recuperare și planificare, deci le verifică alt furnizor.

**Regula de triere:** „nu” doar pentru ce poate pierde date sau progres, bloca mutarea ori întoarcerea, sau împiedica lucrul în atelier; restul pe lista „de reparat”, cu fișierul.

**Ce verifici**, cu probe pe copii, nu din citit:
1. Fiecare punct din 200: cazul vechi nu mai apare; oprirea nu omoară procese care nu sunt ale lucrării (altă lucrare, Tyto, panoul).
2. 201: o lucrare cu `Eligibili:` nu pornește fără confirmare; `Verifică: N` nu poate alege furnizorul care a făcut N; sarcinile cu `Lucrător` merg ca înainte; o confirmare dată de două ori sau pentru o lucrare deja pornită nu strică nimic.
3. Ramura nu strică `final`: probele mutării și ale întoarcerii trec și pe `dupa-mutare`.
4. Suita, pe ambele versiuni.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, lista „de reparat” și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
