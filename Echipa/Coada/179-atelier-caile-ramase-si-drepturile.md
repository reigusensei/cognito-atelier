Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 179: Atelierul separat: căile rămase în predare.py și pregateste.py, atelierul în Medicina/Atelier și drepturile de scriere ale agenților — pe clonă

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, `Lucru/atelier-176/cognito` (Git-ul în `$TMPDIR`, ca la 176), pe o ramură nouă `atelier-179` pornită din `atelier-175` la `4d99b9a`, cu commituri separate. Nu atingi `Sistem/import_copie.py` și nici celelalte fișiere ale importului controlat: Codex lucrează la ele în paralel (178, apoi 180). Nu atingi coada reală, `Sistem/`, `Harta/`, `Materii/` și `Echipa/` din Cognito real.

**De ce.** Verificarea ta (176, jurnal 20:22) a spus „se poate aplica: nu” din patru motive. Andrei (20:28) a hotărât: tu repari punctele 2 și 4 de mai jos; Codex repară instantaneul; proba nativă o rulează Octopus pe Mac.

**Ce faci.**
1. **Căile rămase:** `Echipa/predare.py` (`Predari/`, `modele.lock`, lacătul, care trebuie să fie același cu al dirijorului) și `Sistem/pregateste.py` (`Echipa/Import/FISA.md`) urmează `COGNITO_ROOT` și locul atelierului, ca dirijorul. Cauți și alte căi rămase pe `radacina/Echipa`, în tot depozitul.
2. **Dirijorul fără `COGNITO_ROOT`, dar cu `--dosar`:** nu mai lucrează în tăcere pe `Cognito/Echipa`; refuză clar sau urmează setarea, după cum e mai sigur. Motivezi alegerea.
3. **Atelierul în `~/Desktop/Medicina/Atelier`** (hotărârea lui Andrei), lângă Cognito. Drepturile de scriere ale agenților pornite de dirijor acoperă atelierul și Cognito: Claude (sandboxul și `denyWrite`), Codex (dosarele cu drept de scriere la pornire), Gemini/agy (`--settings`). Rapoartele lor ajung în jurnalul atelierului. Restrângerile de acum la `Sistem/`, `Harta/`, `Materii/` rămân la fel de stricte.
4. **Pașii mutării** din `Echipa/Atelier.md` (din `atelier-175`): îi completezi cu cele de mai sus, plus blocarea vechiului `Cognito/Echipa` cât coexistă cu atelierul, ca nimic să nu mai scrie acolo din greșeală. Drumul de întoarcere rămâne.
5. **Probe** pe copii pentru 1–3. Suita trece.

**Limite.** Fără alte schimbări. Defectele văzute în trecere le treci doar în raport.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, ramura și commiturile, și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
