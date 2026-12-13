Depinde de: 175
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 176: Verificarea de la alt furnizor a lucrării 175 (copiile de bază și atelierul separat) și proba nativă cu coada, panoul și puntea, pe copii

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic. Lucrezi într-o clonă a clonei lui Codex: `git clone Lucru/atelier-175/cognito Lucru/atelier-176/cognito`, pe commiturile `ae114ef`, `ab486b2`, `3b770ae` ale ramurii `atelier-175`. Clona lui Codex nu o atingi: Codex lucrează în ea în paralel (sarcina 177). Nu atingi coada reală, `Sistem/`, `Harta/`, `Materii/` și nici `Echipa/` din Cognito real.

**De ce.** Andrei vrea echipa paralelă fără să renunțe la verificări și la coerența datelor (`Echipa/De_facut.md`, „REGULA” și „Ordinea de acum”, pașii 3–4). Codex a construit copiile de bază pe lucrare cu import controlat și atelierul separat (`COGNITO_ROOT`); raportul lui e în `Echipa/Jurnal.md`, 12.12, 19:19, iar pașii mutării în `Lucru/atelier-175/cognito/Echipa/Atelier.md`. Verdictul lui: „se poate aplica: nu, din cauza probei native cu Pueue, panoul și puntea”, pe care sandboxul lui le-a refuzat.

**Ce verifici**, cu probe pe copii, nu din citit:
1. **Importul controlat:** o lucrare cu „Bază separată: da” nu ține banda; predarea arată toate rândurile schimbate; conflictul (rând schimbat în baza reală după instantaneu, de altă lucrare sau de Tyto) nu aplică nimic și ajunge la „De decis”; fără conflict, totul intră într-o tranzacție și `registru.py verifica` trece. Cauți un caz în care se pierde sau se dublează un rând, sau în care progresul din Tyto (încercări, stări, runde) se schimbă.
2. **Atelierul separat:** cu `COGNITO_ROOT`, dirijorul, MCP, puntea și panoul lucrează pe Cognito din alt folder; fără setare, totul merge ca acum. Cauți căi rămase legate de locul scriptului.
3. **Proba nativă** (ce n-a putut Codex): pe o copie a Cognito și un atelier separat, cu o instanță Pueue separată (alt dosar de configurare și alt socket, niciodată daemonul real), treci o lucrare cap la cap prin coadă, cu panoul pornit pe alt port și puntea MCP pe alt socket. Dacă sandboxul tău refuză și el, spui exact ce rămâne neprobat și comanda unică ce ar face proba.
4. **Pașii mutării** din `Atelier.md`: sunt compleți, ordonați și au drum de întoarcere?
5. Suita pe clona ta.

Raportul în jurnal, cel mult 8 rânduri, pe puncte, cu „dovedit / infirmat / neverificat”, și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
