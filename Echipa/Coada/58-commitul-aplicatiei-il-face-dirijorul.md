Lucrător: claude
Efort: medium
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Depinde de: 56

# Sarcina 58: commitul și capturile aplicației le face dirijorul, nu Andrei din Terminal

Citești: din `Echipa/dirijor.py`, `construieste` și felul în care se aduc schimbările pe `main`; din `Echipa/Jurnal.md`, raportul sarcinii 42 (punctele „Deschis 1” și „Deschis 2”); `Echipa/Coada/_comun.md`.

**De ce.** Sarcina 42 a terminat codul în `Tyto-nou/`, dar două lucruri au rămas ca comenzi de lipit în Terminal: commitul (sandboxul nu scrie în `Aplicatia/.git/worktrees/Tyto-nou`) și capturile de ecran (Electron nu pornește în sandbox). Commitul l-a făcut de data asta Octopus, cu mâna. Dirijorul face deja construirea și instalarea din afara sandboxului; le face și pe acestea.

1. **Commitul.** După o sarcină cu `Construiește:` încheiată cu `REZULTAT: făcut` și cu construirea reușită, dirijorul face commitul în depozitul aplicației (`Tyto-nou/` pe ramura lui, `Aplicatia/` pe a ei). Intră doar fișierele schimbate de sarcină: ce era deja modificat sau neurmărit înainte de sarcină rămâne neatins. Mesajul: titlul sarcinii și numărul ei.
2. **Când nu se poate** (un fișier al sarcinii era deja modificat înainte, depozitul e în mijlocul altei operații): apare la „De decis de Andrei”, cu ce fișiere sunt în joc, și se rezolvă din panou, fără comandă de lipit.
3. **Capturile.** Dacă depozitul aplicației are o probă Electron (`test_electron_nou.cjs`), dirijorul o rulează după construire, pe o copie a fișierelor din `Sistem/` de care are nevoie proba, și pune capturile în `Echipa/Imagini/sarcinaN/`. Nu atinge aplicația instalată și nici datele. Dacă proba nu pornește sau pică, se notează în rândul pentru Andrei; sarcina nu devine eșec din cauza asta.
4. **Regulile pentru agenți** (`_comun.md`): agentul nu mai lasă comenzi de commit sau de capturi pentru Terminal; spune doar ce fișiere a schimbat.

**Ce nu intră:** `git push`, schimbări în aplicație, pornirea aplicației instalate.

Teste cu depozite de probă: commit doar pe fișierele sarcinii; fișier deja modificat → „De decis”, fără commit; proba Electron care pică nu strică sarcina. Testele vechi trec. Lucrezi într-un worktree și aduci schimbările pe `main` după `_comun.md`. Raportul în jurnal.
