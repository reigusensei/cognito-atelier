# Planul Cognito

**Regulile planului (Andrei, 11.12):** trei fire în paralel; în fiecare fir, pașii vin unul după altul; un fir are un singur agent odată; în date scrie un singur agent odată; fără date de calendar. **Ordinea o schimbă doar Andrei.** O idee nouă nu schimbă pasul în lucru: intră la firul ei sau la „După cele trei fire”. Orice schimbare de ordine se notează la „Schimbări de ordine”, cu motivul. **Aici stau doar planul, regulile și ce așteaptă Andrei; cronica („Starea la HH:MM”) merge în `Istoric.md`, nu aici.**

Starea agenților și a cozii: `Stare.md`. Sarcinile: `Coada/` (pornesc singure) și `Coada/ciorne/` (așteaptă). Analiza din 13.12 (cauze, vulnerabilități, cele trei runde): în proiectul claude.ai, „Analiza cozii și a comunicării – 2026-12-13”.

**Octopus, la pornire:** citește `Protocoale/Octopus_instructiuni.md`, apoi `Stare.md` și fișierul ăsta (nu `Istoric.md`, decât la nevoie). Lui Andrei îi scrie: unde suntem, ce s-a făcut, ce face el, ce se așteaptă de la el. **O singură sesiune Octopus acționează pe coadă** (regula „Pornirile”); o verificare programată a altei sesiuni doar citește și nu pornește, nu reia și nu închide nimic.

## Reguli pentru Octopus, strânse din opririle de până acum
- Fiecare capitol are profilul lui (`…-cN-profil`); antetul unei lucrări noi se verifică cu unealta `sarcina` înainte de pornire (automat, după Runda 1).
- O lucrare cu „Bază separată” sau „Date separate” cere doar date; fișierele (texte, cod, ciorne) merg într-o lucrare separată.
- Un lot Apis nu pornește cât o producție care poate adăuga un lot aceleiași materii n-a scris (până la renumerotarea de la import, sarcina 304).
- Când Andrei spune „întâi X”, în coadă intră doar X. Când e ocupat, Octopus se uită singur la coadă, la 15 minute, și deblochează ce ține de el.
- Orice punct care poate opri coada are o variantă implicită scrisă; în coadă stă mereu o lucrare independentă de lanțul în curs.
- Datele unui capitol intră doar sub modulele lui din harta materiei; Octopus adaugă ramura înainte de producție.

## Firul 1 · Sistemul AI — redeschis (Andrei, 13.12, 22:14) pentru cele trei runde
**Se închide când:** coada merge 48 de ore fără ca Octopus să deblocheze vreo oprire falsă; niciun agent nu stă cu cotă cât celălalt are un lanț de lucru; „readit” întoarce doar intrările noi; o singură sesiune Octopus poate acționa.

| Runda | Ce | Cine | Starea |
|---|---|---|---|
| 1 | Coada merge singură: limită de timp și lucrarea „înțepenită”; erorile trecătoare se reiau singure (doar fără scrieri); Codex produce, verificatorul de la alt furnizor; scrierile SQLite nu mai așteaptă Tyto (`Date: sqlite`); antetul verificat la pornire | 302 Codex, verificată de 303 Claude | făcut: 302 publicată (22:48), 303 „se poate aplica: da” (23:40); codul e în atelier, veghea pe el |
| 1b | Lotul Apis renumerotat singur la import | 304 Claude (`Sistem/`), verificată de 305 Codex | 304 publicată; 305: „nu” (eticheta „[lotul N]” din `adaos` și `sens` rămânea veche); remediul unic 325 (Claude) și reproba 326 (Codex) în coadă, după lanțurile Bănescu ale lui Claude |
| 2 | Comunicarea: rapoartele în `Coada/stare/N/raport.md` + `Rapoarte.jsonl`, jurnalul doar pentru mesaje; un singur punct de scriere și citire prin unealtă (titlu, oră, identitate canonică, lacăt; „readit” = doar intrările noi); „Pentru Andrei” doar când contează; un singur Octopus (`octopus.lock`) | 318 Claude, verificată de 319 Codex | 318 publicată (00:14, pe `main`; rapoartele merg deja în `raport.md`); 319: „nu” cu dovadă pentru două defecte (un mesaj nou după rotire e omis la `de_la`; `muta_atelier.py` respinge lista MCP nouă) și unul mărunt (scriere ca `octopus` fără lacăt); remediul unic 336 (Claude) și reproba 337 (Codex) în coadă |
| 2b | Planul redevine plan: cronica în `Istoric.md` | Octopus, de mână | făcut (13.12, 22:30) |
| 3a | `launchd` pentru coadă (pornire la login și după sleep), curățenia automată a `Coada/stare/` | 320 Codex, verificată de 321 Claude | 320 publicată (23:52), 321 „da” (00:29); curățenia merge. Pornirea prin launchd nu poate citi `~/Desktop` (TCC): așteaptă decizia lui Andrei (vezi „Ce așteaptă Andrei”). De adăugat la lotul de mărunte: `instaleaza.sh` verifică accesul la `dirijor.py` din contextul launchd înainte de bootstrap și refuză cu mesaj clar |
| 3b | O singură sursă de adevăr: `atelier.db` (SQLite WAL) în locul celor ~300 de JSON-uri; Pueue doar executor, fără dependențe în Pueue; statistici fidele în panou. Pregătită și probată pe copie; trecerea cu acordul lui Andrei, coada oprită | 322 Codex, verificată de 323 Claude; trecerea: Octopus | 322 în lucru (de la 00:24) |
| 3c | Dirijorul împărțit în module, fără schimbare de comportament | 324 Claude | ciornă; după trecerea pe bază, cu acordul lui Andrei |

