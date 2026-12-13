Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 198: Estimarea și împărțirea lucrărilor ca sfat în panou, cu cele trei greșeli ale estimării reparate — pe o ramură separată, pentru după mutare

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, `Lucru/atelier-175/cognito`, pe o ramură nouă `sfat`, pornită din `final` (`39b287a`), cu `estimari` (`42bdf6f`) și `impartire` (`261fb56`) unite în ea. În clonă comiți. Ramura `final` nu o atingi: din ea se face mutarea, iar Claude o verifică acum (197). Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Andrei a aprobat (12.12, 23:32) ca `estimari.py` și `impartire.py` să intre întâi doar ca sfat în panou, cu decizia la Octopus; e primul pas după mutarea atelierului. Verificarea lui Claude (190, jurnal 23:26) a spus că abaterea raportată e adevărată, dar estimarea nu e gata de afișat. Andrei vrea să vadă în timp real cât mai durează o lucrare, cât consumă și când rămâne un agent fără cotă, cu precizia arătată cinstit.

**Ce faci.**
1. **Greșelile din 190:** un text de reset vechi (de pildă „10:20pm” citit la 22:25) nu mai dă resetul peste 24 de ore: citirea își păstrează ora la care a fost făcută și resetul se socotește față de ea; ora care nu există la schimbarea orei nu dă niciun reset. Verdictul „ajunge / nu ajunge” nu se mai dă din scăderi mai mici decât precizia citirilor (întregi, ±1 pp): până atunci apare „prea puține date”, cu intervalul. Felul „verificare” se desparte în verificarea grilelor și verificarea de cod. Tokenii se afișează cu și fără cache, etichetați.
2. **Textul de reset al lui Claude** ajunge în citirile păstrate (`cote.jsonl`): dirijorul păstrează `resetDescription` de la CodexBar când `resetsAt` lipsește, cu ora citirii.
3. **Sfatul în panou** (doar afișare; nimic nu pornește, nu mută și nu oprește lucrări): pe fiecare lucrare la rând și în lucru, intervalul de durată și de cotă și baza lui; pe fiecare agent, cota pe fiecare fereastră, resetul și „când ajunge la 0%” doar unde datele o susțin; pentru lucrările fără agent impus, agentul recomandat de `impartire.py` și motivul, într-o frază; abaterea măsurată a ultimelor estimări. Fiecare estimare și rezultatul ei se scriu în `estimari.jsonl`, ca precizia să se vadă în timp. Aspectul panoului rămâne cel de acum.
4. **Antetul fără agent impus:** propui în raport (nu construiești) cum s-ar scrie o sarcină pe care o pot face amândoi agenții, ca regula de împărțire să aibă ce alege.
5. Probe fără socket pentru date și pentru pagina generată; suita pe ambele versiuni de Python/SQLite.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
