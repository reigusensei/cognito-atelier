Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 175: Echipa paralelă: fiecare lucrare pe copia ei de bază, cu import controlat, și atelierul separat de Cognito (pe o copie, fără să atingi ce rulează)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Tot restul îl faci într-o clonă: `git clone ~/Desktop/Medicina/Cognito Lucru/atelier-175/cognito` (`Lucru/` e ignorat de Git), cu commituri pe ramura `atelier-175` a clonei. Nu atingi coada care rulează, `Sistem/`, `Harta/`, `Materii/` și nici fișierele din `Echipa/` ale Cognito real. Copiile de date le iei cu API-ul de backup SQLite, nu cu `cp`.

**De ce.** Andrei (12.12, 18:46–19:01) cere echipa paralelă: agenți diferiți lucrează deodată, cu siguranța și corectitudinea datelor păstrate. Acum lucrările care scriu în date se așteaptă una pe alta (banda de date, Tyto deschis), iar lucrul la unealtă și conținutul stau în același Git (174 nu se poate comite cât Claude Code lucrează la panou). Ordinea hotărâtă e în `Echipa/De_facut.md`, „Ordinea de acum”, pașii 3–4; propunerea ta de la 18:52 din jurnal e baza.

Citești: `Echipa/De_facut.md` („REGULA”, „Ordinea de acum”); intrarea ta din jurnal de la 18:52; din `Echipa/dirijor.py`, banda de date, pazele datelor și instantaneele, `Tyto deschis`, `fisiere_doar_citire`; `Sistem/registru.py` (importurile, `verifica`, `--dosar`); `Echipa/mcp_cognito.py` și `Echipa/punte_mcp.py` doar unde își iau calea spre Cognito.

**Partea 1 — copia de bază pe lucrare, cu import controlat.**
1. O lucrare care scrie în `Sistem/cognito.db` primește la pornire o copie coerentă a bazei (backup SQLite) și lucrează doar pe ea; nu ține banda de date cât lucrează.
2. La sfârșit predă modificările ca diferență față de instantaneu (rândurile adăugate, schimbate, șterse, pe tabele). Alegi tu forma și o motivezi în raport.
3. Importul e un singur pas scurt, în banda de date: verifică întâi că rândurile atinse n-au fost schimbate în baza reală după instantaneu (de altă lucrare sau de Tyto). Dacă n-au fost, aplică totul într-o singură tranzacție și rulează `registru.py verifica`. Dacă au fost, nu aplică nimic, iar lucrarea ajunge la „De decis”, cu rândurile în conflict numite. Progresul lui Andrei din Tyto (încercări, stări) nu se pierde niciodată.
4. Spui limpede ce rămâne în afara acestui mecanism (`lexic.json`, `registru_apis.json`, `date.json`, `.copii/`) și cum se poate extinde; nu le faci acum.

**Partea 2 — atelierul separat de Cognito.**
1. `dirijor.py`, `mcp_cognito.py`, `punte_mcp.py` și panoul își iau calea spre Cognito dintr-o setare explicită (variabilă de mediu sau fișier de setări al atelierului). Fără setare, merg exact ca acum.
2. Probezi pe copii: atelierul (conținutul lui `Echipa/`) într-un folder separat, cu Git propriu, legat de o copie a Cognito. Treci cap la cap o sarcină mică de cod și o lucrare de import prin Partea 1, inclusiv commitul fiecăreia în Git-ul ei.
3. Nu muți nimic real. Scrii pașii exacți ai mutării reale (ce se mută, ce setare se pune, ce se oprește înainte și cum se revine), pe care Octopus îi aplică doar cu acordul lui Andrei, cu coada oprită.

**Limite.** Fără alte reparații în dirijor (bucla de reparații mici e oprită; defectele găsite le treci doar în raport). Fără schimbări de protocol. Suita `test_dirijor.py`, `test_mcp_cognito.py`, `test_punte_mcp.py` trece pe clonă, plus probe noi pentru cele două părți.

**Raportul** în `Echipa/Jurnal.md`, cel mult 8 rânduri, pe puncte, cu „dovedit / infirmat / neverificat”, ramura și commiturile din clonă, și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi rândurile `PENTRU ANDREI:` și `REZULTAT:`.