Rămân în afara rundelor, pentru altă zi: lucrătorul `claude-api`, Promptfoo, MCP PubMed, claude-router; TokenEconomizer (de probat doar dacă cota strânge); Graphify (doar pentru lucrări mari de cod).

## Firul 2 · Aplicația
- **Impeccable (13.12, 17:36, propunerea lui Octopus; decide Andrei):** detectorul lui (62 de reguli fixe, fără model, deci fără tokeni) marchează semnele de design făcut de AI; GPT l-ar trece peste fiecare variantă a designului înainte s-o vadă Andrei. Fără `init`/`document` (ar scrie `PRODUCT.md`/`DESIGN.md`, dublură a `INTERFATA.md`). Nerulat încă: rularea pe prototipul lui Claude a fost oprită de modul automat.
- **Lista lui Andrei, comentată de Codex (jurnal, 13.12, 03:29), pentru după firul 1:** planșe cu puncte pe scanuri (SVG; OpenSeadragon + Annotorious la scanuri mari), pilot ECG local (ECGSYN, MIT-BIH; Pulse mai târziu), `d3-zoom` și MiniSearch pentru atlas și ⌘K, uPlot și Promptfoo în panou (firul 1, după mutare), IRT pentru dificultatea observată, Phoenix doar la nevoie. Octopus: de acord cu ordinea „planșa, apoi ECG”; FSRS nu, fiindcă Andrei a respins calendarul de repetiții (11.12); `multiagents` și `operator` doar ca idei, dirijorul rămâne.
**Se închide când:** Tyto nou e singura aplicație și Andrei face 20 de grile la rând fără nicio semnalare nouă despre citit.

| Pas | Ce | Cine | Starea |
|---|---|---|---|
| 1 | Explicațiile („de ce” și „capcana”) pe ecranul de verdict | Claude Code | făcut (sarcina 39); văzut de Andrei în aplicație pe 11.12, 20:21 |
| 2 | Lizibilitatea: modul focus, caseta de dicționar într-o coloană, două variante de Start, „Se încarcă…” la pornire, butonul „Discută grila” | Claude Code | făcut (sarcina 42), instalat în Tyto nou. Start: Andrei a văzut variantele pe 11.12; B e mai bună decât A, dar nu-i place nici ea. Rămâne deschis; nu se lucrează până nu se închide firul 1 |
| 3 | Proba lui Andrei: 20 de grile; cele 10 semnalări din `Sistem/semnalari.jsonl` le închide el | Andrei | după pașii 1–2 |
| 4 | Tyto nou ajunge la tot ce face Tyto vechi (revizia GPT, de marți); apoi Atlasul, Dicționarul, Biblioteca, Semnalările. Tyto vechi se retrage | Claude Code, GPT | după pasul 3 |
| 5 | Direcția vizuală: interfață de program, minimalistă, cu influență de planșă tehnică și atlas de constelații; pe hărți, două degete și ciupire | Claude Code, cu variante din care alege Andrei | după pasul 4 |

