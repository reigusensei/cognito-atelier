Lucrător: claude
Efort: high
Scrie în Sistem: da
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 286

# Sarcina 298: cele patru grile rămase nesigure din capitolul 3 din Bănescu 2015, corectate după verdictul verificatorului

Citești: `Lucru/corecturi/banescu2015-c3-arbitraj.json` (verdictul lui Codex pentru fiecare dintre cele patru: g05, g30, g32, g33); grilele (`python3 Sistem/registru.py item arata ID`); paginile citate, din `Texte/Banescu 2015/`, iar unde textul nu ajunge, scanul (pagina PDF = pagina tipărită + 6); ca model de fișier, `Lucru/corecturi/pascanu2005-c11-g12.json`.

**De ce.** La verificarea oarbă (sarcina 283) cheile au coincis la toate patru, dar verificatorul a cerut corecturi de formulare sau de justificare. Până nu sunt corectate, grilele nu intră în bancă.

1. Pentru fiecare grilă, cu pagina în față: dacă verdictul e îndreptățit, scrii `Lucru/corecturi/ID.json` după model, cu `motiv` („Corectură după verdictul verificării 283: …”), schimbând doar ce cere verdictul; cheia rămâne aceeași. Dacă nu ești de acord cu verdictul, nu corectezi și spui de ce în raport.
2. Cu Tyto și Tyto nou închise: `python3 Sistem/registru.py item corecteaza Lucru/corecturi/ID.json` pentru fiecare, apoi `python3 Sistem/registru.py verifica`.

Raportul: pentru fiecare grilă, ce ai schimbat sau de ce nu; ce au întors comenzile. Lucrezi după `_comun.md`.
