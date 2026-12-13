Depinde de: 217
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 218: Măruntele de sistem rămase: scrierea atomică unificată și verificarea pornirii aplicației după instalare

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, pe o ramură nouă `marunte-3`, pornită din `aplicare`. Codul aplicațiilor (`Aplicatia/`, `Tyto-nou/`) nu-l schimbi. Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Din „Mărunte de sistem” (`Echipa/De_facut.md`) au rămas două care țin de sistemul AI: `importa.scrie_atomic` și `apis.scrie_atomic` sunt două copii ale aceluiași mecanism (iar importul controlat a adus un al treilea); după instalarea unei aplicații, dirijorul nu verifică dacă ea pornește.

**Ce faci**, fiecare cu proba lui:
1. O singură scriere atomică (fișier temporar, `fsync` pe fișier și pe dosar, înlocuire), folosită de toate scripturile de date și de importul controlat; comportamentul rămâne identic, iar probele de import, de oprire forțată și de recuperare trec.
2. După instalarea unei aplicații, dirijorul verifică dacă pornește (pornire fără fereastră, cu termen, apoi închidere) și, dacă nu, oprește la „De decis” cu motivul, în loc de „instalat”. Unde sandboxul nu permite, spui ce rămâne de probat nativ.
3. Suita pe ambele versiuni.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
