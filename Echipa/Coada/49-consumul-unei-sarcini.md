Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 47b, 48

# Sarcina 49: consumul unei sarcini din coadă — ce se încarcă la pornire și producția la efort mediu

Citești: `Echipa/Consum.tsv` (rulările din 11.12); din `Echipa/dirijor.py`, locul unde se construiește comanda lui `claude`; raportul sarcinii 36 și raportul sarcinii 48 din `Echipa/Jurnal.md`.

**De ce.** Fiecare sarcină din coadă e o sesiune nouă, deci plătește de fiecare dată ce se încarcă la pornire. La prima încercare a sarcinii 39, șapte apeluri fără niciun lucru făcut au costat 224 k tokeni. Separat, producția rulează la efort mare, iar raportul sarcinii 36 arată că raționamentul e partea cea mai scumpă.

1. **Ce se încarcă la pornire.** Măsori o sesiune `claude` pornită exact cum o pornește dirijorul, cu o cerere de un rând: câți tokeni intră înainte de orice lucru și din ce (instrucțiunile de sistem, unelte, pluginuri, servere MCP, fișiere `CLAUDE.md` și `AGENTS.md`, memorie). Spui ce se poate opri pentru sesiunile din coadă fără să atingi sesiunile lui Andrei (verifici opțiunile în `claude --help`) și aplici în dirijor doar ce e sigur. Măsori din nou.
2. **Producția la efort mediu.** Pe o copie a datelor (`/tmp`), refaci capitolul XIII cu `Tip: productie` și `Efort: medium` și compari cu cifrele sarcinii 36: tokeni pe categorii, numărul de corecturi cerute de probă, avertismentele linterului, câte grile trec verificarea oarbă. Datele reale nu le atingi.
3. **Concluzia, în cifre:** câți tokeni costă o sarcină de cod, o producție și o verificare, înainte și după; ce recomanzi ca valoare implicită pentru `Efort` și `Model` pe fiecare fel de sarcină.

**Ce nu intră:** instalarea de unelte noi (le alege Andrei după raportul sarcinii 48), schimbări în regulile de verificare.

Toate testele vechi trec. Raportul în jurnal, după `_comun.md`, cu tabelul „înainte / după”.
