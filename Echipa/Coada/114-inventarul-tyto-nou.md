Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 70

# Sarcina 114: inventarul lui Tyto nou — ce e făcut din specificație, ce lipsește, ce face doar Tyto vechi

Excepție de la regulile comune: citești întregi `../Tyto-nou/INTERFATA.md`, `../Tyto-nou/AGENTS.md`, `../Tyto-nou/nou.html`, `../Tyto-nou/index.html`, `../Tyto-nou/runde.js`, `../Tyto-nou/fisiere.js` și testele lor. Nu modifici nimic în `Tyto-nou/` sau în `Aplicatia/`: scrii doar `Lucru/tyto-nou-inventar.md` și raportul în jurnal.

**De ce.** Pasul următor al aplicației, hotărât de Andrei, e ca Tyto nou să ajungă la tot ce face Tyto vechi, apoi etapele 3–5 din specificație (Progres cu Atlas, Dicționar, Bibliotecă și Semnalări). Înainte de orice cod trebuie o listă exactă, din cod și din teste, nu din memorie.

Scrii `Lucru/tyto-nou-inventar.md`, cu trei tabele:
1. **Specificația (`INTERFATA.md` §4, §5 și §8), punct cu punct:** făcut și probat (cu numele probei), făcut fără probă, făcut pe jumătate (ce lipsește), nefăcut.
2. **Ce face Tyto vechi (`index.html`) și Tyto nou nu:** fiecare funcție pe care Andrei o are azi doar în Tyto vechi (de exemplu pauza și alegerea loturilor), cu locul din cod.
3. **Lucrări propuse, în ordinea din specificație:** fiecare cât să încapă într-o singură sarcină, cu criteriul de acceptare luat din `INTERFATA.md` §8 sau, la paritate, din comportamentul lui Tyto vechi; la fiecare spui dacă cere o alegere de aspect a lui Andrei (acelea nu se fac fără el) și ce fișiere atinge.

Nu propui funcții care nu sunt în specificație sau în Tyto vechi. Raportul în jurnal, în cel mult zece rânduri, cu numărul de puncte din fiecare stare. Commit pe `Lucru/tyto-nou-inventar.md` (`git add -f`) și pe jurnal.
