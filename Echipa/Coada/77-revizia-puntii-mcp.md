Lucrător: agy
Efort: high
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 77: revizia de la alt furnizor a punții MCP și a serverului MCP, după întărire

Excepție de la regulile comune: citești `Echipa/punte_mcp.py` și `Echipa/mcp_cognito.py` întregi și, din `Echipa/dirijor.py`, `porneste_punte`, `panou` și `Panou.actioneaza`; modifici doar `Echipa/Jurnal.md`.

**De ce.** Puntea e calea prin care un proces pornit de Claude Desktop cere acțiuni panoului. Planul ei l-ai citit tu (sarcina 61); codul nu l-a citit nimeni de la alt furnizor. Serverul MCP l-a citit GPT înainte de întărirea din sarcina 66; acum citești ce a ieșit.

Cauți, în această ordine:
1. **Cine poate trimite comenzi:** alt proces al aceluiași utilizator, un alt utilizator al Mac-ului, o pagină din browser; ce se întâmplă dacă `~/.cognito/` sau fișierele din el sunt înlocuite (legături simbolice, drepturi schimbate, un socket fals pus înaintea celui adevărat).
2. **Codul de acces:** unde e scris, cine îl poate citi, dacă se schimbă la repornire și ce se întâmplă cu punțile deja pornite; comparația în timp constant.
3. **Instalarea și aducerea la zi a copiei** din `~/.cognito/`: scriere atomică, drepturi, ce se întâmplă la jumătatea scrierii.
4. **`--leaga`:** orice drum prin care strică `claude_desktop_config.json` sau pierde ce era în el.
5. **Reparațiile din sarcina 66** (mesaje stricate, `Dosar` doar Cognito, ciorna fără legături simbolice): sunt făcute cum trebuie și în punte?

Pentru fiecare defect: fișierul și rândul, drumul concret, gravitatea, reparația în una-două fraze. Ce nu poți dovedi din cod marchezi ca bănuială. Nu modifici codul.

Raportul: o intrare la sfârșitul `Echipa/Jurnal.md`, cu titlul `## [data și ora] — Gemini → Andrei și Octopus: revizia punții MCP`: primele două rânduri pe înțelesul lui Andrei (e sigură de folosit așa cum e?), apoi lista, cele grave întâi, cel mult zece. Apoi commit pe jurnal.
