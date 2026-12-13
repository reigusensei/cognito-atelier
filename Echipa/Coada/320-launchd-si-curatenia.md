Lucrător: codex
Efort: medium
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Atelier
Depinde de: 303
Schimbă: Echipa/dirijor.py, Echipa/test_dirijor.py, Echipa/launchd/, Echipa/Atelier.md

# Sarcina 320: Runda 3, partea mică — pornirea cozii la login și după sleep (launchd) și curățenia automată a stărilor

Lucrezi după `_comun.md`, în atelier, în copia ta; probele pe copii. Nu instalezi nimic pe Mac: pregătești fișierele și comanda de instalare, pe care o rulează Andrei o singură dată.

**De ce.** Dacă Mac-ul adoarme sau se repornește, `pueued` și veghea nu pornesc singure și coada stă până le pornește cineva din Terminal. `Coada/stare/` crește cu ~80 MB pe zi (334 MB în patru zile): loguri de 7–19 MB pe lucrare și baze copiate de 5 MB rămase după publicare.

## S3. launchd
1. `Echipa/launchd/ro.cognito.coada.plist` (LaunchAgent al utilizatorului, `RunAtLoad`, `KeepAlive` cu `SuccessfulExit: false`), care rulează `dirijor.py porneste --fara-planificare` prin `/usr/bin/python3`, cu `COGNITO_ROOT` și jurnalul în `Coada/stare/launchd.log`; `porneste --fara-planificare` (opțiune nouă) pornește daemonul, benzile, veghea și panoul fără să pună sarcini noi și fără să schimbe modul automat. Un script `Echipa/launchd/instaleaza.sh` (copiază plistul în `~/Library/LaunchAgents/`, `launchctl bootstrap gui/$UID`) și `dezinstaleaza.sh`; proba lor pe o copie cu un plist de test (`launchctl print` după instalare, în raport, dacă ai acces; altfel spui că n-ai putut).
2. După `sleep`: veghea verifică la fiecare trecere că daemonul Pueue răspunde și că grupurile nu sunt pe pauză fără `panou-oprit`; dacă daemonul a murit, îl pornește din nou (există `porneste_daemon`) și notează în `Stare.md` „coada repornită după întrerupere”.
3. Socketul și starea Pueue: opțional, `COGNITO_STARE` poate muta `Coada/stare/pueue/` și `p.sock` în `~/Library/Application Support/Cognito/`; implicit rămân unde sunt (mutarea o hotărăște Andrei). Documentezi în `Atelier.md`.

## S4. Curățenia
1. La fiecare trecere a veghei, cel mult o dată pe oră: logurile din `Coada/stare/N/*.log` ale lucrărilor publicate de peste 7 zile se comprimă (`gzip`, se păstrează ultimele 200 de rânduri necomprimate în `coada.log`); bazele copiate (`*.db`, `*.db-wal`, `*.db-shm`) ale lucrărilor publicate de peste 24 de ore se șterg, dacă importul lor e „publicat” și nu există `import_recuperare` pendinte; nimic din `stare.json`, `raport.md`, `rezultat.md` nu se atinge.
2. `Stare.md` și panoul arată mărimea lui `Coada/stare/` și ce s-a curățat ultima dată.

## Probe
- un daemon oprit e pornit din nou de veghe pe copie; `porneste --fara-planificare` nu pune nicio sarcină;
- curățenia comprimă doar logurile vechi ale lucrărilor publicate, nu șterge nimic dintr-o lucrare nepublicată sau cu import pendinte; a doua rulare nu mai schimbă nimic;
- suitele întregi, verzi.

Raportul, cel mult 8 rânduri; comanda exactă pentru Andrei la `PENTRU ANDREI:`. Apoi `REZULTAT:`.
