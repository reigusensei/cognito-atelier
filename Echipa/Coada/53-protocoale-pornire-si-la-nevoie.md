Lucrător: agy
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 52

# Sarcina 53: ciornele împărțirii Nucleului și a lui Corvus în „pornire” și „la nevoie”

Excepție de la regulile comune: citești protocoalele întregi. Nu modifici nimic în `Protocoale/`, în `AGENTS.md` sau în Ghid: scrii doar ciorne, în `Lucru/protocoale-impartite/`, și raportul în `Echipa/Jurnal.md`. Aplicarea o face Octopus, după ce verifică ciornele.

Citești: raportul tău din `Echipa/Jurnal.md` („consumul unei sesiuni Corvus”, sarcina 50), `Protocoale/Nucleu_v1.29.md`, `Protocoale/Corvus_v3.12.md`, `AGENTS.md`.

**De ce.** Andrei a aprobat ideea din raportul sarcinii 50: la pornirea unei sesiuni de studiu se încarcă doar ce trebuie la fiecare sesiune, iar restul se citește la nevoie.

Scrii în `Lucru/protocoale-impartite/`:
1. `Nucleu_v1.30.md` și `Corvus_v3.13.md`: ce rămâne la pornire, după tabelul tău din sarcina 50.
2. Fișierele „la nevoie”: `Salvare_harta.md`, `Corvus_harta_materiei.md`, `Corvus_final.md`, `Audit.md`, `Faze.md`, `Sistem_echipa.md`. Detaliile Apis și Tyto care ies din Nucleu le pui în `Mutari_Apis_Tyto.md`, cu locul din `Apis_v1.33.md` sau `Tyto_v1.32.md` în care ar intra; aceste două protocoale nu le rescrii.
3. `AGENTS_nou.md`: felul 3 de muncă (lucrul la sistem) citește `Protocoale/Sistem_echipa.md`; sesiunile de studiu, nu.

Reguli:
- **Muți textul cuvânt cu cuvânt.** Nu reformulezi, nu scurtezi și nu adaugi reguli. Singurele propoziții noi sunt trimiterile („La `salvează` citești `Protocoale/Salvare_harta.md` și rulezi `harta.py concepte` înainte să scrii blocul”) și reparațiile de mai jos.
- **Cele trei riscuri din raportul tău** (salvarea improvizată, rândul de poziție și nivelurile din Corvus §3, regula Bibliotecii) se evită cum ai propus acolo.
- **Contradicțiile se repară așa** (hotărât de Octopus, de confirmat de Andrei la aplicare):
  a. citirea `Stare.md`, `De_facut.md` și a jurnalului la pornire ține doar de lucrul la sistem: trece în `Sistem_echipa.md`;
  b. la finalul unui material blocul de salvare se generează fără să aștepte `salvează` (Nucleu §4, Corvus §7); amintirea „scrie `salvează`” rămâne doar pentru un chat care se încheie la mijlocul unui material; `end cycle` iese din Nucleu;
  c. în Corvus, „materialul atașat” devine „materialul atașat sau numit din Biblioteca”;
  d. în Corvus §3, secțiunile sursei nu dau structura hărții, dar fiecare modul își notează sursa și locul din ea;
  e. Corvus §2a trimite la pasul din Nucleu §4 (`harta.py stare` și nepotrivirile cu `Casete.md`).
- La sfârșit scrii `Verificare.md`: pentru fiecare secțiune veche, în ce fișier nou a ajuns și dacă textul e identic; lista tuturor propozițiilor noi sau schimbate, cu motivul; mărimea în octeți a ce se încarcă la pornire, înainte și după.

Raportul: o intrare la sfârșitul `Echipa/Jurnal.md`, cu titlul `## [data și ora] — Gemini → Andrei și Octopus: ciornele împărțirii protocoalelor`, în cel mult opt rânduri. `Lucru/` e în `.gitignore`: adaugi ciornele cu `git add -f Lucru/protocoale-impartite` și faci commit împreună cu jurnalul.
