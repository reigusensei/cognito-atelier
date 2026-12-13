Lucrător: agy
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 77

# Sarcina 78: revizia de la alt furnizor a scripturilor care scriu datele

Excepție de la regulile comune: citești întregi `Sistem/registru.py`, `Sistem/importa.py`, `Sistem/pregateste.py`, `Sistem/pachet_verificare.py`, `Sistem/apis.py`, `Sistem/tyto.py` și `Sistem/harta.py`; modifici doar `Echipa/Jurnal.md`. Nu rulezi nimic care scrie în `Sistem/`; dacă vrei să probezi ceva, lucrezi pe o copie în `/tmp`.

**De ce.** Scripturile acestea țin baza (`cognito.db`), registrul Apis, harta lexicului, banca de date și harta cunoașterii. Aproape toate au fost scrise sau rescrise de Claude Code între 9 și 11.12, cu probe scrise tot de el. Înainte să pornească lucrări mari care scriu în date, le citește alt furnizor.

Cauți doar defecte care pot pierde, strica sau dubla date:
1. scrieri fără copie de siguranță înainte sau fără verificare după; scrieri în fișiere JSON care nu sunt atomice (fișier rămas pe jumătate la o întrerupere);
2. tranzacții SQLite care rămân deschise sau se confirmă pe bucăți; migrarea schemei întreruptă la jumătate; baza citită sau scrisă fără să țină seama de WAL și de aplicația Tyto deschisă;
3. un import sau o promovare rulate de două ori care dublează sau suprascriu (itemi, variante, explicații, cerințe);
4. potriviri după nume sau după text care pot lega greșit un rând de altul (o explicație pusă la altă grilă, un termen la alt element);
5. erori înghițite: un `except` care ascunde un eșec și lasă scriptul să spună „OK”.

Pentru fiecare defect: fișierul și rândul, intrarea sau starea concretă care îl declanșează, ce date se pierd sau se strică, gravitatea, reparația în una-două fraze. Ce nu poți dovedi din cod marchezi ca bănuială. Nu modifici codul.

Raportul: o intrare la sfârșitul `Echipa/Jurnal.md`, cu titlul `## [data și ora] — Gemini → Andrei și Octopus: revizia scripturilor de date`: primele trei rânduri pe înțelesul lui Andrei (câte defecte, cât de grave, dacă e sigur să pornească o lucrare care rescrie sute de explicații), apoi lista, cele grave întâi, cel mult doisprezece. Apoi commit pe jurnal.
