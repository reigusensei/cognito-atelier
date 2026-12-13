Lucrător: claude
Efort: medium
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Depinde de: 117

# Sarcina 118: reparațiile din revizia punții MCP (cele nouă observații ale lui Gemini)

Citești: din `Echipa/Jurnal.md`, intrarea „Gemini → Andrei și Octopus: revizia punții MCP” (12.12, 01:33), cu rândurile din `Echipa/punte_mcp.py`, `Echipa/mcp_cognito.py` și `Echipa/dirijor.py` pe care le numește.

**De ce.** Gemini spune că pe un Mac cu un singur cont puntea e sigură așa cum e, dar a găsit nouă locuri de întărit. Le închidem cât sunt proaspete.

Pentru fiecare: proba care pică, apoi reparația cea mai mică; dacă nu se reproduce, nu schimbi codul și spui de ce.

1. Alt utilizator al Mac-ului poate citi codul panoului din pagina servită pe `127.0.0.1` și poate trimite acțiuni. Repari doar dacă se poate fără să strici folosirea panoului din browserul lui Andrei; altfel descrii în raport ce ar cere.
2. `instaleaza_punte` nu verifică tipul, proprietarul și drepturile fișierelor din `~/.cognito/` și cade la un `cod` cu UTF-8 stricat.
3. Un socket fals pus la `mcp.sock` înaintea panoului; puntea nu verifică al cui e socketul.
4. Codul de acces nu se schimbă la repornire și e recitit de pe disc, fără pază la legături simbolice.
5. `--leaga` lasă copia de siguranță lizibilă altor conturi și o suprascrie la a doua rulare.
6. `--leaga` rulat din `Echipa/`, pe o legătură simbolică sau cu aplicația deschisă poate strica `claude_desktop_config.json`.
7. `NaN` și `Infinity` trec de validare și dau JSON nevalid la ieșire.
8. `params` și `arguments` de tip greșit, dar „goale”, sunt luate drept `{}`.
9. Fire și conexiuni nelimitate; limita de mărime diferă între punte (4 MB) și server (1 MB).

Nu atingi `~/.cognito/` real în probe. Schimbarea codului de acces nu are voie să rupă puntea deja legată în Claude Desktop: dacă Andrei ar trebui să ruleze din nou ceva, spui exact ce, în `PENTRU ANDREI:`.

Raportul în jurnal, pe puncte. Lucrezi într-un worktree și aduci schimbările pe `main` după `_comun.md`.
