Depinde de: 191
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 193: Împărțirea lucrărilor între agenți după cota rămasă, ca modul separat, probată pe istoricul real

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, `Lucru/atelier-175/cognito`, pe o ramură nouă `impartire`, pornită din `estimari`. Scrii doar fișiere noi (`Echipa/impartire.py`, `Echipa/test_impartire.py`); nu schimbi `dirijor.py`, `panou.html` sau alt fișier existent (legarea se face după mutare). Datele reale le citești din copii luate la început.

**De ce.** Andrei (12.12, 20:32, în `Echipa/De_facut.md`, „Echilibrarea consumului”): agenții să-și consume cota în același ritm, ca niciunul să nu rămână la 0% cu treabă în față cât celălalt stă cu cotă nefolosită, chiar cu resetări diferite. Azi Octopus împarte de mână; pe 12.12 Codex a stat liber de mai multe ori, iar Claude a ajuns la limita de 5 ore.

**Ce faci.**
1. **Regula**, ca funcție fără efecte: primește lucrările la rând (cu felul, cine le poate face, cine le-a făcut pe cele pe care le verifică), cotele și resetările fiecărui agent și estimările din `estimari.py`; întoarce cui merge fiecare lucrare și de ce, într-o frază pe înțelesul lui Andrei. Bugetul pe oră al unui agent e cota rămasă împărțită la timpul până la reset, pe fereastra care strânge mai tare. Constrângeri care nu se calcă: lucrarea unuia o verifică celălalt furnizor; o lucrare rămâne la agentul numit în antet dacă antetul îl impune; cota care expiră prima se folosește prima; unde estimarea e doar interval sau lipsește, regula o spune și alege prudent.
2. **Cotele mai multor ferestre:** Claude are fereastra de 5 ore, cea săptămânală și una separată pentru Fable; Codex, pe Pro, doar pe cea săptămânală în citirile de azi; Antigravity are cote separate pentru Gemini și pentru modelele Claude/GPT. Regula le primește ca listă de ferestre, nu ca două câmpuri fixe.
3. **Proba pe istoricul real:** reiei ziua de 12.12 din `Consum.tsv` și `cote.jsonl` și compari împărțirea făcută de mână cu cea a regulii: câte minute a stat fiecare agent liber cu lucrări la rând, când ar fi ajuns fiecare la limită, câte lucrări s-ar fi terminat. Spui cinstit ce nu se poate reconstitui din date.
4. **Comanda:** `python3 Echipa/impartire.py arata` (ce ar face acum, cu motivele) și `--json`.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, cifrele comparației și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
