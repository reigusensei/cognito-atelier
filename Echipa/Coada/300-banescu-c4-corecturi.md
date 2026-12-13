Lucrător: claude
Efort: high
Scrie în Sistem: da
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 297

# Sarcina 300: cele paisprezece grile rămase nesigure din capitolul 4 din Bănescu 2015, corectate după verdictul verificatorului

Citești: `Lucru/corecturi/banescu2015-c4-arbitraj.json` (verdictul lui Codex pentru fiecare dintre cele paisprezece: g06, g07, g08, g10, g17, g18, g19, g23, g26, g27, g29, g30, g31, g32); grilele (`python3 Sistem/registru.py item arata ID`); paginile citate, din `Texte/Banescu 2015/`, iar unde textul nu ajunge, scanul (pagina PDF = pagina tipărită + 6); ca model de fișier, `Lucru/corecturi/pascanu2005-c11-g12.json`.

**De ce.** La verificarea oarbă (sarcina 294) cheile au coincis la toate paisprezece, dar verificatorul a cerut corecturi: justificări care trimit la altă pagină decât cea care le susține, un pas decisiv care numește greșit varianta-capcană, formulări mai largi decât tabelul. Până nu sunt corectate, grilele nu intră în bancă.

1. Pentru fiecare grilă, cu pagina în față: dacă verdictul e îndreptățit, scrii `Lucru/corecturi/ID.json` după model, cu `motiv` („Corectură după verdictul verificării 294: …”), schimbând doar ce cere verdictul; cheia rămâne aceeași. Dacă nu ești de acord cu verdictul, nu corectezi și spui de ce în raport.
2. Cu Tyto și Tyto nou închise: `python3 Sistem/registru.py item corecteaza Lucru/corecturi/ID.json` pentru fiecare, apoi `python3 Sistem/registru.py verifica`.

Raportul: pentru fiecare grilă, ce ai schimbat sau de ce nu; ce au întors comenzile. Lucrezi după `_comun.md`.
