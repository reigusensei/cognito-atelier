# Sarcina 362

- Panoul afișează lângă acțiune răspunsul dirijorului («reușit» sau «a picat» cu motivul) până la următoarea actualizare reușită.
- „Reia după control” trimite la publicare lucrarea cu verdict „făcut” și raport, fără un nou apel al agentului. Un verdict „nefăcut” rămâne la „De decis”.
- Când copia nu poate fi comparată sau commitul nu poate fi integrat, „De decis” explică motivul și oferă „Fără commit” și „Închide…”. Conflictele remediabile permit reluarea.
- Comenzi noi — niciuna. Panoul folosește comenzile existente `reia`, `reia --forteaza`, `reia --fara-commit` și `inchide`.
- Teste pe copii temporare, cu `python3 -m unittest test_dirijor test_panou_oprire` — 238 au trecut înainte și 243 după. `git diff --check` a trecut pentru cele patru fișiere ale sarcinii.
- Fișiere schimbate — `Echipa/dirijor.py`, `Echipa/panou.html`, `Echipa/test_dirijor.py`, `Echipa/test_panou_oprire.py`.
- Modificări deja prezente la pornire în `Consum.tsv`, `Jurnal.md` și `Stare.md`.
- Protocoale — fără schimbări necesare.
- panoul trebuie repornit
