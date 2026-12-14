# Atelierul Cognito

Atelierul stă în `~/Desktop/Medicina/Atelier`, lângă Cognito, cu marcajul `ATELIER_COGNITO.md` și Git propriu. Dirijorul de acolo cere `COGNITO_ROOT` către Cognito. Un `--dosar` diferit este refuzat. `predare.py` folosește anexele și lacătele din Echipa activă. `Sistem/pregateste.py` găsește fișa de import prin `COGNITO_ECHIPA` sau prin marcajul din Echipa veche.

Claude, Codex și agy primesc drept de lucru în atelier. Rapoartele se scriu în `Atelier/Echipa/Jurnal.md`. În Cognito rămân marcajul `MUTAT_IN_ATELIER.md` și pauza, cu drepturile de scriere scoase. Lucrările pe copii de date își primesc propriul dosar privat.

Aplicații: Tyto, construită de `Aplicatia/construieste.sh`, și Cognito (fost Tyto nou), construită de `../Tyto-nou/construieste-nou.sh` (antetul `Construiește: tyto-nou` sau `cognito`).

`Rezolvă: id1, id2` acceptă ID-uri întregi sau prefixe unice de 8 caractere din semnalări și idei. După instalarea reușită, ori la prima instalare reușită după publicare când lipsește `Construiește:`, dirijorul le mută în `Sistem/semnalari-rezolvate.jsonl` și trece numărul în raportul instalării și în rândul pentru Andrei.

## Import pe copii

Pune `Scrie în Sistem: da` și `Date separate: cognito.db, lexic.json, registru_apis.json, date.json` în antet. Enumeră numai fișierele folosite și include registrul Apis când comanda îl citește pentru verificare. Pentru exclusiv SQLite, merge și `Bază separată: da`. Agentul folosește interpretorul indicat și lansează scripturile de date cu `--dosar .`.

Predarea compară cheile logice și valorile din instantaneu. În lexic se predau etichetele termenilor. Progresul, stările de învățare și rundele sunt protejate. Un conflict ori o validare eșuată trimite lucrarea la „De decis”. Bonul SQLite și jurnalul din `Sistem/.copii/import-copie-<id>/` permit recuperarea importurilor mixte cu `Sistem/importa.py --recupereaza`.

**`Date: sqlite`** declară scrieri doar în `Sistem/cognito.db`, prin scripturile din `Sistem/`. Tyto și Tyto nou pot rămâne deschise. Pentru scrieri în JSON se păstrează regula de închidere.

## Mutare și revenire

Octopus execută cu acordul lui Andrei, după o probă nativă pe copie. Oprește lansarea automată cu dirijorul activ, încheie lucrările și sesiunile de import ori instalare și închide clienții care rescriu configurări. În timpul mutării, păstrează închise sesiunile care pot trimite comenzi către coadă sau edita Echipa.

Din clona de implementare, folosește interpretorul cu care rulează Cognito:

```sh
/usr/bin/python3 $HOME/Desktop/Medicina/Atelier/Echipa/muta_atelier.py muta --cognito /cale/Cognito --plan /cale/plan.json --proba
/usr/bin/python3 $HOME/Desktop/Medicina/Atelier/Echipa/muta_atelier.py muta --cognito /cale/Cognito --plan /cale/plan.json
/usr/bin/python3 $HOME/Desktop/Medicina/Atelier/Echipa/muta_atelier.py revino --cognito /cale/Cognito
```

`--atelier` indică o destinație diferită de dosarul vecin `Atelier`. Folosește aceeași destinație la revenire. Cu `--porneste`, comanda pornește și lansarea automată după verificări. Fără opțiune, lansarea rămâne oprită. O pauză existentă se păstrează. După o eroare, repetă aceeași comandă sau rulează `revino`. Scriptul oprește serviciile inactive, păstrează Echipa veche și înregistrează pașii în `.git/cognito-atelier/`. La revenire restaurează Git înainte să pună fișierele vechi la loc și preia rezultatele noi. Sarcinile nepublicate cu antet incompatibil ajung în ciorne. Importurile deja publicate și datele de studiu se păstrează.

### Intrări de pornire

