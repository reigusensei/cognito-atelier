Depinde de: 253
Dosar: ~/Desktop/Medicina/Atelier
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/dirijor.py, Echipa/test_dirijor.py, Echipa/mcp_cognito.py

# Sarcina 255: Primul lot de mărunte: ora, probele jurnalului, nota agentului, eroarea 429

Lucrezi după `_comun.md`, în atelier. Nu atingi coada reală; probele le faci pe copii.

**Ce faci**, fiecare cu o probă care pică înainte și trece după:
1. **Ora.** Ramura `ora` (`9fec258`, din `~/Desktop/Medicina/Cognito/Lucru/atelier-236/ora.bundle`): trei commituri peste `final`, scrise în 236 și 246, verificate „da” de Codex în 247 (jurnalul din Cognito, `Echipa/Jurnal.md`). O aduci peste `main`: se ciocnește în șase locuri din `dirijor.py` cu codul adus după mutare și cu echilibrarea (253); păstrezi intenția ambelor părți.
2. **Probele `test_208` din `ProbeJurnal`:** procesul copil pornește cu `cwd=Path(dirijor.SCRIPT).parent`, nu cu `Path(dirijor.__file__).parent`, în cele trei locuri (raportul 252).
3. **Nota agentului pentru `adauga-raport`:** comanda primește în față `COGNITO_ROOT=…`, ca să meargă și rulată de mână; în docstringul din `mcp_cognito.py`, `python3 -B`.
4. **Eroarea 429 de la OpenAI:** „Too Many Requests” și „exceeded retry limit” (și forma „status: 429”) se recunosc ca supraîncărcare trecătoare: reluare după câteva minute, fără „De decis” și fără așteptarea resetului; limita contului rămâne separată (`Echipa/De_facut.md`, „Mărunte de sistem”, ultimul punct).

Apoi suitele întregi, ca în 252; `ProbeJurnal` trebuie să treacă tot.

Raportul în jurnal, cel mult 8 rânduri: ce s-a schimbat, probele, ce a rămas neverificat. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
