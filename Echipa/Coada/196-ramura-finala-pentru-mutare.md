Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 196: Ramura finală pentru mutare: toate ramurile unite și defectele care blochează mutarea sau întoarcerea, reparate

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, `Lucru/atelier-175/cognito`. În clonă comiți: regula „Codex nu comite” privește Cognito real, nu clona ta (la 187 și 193 `estimari.py`, `impartire.py` și testele lor au rămas necomise; le comiți acum pe ramurile `estimari` și `impartire`). Nu atingi coada reală, `Sistem/`, `Harta/`, `Materii/` și nici `Echipa/` din Cognito real. Nu muți nimic real.

**De ce.** Verificările din 12.12, 23:17–23:26, au spus „nu” în trei locuri, iar ramurile sunt încă neunite (`atelier` e la `e5e09af`). Andrei vrea mutarea atelierului sigură, cu întoarcere sigură. Regula de triere a lui Octopus pentru runda asta: înainte de mutare se repară doar ce poate pierde date, ce poate bloca mutarea ori întoarcerea și ce împiedică lucrul în atelier după mutare; restul îl enumeri pentru după mutare.

**Ce faci**, pe o ramură nouă `final`, pornită din `atelier`:
1. **Unirea:** `atelier-184` (Claude: `c33e1f2`, `c56f81f`; Git-ul în `Lucru/atelier-184/cognito.git`), `atelier-191` și `atelier-195` (ale tale), fără să rescrii commituri. Dacă raportul verificării 192 (Claude, pentru `atelier-191`) e în jurnal, repari aici și ce infirmă el din categoriile de mai sus.
2. **Întoarcerea nu se blochează** (verificarea 189, Fable, jurnal 23:17; probele în `Lucru/atelier-189/proba/`): `revino` oprit forțat între `git restore --staged` și commitul „Restaurează codul” se reia singur; `revino` merge și dacă după mutare s-a editat un fișier din plan (`AGENTS.md`) ori unul dintre cele 7 scripturi din `Sistem/` (păstrează editarea deoparte și spune unde). Din orice stare, `muta` sau `revino` ori înaintează, ori spun exact comanda de ieșire.
3. **Atelierul se poate lucra după mutare** (tot 189): suita rulează în atelierul mutat și în orice clonă a lui (marcajul `ATELIER_COGNITO.md` nu mai strică probele; cele 5 fișiere de teste ale ramurii se copiază; probele care au nevoie de `Sistem/` îl găsesc prin `COGNITO_ROOT` sau sunt sărite cu motiv). Un raport scris în atelier înainte de faza „mutat” nu se pierde.
4. **Paza** (verificarea ta, 185): o lucrare cu text liber nu pornește într-un dosar fără Git (mesaj limpede), ca scrierea în `Harta/` să nu mai poată trece neobservată; publicările simultane în același Git se fac una câte una, sub lacăt, ca un commit să nu ia conținutul altei lucrări.
5. **Proba nativă** (`Lucru/atelier-183/proba_nativa.py`, aceeași comandă) rulează pe `final` și include: întoarcerea după un fișier din plan editat și suita pornită din atelierul mutat.
6. Suita pe ambele versiuni de Python/SQLite, pe `final`.

**Pentru după mutare** (nu repari; enumeri, cu fișierul): scrierea în `.claude/` care dispare cu copia; ce a infirmat verificarea 190 la `estimari.py` (resetul greșit cu 24 h la text vechi, „ajunge” dedus din 2 pp, felul „verificare” amestecat); orice altceva din afara regulii de triere.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commitul final al ramurii `final`, comanda probei pe un rând și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