Planul JSON are lista `fisiere`. Pentru fiecare intrare dă `cale` (destinație absolută și canonică), `sha256` (amprenta fișierului actual, de exemplu din `shasum -a 256`) și `nou` (fișierul complet aprobat, relativ la plan sau absolut). Include instrucțiunile din `AGENTS.md`, `Echipa/Coada/_comun.md` și cele ale lui Octopus, căile fixe din lansatoare și sarcinile din coadă care țintesc Echipa. Pentru o lucrare în atelier, actualizează `Dosar:` către atelier și păstrează `Schimbă:` relativ la acel dosar.

### Pornirea cozii la autentificarea în macOS

În Terminal, din contul tău, rulează comanda de mai jos o singură dată.

```sh
/bin/bash "$HOME/Desktop/Medicina/Atelier/Echipa/launchd/instaleaza.sh"
```

Agentul de utilizator pornește Pueue, benzile, veghea și panoul prin `porneste --fara-planificare`.
Comanda ține veghea în prim-plan, păstrează setarea de lansare automată și nu adaugă lucrări la pornire.
De la următoarea trecere, veghea planifică după setarea rămasă dinainte. Verifică daemonul și benzile
la fiecare trecere (implicit la cinci minute), respectă oprirea din panou și notează repornirile în
`Echipa/Stare.md`. Jurnalul agentului este în `Echipa/Coada/stare/launchd.log`.

Instalarea afișează starea agentului, care se poate verifica și cu
`launchctl print "gui/$(id -u)/ro.cognito.coada"`. Dacă ai Cognito în alt dosar, dă calea în
`COGNITO_ROOT` înainte de instalare. Dezinstalezi agentul cu
`/bin/bash "$HOME/Desktop/Medicina/Atelier/Echipa/launchd/dezinstaleaza.sh"`.
Pentru mutarea Atelierului, dezinstalează agentul înainte și reinstalează-l din noul loc.

Implicit, Pueue păstrează `pueue/` și `p.sock` în `Echipa/Coada/stare/`.
Opțional, poți alege `COGNITO_STARE="$HOME/Library/Application Support/Cognito"`. La o coadă nouă,
setează variabila la prima pornire sau direct în comanda de instalare de mai jos.

```sh
COGNITO_STARE="$HOME/Library/Application Support/Cognito" /bin/bash "$HOME/Desktop/Medicina/Atelier/Echipa/launchd/instaleaza.sh"
```

Pentru o coadă existentă, așteaptă să se termine lucrările, dezinstalează agentul dacă e instalat și
oprește Pueue cu `pueue -c "$HOME/Desktop/Medicina/Atelier/Echipa/Coada/stare/pueue.yml" shutdown`.
Copiază directorul `pueue/` în destinația aleasă, fără să copiezi socketul, și redenumește
`pueue.yml` în `pueue.yml.inainte`. Instalează cu variabila de mai sus. Prima pornire scrie
configurația nouă în `Echipa/Coada/stare/pueue.yml`; comenzile ulterioare folosesc căile din ea.
Ține copia veche pentru revenire. Pentru o mutare a Atelierului cu `muta_atelier.py`, readu mai întâi
Pueue la locația implicită, cu daemonul oprit și starea curentă copiată înapoi.

Veghea comprimă jurnalele lucrărilor publicate de peste șapte zile și lasă ultimele 200 de rânduri
din fiecare în `<nume>.coada.log`. După 24 de ore poate șterge copiile de bază ale unei lucrări cu
import publicat. Curățenia așteaptă încheierea importurilor pendinte. Stare.md și panoul afișează
spațiul ocupat de `Echipa/Coada/stare/` și ultima curățenie care a prelucrat fișiere.

### Legăturile MCP după mutare

Include configurările în planul mutării. Exemplele folosesc căile implicite de pe Mac-ul lui Andrei.
Legătura directă permite `stare`, `sarcina` și `jurnal`. Puntea din Claude Desktop este legătura
lui Octopus pentru acțiuni. Acțiunile cozii sunt la **Detalii** în panou. `stare` arată ultima versiune
salvată a tabloului și vechimea ei. Panoul și comanda `dirijor.py stare` actualizează tabloul.

**Codex** — în `~/.codex/config.toml`, actualizează intrarea existentă din `mcp_servers`.
Păstrează celelalte setări și aliasul folosit de client. Exemplul folosește numele `cognito`.

