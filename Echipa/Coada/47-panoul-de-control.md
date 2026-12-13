Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 46b

# Sarcina 47: panoul de control al agenților

Citești: `Echipa/Coada/stare/tablou.json` (făcut de sarcina 46) și locul din `Echipa/dirijor.py` care îl scrie; comenzile `porneste`, `opreste`, `reia`, `inchide`; din `../Tyto-nou/INTERFATA.md`, §2 („Principiile”) și §6 („Sistemul vizual”).

**De ce.** Andrei vrea să vadă și să controleze agenții dintr-un singur loc, fără terminal și fără fișiere: cine lucrează, la ce, câtă cotă are fiecare, ce s-a terminat și ce îl așteaptă pe el. Azi are doar `Stare.md` și comenzi de lipit.

1. **O pagină locală,** servită de dirijor doar pe `127.0.0.1`, fără pachete noi (biblioteca standard Python, un singur fișier HTML). Pornește odată cu coada și rămâne pornită cât e pornită coada. Andrei o deschide din browser, de la o adresă fixă.
2. **Ce arată,** de sus în jos, cu literă mare și puține cuvinte:
   - „De făcut de tine”: ce așteaptă decizia lui, în cuvinte simple;
   - agenții (Claude, GPT, Gemini, modelul local): ce face fiecare acum, pe înțeles, și cota rămasă în procente, pe sesiune și pe săptămână, cu ora resetării;
   - coada: ce rulează, ce urmează, ce ciorne așteaptă;
   - „Ultimele lucrări, pe scurt”: rândurile „Pentru Andrei”.
   Pagina se reîmprospătează singură.
3. **Ce poate face Andrei din ea:** pornește și oprește coada; pornește o ciornă (fișierul trece din `ciorne/` în `Coada/`); reia o sarcină oprită; închide o sarcină, cu motivul scris de el. Fiecare buton rulează o comandă fixă a dirijorului; pagina nu rulează nimic altceva și cere o confirmare la fiecare acțiune.
4. **Cotele:** CodexBar e instalat din 11.12 (`/Applications/CodexBar.app`). Cauți comanda lui: `codexbar` în `PATH` sau binarul din pachetul aplicației (`Contents/Helpers/CodexBarCLI`); verifici în `--help` forma exactă. Dacă există, cotele se iau din `codexbar usage --format json` (umple și cota Claude, azi „necunoscută”); altfel, din sursele de acum, iar unde cota lipsește pagina spune de ce și ce o rezolvă.
5. **Anunțul:** când apare ceva la „De făcut de tine”, dirijorul trimite o notificare macOS, o singură dată pentru fiecare lucru.
6. **Paza:** pagina ascultă doar pe `127.0.0.1`; acțiunile cer un cod generat la pornire, ca o altă pagină din browser să nu le poată declanșa.

**Ce nu intră:** un ecran în Tyto nou, alt orchestrator, o căsuță de scris cereri către Octopus, schimbări în regulile cozii.

Teste: datele afișate vin din `tablou.json`; fiecare buton pornește comanda lui și doar pe aceea; o cerere fără cod e refuzată. Pui în raport o imagine a paginii. Lucrezi într-un worktree și aduci schimbările pe `main` când nu rulează altă sarcină. Raportul în jurnal, după `_comun.md`.
