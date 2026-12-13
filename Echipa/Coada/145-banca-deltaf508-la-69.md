Depinde de: 144
Dosar: ~/Desktop/Medicina/Cognito
Efort: low
Lucrător: claude
Scrie în Sistem: da

# Sarcina 145: banca de date — data ΔF508 (47 bp față de 50 bp) trece la modulul 69

Citești: din `Protocoale/Tyto_v1.35.md`, §7, „Trecerea în bancă” (`--inlocuieste`); `python3 Sistem/tyto.py format date-banca`; `Lucru/banca-remapare/verdicte.md` (rândul `pascanu2005-c11-d23`).

**Decizia lui Andrei (12.12, 04:29), după remaparea din sarcina 130:** din cele trei date rămase „nesigur”:
- `pascanu2005-c11-d23` (ΔF508: fragment de 47 bp față de 50 bp, p. 146) trece la modulul **69** (PCR și Southern), pentru că e despre metoda de detecție;
- `pascanu2005-c10-d1` (pragul de polimorfism) și `pascanu2005-c11-d24` (>70% din cazurile de fibroză chistică au ΔF508) rămân unde sunt. Nu le atingi.

**Ce faci.**
1. Pe o copie a datelor în `/tmp` (`--dosar`): construiești fișierul pentru `tyto.py banca adauga --inlocuieste` cu cele două module atinse (cel vechi al itemului și 69), fiecare cu toți itemii lui; itemul mutat își păstrează exact toate câmpurile, se schimbă doar `modul`. Rulezi `tyto.py banca verifica`; numeri itemii înainte și după: același număr, aceleași id-uri. Dacă diferă, te oprești cu `REZULTAT: nefăcut — copia nu păstrează itemii`.
2. Abia apoi pe datele reale, cu Tyto și Tyto nou închise: aceeași comandă; scriptul face copia de siguranță. Verifici din nou cu `tyto.py banca verifica` și compari `Sistem/lexic.json` înainte și după: treptele nu se ating.

Raportul în jurnal, în două rânduri. `PENTRU ANDREI:` că data despre fragmentul ΔF508 apare acum la PCR și că celelalte două au rămas pe loc.
