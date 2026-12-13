Depinde de: 187
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 190: Verificarea de la alt furnizor a lucrării 187 (estimarea vie și abaterea ei măsurată)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic. Lucrezi într-o clonă nouă a clonei lui Codex: `git clone Lucru/atelier-175/cognito Lucru/atelier-190/cognito`, pe ramura `estimari`. Datele reale (`Echipa/Consum.tsv`, `Echipa/Coada/stare/cote.jsonl`) le citești din copii. Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Codex (187) a scris `Echipa/estimari.py`: estimarea duratei, a tokenilor și a cotei pe lucrare, pe agent și pe coadă, cu abaterea măsurată pe istoric. Pe ea se va sprijini împărțirea lucrărilor între agenți și ce vede Andrei în panou, deci cifrele trebuie să fie adevărate.

**Ce verifici**, cu probe, nu din citit:
1. **Abaterea raportată e reală:** refaci tu proba mergând înainte, cu codul tău, și compari cu cifrele lui. Cauți scurgeri din viitor (o rulare estimată cu date de după ea), rulări numărate de două ori și grupări care amestecă lucruri diferite.
2. **Unitățile:** procent sau fracție, tokeni cu sau fără cache, minute sau secunde, fereastra de 5 ore sau cea săptămânală; diferențele de cotă atribuite greșit când doi agenți sau două lucrări au rulat deodată.
3. **Datele rele:** rânduri cu `?`, rulări `neconfirmat`, `limita`, `eroare`, citiri de cotă lipsă sau vechi, resetul căzut între două citiri.
4. **Resetul lui Claude din text:** formele din sarcina 187, plus miezul nopții, amiaza, ziua următoare, altă lună și schimbarea orei de vară.
5. **Cinstea afișării:** unde sunt puține rulări apare interval și se spune pe ce se sprijină; nicio cifră precisă din două rulări.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, cifrele tale lângă ale lui și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
