Lucrător: claude
Efort: high
Scrie în Sistem: da
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 279: cele șase grile rămase nesigure din capitolul 1 din Bănescu 2015, corectate după verdictul verificatorului

Citești: `Lucru/corecturi/banescu2015-c1-arbitraj.json` (verdictul lui Codex pentru fiecare dintre cele șase: g12, g32, g33, g37, g38, g39); grilele (`python3 Sistem/registru.py item arata ID`); paginile citate, din `Texte/Banescu 2015/`, iar unde textul nu ajunge, scanul (pagina PDF = pagina tipărită + 6); ca model de fișier, `Lucru/corecturi/pascanu2005-c11-g12.json`.

**De ce.** La verificarea oarbă (sarcina 268) cheile au coincis la toate șase, dar verificatorul a cerut corecturi de formulare (o variantă ambiguă, o justificare ancorată pe altă pagină, o denumire care repetă greșeala de tipar „metacentric” de la p. 16). Până nu sunt corectate, grilele nu intră în bancă.

1. Pentru fiecare grilă, cu pagina în față: dacă verdictul e îndreptățit, scrii `Lucru/corecturi/ID.json` după model, cu `motiv` („Corectură după verdictul verificării 268: …”), schimbând doar ce cere verdictul; cheia rămâne aceeași. Dacă nu ești de acord cu verdictul, nu corectezi și spui de ce în raport.
2. Cu Tyto și Tyto nou închise: `python3 Sistem/registru.py item corecteaza Lucru/corecturi/ID.json` pentru fiecare, apoi `python3 Sistem/registru.py verifica`.

Raportul: pentru fiecare grilă, ce ai schimbat sau de ce nu; ce au întors comenzile. Lucrezi după `_comun.md`.
