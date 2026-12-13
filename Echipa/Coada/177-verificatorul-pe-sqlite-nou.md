Depinde de: 175
Dosar: ~/Desktop/Medicina/Cognito
Efort: medium
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 177: Verificatorul bazei pe SQLite nou (3.55): cheile grilelor comparate după conținut, nu după forma JSON — pe clona lucrării 175

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, `Lucru/atelier-175/cognito`, pe ramura `atelier-175`, cu un commit nou, separat. Nu rescrii commiturile `ae114ef`, `ab486b2`, `3b770ae`: Claude le verifică în paralel (sarcina 176), în clona lui. Nu atingi `Sistem/` din Cognito real. Copiile de bază le iei cu API-ul de backup SQLite.

**De ce.** În raportul tău de la 19:19 (sarcina 175): verificatorul existent respinge 457 de chei cu SQLite 3.55, din cauza redării JSON a variantelor; variantele decodate sunt identice, iar cu SQLite 3.51 trece. Mutarea atelierului nu se poate face cât verificarea bazei depinde de versiunea de SQLite.

**Ce faci.**
1. Găsești în `Sistem/registru.py` (și oriunde altundeva se compară cheile sau variantele) locurile care compară text JSON în loc de conținut decodat.
2. Le schimbi să compare după conținut, la fel pe orice versiune de SQLite. Nu slăbești verificarea: o cheie greșită, o variantă lipsă sau în plus trebuie să pice în continuare.
3. Probe pe copii ale bazei actuale, cu ambele versiuni de SQLite (3.51 și 3.55): baza bună trece pe amândouă; trei stricăciuni făcute de tine pe copie (cheie schimbată, variantă scoasă, variantă dublată) pică pe amândouă. Suita existentă trece.

**Limite.** Fără alte schimbări. Defectele văzute în trecere le treci doar în raport.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commitul nou și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
