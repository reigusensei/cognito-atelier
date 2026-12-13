# Predarea între modele

Andrei formulează cererea o singură dată. Fișa păstrează cererea, traseul, anexele alese și răspunsul fiecărui model. Când un model predă rezultatul, destinatarul următor primește aceeași cerere și predările validate cronologic. Un blocaj păstrează responsabilul și pasul de deblocare.

## Pornirea de pe Mac

Din `Cognito/`, o singură comandă deschide și parcurge fișa până la Andrei sau până la primul blocaj.

```bash
COGNITO_ROOT=$HOME/Desktop/Medicina/Cognito python3 $HOME/Desktop/Medicina/Atelier/Echipa/predare.py deschide 'Verificarea fișei scurte' \
  --mesaj 'Identificați ce lipsește pentru ca predarea să poată fi verificată.' \
  --traseu codex,gemini,claude --fisier Echipa/Import/FISA.md --ruleaza
```

Traseul implicit este Codex → Gemini → Claude → Andrei. Pentru o solicitare care cere un singur model, dă de exemplu `--traseu claude`. Firul se termină la Andrei. `--fisier` se poate repeta pentru extrase text din proiect. Fișa păstrează conținutul anexelor de la pornire. Expeditorul alege pasajele pe care le trimite celor din traseu.

| Comandă după `COGNITO_ROOT=$HOME/Desktop/Medicina/Cognito python3 $HOME/Desktop/Medicina/Atelier/Echipa/predare.py` | Ce obții |
|---|---|
| `lista --pentru andrei` | Fișele ajunse la Andrei și blocajele |
| `lista --pentru claude` | Fișele aflate la Claude |
| `context ID` | Cererea, revizia, responsabilul, anexele și predările confirmate |
| `ruleaza ID` | Continuarea unei fișe în așteptare |
| `ruleaza ID --reia` | O nouă încercare la pasul blocat, cu păstrarea predărilor deja confirmate |
| `raspunde ID --mesaj 'Clarificarea ta' --ruleaza` | Continuă de la blocaj sau deschide o rundă nouă în aceeași fișă după ce răspunsul a ajuns la Andrei |

Transportul automat folosește sesiunile CLI locale Codex, Claude Code și Antigravity. Sesiunile sunt pornite dintr-un dosar temporar și primesc fișa ca text. Aceste sesiuni redactează predarea. Sarcinile care modifică fișiere sau date folosesc coada Cognito și propriile fișe. O sesiune de chat care are acces la proiect poate prelua același fir prin comenzile de mai jos. Un chat fără acces la folder nu poate citi direct fișa locală.

## Leagă o predare de o sarcină din coadă

Pentru o probă locală, lucrează într-o copie cu definiția sarcinii în `Echipa/Coada/` și cu materialul de probă în dosarul ei. Comanda pregătește fișa pentru preluare.

```bash
python3 -B Echipa/predare.py --dosar /tmp/cognito-proba deschide 'Verificarea rezultatului' \
  --sarcina 8 --fisier material.md --mesaj 'Verifică dovezile din material.' --traseu codex
```

`--sarcina` cere numărul din `Echipa/Coada/` și cel puțin o anexă de material. Include în anexe fișierele a căror schimbare cere o revizie nouă. Fișa păstrează numărul sarcinii, revizia materialului și amprenta definiției și a anexelor. Același material, cu aceeași cerere și același traseu, deschide aceeași fișă chiar dacă două comenzi vin simultan. După o schimbare, comanda deschide fișa reviziei următoare.

În `context ID`, `revizie` este contorul predărilor și merge la `preda --revizie`. Revizia materialului apare în `legatura.revizie_material` și în `Stare.md`. Când materialul sau definiția se schimbă, predările pentru fișa veche sunt respinse. Dacă răspunsul sosește în timpul schimbării, logul rămâne disponibil pentru diagnostic.

## Verificarea independentă 3/3

