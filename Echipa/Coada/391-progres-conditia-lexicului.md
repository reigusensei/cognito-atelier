Lucrător: claude
Fel: cod
Efort: medium
Prioritate: sistem
Depinde de: 390
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 391: Progres: „trecut” cere și lotul Apis al capitolului închis la ultima treaptă (acoperirea loturilor, 356/358)

Citești: `../Tyto-nou/AGENTS.md`; în `../Tyto-nou/nou.html`, `stareCapitol` și `lexicCapitol` (din 351); `fisiere.js` (citirea registrului Apis și a hărții lexicului); `Protocoale/Nucleu_v1.33.md` §1 și `Tyto_v1.36.md` §6. Lucrezi pe `../Tyto-nou`, după 390; nu scrii în `Sistem/`. Instalarea după 392.

**De ce.** Verificarea 352 a semnalat că „trecut” nu ține cont de lexic (Nucleu §1 o cere); loturile au acum `acoperire` (sursa și paginile; sarcinile 356, 358).

1. Lotul (loturile) unui capitol = cele a căror `acoperire` se suprapune cu paginile capitolului. Capitolul e „trecut” doar dacă toate cerințele lui sunt verificate **și** loturile lui sunt închise cu toate elementele la ultima treaptă (harta lexicului); altfel rămâne „în lucru”, iar rândul capitolului spune „lexic: X din Y la ultima treaptă”. Capitol fără lot: condiția nu se aplică (rândul spune „fără lot Apis”).
2. Probe în `test_nou.cjs`: capitol cu lot închis → trecut; cu lot deschis → în lucru; fără lot → trecut după cerințe. Testele vechi trec; `./construieste-nou.sh --fara-instalare`.
3. Commit: „Progres: condiția lexicului la «trecut»”.

Raportul: fișierele, testele, commitul. `PENTRU ANDREI:` un capitol e „trecut” abia când și vocabularul lui e la ultima treaptă. Apoi `REZULTAT:`.