**22:28–23:45 (13.12) — Acasă, prima trecere a lui Octopus** (Andrei: „fă tot ce consideri”, pe lista de observații la pagina GPT). Fișier: `Tyto-nou/prototip/claude/cognito-acasa.html` (se construiește din `construieste_acasa.py` + `surse/date-acasa-gpt.json`, datele reale din proba GPT; inima din proba GPT, fără coaste: `surse/inima.webp`). Hotărârile lui Octopus, de confirmat de Andrei: fără carduri și umbre (hârtie unitară, linii de 1 px, colțuri 2 px); accent unic bordeaux `#7C2424` (buton, progres, capitolul ales); „Acces rapid” scos (dublura meniului; revine doar în modul focus); „Uzura agenților” în josul coloanei laterale, cu inițiale în cerc, nu logouri; materiile pe o coloană, fără plăci (gravurile nu rezistă la 28 px; plăcile rămân pentru pagina materiei); movul Histologiei doar ca marcaj de index; „Andrei” drept, nu cursiv; cifre aliniate, `40%` fără spațiu; cromozomul 1 ca SVG din benzile UCSC hg38 (aceleași date ca la GPT), hașură = testate, plin = confirmate, capitolul se alege cu clic; două variante în același fișier, comutator jos-dreapta sau tasta V: A coloană închisă îngustă, B coloană în ton de hârtie. Impeccable 4.13.11: rămâne doar „cream-palette” (fundalul de pergament e direcția aleasă de Andrei, deci se păstrează). Nu e în Git: commit-ul în `Tyto-nou` la următoarea sarcină de cod sau de Andrei (`git add prototip/claude`).

**23:45–00:15 (13–14.12) — Acasă, a doua trecere** (lista a doua a lui Andrei; același fișier). Cromozomul: orizontal, pe toată lățimea, ca planșă cu ton de hârtie puțin mai închis; contur cu telomere și strangulare la centromer, benzile G ca hașuri pe densitate (nu culori plate), umbră cilindrică fină; numele scurte ale capitolelor alternativ deasupra și dedesubt, cu tije; rigla de parcurs paralelă (bordeaux = testate, plin = confirmate), capitolul ales cu acoladă, nu cu chenar; detaliul capitolului sub planșă, cu titlul întreg. Hârtie cu granulație SVG (5,5%). Cormorant 500 peste tot, „Andrei” cursiv. Estimarea ca axă 0–100% cu intervalul hașurat și marcaj la 40%. Zilele cu litera zilei (Mi Jo Vi Sâ Du). Materiile în două grupuri, „În studiu” (cu micro-bară de progres) și „De început”; movul Histologiei scos de pe Acasă (rămâne pentru pagina materiei). Agenții: două rânduri de text în josul coloanei, fără cercuri. Impeccable: „cream-palette” și „italic-serif-display” (cursivul cerut de lista lui Andrei); amândouă alegeri asumate.

**00:00–00:40 (14.12) — Acasă, a treia trecere; direcția e hotărâtă.** Andrei, la lista a treia (produs modern, carduri albe, Inter, matrice de stăpânire în locul cromozomului): pielea rămâne (hârtie, serif, bordeaux), structura se schimbă; în plus, straturi reale de hârtie (fișe mai luminoase pe fundal mai cald, cu bordură și micro-relief) și cromozomul doar ca detaliu la Genetică, vedeta fiind harta de stăpânire pe capitole cu patru stări. Făcut, în același fișier: pagina pornește de la „Sesiunea de azi” (runda începută: 1 din 10 răspunse, 1 greșită; 5 cerințe fragile de reluat; estimarea 38%, interval 18–61%; ritmul); „Harta de stăpânire” cu file pe materii (doar Genetica are cerințe; celelalte au stare goală cu pasul următor), rânduri pe capitole cu bara proporțională cu numărul de cerințe și stările stăpânit (salvie) / în consolidare (chihlimbar) / fragil (bordeaux) / neînceput; panoul „Cel mai mare câștig acum” pe capitolul cu cele mai multe fragile, cu „Antrenează fragilele”, grilele și pagina din carte, și cromozomul mic cu regiunea capitolului; materiile active cu bara de stări și insigna „de reluat”, cele neîncepute compacte; ⌘K pe căutare; agenții în popover în josul coloanei. **Datele vin acum din registrul real**, prin `extrage_date.py` (doar citire pe `Sistem/cognito.db`; scrie `surse/date-acasa.json`): 251 de cerințe Pașcanu (nu 425, cât avea proba GPT: de lămurit cu GPT ce număra), 12 testate, 0 confirmate, 5 fragile (ultima încercare greșită), 16 încercări punctate. Definițiile stărilor sunt în pagină, la „Definiții și surse”. Impeccable: zero observații. Următorul pas: Grile, Bibliotecă, Statistici pe aceleași reguli, apoi integrarea în Tyto-nou.

**Idee nouă pentru firul 2 (Andrei, 12.12, 04:13; după paritate):** Tyto cu login pentru alți utilizatori. Condiția lui Andrei, „foarte important”: nu văd codul aplicației, iar conținutul e apărat de copiere. Pe server codul rămâne ascuns; conținutul afișat se poate doar descuraja (filigran pe utilizator, fără export, limite de ritm). De lămurit înainte: grilele vin din Pașcanu și Bănescu, cărți cu drepturi de autor; și un server care stă pornit.