Exemplu pe o copie fictivă, cu materialul și sarcina din comanda anterioară.

```bash
python3 -B Echipa/predare.py --dosar /tmp/cognito-proba deschide 'Verificarea rezultatului' \
  --sarcina 8 --fisier material.md --mesaj 'Verifică afirmația din material.' \
  --verificare --autor codex

python3 -B Echipa/predare.py --dosar /tmp/cognito-proba verificator ID --pentru gemini

python3 -B Echipa/predare.py --dosar /tmp/cognito-proba verdict ID --de gemini \
  --revizie-material 1 --verdict acceptat --motiv 'Afirmația concordă cu anexa.' \
  --dovada material.md 'Fragmentul exact din anexă.'
```

- Codex, Gravity și Claude depun în orice ordine pe aceeași fișă. `verificator` dă pachetul fiecărui participant, fără verdictele celorlalți. Când există un autor declarat, contribuția lui e autocontrol. Fără autor declarat, toate cele trei contribuții sunt marcate drept verificări independente.
- Fiecare verdict cere un motiv și cel puțin un citat care există în anexă. Repetarea verdictului identic este idempotentă. Alt verdict al aceluiași participant pentru aceeași revizie este refuzat.
- La 1/3 sau 2/3 afișăm progresul și participanții rămași. După a treia contribuție, `context` arată toate verdictele. Trei acceptări înseamnă „gata pentru decizia lui Andrei”. O respingere trimite o revizie contestată la Andrei. Aplicarea rămâne separată.
- Revizia nouă pornește cu 0/3. Folosește `--revizie-material` din pachetul verificatorului. Identitatea vine din participantul declarat prin `--de`. Fișierele locale sunt accesibile sesiunilor cu acces la dosar. Pentru independență, fiecare sesiune primește doar pachetul ei din `verificator`.

## Predarea dintr-un chat cu acces la proiect

1. Citește `context ID`. Verifică dacă numele din `la` îți corespunde și reține valoarea `revizie`.
2. Consemnează ce ai verificat și pasul următor. Cu `--dovada CALE FRAGMENT` poți cita un pasaj exact dintr-o anexă a fișei. Comanda verifică destinatarul declarat, revizia și citatele. Interpretarea pasajului rămâne răspunderea modelului care predă.

```bash
COGNITO_ROOT=$HOME/Desktop/Medicina/Cognito python3 $HOME/Desktop/Medicina/Atelier/Echipa/predare.py preda ID --de codex --revizie 0 \
  --rezumat 'Am verificat câmpurile fișei și am găsit o referință lipsă.' \
  --urmatorul-pas 'Verifică referința înainte de acceptarea fișei.'
```

Folosește `--stare blocat` dacă lipsește o dovadă sau e necesară o decizie. Predarea confirmată avansează automat la următorul destinatar din traseu. Un rezultat gol sau nevalid rămâne la modelul care trebuia să răspundă. Jurnalul echipei este pentru decizii și observații la `tellhim`.

## Pauza de producție

Fișierul `Echipa/PAUZA` oprește lansarea sarcinilor de producție și a scriptului vechi de noapte. Poți continua să citești starea și să testezi predarea pe conținut fictiv, într-un dosar separat prin `--dosar`. În reluarea producției contează mai întâi o probă actuală a transportului cu modelele disponibile și apoi eliminarea marcajului de pauză.

Probele automate simulate se rulează cu `python3 -B Echipa/test_predare.py`. Din Terminalul Mac, `python3 -B Echipa/predare.py proba` încearcă traseul real pe o anexă fictivă și afișează dosarul probei. `proba --traseu claude` permite verificarea unui singur CLI. Rezultatul așteptat pentru traseul complet este `la_andrei`. Fișele și logurile de predare sunt în `Echipa/Predari/`, sub dosarul activ sau sub dosarul temporar al probei. Logurile sunt destinate diagnosticului. Pentru a înțelege firul este suficient `context ID`.
