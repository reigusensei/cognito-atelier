Lucrător: claude
Fel: cod
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem

# Sarcina 154: rotirea jurnalului — intrările mai vechi de 7 zile trec singure într-o arhivă lunară

Citești: capul lui `Echipa/Jurnal.md` (regulile) și titlurile lui (`grep -n '^## ' Echipa/Jurnal.md`), ca să vezi toate formele de titlu; din `Echipa/De_facut.md`, paragraful „Decizii 12.12, 03:34”, punctul 2; din `Echipa/dirijor.py`: veghea (ce face la fiecare trecere), `recupereaza_jurnalul`, commitul făcut de dirijor și `FARA_AMPRENTA`; din `Echipa/mcp_cognito.py`, `intrari_jurnal`.

**De ce (Andrei, 12.12, 03:34).** `Jurnal.md` are peste 400 KB și se citește la fiecare sesiune. Hotărât: în jurnal rămân intrările din ultimele 7 zile; cele mai vechi se mută într-o arhivă lunară, `Echipa/Jurnal_arhiva/AAAA-LL.md`, fără să se șteargă nimic; o face dirijorul, nu un agent de mână. **Cerința lui: la trecerea duminică–luni nu se pierde nimic.**

**Ce construiești** (comanda `dirijor.py roteste-jurnalul`, chemată de veghe cel mult o dată pe zi):
1. O intrare = de la un titlu `## …` până la următorul. Capul fișierului și „Rezumatul discuțiilor închise” nu se mută niciodată.
2. Se mută după **data și ora din titlu**, nu după săptămâna din calendar: mai veche de 7 zile față de acum. Toate formele de titlu existente se citesc (`2026-12-12 14:46`, `12.12.2026 15:06`, cele fără oră). O intrare fără oră se socotește la sfârșitul zilei ei; una fără dată citibilă rămâne în jurnal.
3. **Ordinea scrierilor:** întâi se scrie arhiva (atomic) și se recitește pentru verificare, abia apoi se scoate din jurnal. Dacă se oprește la mijloc, o intrare poate fi în ambele, niciodată în niciunul. Arhiva lunii se alege după data intrării; intrările intră în ordine cronologică.
4. **Nimeni nu-și pierde intrarea.** Agenții scriu în jurnal direct, fără un lacăt pe care să-l respecte toți. De aceea: rotirea pornește doar când nu rulează nicio sarcină; chiar înainte de a scrie jurnalul nou verifică dacă fișierul e același ca la citire; dacă s-a schimbat, renunță fără nicio urmă și încearcă la trecerea următoare. Dacă dirijorul are deja un lacăt al jurnalului, îl ține și pe acela.
5. **Numărătoarea:** intrările din jurnal plus cele din arhive sunt, după rotire, tot atâtea câte erau înainte; altfel nu se publică nimic și apare un punct la „De decis”. O rotire repetată nu dublează nimic (o intrare deja în arhivă, cu același titlu și același text, nu se mai adaugă).
6. După o rotire reușită, dirijorul face commitul (`Jurnal.md` și `Jurnal_arhiva/`), dacă depozitul nu e în mijlocul altei operații; rotirea nu trimite nicio sarcină la „De decis” și nu blochează commitul alteia.
7. Unealta MCP `jurnal` rămâne pe jurnalul curent; primește doar un rând în plus care spune câte intrări sunt în arhivă și unde.

**Probele**, pe o copie (`--dosar` în `/tmp`): intrări de duminică 23:59 și de luni 00:00, de o parte și de alta a pragului de 7 zile; un agent care adaugă o intrare în timpul rotirii (rotirea renunță, intrarea rămâne); oprire între scrierea arhivei și scrierea jurnalului, apoi rotire din nou (nimic pierdut, nimic dublat); titluri în toate formele; numărătoarea care nu iese (nimic publicat). **Pe jurnalul adevărat nu rulezi rotirea**: prima rotire reală o pornește Octopus, după ce Andrei vede raportul. Testele vechi trec.

Nu atingi datele și nici protocoalele. Regula pentru capul jurnalului și pentru `AGENTS.md` (unde scrie „nu faci foldere de arhivă”) o descrii exact în raport; o aplică Octopus. Lucrezi după `_comun.md`.
