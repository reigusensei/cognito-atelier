Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 225: Mac-ul adoarme, repornește sau pueued moare în mijlocul unei lucrări: ce rămâne și cum își revine dirijorul singur

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, pe o ramură nouă `repornire`, pornită din `aplicare` dacă există, altfel din `final`. Nu atingi coada reală.

**De ce (problemă anticipată).** În noaptea de 11–12.12 coada s-a oprit după ora 5 și nimeni n-a știut de ce. Coada rulează nopțile pe un MacBook Air care poate adormi, se poate reporni după o actualizare sau poate rămâne fără baterie.

**Ce faci.**
1. Din cod și din jurnalele Pueue: ce se întâmplă cu o lucrare care rula când (a) pueued e omorât, (b) Mac-ul repornește, (c) callbackul nu mai ajunge, (d) dirijorul pornește după repornire și găsește stări „rulează” fără proces.
2. Pe simulatorul de Pueue (220, dacă e gata; altfel unul minimal), fiecare caz: nicio lucrare pierdută, nicio dublură, motivul așteptării spus corect în panou.
3. Ce lipsește ca dirijorul să-și revină singur la pornire (o „reconciliere” la start) și cum ar afla Andrei dimineața că noaptea s-a oprit și de la ce oră. Implementezi pe clonă doar ce e mic și sigur; restul enumeri.
4. Pornirea automată după repornire (launchd): ce există, ce lipsește; doar propunere, nimic instalat.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
