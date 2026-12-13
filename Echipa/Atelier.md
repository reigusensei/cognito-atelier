# Atelierul Cognito

Atelierul stă în `~/Desktop/Medicina/Atelier`, lângă Cognito, cu marcajul `ATELIER_COGNITO.md` și Git propriu. Dirijorul de acolo cere `COGNITO_ROOT` către Cognito. Un `--dosar` diferit este refuzat. `predare.py` folosește anexele și lacătele din Echipa activă. `Sistem/pregateste.py` găsește fișa de import prin `COGNITO_ECHIPA` sau prin marcajul din Echipa veche.

Claude, Codex și agy primesc drept de lucru în atelier. Rapoartele se scriu în `Atelier/Echipa/Jurnal.md`. În Cognito rămân marcajul `MUTAT_IN_ATELIER.md` și pauza, cu drepturile de scriere scoase. Lucrările pe copii de date își primesc propriul dosar privat.

## Import pe copii

Pune `Scrie în Sistem: da` și `Date separate: cognito.db, lexic.json, registru_apis.json, date.json` în antet. Enumeră numai fișierele folosite și include registrul Apis când comanda îl citește pentru verificare. Pentru exclusiv SQLite, merge și `Bază separată: da`. Agentul folosește interpretorul indicat și lansează scripturile de date cu `--dosar .`.

Predarea compară cheile logice și valorile din instantaneu. În lexic se predau etichetele termenilor. Progresul, stările de învățare și rundele sunt protejate. Un conflict ori o validare eșuată trimite lucrarea la „De decis”. Bonul SQLite și jurnalul din `Sistem/.copii/import-copie-<id>/` permit recuperarea importurilor mixte cu `Sistem/importa.py --recupereaza`.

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

În același plan include configurările MCP folosite. Stdio rulează `Atelier/Echipa/mcp_cognito.py` cu `COGNITO_ROOT` și cu `--doar-citire` pentru Codex. Claude Desktop folosește copia instalată a `punte_mcp.py`, în directorul `~/.cognito-<amprenta căii>/`. Dacă folosești o cale dedicată, dă `--punte` la mutare și aceeași cale în configurarea clientului. `--punte-veche` păstrează calea personalizată folosită de vechiul lansator. Numai pentru o copie izolată fără clienți și ajustări, planul poate fi `{"fisiere":[]}`.

### Probe

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s Echipa -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s Sistem -v
```

Pentru proba nativă pe copie folosește o coadă de test, agenți simulați în `PATH`, `COGNITO_PANOU_PORT` pe un port liber și `--punte` pe o cale de probă scurtă. Verifică panoul, o ciornă, un rezultat vechi și citirea MCP, publică o lucrare în atelier și repetă verificarea după revenire.