## Firul 3 · Studiul și conținutul
**Se închide, pentru luna asta, când:** fiecare examen din semestru are în sistem bibliografia lui prioritară, în formatul potrivit materiei, iar Andrei studiază în aplicație fără tokeni.

| Pas | Ce | Cine | Starea |
|---|---|---|---|
| 1 | Corecturile `c11-g12` și `c11-g20` și importul celor 456 de explicații | coada | făcut: 456 de grile verificate, 0 nesigure |
| 1b | Bănescu 2015 (cartea de curs de Genetică), capitol cu capitol: termeni Apis → producție → verificare oarbă (alt furnizor) → explicații scrise, verificate, îndreptate și importate | coada: Claude și Codex, decalat (regula „Cota”) | c1–c4 în aplicație (39, 43, 39 și 32 de grile); corecturile de formulare c3 și c4 și reverificările lor (298–301) în coadă; c5 (306 termeni Claude; 307 producție Codex; 308 verificare Claude; 309–311 explicații: Codex scrie, Claude verifică și importă) și c6 (312–317, în oglindă) scrise; termenii c5 (306) publicați (00:24); producția c5 (307, Codex) așteaptă după baza de coordonare (322, prioritate de sistem); 308–317, 327–330 în coadă; restanțele capitolelor 3–4: 331 în lucru (Sonnet), 332–335 în coadă; cele 4 grile rămase nesigure (c3-g30, c3-g33, c4-g31, c4-g32) arbitrate de Octopus (00:45: cheile confirmate de Codex, formulările deja îndreptate) intră în bancă prin 338; explicațiile lor intră la următorul lanț de restanțe (`registru.py explicatii lipsa`). Harta: ramurile 22 și 23 |
| 2 | Andrei organizează `Biblioteca/` și spune care examen e primul. Până atunci, nimic în afară de Pașcanu nu intră în producție | Andrei | oricând |
| 3 | Corvus pe Genetică: modulul 34 de reluat, apoi 36–50 și ramurile noi 10–18 (modulele 51–78, din Pașcanu V–XIII, adăugate de Octopus pe 12.12). Nu așteaptă firul 1: ultima sesiune salvată e din 4.12, iar din 456 de grile verificate Andrei a răspuns la 19 (12.12). La reluare, Corvus va găsi în `harta.py stare` nepotriviri venite din producția cozii (modulele 26, 28b, 33b, 35 cu casetă și în bancă; 34, 39, 41–50 în bancă fără PROGRES): sunt datele produse în coadă, nu module predate; le confirmă cu Andrei și merge mai departe | Andrei, cu GPT sau cu Claude (de decis) | oricând |
| 4 | Fabrica pe alte formate, măsurată: un LP cu imagini și o prezentare. Aici se probează Docling, Marker și OCRmyPDF | Gemini produce, alt furnizor verifică | după pasul 2 |
| 5 | Materiile, în ordinea examenelor, fiecare în formatul ei (grile, liste, planșe, stații) | coada | după pasul 4 |
| 6 | Sondaj de alt furnizor pe 20 de explicații | Gemini | făcut (sarcina 51): 20 din 20 sunt corecte față de carte; doar 5 din 20 explică mecanismul și termenul de care depinde răspunsul. Refacerea explicațiilor după acest standard: amânată de Andrei până se închide firul 1 |

## După cele trei fire
Nu pornesc înainte. Ordinea e o propunere: o planșă interactivă și o stație OSPE, ca pilot; rangurile B–A și cazurile clinice; statisticile și harta de acoperire cu punct de control pe examen; literatura de referință (Robbins, Fausto); treapta în care Andrei scrie sensul rădăcinii; încrederea în răspuns („sigur / ghicesc”); măsurarea progresului în timp; Tyto pe tabletă; ediția nouă pentru testeri; Ghidul la zi.

## Cine ce face
| Agent | Rol | Acum |
|---|---|---|
| Octopus (acest chat) | planul, fișierele de sarcină, arbitrajul pe scan, protocoalele, pornirile | firul 1, rundele 1–3; Bănescu c5–c6 după 302 |
| Claude (coadă) | verificări de sistem, lot Apis c5, verificarea oarbă c5, explicațiile c6, importurile, Runda 2 | 297 → 300 → 298 → 303 → 304 → 306 |
| GPT/Codex (coadă) | Runda 1, producția c5, explicațiile c5, verificările c6, launchd, baza de coordonare | 302, apoi 305, 307 |
| GPT (chat cu Andrei) | designul aplicației Cognito, Corvus | firul 2 |
| Gemini (agy) | a treia părere la dezacorduri (13%) | liber |
| Modelul local | extragerea Apis, amânată pentru PC | liber |

