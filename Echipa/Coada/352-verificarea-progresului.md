Lucrător: codex
Efort: medium
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 351
Construiește: tyto-nou

# Sarcina 352: Verificarea de la alt furnizor a ecranului Progres (351); la „da”, dirijorul instalează Cognito.app

Lucrezi după `_comun.md`; e o verificare: nu schimbi niciun fișier în afară de raport. Cel mult 40 de minute. Instalarea stă pe lucrarea asta: dirijorul construiește și instalează numai după `REZULTAT: făcut`, cu aplicația închisă. Tu nu construiești și nu instalezi.

Pe commitul sarcinii 351 (`../Tyto-nou`, `interfata-noua`), într-o copie, cu o copie a bazei în `/tmp`:
1. Stările capitolului sunt calculate exact după Nucleu v1.33 §1 (neînceput / în lucru / trecut = toate cerințele verificate / stăpânit = toate confirmate), pe cerințele neexcluse ale capitolului cu subsecțiunile; o cerință fără grile nu face capitolul „trecut”. Verifici pe datele reale: capitolul I din Pașcanu (20 de încercări pe 13.12) e „în lucru”, capitolele netestate sunt „neînceput” sau „în lucru” dacă au citiri.
2. Filtrul pe bibliografia activă și „Toată biblioteca”; ordinea capitolelor după `pagina_de`; numele cărților.
3. „Grile din capitol” pornește o rundă doar din cerințele capitolului; `runde.js` și `fisiere.js` (formatul datelor) neschimbate; nicio scriere în `Sistem/`.
4. Testele trec: `test_nou.cjs`, `test_grile.cjs`, `test_paritate.cjs` (3/3), `test_registru.py`, `test_electron_nou.cjs`; fără decor nou, fără cadrane, serii de zile sau estimări.

Raportul în `raport.md`, cel mult 8 rânduri, cu rândul final „se poate instala: da / nu, din cauza …”. **La „nu”**, ultima linie e `REZULTAT: nefăcut — se poate instala: nu, …`. La „da”: `PENTRU ANDREI:` Progres pe cărți și capitole se instalează când închizi Cognito; apoi o redeschizi. Apoi `REZULTAT: făcut`.
