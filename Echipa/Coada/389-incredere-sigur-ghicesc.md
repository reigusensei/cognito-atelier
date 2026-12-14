Lucrător: claude
Fel: cod
Efort: medium
Prioritate: sistem
Depinde de: 367
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 389: încrederea în răspuns („sigur” / „ghicesc”) la grile, înregistrată și folosită la „Doar greșelile”

Citești: `../Tyto-nou/AGENTS.md`; în `../Tyto-nou/nou.html`, ecranul de grile (după 365) și `salveazaIncercareGrila` din `fisiere.js`; `Protocoale/Principii_invatare.md` („Testarea”, „Revenirea”). Lucrezi pe `../Tyto-nou`, după 367; nu scrii în `Sistem/`; formatul bazei nu se schimbă (încrederea intră în câmpul `raspuns` JSON al încercării, deja liber). Instalarea după 392.

**De ce (Andrei, pasul 7; `Principii_invatare.md`).** Un răspuns corect ghicit nu e cunoaștere; dovezile pentru testare spun că feedbackul contează mai ales la răspunsurile sigure și greșite (hipercorecția). Azi aplicația nu deosebește.

1. Înainte de „Răspunde”, două butoane mici, cu taste: **Sigur** (S) / **Ghicesc** (G); implicit niciunul (răspunsul merge și fără). Valoarea intră în `raspuns.incredere` („sigur” / „ghicesc” / lipsă).
2. După verdict: „sigur și greșit” primește o etichetă vizibilă (sanguină) și explicația se deschide desfăcută; „ghicesc și corect” apare ca „de confirmat” și intră la „Doar greșelile” până la un răspuns corect sigur. Nimic altceva nu se schimbă în scor sau în stări (Tyto §6 rămâne).
3. Probe în `test_grile.cjs`/`test_nou.cjs`: încrederea salvată; „ghicesc + corect” intră la greșeli; fără alegere, nimic nou. Testele vechi trec; `./construieste-nou.sh --fara-instalare`.
4. Commit: „Grile: sigur / ghicesc”.

Raportul: fișierele, testele, commitul. `PENTRU ANDREI:` la grile poți spune „sigur” sau „ghicesc”; ce ai ghicit corect revine la „Doar greșelile” până îl știi sigur. Apoi `REZULTAT:`.
