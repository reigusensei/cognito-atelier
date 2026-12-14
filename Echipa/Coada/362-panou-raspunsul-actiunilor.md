Eligibili: claude, codex
Fel: cod
Efort: medium
Prioritate: sistem
Depinde de: 360
Dosar: ~/Desktop/Medicina/Atelier
Schimbă: Echipa/dirijor.py, Echipa/panou.html, Echipa/test_dirijor.py, Echipa/test_panou_oprire.py

# Sarcina 362: Panoul arată pe loc rezultatul unei acțiuni; „Reia după control” nu repornește un agent terminat; publicarea imposibilă oferă „Închide” direct

Lucrezi după `_comun.md`, în atelier, în copia ta. Schimbare minimă, fără altă reorganizare.

**De ce (Andrei, 14.12, 15:57–16:00, în panou).** A apăsat „Reia după control” la 326 și 332: publicarea a rulat și a picat din nou cu aceeași eroare (copia pe alt commit), iar pagina n-a arătat nimic — a crezut că butonul nu merge. La 344 (o verificare deja terminată, înlocuită de 348), „Reia după control” a repornit agentul (o rulare irosită). La 345, „Reia commitul” a picat identic, tot fără mesaj.

1. **Răspunsul acțiunii:** după orice `POST /actiune`, pagina arată imediat, lângă punctul respectiv, ce s-a întâmplat: „reușit: …” sau „a picat: motivul” (textul întors de comanda dirijorului), și rămâne până la următoarea actualizare a tabloului. Fără bibliotecă nouă, în `panou.html`.
2. **„Reia după control” la o lucrare al cărei agent a terminat** (are `rezultat` cu `REZULTAT:` și raport): nu mai apelează agentul; trece direct la publicare (sau la „De decis” cu motivul). Dacă agentul nu terminase, rămâne cum e.
3. **Publicarea imposibilă** (copia nu se poate compara, commitul nu se poate aduce): punctul din „De decis” spune asta în clar și oferă „Fără commit” (publică raportul, fără salvarea copiei) și „Închide…”; „Reia commitul” apare doar când există ceva de reluat.
4. Probe pentru 1–3 (`test_dirijor.py`; `test_panou_oprire.py` dacă atinge pagina).

**Ce nu intră:** baza de coordonare, MCP, alte butoane.

Raportul: diff-ul pe scurt, testele înainte și după, și rândul „panoul trebuie repornit”. `PENTRU ANDREI:` un rând: după repornirea panoului, fiecare buton îți spune pe loc ce a făcut. Apoi `REZULTAT:`.
