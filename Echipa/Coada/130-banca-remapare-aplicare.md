Lucrător: claude
Efort: medium
Scrie în Sistem: da
Depinde de: 129, 119
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 130: aplicarea remapării băncii de date (itemii din Pașcanu V–XIII pe modulele 51–78)

Citești: `Lucru/banca-remapare/propunere.json` și `verdicte.json`; din `Protocoale/Tyto_v1.35.md`, §7 („Trecerea în bancă”, `--inlocuieste`); `python3 Sistem/tyto.py format date-banca`; din `Sistem/tyto.py`, `cmd_banca` și `verifica_banca`.

**Paza, înainte de orice:** dacă în `Echipa/Jurnal.md` intrarea „verificarea reparațiilor la date și la punte” (sarcina 119) lipsește sau spune că scrierile în date nu sunt sigure, nu scrii nimic și închei cu `REZULTAT: nefăcut — aplicarea așteaptă verificarea reparațiilor`.

**Ce aplici.** Doar itemii cu verdict `ok` din sarcina 129 (sau `alt_modul`, cu modulul verificatorului, când propunerea și verdictul dau module diferite dar amândouă în ramurile 10–18 și motivul verificatorului e cel întemeiat pe pagină). Itemii `nesigur` și cei „de decis” rămân unde sunt și îi listezi pentru Andrei.

1. Întâi pe o copie a datelor în `/tmp` (`--dosar`): construiești fișierul JSON pentru `tyto.py banca adauga --inlocuieste "…"` cu modulele atinse, vechi și noi: fiecare item își păstrează exact `id`, `intrebare`, `raspuns`, `accepta`, `variante`, `tip`, `leg`, `context`, `sursa`, `nota`, `ref`; se schimbă doar `modul`. Modulele vechi (14, 15, 35, 46, 48, 50 și celelalte atinse) le dai înapoi cu itemii rămași. Rulezi pe copie `tyto.py banca adauga`, apoi `tyto.py banca verifica` și `python3 Sistem/harta.py stare --materie "Genetică medicală"`; numeri itemii înainte și după: același număr, aceleași id-uri; dacă diferă numărul sau un `id`, nu treci la pasul 2 și închei cu `REZULTAT: nefăcut — copia nu păstrează itemii`.
2. Abia apoi pe datele reale, cu Tyto și Tyto nou închise (dirijorul așteaptă asta): aceeași comandă; scriptul face copia de siguranță. Verifici din nou cu `tyto.py banca verifica` și compari `Sistem/lexic.json` înainte și după: treptele nu se ating.
3. Nu refaci `Date de examen.pdf` (itemii produși în coadă n-au casete).

Raportul în jurnal: câți itemi mutați, pe module; câți rămași; comenzile rulate. `PENTRU ANDREI:` ce se schimbă în aplicație (titlul modulului de după răspuns) și ce a rămas de hotărât de el.