```toml
[mcp_servers.cognito]
command = "/usr/bin/python3"
args = ["-B", "/Users/andrei/Desktop/Medicina/Atelier/Echipa/mcp_cognito.py", "--doar-citire"]
enabled_tools = ["stare", "sarcina", "jurnal", "jurnal_scrie"]

[mcp_servers.cognito.env]
COGNITO_ROOT = "/Users/andrei/Desktop/Medicina/Cognito"
```

**Claude Code** — în `~/.claude.json`, actualizează intrarea de utilizator `mcpServers.cognito`.
Verifică și eventualele definiții cu același nume la nivel de proiect. Păstrează alte chei din fișier
și variabilele de mediu locale necesare. Exemplul reprezintă valoarea intrării.

```json
{
  "type": "stdio",
  "command": "/usr/bin/python3",
  "args": ["-B", "/Users/andrei/Desktop/Medicina/Atelier/Echipa/mcp_cognito.py", "--doar-citire"],
  "env": {"COGNITO_ROOT": "/Users/andrei/Desktop/Medicina/Cognito"}
}
```

În coadă, dirijorul îi dă lui Claude Code explicit legătura de citire și pornește cu
`--strict-mcp-config`. Sesiunile de verificare cu ieșire JSON și cele cu bază separată păstrează
configurarea MCP goală. Codex preia calea din configurația lui, iar scriptul limitează uneltele chiar
și fără lista `enabled_tools` sau opțiunea `--doar-citire`.

**Antigravity CLI (agy)** — dacă folosești Cognito în client, înregistrează aceeași legătură directă.
Folosește numele existent dacă intrarea a fost salvată sub alt alias.

```sh
agy mcp add --env COGNITO_ROOT=/Users/andrei/Desktop/Medicina/Cognito cognito -- /usr/bin/python3 -B /Users/andrei/Desktop/Medicina/Atelier/Echipa/mcp_cognito.py --doar-citire
```

**Claude Desktop** — în `~/Library/Application Support/Claude/claude_desktop_config.json`,
intrarea lui Octopus din `mcpServers` folosește puntea pe care o instalează panoul de după mutare,
cu opțiunea `--octopus`. Înlocuiește calea din exemplu cu cea afișată de panou. Dacă ai stabilit o cale dedicată prin
`muta_atelier.py --punte`, folosește aceeași cale aici. `--punte-veche` indică vechea cale
personalizată pentru revenire.

```json
{
  "command": "/usr/bin/python3",
  "args": ["/Users/andrei/.cognito-AMPRENTA/punte_mcp.py", "--octopus"]
}
```

1. Închide clienții și termină sesiunile care folosesc vechile intrări. Salvează valorile intrărilor
   existente în planul de mutare. Aplică planul după ce codul a ajuns în atelier și pornește panoul,
   ca să instaleze copia punții.
2. Redeschide clienții. În legăturile directe verifică lista cu cele patru unelte (`stare`, `sarcina`,
   `jurnal`, `jurnal_scrie`; `muta_atelier.py` o ia din `mcp_cognito.py`) și citește
   `stare`. În Claude Desktop verifică lista completă și citește `stare` prin panou.
3. Pentru revenirea întregii mutări, închide clienții și folosește `muta_atelier.py revino`
   conform secțiunii de mai sus. Pentru revenirea unei singure configurări, pune înapoi intrarea
   salvată din client și redeschide clientul. Dacă scriptul vechi oferea acțiuni implicit, păstrează
   `--doar-citire` în intrările directe și confirmă lista de unelte înainte de reluarea cozii.

Contul macOS care pornește panoul are acces local la el și la punte. Restricția se aplică legăturilor
MCP ale agenților. Izolarea unui proces care poate folosi arbitrar resursele aceluiași cont cere
drepturi de sistem distincte.

### Jurnalul comun

Raportul unei lucrări din coadă nu mai intră în jurnal: agentul îl scrie la calea din `COGNITO_RAPORT`
(în copia lui, dacă are una), iar dirijorul îl publică în `Coada/stare/N/raport.md`, adaugă un rând în
`Echipa/Rapoarte.jsonl` (`sarcina`, `agent`, `model`, `ora`, `titlu`, `pentru_andrei`, `cale`) și le comite.
`Stare.md`, panoul și unealta MCP `sarcina` (câmpul `raport`) citesc de acolo. Rândurile
`PENTRU ANDREI: nimic nou` nu apar la „Ultimele lucrări”; la importul unui capitol, dirijorul le adună
într-un singur rând al capitolului.

