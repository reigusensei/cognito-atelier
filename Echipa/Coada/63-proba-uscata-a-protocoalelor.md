Lucrător: agy
Efort: high
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 63: proba uscată a protocoalelor împărțite — poate un asistent să le urmeze, citind doar ce i se spune?

Excepție de la regulile comune: citești protocoalele întregi; modifici doar `Echipa/Jurnal.md`.

**De ce.** Pe 11.12 Nucleul și Corvus au fost împărțite în „pornire” și „la nevoie” (Nucleu v1.30, Corvus v3.13, Apis v1.34, Tyto v1.33 și șase fișiere noi în `Protocoale/`). Textul a fost mutat cuvânt cu cuvânt, dar nicio sesiune de studiu n-a rulat încă pe ele. Împărțirea a scris-o Claude; o probează un model de la alt furnizor.

Te pui pe rând în locul unui asistent care începe: (1) o sesiune Corvus pe o materie care are deja `Harta materiei.md`, fără material nou; (2) o sesiune Corvus cu un material nou; (3) finalul unui material; (4) comanda `salvează` la mijlocul unui material; (5) comanda `audit`; (6) o sesiune Tyto; (7) o sesiune Apis; (8) lucrul la sistem. Pentru fiecare citești exact ce îți spun `AGENTS.md`, Nucleul și protocolul, în ordinea în care ți-o spun, și notezi:
- ce fișiere ai citit și în ce moment;
- orice regulă de care ai avea nevoie în acel moment, dar care stă într-un fișier pe care nimic nu te-a trimis să-l citești;
- orice trimitere care nu duce nicăieri (secțiune sau fișier care nu există, paragraf mutat);
- orice loc în care două fișiere cer lucruri diferite.

Nu predai nimic, nu rulezi scripturi care scriu și nu propui reguli noi. Dacă nu găsești nimic la un caz, scrii „fără probleme”.

Raportul: o intrare la sfârșitul `Echipa/Jurnal.md`, cu titlul `## [data și ora] — Gemini → Andrei și Octopus: proba uscată a protocoalelor`, cu un tabel pe cele opt cazuri (fișiere citite; probleme, cu fișierul și rândul) și, la sfârșit, cel mult cinci reparații, în ordinea importanței. Apoi commit pe jurnal.
