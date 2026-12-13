Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 248: Scriptul de mutare după verificarea 205: o ieșire explicită când atelierul a fost șters și reluarea lui revino din atelierul retras

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Continui în clona ta din 204 (`Lucru/atelier-204/cognito`, ramura `muta-dupa`), cu commituri noi. Nu atingi coada reală.

**De ce.** Verificarea 205 (Claude, jurnal 07:50) a dat „nu”: cu atelierul șters definitiv, `revino` refuză („Pune-l la loc”) și `muta` refuză și el, deci nu rămâne nicio ieșire. Citește raportul 205 întreg.

**Ce faci** (în `Echipa/muta_atelier.py`, cu probe care pică înainte și trec după):
1. O revenire explicită fără atelier (de pildă `revino --fara-atelier`), care spune înainte exact ce se pierde și cere confirmarea; și primirea unui atelier refăcut din copie după marcaj și Git, nu după inod.
2. Dacă `revino` rulat din atelier e oprit după retragere, mesajul „După remediere” arată calea reală din `atelier-retras/Echipa/muta_atelier.py`, nu `Atelier/…`.
3. Mesajul corect când în locul atelierului e o legătură simbolică.
4. Pe `final` (cel cu care se face mutarea, `297abb5`), spui doar ce se întâmplă în aceleași cazuri, fără să schimbi `final`; dacă e ceva ce Andrei trebuie să știe în ziua mutării, îl scrii la `PENTRU ANDREI`.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
