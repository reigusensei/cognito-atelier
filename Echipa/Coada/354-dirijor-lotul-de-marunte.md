Lucrător: codex
Fel: cod
Efort: high
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Atelier
Schimbă: Echipa/dirijor.py, Echipa/test_dirijor.py, Echipa/test_import_json_copie.py, Echipa/modele.json, Echipa/Atelier.md, .gitignore

# Sarcina 354: Dirijorul, lotul de mărunte din 14.12: „publicat” doar cu commitul pe `main`, paza nu mai acuză copiile altor lucrări, Cognito în mesajele importului, `Eligibili` după cotă, `-m` la Codex, 429 ca supraîncărcare

Lucrezi după `_comun.md`, în atelier, în copia ta. Acordul lui Andrei: 14.12, 14:42 („fă tot ce ai de făcut”). Faci punctele în ordinea de mai jos; dacă unul nu iese în 2 ore, îl lași, îl numești în raport și treci mai departe (1 și 2 sunt obligatorii). Fără alte schimbări de comportament; toate testele vechi trec.

1. **„Publicat” înseamnă pe `main`.** De două ori azi (343 în atelier, 349 în Cognito) lucrarea a fost marcată „publicat” deși commitul ei rămăsese pe ramura copiei (`worktree-sarcina-343`, `worktree-s349`): în 343 sesiunea izolată n-a putut face fast-forward în copia comună; în 349 `main` se mișcase între timp (commiturile Octopus), deci `--ff-only` a picat tăcut. Octopus a făcut merge-urile de mână. De acum, în `publica` (r. ~7774) și pe orice drum spre „publicat”: după `REZULTAT: făcut`, dirijorul aduce el commitul copiei pe `main` (fast-forward; dacă `main` s-a mișcat, `git merge --no-ff` cu mesajul lucrării; conflict → „De decis” cu mesaj clar, fără „publicat”), apoi verifică `git merge-base --is-ancestor <commit> main` și abia atunci scrie „publicat”. La fel pentru worktree-ul `Tyto-nou` (ramura `interfata-noua`). Probe: ff posibil; `main` mișcat; conflict.
2. **Paza nu acuză copiile altor lucrări.** 345 (`Date: sqlite`, Cognito) s-a oprit la „De decis” cu „a schimbat și fișiere pe care nu le avea în Schimbă: `atelier: .claude/worktrees/sarcina-343/`” — copia de lucru a lui 343. Paza ignoră `.claude/worktrees/` (și orice copie înregistrată de dirijor în `Coada/stare/*/copie`) în ambele depozite; `.claude/worktrees/` intră în `.gitignore` al atelierului și al Cognito (în Cognito, prin raport: Octopus îl adaugă, nu scrii tu acolo). Probă: o copie străină nu oprește publicarea.
3. **Cognito în mesajele de recuperare a importului** (r. ~8619–8640, ~9870: „Ține Tyto și Tyto nou închise”), cu `test_import_json_copie.py` adus la noile texte.
4. **`Eligibili:` alege după cotă.** La 349 și 350 (`Eligibili: codex, claude`) dirijorul a ales de două ori Claude, deși Codex avea cota săptămânală mai mare (82 % față de 60 %) și expiră mai devreme (sâmbătă față de duminică). Citești `impartire.py` și locul alegerii din dirijor; afli cauza din `Coada/stare/349/stare.json` și `350` (de ce a picat Codex: cota de 5 h necunoscută? estimare lipsă?) și o repari, ca regula „întâi cota care expiră prima” să se aplice când ambii încap; raportul spune cauza găsită. Probă cu cele două ferestre.
5. **`-m` explicit la Codex și la `Tip: productie`/`verificare`** (coloană în `modele.json`), ca `~/.codex/config.toml` rescris de aplicația ChatGPT să nu mai poată opri coada (mărunte, 14.12, 01:05).
6. **429 ca supraîncărcare trecătoare.** `LIMITA` (r. 66) prinde `status 429`, dar nu „Too Many Requests” / „exceeded retry limit” (văzut pe 12.12, 18:27, cu cota la 63 %); acestea devin „supraîncărcare trecătoare”: reluare după câteva minute, fără „De decis” și fără așteptarea resetului, separat de limita contului. Probă pe textul exact din 12.12.

**Ce nu intră:** baza de coordonare (3b), modulele (3c), mutarea folderului, MCP.

**Raportul:** pe puncte: făcut / lăsat, cu cauza de la 4, testele înainte și după. `PENTRU ANDREI: nimic nou` (dacă punctul 1 e făcut: „Coada nu mai marchează o lucrare ca publicată până nu e pe ramura principală.”). Apoi `REZULTAT:`.
