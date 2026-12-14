Lucrător: claude
Fel: cod
Efort: medium
Prioritate: sistem
Depinde de: 389
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 390: rundele amestecă capitolele bibliografiei active, iar selecția preferă grilele nevăzute de cel mai mult timp

Citești: `../Tyto-nou/AGENTS.md`; `../Tyto-nou/runde.js` (selecția grilelor unei runde) și `test_paritate.cjs`; `Protocoale/Principii_invatare.md` („Revenirea în timp”, „Întrebările amestecate”). Lucrezi pe `../Tyto-nou`, după 389. **Atenție:** `runde.js` e comun cu Tyto vechi (`Aplicatia/runde.js`, paritate 3/3): schimbarea se face în `../Tyto-nou/runde.js` și se copiază identic în `Aplicatia/runde.js` (sau lași paritatea să pice cu motivul în raport, dacă Andrei a retras Tyto vechi între timp — vezi `Echipa/De_facut.md`). Instalarea după 392.

**De ce (`Principii_invatare.md`: amestecarea față de blocare; evocarea eșalonată, g = 0,74).** Azi o rundă ia grilele în ordinea capitolului și repetă ce a mai văzut.

1. **Amestecarea:** într-o rundă din profilul activ cu mai multe capitole (de pildă „Examen · până la p. 79”), cele 10 grile vin din capitole diferite, amestecate; dintr-un singur capitol, amestecate între secțiuni.
2. **Selecția:** întâi grilele niciodată văzute, apoi cele cu ultima încercare cea mai veche, apoi cele greșite recent; fără calendar și fără date de repetiție (Andrei, 11.12: fără FSRS). O grilă răspunsă azi nu revine în aceeași zi decât la „Doar greșelile”.
3. Probe (în `test_grile.cjs`, pe o copie): amestecarea pe profil cu 3 capitole; ordinea selecției; fără repetare în aceeași zi. Paritatea 3/3 sau motivul. `./construieste-nou.sh --fara-instalare`.
4. Commit: „Runde: capitole amestecate, selecția după vechimea ultimei încercări”.

Raportul: fișierele, testele, commitul. `PENTRU ANDREI:` rundele amestecă capitolele și îți dau întâi ce n-ai mai văzut de mult. Apoi `REZULTAT:`.