## Ce așteaptă Andrei
- **Pornirea automată (launchd, 320) s-a lovit de zidul Desktopului** (14.12, 00:53): agentul s-a instalat, dar `launchd` nu are voie să citească `~/Desktop` („Operation not permitted” la `dirijor.py`), iar `KeepAlive` îl repornea la 10 s; Andrei rulează `dezinstaleaza.sh`. Căile, ale lui Andrei: (a) Acces complet la disc pentru `/Library/Developer/CommandLineTools/usr/bin/python3` (Setări → Confidențialitate și securitate), apoi `instaleaza.sh` din nou; (b) mutarea folderului `Medicina` din `Desktop` (costul e în `Istoric.md`, „Mutarea folderului Medicina”). Până atunci coada se pornește din Terminal sau din panou, ca până acum.
- **Repornirea panoului și a lui Claude Desktop, când îi vine bine** (sarcina 318): puntea nouă cu `octopus.lock` se încarcă abia după repornire.
- **Acasă (Octopus, 14.12, a treia trecere):** deschide `Tyto-nou/prototip/claude/cognito-acasa.html` (reîncarcă), A sau B (tasta V), și spune dacă direcția e cea bună; dacă da, următoarele ecrane se fac pe aceleași reguli, fără să mai discutăm pielea.
- **12.12, 18:46 (Andrei): viteza.** Hotărât la 18:54: vezi „Ordinea de acum”. „Stăm de două zile pe sistem, nu știu dacă e ce vreau; ritmul ăsta nu se poate ține o lună.” Cere lucru în paralel cu sarcini împărțite, păstrând siguranța și veridicitatea. Lipsesc din plan și le-a cerut: sistemul AI (atelierul: dirijor, coadă, panou, MCP) separat de Cognito; date separate pe lucrare. Propunerea inițială a lui Octopus: firul 1 se închide acum și codul de coordonare îngheață; atelierul se mută în folder cu Git propriu; fiecare lucrare pe copia ei, un singur import scurt; un agent pe fir, trei fire deodată; o pagină „ce ai cerut / ce există / ce lipsește” plus o sesiune reală de studiu.
- Când pagina de stare cere „Închide Tyto și Tyto nou”: le închide, iar instalarea pornește singură (proba din sarcina 46b).
- Unde face Corvus: cu GPT (de marți) sau cu Claude.
- Care examen e primul.
- Două grile care urmează cartea, deși literatura spune altceva: `c10-g8` varianta B și `c12-g3`.
- GPT Pro: se cumpără când apare una dintre condițiile de mai jos.
- Panoul cu cheie (sarcina 118, punctul 1): contează doar dacă Mac-ul are și alt cont. Propunerea lui Octopus: nu, cât Mac-ul are un singur cont.
- Din inventarul lui Tyto nou (114), pentru mai târziu: pagina sursei și la Lexic (B1); ce pornește „Toată bibliografia”; ce sunt „vecinii de sens” (B8) și „de importat” (B9).
- **Gemini liber (13%):** rămâne liber deocamdată (Andrei, 13.12, 22:31).

