Depinde de: 203
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 216: Consumul: de unde vin tokenii fiecărei lucrări și ce se poate tăia fără să pierdem verificarea

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Citești din copii: `Echipa/Consum.tsv`, jurnalele lucrărilor din `Echipa/Coada/stare/*/*.log` (Claude și Codex), fișierele de sarcină din `Echipa/Coada/`, `_comun.md`, `AGENTS.md`, protocoalele încărcate la pornire. Propunerile de schimbare le scrii într-o clonă nouă (`git clone Lucru/atelier-175/cognito Lucru/atelier-216/cognito`, ramura `consum`, pornită din `aplicare` dacă există, altfel din `final`); nu le aplici. Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Andrei vrea să nu se piardă tokeni pe ce se poate evita (12.12: 366 de milioane într-o zi; o verificare Claude are 10–17 milioane, 97% din cache). Cota lui Claude e limitată; o tăietură care păstrează calitatea verificării înseamnă mai multe lucrări pe zi.

**Ce faci.**
1. Pe ultimele 60 de lucrări: ce intră în context la pornire (instrucțiuni, protocoale, fișierul sarcinii, citirile inițiale), câte apeluri, cât e recitire din cache, cât e ieșire și raționament, pe agent și pe fel de lucrare. Unde se duc cele mai multe: probe repetate, suite rulate de mai multe ori, fișiere mari citite întregi, jurnalul citit de la cap.
2. Cinci–zece tăieturi concrete, fiecare cu câștigul estimat din date și riscul pentru calitate (de pildă: jurnalul citit doar de la ultima intrare relevantă; suita rulată o singură dată pe versiune; sarcini mai scurte; ce din `_comun.md` nu folosește nimeni). Le scrii pe ramura `consum` ca schimbări propuse.
3. Ce nu trebuie tăiat, cu motiv: verificarea de la alt furnizor, probele pe ambele versiuni, tot ce a prins defecte reale pe 12–13.12.

Raportul în jurnal, cel mult 8 rânduri, cu cifrele principale, tăieturile în ordinea câștigului și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
