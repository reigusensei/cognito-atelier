Lucrător: claude
Fel: cod
Efort: medium
Prioritate: sistem
Depinde de: 366
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 395: lectura lotului: blocul „Date de examen” apare pe toate fișele, și în lectura filtrată (defectul găsit de 367)

Citești: `Echipa/Coada/stare/367/raport.md` (reproducerea: lotul 7 din Genetică medicală, Bibliotecă → Citește lotul → Nume → „micronucleu”); în `../Tyto-nou/nou.html`, lectura lotului din 363 (fișa modulară, filtrele). Lucrezi pe `../Tyto-nou` (`interfata-noua`), pe o copie a datelor în `/tmp`; nu scrii în `Sistem/`. Instalarea după 396.

**De ce.** Fișele de completare și de capcană, și lectura filtrată pe „Nume” (și pe alte file), omit blocul „Date de examen” al termenului, deși datele apar în rundele din „Testează din lot”: Andrei poate primi la test date pe care nu le-a putut citi în lot.

1. Blocul „Date de examen” (datele legate de termen, cum le arată fișa nefiltrată) apare pe orice fișă a elementului, în orice filtru și pentru fișele de completare și de capcană; cu filtrul „Cifre”/„Nume”/„Liste” activ, datele de felul filtrului sunt evidențiate, celelalte rămân vizibile.
2. Probă în `test_nou.cjs` pe cazul din raport (lotul 7, „micronucleu”, filtrul Nume: ambele date de examen apar). Testele vechi trec (`test_nou.cjs`, `test_grile.cjs`, `test_paritate.cjs`, `test_registru.py`); `./construieste-nou.sh --fara-instalare`.
3. Commit: „Lectura lotului: datele de examen pe toate fișele”.

Raportul: cauza, fișierele, testele, commitul. `PENTRU ANDREI: nimic nou`. Apoi `REZULTAT:`.
