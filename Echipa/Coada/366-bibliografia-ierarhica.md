Lucrător: claude
Fel: cod
Efort: medium
Prioritate: sistem
Depinde de: 365
Dosar: ~/Desktop/Medicina/Cognito
Rezolvă: 0ceba72e

# Sarcina 366: Start: alegerea bibliografiei pe Materie → Carte → Capitol, în locul listei plate

Citești: `../Tyto-nou/AGENTS.md`; în `../Tyto-nou/nou.html`, `showStart` (selectul `#profil`, grupat pe carte din 346) și `aplicaProfilul`; în `fisiere.js`, `profiluri` (cu `sursa`). Lucrezi pe `../Tyto-nou`, după 365; nu scrii în `Sistem/`. Instalarea după 367.

**De ce (semnalarea lui Andrei, 13.12).** „Bibliografia trebuie filtrată și selectată; dacă fiecare capitol e o opțiune, cu 50 de cărți dau scroll până dimineața.”

1. În locul selectului: un selector în trei trepte, pe același rând — **Materia** (din `surse`/profiluri: azi „Genetică medicală”), **Cartea** (profilurile speciale ale cărții întâi: „Examen…”, „Toată cartea…”, apoi capitolele), **Capitolul**. Alegerea unei trepte restrânge următoarea; „Toată bibliografia” rămâne o alegere la nivelul materiei. Alegerea se păstrează (ca azi profilul). Tastatură: săgeți și Enter.
2. Titlul „Bibliografia activă” arată calea aleasă (Materie › Carte › Capitol).
3. Probe în `test_nou.cjs`: treptele se restrâng corect; alegerea unui capitol aplică profilul lui; „Toată bibliografia” funcționează. Testele vechi trec; `./construieste-nou.sh --fara-instalare`.
4. Commit: „Start: bibliografia pe materie, carte și capitol”.

**Raportul:** fișierele, testele, commitul. `PENTRU ANDREI:` la Start alegi bibliografia pe materie, carte și capitol, fără lista lungă; apare după instalare. Apoi `REZULTAT:`.