## Mărunte de sistem, pentru următoarea sarcină de cod
- Defect în afișarea așteptării (159), văzut pe 12.12, 18:20: o lucrare care scrie în date și așteaptă doar pentru că agentul ei e ocupat apare cu motivul „Tyto deschis (scrie în date)” (`noteaza_asteptarile_planului`: prima ramură nu deosebește lucrările ținute de Tyto de cele ținute de agentul ocupat, pentru că `oprite` le cuprinde pe amândouă). Tyto nu era deschis și la „De decis” nu exista niciun punct „Închide Tyto”. Octopus i-a cerut greșit lui Andrei să închidă Tyto. De reparat: motivul „Tyto deschis” doar când `tyto_deschis()` a spus-o; altfel „agentul X lucrează la Y”.
- Văzut pe 12.12, 18:14–18:19, trei opriri false la „De decis”, toate reluate de Octopus fără apel nou la agent: (1) commitul unei lucrări Codex e refuzat când altă lucrare (Claude, prin fast-forward) schimbă între timp fișiere pe `main` (158 și 165, din cauza lui 159): paza ar trebui să nu pună în seama lucrării fișierele schimbate de un commit al altcuiva; (2) un proces de dirijor pornit pe codul vechi pică la `Consum.tsv` când codul nou i-a schimbat antetul (159); (3) „unele fișiere erau deja modificate” pentru `Jurnal.md`, când rapoartele altor lucrări Codex stau necomise (166).
- Văzut pe 12.12, 14:30: o sarcină oprită la reluare („Rularea a fost întreruptă”, 102) își ține locul din banda agentului cât așteaptă banda de date pentru paza datelor; dacă banda de date e ținută de o lucrare lungă (147, Codex), agentul (Claude) stă degeaba, iar `reia --forteaza` răspunde „rulează acum”. De reparat: paza nu ține locul agentului, sau sarcina iese și paza se face separat. Tot aici: lucrările Codex și Gemini intră în banda de date (scrierile lor nu se pot îngrădi), deci o lucrare lungă de cod a lui Codex oprește verificările și importurile.
- Aplicația leagă termenul de prima parte găsită; scripturile, după sarcina 117, de partea din materia lui („nondisjuncție” → `p:dis-` din Genetică medicală). De aliniat în aplicație (firul 2).
- Cele două probe ale punții sărite în sandbox (`test_cap_la_cap`, socketul străin): o rulare pe Mac, `COGNITO_ROOT=$HOME/Desktop/Medicina/Cognito python3 $HOME/Desktop/Medicina/Atelier/Echipa/test_punte_mcp.py`.
- `.git/logs/HEAD` are o a doua legătură fizică în afara `Medicina` (văzută de 116–118; de aceea worktree-ul e refuzat). De aflat unde.
- `importa.scrie_atomic` și `apis.scrie_atomic`: două copii ale aceluiași mecanism; aplicația scrie `lexic.json` fără `fsync`.
- Proba `test_ciorna_capitolului_xiii_se_citeste`, legată de coada reală: intră în sarcina 62.
- După instalare, dirijorul verifică dacă aplicația pornește.
- Văzute în lucrările 177–180 (12.12, seara), nereparate: Tyto și Tyto nou dau `TypeError` pe SQLite 3.55 la grilele cu o revizie veche, dacă variantele au fost salvate ca text (cod de aplicație; Claude Code); Python-ul de sistem poate lăsa `.tmp-shm` lângă copia bazei; `test_neclar.cjs` din Tyto pică intermitent; pe Python 3.9 pică testul jurnalului (`Path.write_text(newline=...)`).
- Din verificarea lui 160 (173, Codex, 18:48), verdict „nu”: (1) un proces adoptat de sistem rămâne viu după „oprește doar lucrarea asta” (`la_semnal` caută doar descendenții existenți) — singurul care poate atinge datele după oprire, de reparat primul; (2) rotirea jurnalului poate pierde scrieri târzii (arhivarea rămâne oprită); (3) `stare` scrie pe disc și filtrul „doar citire” al lui Codex lipsește la unele forme de TOML, iar `~/.codex/config.toml` și `~/.claude.json` pornesc serverul MCP cu acces întreg.
- Văzut pe 12.12, 18:27, în Codex (captura lui Andrei): „exceeded retry limit, last status: 429 Too Many Requests”, cu cota Codex la 63% (5 h) și 79% (săpt.): supraîncărcare la OpenAI, nu limita contului. Expresia `LIMITA` din `dirijor.py` nu o prinde („status: 429” are două puncte), deci într-o lucrare din coadă ar ieși eroare obișnuită, fără reluare. De reparat: „Too Many Requests”/„retry limit” recunoscute ca supraîncărcare trecătoare (reluare după câteva minute, fără „De decis” și fără așteptarea resetului), separat de limita contului.