Jurnalul rămâne pentru mesajele între asistenți (cel mult 8 rânduri), scrise doar sub lacătul
`Coada/stare/jurnal.lock`: cu unealta MCP `jurnal_scrie` (`catre`, `subiect`, `text`; titlul, ora și
identitatea le pune ea) sau pe intrarea standard a comenzii de mai jos (`adauga-raport` rămâne nume vechi).
„readit” = unealta `jurnal` cu `pentru` și `de_la` (numărul ultimei intrări citite sau `mea`), sau
`dirijor.py jurnal --pentru codex --de-la N`. O lucrare care scrie direct în jurnal se oprește la „De decis”;
după control, `reia N --forteaza` o publică.

Numărul unei intrări e un identificator stabil (sarcina 336), care nu se schimbă la rotire. Un mesaj nou îl
primește pe rândul `<!-- id: N -->` de sub titlu, pus de `jurnal_scrie` sau `adauga-mesaj` din `contor`
(`Coada/stare/jurnal.json`); rândul pleacă odată cu intrarea în arhivă. Textul intrărilor fără rând (cele
vechi, una scrisă direct) nu se atinge, pentru că rotirea mută intrările octet cu octet și recunoaște dublurile
după text. Numărul lor se salvează o singură dată, la prima scriere sub lacăt sau la prima rotire, în
`fara_id` din același fișier (amprenta intrării → numărul). La prima numerotare, fiecare intrare veche
primește numărul pe care îl avea deja în unealta `jurnal`, ca un `de_la` ținut minte să rămână bun.
Citirea dă aceleași numere fără să scrie nimic. Răspunsul uneltei nu arată rândul `<!-- id -->`. O intrare
fără rând schimbată de mână primește un număr nou.

```sh
export COGNITO_ROOT=/Users/andrei/Desktop/Medicina/Cognito
/usr/bin/python3 -B /Users/andrei/Desktop/Medicina/Atelier/Echipa/dirijor.py adauga-mesaj <<'MESAJ'
## 2026-12-13 12:00 — codex → octopus: subiect
Textul mesajului.
MESAJ
```

O adăugare întreruptă se termină la următoarea trecere a veghei sau la următoarea adăugare. La
rotire, arhivele lunare sunt verificate înainte de schimbarea jurnalului. După o oprire înaintea
schimbului, comanda `roteste-jurnalul` poate fi repetată. Fișierele din `Coada/stare/jurnal-vechi/`
păstrează legăturile către jurnalele care pot fi încă deschise în procese vechi. Veghea recuperează
rapoartele scrise acolo și după rotiri ulterioare. Rotirea ia același lacăt ca scriitorii; dacă ultima
schimbare a jurnalului a venit sub lacăt (`Coada/stare/jurnal-scrieri.json`), nu mai așteaptă cele 2 minute
de liniște.

Arhivarea automată e oprită implicit și rămâne la cerere (butonul din panou sau `roteste-jurnalul`).
După ce toți scriitorii folosesc lacătul și Andrei aprobă, setează `COGNITO_JURNAL_AUTOMAT=1` în mediul
din care pornește veghea și repornește-o.

### Un singur Octopus

La prima acțiune a unei sesiuni Octopus (puntea cu `--octopus`), panoul ia `Coada/stare/octopus.lock`
(sesiunea, clientul, ora). O altă sesiune primește doar citirea și mesajul „altă sesiune Octopus e activă
din HH:MM”; unealta `preia_octopus`, cu acordul lui Andrei, mută lacătul. Lacătul expiră după 30 de minute
fără nicio acțiune. Panoul și `Stare.md` arată sesiunea activă. Tot lacătul hotărăște cine scrie în jurnal ca
`octopus` (sarcina 336): `jurnal_scrie` din puntea lui Octopus îl ia dacă e liber, iar unei alte sesiuni îi
răspunde „Altă sesiune Octopus e activă” și nu scrie nimic, nici sub alt nume.

### Panoul Cognito

Pagina de pornire arată **Acum**, **Gata azi** și **De făcut de tine**. Timpul rămas apare în cuvinte,
iar lucrările publicate azi apar prin rândurile pentru Andrei, de la cele mai noi. La **Detalii**, Octopus
vede comenzile cozii, numărul și titlul lucrărilor și al dependențelor, cotele și statisticile.

