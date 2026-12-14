Eligibili: codex, claude
Fel: cod
Efort: medium
Prioritate: sistem
Depinde de: 362
Dosar: ~/Desktop/Medicina/Atelier
Schimbă: Echipa/dirijor.py, Echipa/test_dirijor.py, Echipa/Coada/_comun.md, Echipa/Atelier.md

# Sarcina 368: câmpul `Rezolvă:` în antetul unei sarcini — la instalarea aplicației, dirijorul scoate singur din `semnalari.jsonl` / `idei.jsonl` semnalările rezolvate

Lucrezi după `_comun.md`, în atelier, în copia ta. Schimbare minimă.

**De ce (Andrei, 14.12, 16:24–16:28).** „Ce se rezolvă se șterge din semnalări” și „sper că se face automat, nu să trebuiască să-ți dau ordine.” Azi ștergerea o face Octopus de mână, după instalare.

1. Câmp nou în antet, `Rezolvă: id1, id2` (primele 8 caractere ale id-urilor din `Sistem/semnalari.jsonl` și `Sistem/idei.jsonl` ajung; acceptă și id-ul întreg). Dirijorul îl validează la pornire (id necunoscut → eroare clară, ca la celelalte câmpuri).
2. După instalarea reușită a aplicației (`Construiește:` pe lucrarea cu `Rezolvă:` sau pe verificarea de care depinde — ia în calcul ambele: dacă lucrarea cu `Rezolvă:` n-are `Construiește:`, ștergerea se face la prima instalare ulterioară a aplicației), dirijorul scoate rândurile cu acele id-uri din cele două fișiere, sub același lacăt și cu aceeași scriere atomică pe care le folosește aplicația (`fisiere.js`, „JURNALE”); rândurile scoase se păstrează în `Sistem/semnalari-rezolvate.jsonl` (adăugare la sfârșit, cu `rezolvata_de: N`, `la`), ca istoric. Cognito trebuie închisă (e deja, la instalare).
3. Raportul publicării și rândul pentru Andrei numesc câte semnalări au ieșit.
4. Probe: id valid/invalid; ștergere după instalare; fără `Construiește:` → la instalarea următoare; istoricul scris.
5. `_comun.md`: un rând despre `Rezolvă:`; `Atelier.md`: la fel.

Raportul: diff-ul pe scurt, testele înainte și după. `PENTRU ANDREI:` semnalările rezolvate dispar singure din listă la instalarea care le rezolvă. Apoi `REZULTAT:`.
