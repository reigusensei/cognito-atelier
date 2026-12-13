Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Construiește: tyto-nou

# Sarcina 46b: paze după a doua părere, modelul ales pe sarcină și proba reală a instalării

Citești: din `Echipa/Jurnal.md`, intrarea „Gemini → Andrei și Octopus: a doua părere despre plan” (punctul 4) și rapoartele sarcinilor 44 și 46; din `Echipa/dirijor.py`, locul unde se construiește comanda fiecărui lucrător, sandboxul lui `claude`, `date.lock` și construirea aplicației.

**De ce.** Al doilea cititor a găsit două riscuri pentru date în lucrul în paralel. Separat, Andrei vrea ca fiecare sarcină să meargă pe modelul potrivit ei, nu toate pe cel mai scump: azi dirijorul trimite `--model` doar lui `agy`.

1. **O sarcină care nu și-a declarat scrierile nu poate scrie în date.** La `claude` cu text liber, fără `Scrie în Sistem: da`, sandboxul nu lasă scrierea în `Sistem/` (citirea rămâne). Dacă sandboxul nu poate exclude un subfolder, spui în raport ce se poate și păstrezi paza de după sarcină. Pentru `codex` și `agy` spui în raport ce pază există.
2. **Instalarea aplicației așteaptă și scrierile în date:** construirea ia `date.lock` cât înlocuiește aplicația din `/Applications`.
3. **Modelul pe sarcină.** Câmp nou în antet, `Model:`, pentru `claude` (și pentru `codex`, dacă CLI-ul lui are opțiunea): valoarea merge la CLI ca `--model`. Fără câmp, rămâne modelul implicit de acum. Verifici în `claude --help` numele acceptate și le scrii în raport. `Consum.tsv` și `tablou.json` notează modelul folosit.
4. **Proba reală a instalării.** Sarcina asta are `Construiește: tyto-nou`: după `REZULTAT: făcut`, dirijorul construiește și instalează Tyto nou pe bune. Nu schimbi nimic în `../Tyto-nou`; proba e drumul, nu aplicația.

**Ce nu intră:** panoul de control, un router automat de modele, schimbări în verificare sau în producție.

Toate testele vechi trec; teste noi pentru punctele 1–3, cu lucrători simulați. Lucrezi într-un worktree și aduci schimbările pe `main` când nu rulează altă sarcină. Raportul în jurnal, după `_comun.md`.
