Lucrător: claude
Fel: import
Efort: high
Scrie în Sistem: da
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem

# Sarcina 155: cinci explicații din capitolul 5, semnalate de al doilea verificator, confruntate cu pagina

Citești: `Echipa/Import/EXPLICATII.md` (întrebările 1 și 5); din `Lucru/comparatii/explicatii-c5/verificare-A.json`, doar intrările `g03`, `g13`, `g21`, `g24` și `g30` (motivul lui Codex); explicațiile lor de acum, din `Lucru/explicatii/pascanu2005-c5.json`; grilele lor (`python3 Sistem/registru.py --dosar COPIE item arata ID`, pe o copie în `/tmp`); pp. 51–57 din `Texte/Pascanu 2005/`, iar unde textul nu ajunge, scanul paginii.

**De ce.** La măsurătoarea de model (sarcina 152), Codex a verificat orb rescrierea lui Opus a capitolului 5 și a picat la corectitudine șapte explicații; Gemini, pe același text, două. Cinci dintre ele n-au fost semnalate de Gemini, deci au intrat în aplicație neschimbate la importul din sarcina 98. Nu se știe cine are dreptate: tu arbitrezi, cu pagina în față.

1. Pentru fiecare dintre cele cinci: citești motivul lui Codex, explicația de acum și pagina. Verdict: „Codex are dreptate” (explicația spune altceva decât pagina sau face dintr-un exemplu o regulă), „explicația e corectă” (cu rândul din pagină care o susține) sau „pagina nu lămurește”.
2. Îndrepți doar explicațiile la care pagina lămurește fără dubiu, după `EXPLICATII.md`; celelalte rămân cum sunt și le numești în raport.
3. Importul: `python3 Sistem/registru.py explicatii importa Lucru/explicatii/pascanu2005-c5.json`, apoi `registru.py verifica`. Grilele nu le atingi.

Raportul în jurnal: verdictul pe fiecare dintre cele cinci, cu pagina; câte ai îndreptat; ce spune asta despre cei doi verificatori (cine a avut dreptate de câte ori). Commit pe fișierul de explicații (`git add -f`) și pe jurnal. Lucrezi după `_comun.md`.
