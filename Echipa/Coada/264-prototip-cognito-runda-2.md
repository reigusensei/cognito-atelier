Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude

# Sarcina 264: Prototipul Cognito, runda a doua: decorul complet așezat în ramă

Lucrezi după `_comun.md`, pe prototipul tău din 263 (`../Tyto-nou/prototip/cognito/`; commitul lui Octopus `eadc45c` a schimbat butonul Corvus spre ChatGPT, culoarea textului din `#panou .card` și regula `background` din `.antet-desen`; le păstrezi). Citești imaginile din `../Tyto-nou/prototip/model/` și numele din `../Tyto-nou/prototip/decor/PROMPTURI.md`. Nu schimbi aplicația (`nou.html`, `index.html`, `fisiere.js`). Datele, din copii în `/tmp`.

**De ce.** Andrei a generat aproape tot decorul (în `../Tyto-nou/prototip/decor/`: antetele Acasă, Tyto, Statistici, Apis, Corvus, Bibliotecă; pergamentul și lemnul; emblemele Cognito, Apis, Corvus, Tyto; coloana laterală; obiectele sferă, cărți, microscop, clepsidră, pană, craniu). Lipsesc doar plăcile materiilor. Vrea să-și dea părerea o singură dată, pe varianta completă.

**Ce faci.**
1. **Antetele:** mai înalte (în jur de 220–240 px) și încadrate astfel încât grupul de desene să se vadă întreg, nu tăiat, pe toate ecranele; titlul rămâne pe partea goală a foii.
2. **Obiectele în ramă**, ca în model: sfera, cărțile, microscopul, clepsidra, pana și craniul, la baza meniului din stânga și a panoului din dreapta și în colțurile ramei, niciodată peste text sau peste un control. Le ascunde modul focus.
3. **Coloana laterală** (`coloana-laterala.png`) în meniul din stânga, sub elemente, cu o estompare spre lemn.
4. **Emblemele** Apis, Corvus, Tyto și Cognito în locul cercurilor cu inițiale din bara de sus și din meniu.
5. **Plăcile materiilor** iau `materie-<nume>.png` când fișierul există (numele din `PROMPTURI.md`); altfel rămâne inițiala.
6. **Densitatea**, apropiată de model: Acasă și Statistici mai bogate vizual (inelul de progres, plăci ilustrate, separatoare desenate), cu aceleași reguli: textul de bază de cel puțin 16 px, contrastul de cel puțin 7:1, fără albastru, decorul niciodată sub text.

Refaci `index.html` cu `genereaza.py`. Gata când `test.cjs` trece, fără erori în consolă, cu toate imaginile din `decor/` încărcate (niciuna lipsă în afară de plăcile materiilor), F ascunde tot decorul, iar Enter închide caseta. Commit doar cu fișierele prototipului (fără `decor/` și `model/`).

Raportul în jurnal, cel mult 6 rânduri. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
