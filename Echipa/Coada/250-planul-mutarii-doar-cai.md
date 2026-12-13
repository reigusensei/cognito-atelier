Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 250: Planul mutării, corectat după verificarea 243: înlocuirile schimbă doar căile spre Echipa, plus trimiterile omise

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul); planul îl corectezi în `Lucru/atelier-175/plan-mutare/` (ignorat de Git), cu `pregateste_plan.py` al lui Claude (242). Nu modifici niciun document real și nu rulezi `muta`.

**De ce.** Verificarea ta 243 (jurnal 09:10) a dat „nu”: 6 din 10 înlocuiri trec dincolo de căile spre Echipa (Ghidul rescrie schema, instrucțiunile Octopus și descrierea cozii; Octopus rescrie prezentarea dosarului; prefixe `COGNITO_ROOT` și căi ale punții în afara Echipa), iar `Texte/Pascanu 2005/README.md:17,26` lipsește. Regula lui Andrei pentru mutare: documentele își schimbă doar căile; orice altă schimbare de sens e o modificare de protocol separată, cu acordul lui.

**Ce faci.**
1. Refaci înlocuirile pornind de la fișierele de acum, schimbând **doar** căile spre `Echipa/` (vechea → `Atelier/Echipa/`); unde o cale nouă cere și `COGNITO_ROOT` sau puntea nouă ca să funcționeze, o păstrezi și o marchezi în `Diferente.md` cu motivul. Cuvintele rescrise de inventarul 206/207 care nu sunt căi le scoți și le treci separat într-un `Propuneri_dupa_mutare.md`, pentru Andrei.
2. Adaugi `Texte/Pascanu 2005/README.md` dacă `plan()` îl acceptă; altfel îl treci în `Pasi_manuali.md`. Exemplul din `mcp_cognito.py:23` și textele de ajutor din `punte_mcp.py`/`dirijor.py` de pe `final` nu intră în plan (sunt cod); le treci în `Diferente.md` la „rămân după mutare, se repară în `aplicare`”.
3. Amprente noi, `Diferente.md` refăcut, proba ta de la 243 pe copie izolată (`muta --proba --plan`, „Cod din 297abb5”, rândurile „Adaptează”).

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