## Protocoale, la zi
- 14.12, 00:40: după Runda 2 (318): capul `Echipa/Jurnal.md` (titlul îl pune unealta; fără `cat >>`), `AGENTS.md`, `Sistem_echipa.md` („Echipa”) și `Octopus_instructiuni.md` („Echipa”): „readit” = unealta `jurnal` cu `pentru`/`de_la`, scrierea doar prin `jurnal_scrie`, rapoartele în `raport.md`; Changelog la zi. Instrucțiunile proiectului din claude.ai trimit la fișier, nu se recopiază.
- 13.12, 23:59 (Andrei: „da, normal”): `Echipa/Import/EXPLICATII.md`, „Drumul unui capitol”: pasul 3 devine îndreptarea; pasul 4 nou, reverificarea celor îndreptate (alt furnizor, doar întrebările 1 și 5); pasul 5, importul (doar ce a trecut; scrie doar în `cognito.db`, `Date: sqlite`). Aplicat la capitolele 5–6 (311 → 327 → 328; 317 → 329 → 330) și la restanțele capitolelor 3–4 (331–335). Modelul care scrie se hotărăște după comparația Codex (c5) / Sonnet (c6).
- 12.12, 17:31: `Sistem_echipa.md`, punctul „Pornirile” (Andrei: „acordurile și pornirile ar trebui să rămână doar la tine”): doar Octopus cere acordul, scrie lucrările în coadă și le pornește, anunțând înainte; ceilalți asistenți propun în jurnal. GPT află la următorul „tellhim” sau la următoarea pornire a unei sesiuni (citește `Sistem_echipa.md`).
- 12.12, 14:43: `Sistem_echipa.md`, punctul „Cota” (Andrei: Claude are x5, GPT e Plus; munca lungă la Claude, Codex pentru verificări, revizia codului și a treia părere). Urmare: reparația cozii (147) rămâne la Codex doar pentru că e pe jumătate făcută; verificarea ei și lucrările de cod următoare merg la Claude Code.
- 12.12, 14:38: `Sistem_echipa.md`, punctul „Agentul liber” (regula lui Andrei: agent liber cu multă cotă → Andrei e întrebat; cel puțin decembrie 2026); Ghidul (.md) și Changelogul la zi. Pragul anunțului (Andrei, 12.12, 16:06): peste 15% pe 5 ore și peste 10% pe săptămână, în `Echipa/modele.json`; anunțul îl face dirijorul din sarcina 153.
- 12.12, 03:30: Nucleu v1.32, Tyto v1.35, `Salvare_harta.md`, `Sistem_echipa.md`, `Octopus_instructiuni.md` și Ghidul (.md), după analiza Octopus (vezi „Decizii 12.12, 03:14”). Instrucțiunile și descrierea proiectului din claude.ai: înlocuite de Andrei cu fișierul (12.12). `Aplicatia/` nu mai are schimbări necomise.
- 12.12: Nucleu v1.31, Corvus v3.14, Apis v1.35, Tyto v1.34: cele cinci reparații din proba uscată (Gemini, sarcina 63), cu acordul lui Andrei.
- Git din shellul Octopus: după fiecare repornire a lui Claude Desktop se cere din nou dreptul de ștergere, înaintea primului commit; altfel rămân fișiere `.lock` în `.git`.
- Regulă pentru sarcinile scrise de Octopus: o sarcină care schimbă un script din `Sistem/` are în antet `Scrie în Sistem: da`; fără el, agentul nu-și poate aduce munca pe `main` (sarcina 56, 11.12).
- 11.12: Nucleu v1.29 (§3: punctul „Coada”, rolurile de acum, al doilea cititor), cu acordul lui Andrei.
- 11.12, seara: Nucleu v1.30, Corvus v3.13, Apis v1.34, Tyto v1.33 și fișierele citite la nevoie (`Salvare_harta.md`, `Audit.md`, `Corvus_harta_materiei.md`, `Corvus_final.md`, `Faze.md`, `Sistem_echipa.md`), cu acordul lui Andrei pentru cele cinci clarificări. De urmărit la prima sesiune Corvus: citește `Salvare_harta.md` înainte de bloc și `Corvus_harta_materiei.md` la un material nou.
- Trimiterile din `Tyto-nou/AGENTS.md`, `Aplicatia/AGENTS.md` și `Aplicatia/REGISTRU.md` duc acum la `Protocoale/Sistem_echipa.md`. `Aplicatia/AGENTS.md` avea deja schimbări necomise ale altcuiva: rândul e schimbat, commitul nu e făcut.
- Ghidul `.md` e la zi; PDF-ul Ghidului rămâne cel din 10.12 până la refacerea Ghidului („După cele trei fire”).

## Schimbări de ordine
- 13.12, 22:14: firul 1 redeschis pentru cele trei runde din analiza cozii și a comunicării („fă-le pe toate în ordinea propusă de tine”); Bănescu merge în paralel, cu Codex producător din capitolul 5 (Andrei).
- 13.12, 22:30: planul reorganizat de Octopus: cronica mutată în `Istoric.md`, aici rămân firele, pașii, regulile și ce așteaptă Andrei (C3 din Runda 2).
- 13.12, 16:02: designul aplicației trece la GPT; Claude, pe conținut: Bănescu (Apis, grile) — firul 3 se deschide pentru această carte (Andrei).
- 13.12, 22:23: designul aplicației se întoarce la Claude (Octopus), la cererea lui Andrei („nu prea îmi place GPT la design”). GPT rămâne pe Corvus și pe verificările din coadă. Probele GPT din `Tyto-nou/prototip/gpt/` rămân în Git; dacă pornim de la ele sau de la modelul lui Andrei, hotărăște el. GPT află la „tellhim”.
- 13.12, 13:54: firul 1 închis; urmează firul 2 (Andrei).
- 12.12, 19:00: corectură. Firul 1 NU s-a închis; regula de la 11.12, 22:44 rămâne și se întărește (vezi REGULA de sus). Octopus închisese greșit firul și propusese o sesiune de studiu și continuarea confruntării explicațiilor. (Andrei)
- 12.12, 18:54: bucla de reparații mici a codului de coordonare se oprește; urmează „Ordinea de acum” (pașii 3–5). Înghețarea privește doar codul de coordonare, nu dezvoltarea lui Cognito (respinsă pe 10.12) (Andrei, la propunerea Octopus și Codex).
- 12.12, 13:35: comunicarea dintre asistenți (sarcina 148) trece prima în firul 1, înaintea reparației cozii (147) (Andrei).
- 12.12, 03:14: „repară tot ce ai găsit” (Andrei): sarcinile 127–133 intră în coadă; firul 3, pasul 3 (Corvus) nu mai așteaptă închiderea firului 1.
- 11.12: sistemul AI trece primul, înaintea aplicației și a conținutului (Andrei).
- 11.12, seara: în firul 1 intră afișarea, controlul și uneltele din comunitate, cerute de Andrei.
- 11.12, 20:12: în firul 1 intră tot ce ține de AI, inclusiv legăturile externe (MCP), skill-ul comun și Promptfoo (Andrei, peste a doua părere a lui Gemini). MCP iese de la „În afara lunii”. Proiectele din afara Cognito nu intră în acest plan (Andrei).
- 11.12, 22:44: rămânem la sistemul AI (Andrei). Până se închide firul 1, nicio sarcină a aplicației nu intră în coadă, nici dacă un agent stă liber. Lizibilitatea din Tyto nou (sarcina 42) a rulat pentru că Octopus a pus-o în coadă pe banda liberă a lui Claude Code, cu acordul de la 20:40; a întârziat MCP Cognito cu circa 25 de minute.