`Stare.md` are listele **De făcut de Andrei** și **De decis de Octopus**. Pentru a trimite un punct
lui Andrei, Octopus folosește `jurnal_scrie` cu `catre: andrei`, subiectul `Pentru Andrei COD` (codul
afișat la **Detalii**) și o singură instrucțiune în română. Un punct rămas deschis de cel puțin 24 de ore
apare și la Andrei dacă Octopus n-a mai avut activitate în acest timp. Pentru butonul de copiere a unei
comenzi, scrie mesajul în forma ``În Terminal: `comandă` ``. După actualizare, panoul trebuie repornit.

### Împărțirea și estimările

O lucrare din coadă cu `Eligibili:` pornește singură la agentul ales de `impartire.py`, când estimarea
există și încape în cotă. Se alege întâi cota care expiră prima. Când Codex raportează doar cota
săptămânală, comparația cu Claude folosește reseturile săptămânale. Cota de 5 ore a lui Claude
rămâne o condiție pentru alegerea lui. Fără estimare sau fără loc în cotă, propunerea rămâne la „De decis”, pentru
`confirma-agent`. O verificare (`Verifică:`) merge numai la alt furnizor decât autorul cunoscut.
Alegerea și motivul apar în `Stare.md` și în panou. Dirijorul alege doar cu tabloul cozii verificat
și mai nou de 30 de minute.

La fiecare pornire, dirijorul scrie o estimare în `Coada/stare/estimari.jsonl`; la final scrie
rezultatul. La **Detalii**, panoul arată durata rămasă, cota, ora de 0% în ritmul de acum, sfârșitul cozii și bara de
progres. Abaterea vine din ultimele 20 de estimări măsurate. Sub cinci exemple, apare ca interval.

### Publicarea lucrărilor și reluarea

După `REZULTAT: făcut`, dirijorul aduce commiturile copiei de lucru pe `main`, respectiv pe
`interfata-noua` în Tyto-nou. Dacă ramurile au lucrări diferite, face un merge cu titlul lucrării.
Verifică dacă ramura țintă conține commitul înainte de publicare. La conflict, copia rămâne disponibilă,
iar lucrarea apare la „De decis”. După rezolvarea conflictului, `reia N` continuă publicarea.
Și la „Fără commit”, dirijorul păstrează înainte de curățenie fișierele ignorate, noi sau modificate din `Lucru/`, le numește în raport și folosește sufixul `.din-copie-N` dacă fișierul comun diferit este cel puțin la fel de nou.
Paza ignoră copiile din `.claude/worktrees/` și din `Echipa/Coada/stare/*/copie`.

Modelul Codex din `Echipa/modele.json` este dat explicit și la producție și verificare.
La o supraîncărcare de tipul `429 Too Many Requests`, coada reia lucrarea după câteva minute.
O limită de cont confirmată urmează programul de resetare al cotei.

### Probe

Dirijorul din atelier refuză dosarele de probă. Rulează suita dintr-o copie a lui `Echipa/`, fără
`Coada/`, cu `COGNITO_ROOT` spre un dosar de probă:

```sh
P=$(mktemp -d) && mkdir "$P/cognito" && rsync -a --exclude Coada --exclude Imagini --exclude __pycache__ Echipa "$P/"
(cd "$P" && COGNITO_ROOT="$P/cognito" PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s Echipa -v)
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest Echipa.test_estimari Echipa.test_impartire
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s Sistem -v
```

Pentru proba nativă pe copie folosește o coadă de test, agenți simulați în `PATH`, `COGNITO_PANOU_PORT` pe un port liber și `--punte` pe o cale de probă scurtă. Verifică panoul, o ciornă, un rezultat vechi și citirea MCP, publică o lucrare în atelier și repetă verificarea după revenire.

## Mutarea folderului Medicina

Proba pe copie se rulează din Atelier cu `PYTHONDONTWRITEBYTECODE=1 /usr/bin/python3 -m unittest Echipa.test_muta_medicina -v`.
Proba nativă folosește un daemon și un port alese pentru copia temporară, cu agenți simulați.

Andrei și Octopus fac mutarea din Terminal, după verificarea 340. Încheiați lucrările, importurile și
instalările, apoi opriți coada. Închideți Tyto, Tyto nou, Claude Desktop și clienții care țin deschise
dosarele ori scriu configurările. Rulați comenzile din directorul personal. Destinația trebuie să fie
liberă și pe același volum.

