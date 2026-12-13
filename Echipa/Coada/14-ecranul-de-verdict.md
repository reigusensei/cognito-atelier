Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 14: ecranul de verdict al grilelor și tipografia, în Tyto nou

Citești: `Sistem/semnalari.jsonl` (cele 7 semnalări ale lui Andrei, din 10.12), `../Tyto-nou/AGENTS.md` (secțiunile „Cum lucrăm” și „Testele”) și, din `../Tyto-nou/nou.html`, stilurile `.gopt`, `.prompt`, `.just` și codul care desenează grila și verdictul (în jurul lui `pregatesteGrila` și al blocului `#gfb`).

**Ce e greșit acum, confirmat în cod**
- O variantă falsă pe care Andrei n-a bifat-o apare verde (`.okv`), cu „Greșită, n-ai bifat-o ✓”. O variantă adevărată omisă are chenar verde (`.right`) și text roșu. Adevărul variantei și alegerea lui folosesc aceleași cuvinte și culori.
- Selecția schimbă fundalul din `#FAF8F2` în `#FFFDF8`: nu se vede.
- Verdictul (`#gfb`) stă sub cele cinci variante desfăcute: trebuie derulat.
- Enunțul (`.prompt.long`) e în Cormorant Garamond, iar justificările (`.just`) în italic.
- „rangul B” n-are nicio explicație.

**Ce se cere**
1. **Patru stări, cu text și simbol, lizibile și fără culoare:** „Adevărată · ai bifat-o”, „Adevărată · ai omis-o”, „Falsă · ai bifat-o”, „Falsă · ai lăsat-o”. Ultima e neutră (niciodată verde) și stă pe un rând.
2. **Verdictul sus,** imediat sub enunț, vizibil fără derulare: Corect sau Greșit, „Corecte: A, C · Ai bifat: A, D”, apoi „Ai omis: C. Ai bifat în plus: D.”
3. **După verificare se desfac doar variantele greșite** (omise sau bifate în plus), cu justificarea lor. Celelalte se desfac la cerere, cu clic sau cu o tastă.
4. **Selecția înainte de verificare se vede clar:** chenar gros, fundal distinct, litera plină.
5. **Textul de citit** (enunț, variante, justificări, ecranul Progres) în Atkinson Hyperlegible, din `fonturi/`, fără italic la justificări. Cormorant rămâne doar la titlurile mari.
6. **Rangul:** la clic pe „rangul B” apare descrierea fiecărui rang, câte un rând, din Tyto §2.
7. **Startul:** sub butonul principal, ce conține bibliografia activă: câte cerințe au grile, câte sunt testate, câte greșite.

**Ce nu intră:** Atlasul, moduri noi, schimbări în `runde.js` care strică paritatea, schimbări de date. `pas_decisiv` rămâne cum e în bază; rescrierea explicațiilor e o sarcină separată.

**Testele:** verificări noi în `test_nou.cjs` pentru cele patru stări, pentru poziția verdictului și pentru variantele desfăcute; toate testele vechi trec, inclusiv `test_paritate.cjs`. Construiești „Tyto nou.app” cu `construieste-nou.sh`. Commit pe ramura `interfata-noua`; include și `test_registru.py`, modificat de Octopus pe 11.12 și necomis. Raportul în jurnal, după `_comun.md`.

**Proba lui Andrei:** 20 de grile în aplicație. Sarcina se închide când el confirmă că cele 7 semnalări s-au rezolvat.
