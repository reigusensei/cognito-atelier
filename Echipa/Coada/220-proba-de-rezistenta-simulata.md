Depinde de: 218
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 220: Proba de rezistență a cozii: zeci de lucrări simulate, opriri la întâmplare și publicări simultane, fără socketuri

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, pe o ramură nouă `rezistenta`, pornită din `aplicare`. Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Explicația ta de la 23:37 (12.12): erorile reapar la interacțiunile dintre procese (publicare, oprire, întoarcere întreruptă), nu în pașii luați separat. Probele de până acum trec câte un caz pe rând. După mutare, coada va rula zeci de lucrări pe zi, în paralel.

**Ce faci.**
1. Un simulator de Pueue fără socketuri (comenzile pe care le folosește dirijorul, pe fișiere), suficient cât dirijorul să ruleze nemodificat peste el într-o copie.
2. Proba de rezistență: 40–60 de lucrări simulate (cod, bază separată, JSON, mixte, verificări, „doar citire”, cu `Eligibili:`), doi–trei agenți simulați, durate și eșecuri la întâmplare (limită, eroare, raport lipsă), opriri forțate ale dirijorului și ale agenților în puncte la întâmplare, Octopus simulat care scrie în plan și în coadă în timpul lucrărilor, Tyto simulat care scrie progres. Cu sămânță fixă, ca un eșec să se poată reproduce.
3. La sfârșit verifici: nicio lucrare pierdută sau rulată de două ori; fiecare commit are doar fișierele lucrării lui; jurnalul are fiecare raport o singură dată; baza și fișierele JSON trec verificarea, iar progresul e întreg; nicio oprire falsă din cauza scrierilor altcuiva; motivul fiecărei așteptări e adevărat.
4. Rulezi cu cel puțin 20 de semințe diferite. Fiecare eșec: sămânța, pașii și fișierul de cod în cauză. Nu repari; enumeri.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, eșecurile găsite și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
