Lucrător: codex
Efort: medium
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 65: revizia de securitate a serverului MCP Cognito, de la al treilea furnizor

Excepție de la regulile comune: citești `Echipa/mcp_cognito.py` întreg și, din `Echipa/dirijor.py`, doar `Panou.argumente`, `Panou.actioneaza`, `ciorna` și `sarcina`; modifici doar `Echipa/Jurnal.md`.

**De ce.** `mcp_cognito.py` dă asistenților unelte care pornesc, opresc, reiau și închid sarcini și scriu ciorne noi. L-a scris Claude Code; planul l-a citit Gemini. Codul îl citește acum al treilea furnizor. Ai cotă puțină: fii scurt și oprește-te la ce contează.

Cauți doar:
1. un apel de unealtă care ajunge să ruleze altceva decât lista fixă de comenzi a dirijorului;
2. un `sarcina_noua` care scrie în afara `Echipa/Coada/ciorne/`, suprascrie un fișier sau produce o sarcină cu drepturi pe care apelantul nu le-a cerut limpede (`Scrie în Sistem: da`, `Construiește:`);
3. text venit prin unelte (titluri, motive, nume de fișiere) care ajunge într-o comandă de shell sau într-un drum de fișier;
4. un mesaj JSON-RPC stricat care oprește serverul.

Pentru fiecare: rândul, intrarea concretă care îl declanșează, reparația într-o frază. Dacă nu găsești nimic la un punct, scrii „nimic”. Nu modifici codul.

Raportul: o intrare la sfârșitul `Echipa/Jurnal.md`, cu titlul `## [data și ora] — GPT → Andrei și Octopus: revizia MCP Cognito`, în cel mult zece rânduri, primul pe înțelesul lui Andrei. Apoi commit pe jurnal.
