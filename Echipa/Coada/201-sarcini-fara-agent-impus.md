Depinde de: 200
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 201: Sarcini fără agent impus: antetul `Eligibili:` și agentul propus de regula de împărțire, confirmat de Octopus

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, `Lucru/atelier-175/cognito`, pe ramura `dupa-mutare`, după commiturile lucrării 200. Ramura `final` nu o atingi. Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Raportul tău la 193: pe 12.12 regula de împărțire n-a avut ce muta, pentru că toate sarcinile aveau agent impus; Codex a stat liber 62 de minute cu lucrări la rând. Andrei vrea ca agenții să-și consume cota în același ritm și să nu stea. La 198 ai propus antetul `Eligibili: claude, codex`, `Fel: …`, `Verifică: …`, fără `Lucrător`. Andrei a aprobat împărțirea întâi doar ca sfat, cu decizia la Octopus.

**Ce faci.**
1. **Antetul:** dirijorul și MCP (`sarcina_noua`) primesc o sarcină cu `Eligibili:` în loc de `Lucrător`, plus `Verifică: N` când e verificarea lucrării N (agentul ales nu poate fi furnizorul care a făcut-o). Sarcinile cu `Lucrător` merg exact ca acum.
2. **Alegerea, ca sfat confirmat:** o sarcină cu `Eligibili:` nu pornește singură. Apare la „De decis” și în panou cu agentul propus de `impartire.py`, motivul într-o frază și intervalul de durată și de cotă; o pornește Octopus (unealtă MCP nouă sau parametru la `porneste_ciorna`: agentul ales) ori Andrei, din panou. Alegerea și motivul se scriu în starea lucrării, ca mai târziu să se poată măsura dacă regula alege bine.
3. **Fără surprize:** dacă estimarea lipsește, propunerea o spune și alege agentul cu cea mai multă cotă pe fereastra care expiră prima; dacă un singur agent e eligibil după regula verificării, îl propune pe el și spune de ce.
4. Probe pe copii: două sarcini eligibile pentru amândoi, cu cote diferite; o verificare cu `Verifică:`; o sarcină veche cu `Lucrător`. Suita pe ambele versiuni de Python/SQLite.
5. Propui în raport rândul de adăugat în `Protocoale/Sistem_echipa.md`, punctul „Coada”; nu-l scrii.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