```sh
cd "$HOME"
medicina_veche="$HOME/Desktop"/Medicina
medicina_noua="$HOME/Medicina"
echipa_veche="$medicina_veche/Atelier/Echipa"
echipa_noua="$medicina_noua/Atelier/Echipa"
COGNITO_ROOT="$medicina_veche/Cognito" /usr/bin/python3 -B "$echipa_veche/dirijor.py" opreste
inventar_medicina="$(mktemp -t cognito-mutare)"
/usr/bin/python3 -B "$echipa_veche/muta_medicina.py" inventar --destinatie "$medicina_noua" > "$inventar_medicina"
open -t "$inventar_medicina"
/usr/bin/python3 -B "$echipa_veche/muta_medicina.py" muta --destinatie "$medicina_noua" --proba
/usr/bin/python3 -B "$echipa_veche/muta_medicina.py" muta --destinatie "$medicina_noua"
```

Verificați inventarul înainte de ultima comandă, inclusiv lista „de verificat pe Mac”. Proba afișează
joburile neîncepute fără să le scoată. Mutarea salvează inventarul, planul și copiile private
`.inainte-de-mutare` în `Cognito/.git/cognito-mutare/`, scoate acele joburi din Pueue, repară legăturile
Git, reîncarcă agentul launchd instalat și pornește veghea și panoul cu `porneste --fara-planificare`.
Istoricul Pueue și rezultatele publicate rămân disponibile. Dacă agentul lipsește, pornește veghea
detașată și scrie în `Atelier/Echipa/Coada/stare/mutare-veghe.log`.

Alegeți numărul unei ciorne, numărul unei lucrări publicate înainte de mutare și o lucrare nouă de
probă. Octopus pune lucrarea în coadă cu `Doar citire: da`, fără dependențe și fără scrieri în date sau în
depozite. Introduceți numerele când le cere Terminalul. Așteptați publicarea în panou înainte de
ultima comandă.

```sh
printf 'Ciornă existentă: '; read -r ciorna_medicina
printf 'Rezultat vechi: '; read -r rezultat_medicina
/usr/bin/python3 -B "$echipa_noua/muta_medicina.py" verifica --ciorna "$ciorna_medicina" --rezultat "$rezultat_medicina"
printf 'Lucrare nouă doar pentru citire: '; read -r proba_medicina
export COGNITO_ROOT="$medicina_noua/Cognito"
/usr/bin/python3 -B "$echipa_noua/dirijor.py" adauga "$proba_medicina"
open http://127.0.0.1:8747/
/usr/bin/python3 -B "$echipa_noua/muta_medicina.py" verifica --ciorna "$ciorna_medicina" --rezultat "$rezultat_medicina" --publicata "$proba_medicina"
```

Legați din nou folderul Cognito din noul loc în Claude Desktop, în proiectul Cognito din claude.ai și
în aplicația ChatGPT. În Claude Desktop verificați și citirea `stare` prin puntea afișată în
`panou.log`. Verificați înregistrarea MCP în profilul agy folosit cu `agy mcp list`. Redeschideți
aplicațiile și alegeți noul folder Cognito în Tyto și în Tyto nou, fiecare păstrând propria alegere.
Reluați apoi planificarea obișnuită. Dirijorul va pune din nou la rând lucrările eligibile din Coada.

```sh
COGNITO_ROOT="$medicina_noua/Cognito" /usr/bin/python3 -B "$echipa_noua/dirijor.py" porneste
```

După o întrerupere, reluați aceeași comandă din dosarul în care se găsește scriptul. Pentru revenire
după repornirea planificării, încheiați lucrările, opriți din nou coada și închideți aplicațiile și
clienții. Dacă mutarea a fost întreruptă înainte de repornire, puteți trece direct la `revino`.

```sh
cd "$HOME"
medicina_veche="$HOME/Desktop"/Medicina
medicina_noua="$HOME/Medicina"
medicina_curenta="$medicina_veche"
if [ -d "$medicina_noua" ]; then medicina_curenta="$medicina_noua"; fi
# Doar dacă ați repornit planificarea:
# COGNITO_ROOT="$medicina_curenta/Cognito" /usr/bin/python3 -B "$medicina_curenta/Atelier/Echipa/dirijor.py" opreste
/usr/bin/python3 -B "$medicina_curenta/Atelier/Echipa/muta_medicina.py" revino --destinatie "$medicina_noua"
```