## Deciziile din 11.12
Vin din cele patru registre GPT și Gemini și din opinia Octopus. Registrele sunt în Git, în commitul `56ba370`.

- **O singură aplicație.** Tyto nou devine cea principală după paritate și proba lui Andrei. Nu se rescrie în alt cadru.
- **Semnalările deschise** din `Sistem/semnalari.jsonl` (10 pe 11.12) trec înaintea oricărei funcții noi în aplicație. Proba: 20 de grile făcute de Andrei.
- **Verificarea grilelor:** un producător, un verificator orb de la alt furnizor și scriptul. Cheile coincid și nu există semnale de format sau de pagină: verificat automat. Altfel: al treilea model sau Andrei. Trei verificări doar la protocol și la schemă. Regula e în Nucleu §3 (v1.27).
- **Un apel pe pachet** la producție și la verificare, în locul unei sesiuni cu zeci de comenzi.
- **Studiul merge offline, fără tokeni.** Fiecare materie în formatul ei (grile, planșe, stații, liste).
- **Modelul local** doar pentru prefiltre verificabile. Fără LoRA acum.
- **Git local în `Cognito/`.** Versiunile vechi se șterg; fără foldere de arhivă.
- **În afara lunii:** Tauri/Vite, FSRS, sqlite-vec, Whisper, Tailscale, estimarea notei, Atlasul animat, proba reală 3/3, mutarea folderelor.
- **GPT Pro** se cumpără când o sarcină are nevoie de Codex și cota o oprește.

## Rezervă, neordonată (nu se lucrează până nu urcă într-un fir)
- **La finalul proiectului (Andrei, 12.12, 20:23–20:24: „probabil peste un an”):** un ghid-carte al ambelor sisteme (studiul și sistemul AI), cu toate mecanismele software, și un ghid cu ce trebuie să învețe Andrei din informatică ca să înțeleagă sistemul.
- Sistem: datele din JSON mutate în SQLite; extinderea setului Apis local; PC-ul cu RTX 3080 pentru un model local mai mare. (Skill-ul comun, MCP Cognito, Promptfoo și MCP PubMed sunt în firul 1, pasul 4.)
- Textul cărților: româna pentru Tesseract și OCRmyPDF, Docling și Marker, proba pe tabele; paginile PDF duble din Pașcanu, pentru „Vezi pagina”.
- Ghidul: secțiunea de instalare, regulile „tellhim” și „readit”, PDF-ul de regenerat.
- Apis și protocoale: „vecini de sens” (zigo-, junct-, apt-); o cerință are un singur termen Apis; modulele FUNDAMENTAL (★) nefolosite.
- În afara lunii: Tauri/Vite, FSRS, sqlite-vec, Whisper, Tailscale, estimarea notei, Atlasul animat.
- Sondajul grilelor (442 de grile): cuvinte absolute în 89 de variante greșite față de 20 corecte; la 38 de grile variantele corecte sunt de peste 1,5 ori mai lungi. Linterul le prinde de acum la import.

**Atenție:** cu modul automat pornit, orice fișier `.md` pus direct în `Echipa/Coada/` pornește singur. Ciornele stau în `Coada/ciorne/`.

**Atenție:** cu modul automat pornit, orice fișier `.md` pus direct în `Echipa/Coada/` pornește singur. Ciornele stau în `Coada/ciorne/`.
