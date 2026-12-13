Lucrător: agy
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 50

# Sarcina 51: sondaj pe 20 de explicații ale grilelor, făcut de alt furnizor

Excepție de la regulile comune: nu modifici niciun fișier în afară de `Echipa/Jurnal.md` și nu rulezi comenzi care scriu în `Sistem/`.

Citești: fișierele din `Lucru/explicatii/` (explicațiile „de ce” și „capcana”, scrise de Claude) și, pentru grilele alese, grila întreagă cu `python3 Sistem/registru.py item arata <id>` și pagina citată din `Texte/Pascanu 2005/` (textul; imaginea paginii doar unde textul nu ajunge).

**De ce.** Cele 456 de explicații le-a scris un singur model și nu le-a verificat nimeni. Andrei a citit una în aplicație (`pascanu2005:c1:g046`) și n-a înțeles din ea de ce varianta e corectă: explicația repeta termenul „discontinuă” fără să spună ce înseamnă.

Alegi 20 de grile: `pascanu2005:c1:g046` și încă 19, din cel puțin zece capitole diferite, amestecând ranguri. Pentru fiecare explicație răspunzi, pe un rând de tabel:
1. E corectă față de pagina citată?
2. Spune de ce sunt adevărate variantele corecte, sau doar le repetă?
3. Spune ce înseamnă termenul de care depinde răspunsul?
4. „Capcana” numește confuzia reală dintre variante?
5. Repetă vreo eroare de tipar a cărții?
6. Un student care a greșit grila ar înțelege din ea unde a greșit?

La sfârșit: câte din 20 trec toate cele șase întrebări, tiparele de defect pe care le vezi și, pentru cele trei cele mai slabe, cum ar suna explicația bună. Nu corectezi nimic în date.

Raportul: o intrare la sfârșitul `Echipa/Jurnal.md`, cu titlul `## [data și ora] — Gemini → Andrei și Octopus: sondajul explicațiilor`. Apoi `git add Echipa/Jurnal.md && git commit -m "Jurnal: sondajul explicațiilor (Gemini)"`.