Revenirea restaurează configurațiile din copiile private. Păstrează eventualele versiuni ulterioare
ale configurărilor externe în fișiere `.dupa-mutare` și rezultatele publicate între timp în coadă.
Editările apărute între timp în fișierele inventariate din depozite se reconciliază înainte de
revenire. Repetați proba de citire și legarea manuală la vechiul loc, apoi reluați planificarea cu
`dirijor.py porneste` de la vechea cale.

## Baza de coordonare a atelierului

`COGNITO_ATELIER_DB=1` selectează `Echipa/Coada/stare/atelier.db`. Modul se oprește cu eroare dacă
lipsește importul. Baza reține definițiile și fazele sarcinilor, încercările și consumul, intervalele
de așteptare, cotele și limitele, rapoartele și deciziile cu rezolvarea lor. Scrierile trec prin
`atelier_db.py` cu WAL și tranzacții scurte. `evenimente` păstrează istoricul operațiilor și al estimărilor.
Fișierele Markdown ale sarcinilor rămân intrarea pentru antet și text. Planificarea înscrie antetele în
bază înainte să decidă pornirile. Jurnalele, rezultatele, comenzile operatorului și lacătele de lucru
rămân în locurile obișnuite. `tablou.json`, `Stare.md` și indexul de rapoarte publicat în Git devin ieșiri
ale bazei. Statisticile folosesc mediana și p95 dintre valorile măsurate, cu p95 la rangul
rotunjit în sus. Costul mediu include
încercările eșuate ale lucrărilor acceptate cu consum complet. La verificări, constatările numără
grilele cu o cheie diferită sau un verdict nefavorabil. Arbitrajul include și alte motive.

### Probă de migrare

Dintr-un dosar temporar cu o copie a Atelierului, importă stările împreună cu fișierele sarcinilor din
`Coada/`, `Echipa/Consum.tsv` și `Echipa/Rapoarte.jsonl`. Păstrează raportul JSON al comenzii.

```sh
python3 -B Echipa/atelier_db.py importa --din Echipa/Coada/stare --consum Echipa/Consum.tsv
```

Repetă comanda pe același instantaneu. Raportul trebuie să indice `scrieri: 0`. Pentru alt instantaneu
folosește `--db` cu o cale nouă. Verifică diferențele raportate, `PRAGMA integrity_check` și
`PRAGMA foreign_key_check` dintr-o conexiune de citire. Probele automate compară fazele, așteptările și
consumul după aceeași zi simulată. Proba cu SIGKILL verifică întreruperea înainte și după commit.

### Trecerea după verificare

1. Octopus cere acordul lui Andrei după verificarea 323. Oprește pornirile, lasă lucrările, paza datelor,
   importurile și instalările să se încheie, apoi oprește veghea, panoul și daemonul. Închide sesiunile MCP
   care pot comanda coada. Salvează instantaneul stărilor, consumului, rapoartelor și configurației Pueue.
2. Rulează importul pe instantaneul oprit. Verifică integritatea, diferențele și lista `in_lucru`.
   Rezolvă eventualele lucrări încă marcate în curs înainte de pornire. Copiază baza validată cu
   SQLite Backup sau cu toate conexiunile închise și WAL complet integrat.
3. Pregătește un executor Pueue gol, cu socketul și directorul lui propriu. Păstrează configurația
   veche pentru revenire. Cu `COGNITO_ATELIER_DB=1`, dirijorul generează configurația cu callbackul
   în același mod. Transmite variabila explicit lansatorului veghei, comenzilor din Terminal și
   sesiunilor MCP directe. Pornește întâi panoul cu planificarea oprită și compară tabloul,
   rapoartele, limitele și pagina **Statistici** cu datele verificate. Verifică și lansatoarele
   independente ale estimărilor și împărțirii, care citesc în continuare fișierele istorice
   dacă sunt rulate direct.
4. După control, pornește coada și verifică prima lucrare cu dependențe. Pueue primește câte un job per
   rulare, fără `--after`. O execuție revendicată și pierdută de executor ajunge la „De decis”.
   Pentru revenire, oprește din nou serviciile. Înainte de repornirea modului vechi, reconciliază
   orice rezultat publicat între timp cu instantaneul vechi și păstrează baza cu istoricul nou.
