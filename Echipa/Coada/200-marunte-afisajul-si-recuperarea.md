Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 200: Lotul de mărunte pentru după mutare: afișajul care induce în eroare, recuperarea importului și procesul rămas viu după oprire

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, `Lucru/atelier-175/cognito`, pe o ramură nouă `dupa-mutare`, pornită din `sfat` (`52d76cf`), cu câte un commit pe punct. Ramura `final` (`39b287a`) nu o atingi: din ea se face mutarea. Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Regula de triere (`Echipa/De_facut.md`, „Starea la 23:35”) a lăsat pentru după mutare defectele care nu pierd date și nu blochează mutarea. Le pregătim acum, pe o ramură separată, ca să intre după mutare, verificate. Cele de mai jos l-au costat pe Andrei cel mai mult pe 12.12: afișajul i-a spus de mai multe ori altceva decât se întâmpla.

**Ce repari**, fiecare cu proba care îl reproduce întâi:
1. **Motivul așteptării.** O lucrare ținută doar de agentul ocupat sau de banda de date apare cu „Tyto deschis (scrie în date)” (văzut la 18:20, 21:08, 22:43, 23:15; Tyto era închis). „Tyto deschis” apare doar când verificarea a spus-o; altfel motivul adevărat: agentul și lucrarea lui, banda și cine o ține, „nu pot verifica Tyto”.
2. **Textul cardurilor de la „De decis”.** Pentru o lucrare care are de comis doar raportul, cardul spune „salvarea schimbărilor aplicației (commitul) n-a mers singură”. Textul spune ce e de fapt: ce fișiere sunt în joc, ale cui sunt și ce face fiecare buton, pe înțelesul lui Andrei.
3. **Recuperarea importului** (limitele (b) și (c) din verificarea 192, jurnal 00:05): un import ajuns înaintea veghei, cât există unul întrerupt, așteaptă în loc să cadă; dacă recuperarea eșuează, veghea planifică mai departe ce nu atinge datele, iar „De decis” spune motivul și ce e de făcut; „Conflict de recuperare” spune care termen și ce alegeri sunt.
4. **Procesul rămas viu** după „oprește doar lucrarea asta” (verificarea ta, 173, punctul 1: un proces adoptat de sistem, PPID 1, supraviețuiește; `la_semnal` caută doar descendenții existenți). Oprirea prinde și procesele desprinse ale lucrării.
5. **Scrierea în `.claude/`** din copia lucrării: ori e adusă înapoi când e în `Schimbă:`, ori lucrarea e oprită ca la orice scriere nepermisă; nu se mai pierde în tăcere.

Suita pe ambele versiuni de Python/SQLite; probele mutării și ale întoarcerii trec și pe ramura asta.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
