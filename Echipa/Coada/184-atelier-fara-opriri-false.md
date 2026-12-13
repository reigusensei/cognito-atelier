Depinde de: 183
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 184: Atelierul fără opriri false: jurnalul atelierului comis după fiecare lucrare și fișierele schimbate de altcineva nepuse în seama lucrării — pe ramura unită

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi într-o clonă nouă a clonei lui Codex: `git clone Lucru/atelier-175/cognito Lucru/atelier-184/cognito`, pe o ramură `atelier-184` pornită din ramura unită `atelier` (lucrarea 183). Dacă sandboxul îți cere Git-ul în afara lui Cognito, spui în raport calea lui exactă. Nu atingi coada reală, `Sistem/`, `Harta/`, `Materii/` și nici `Echipa/` din Cognito real.

**De ce.** Pe 12.12, între 18:14 și 20:56, opt lucrări terminate corect s-au oprit la „De decis” fără să fi greșit ceva (158, 165, 166, 173, 174, 175, 178, 180): paza le-a pus în seamă fișiere schimbate între timp de altcineva (Octopus, în `De_facut.md`, protocoale și fișierele din `Coada/`; altă lucrare, prin commitul ei). De fiecare dată agenții au stat până a intervenit Octopus. Andrei cere ca echipa să nu mai stea. În raportul tău la 179 ai văzut și varianta din atelier: nimic nu comite jurnalul atelierului după sarcinile pe Cognito, deci următoarea lucrare l-ar găsi modificat și s-ar opri. După mutare, atelierul trebuie să meargă fără aceste opriri. Rândurile din `Echipa/De_facut.md`, la „Mărunte de sistem” (12.12, 18:14–18:20), și punctele 4–6 din raportul lucrării 174 (jurnal, 18:31) descriu cazurile.

**Ce faci**, pe ramura unită:
1. **Jurnalul atelierului:** raportul fiecărei lucrări se comite în Git-ul atelierului la publicare, sub lacăt, oricare ar fi dosarul lucrării (Cognito sau atelier). O lucrare nu se oprește pentru că în jurnal sunt rapoartele necomise ale altora.
2. **Fișierele altcuiva:** o lucrare răspunde doar de ce a schimbat ea. Fișierele schimbate în timpul ei de Octopus sau de altă lucrare (plan, protocoale, fișiere de sarcină, un commit străin apărut între timp) nu o opresc și nu intră în commitul ei. Alegi mecanismul cel mai simplu care deosebește sigur „a ei” de „a altcuiva” (de pildă: lucrarea rulează în copia ei de Git și se compară copia, nu dosarul comun) și îl motivezi. Paza nu slăbește: o scriere a lucrării în afara lui `Schimbă:` sau în `Sistem/`, `Harta/`, `Materii/` trebuie prinsă în continuare.
3. **Scrierile în atelier** (verificarea lui Codex, 182, jurnal 21:04): cu `Dosar` în Cognito, dirijorul publică deși agentul a scris un fișier nedeclarat în atelier. Paza acoperă și atelierul: o astfel de scriere oprește lucrarea, ca una în `Harta/`.
4. **Probe** pe copii: cele trei cazuri reale de azi, reproduse, nu mai opresc lucrarea; o scriere nepermisă făcută chiar de lucrare o oprește în continuare. Suita trece.

**Limite.** Doar atât. Celelalte defecte din „Mărunte de sistem” rămân pentru sarcina săptămânală.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, ramura și commiturile, și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
