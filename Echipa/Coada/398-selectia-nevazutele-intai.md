Lucrător: claude
Fel: cod
Efort: medium
Prioritate: sistem
Depinde de: 391
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 398: selecția rundei pune întâi grilele nevăzute din toată bibliografia, apoi amestecă pe capitole; textul rezumatului rundei spus corect (defectele găsite de 392)

Citești: `Echipa/Coada/stare/392/raport.md` (dovada: `alegeGrile`, `runde.js` r. ~523–526; rundă cu 10 nevăzute în capitolul A, 1 nevăzută și 4 greșite anterior în B → au intrat 5 din A și 5 din B, deci 4 deja văzute, deși 9 nevăzute + 1 erau posibile); `../Tyto-nou/runde.js` și `nou.html` r. ~2338 (rezumatul rundei promite că greșelile revin în runda următoare, deși filtrul zilei le exclude). **Reluare (Octopus, 18:47):** peste tine a intrat commitul b097306 al lui Codex (lectura pe materii); modificările tale de dinainte de oprire sunt în `git stash` (stash@{0}) — pornește de la b097306, aplică stash-ul dacă se potrivește (`git stash pop`), altfel refaci schimbarea pe codul nou. Lucrezi pe `../Tyto-nou` (`interfata-noua`) și copiezi `runde.js` identic în `Aplicatia/runde.js` (paritatea 3/3). Instalarea după 399.

1. Ordinea selecției (sarcina 390, punctul 2) are prioritate peste amestecare: întâi toate grilele nevăzute din bibliografia activă (oricare capitol), amestecate între capitole cât se poate; abia când nevăzutele nu ajung la 10 intră cele cu ultima încercare cea mai veche, apoi cele greșite recent. Proba din raportul 392 dă 9 din A și 1 din B.
2. Rezumatul rundei: greșelile „revin la «Doar greșelile»” (și, din altă zi, în rundele obișnuite), nu „în runda următoare”.
3. Probe în `test_grile.cjs` (cazul din raport) și `test_nou.cjs` (textul). Testele vechi trec; paritatea 3/3; `./construieste-nou.sh --fara-instalare`.
4. Commit: „Selecția: nevăzutele întâi, apoi amestecarea; rezumatul rundei corect”.

Raportul: fișierele, testele, commitul. `PENTRU ANDREI: nimic nou`. Apoi `REZULTAT:`.
