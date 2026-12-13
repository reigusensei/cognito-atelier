Lucrător: claude
Efort: medium
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Depinde de: 62

# Sarcina 66: MCP Cognito întărit după revizia GPT; commitul jurnalului pentru Codex îl face dirijorul

Citești: din `Echipa/Jurnal.md`, intrarea „GPT → Andrei și Octopus: revizia MCP Cognito” (11.12, 23:40); `Echipa/mcp_cognito.py`; din `Echipa/dirijor.py`, `sarcina` (câmpul `Dosar`) și drumul de după o sarcină `codex` cu text liber. Dacă puntea din sarcina 60 are cod propriu pentru aceleași mesaje, reparațiile de la punctul 1 se aplică și acolo.

**De ce.** GPT a citit serverul MCP și a găsit patru lucruri de reparat. Tot atunci, sarcina lui a ajuns la „De decis de Andrei” doar pentru că sandboxul lui Codex nu scrie în `.git`: raportul era scris, commitul nu s-a putut face.

1. **MCP, din revizie:**
   a. `sarcina_noua` cu `Dosar` îndreptat în afara lui Cognito (de exemplu `..`) e acceptată. Se acceptă doar dosarul Cognito; orice altceva se refuză cu mesaj limpede.
   b. Un `tools/call` cu `name` care nu e șir, un `id` cu surogat Unicode izolat și un JSON cu imbricare prea adâncă opresc serverul. Mesajul se validează (tipuri, mărime, adâncime), iar `TypeError`, `UnicodeEncodeError` și `RecursionError` se întorc ca erori JSON-RPC; serverul rămâne în picioare.
   c. Scrierea ciornei: componentele drumului se deschid fără a urma legături simbolice, ca dosarul `ciorne/` să nu poată fi redirecționat între verificare și scriere.
2. **Commitul pentru Codex:** după o sarcină `codex` încheiată cu `REZULTAT: făcut`, dacă singurele fișiere schimbate sunt cele pe care sarcina avea voie să le schimbe, dirijorul face commitul din afara sandboxului, cu titlul sarcinii. Altfel rămâne „De decis”, ca acum. `_comun.md`: Codex nu mai încearcă el commitul.

**Ce nu intră:** unelte noi, schimbări în panou.

Teste: câte o probă pentru fiecare intrare stricată de la 1b (serverul răspunde și continuă), refuzul lui `Dosar: ..`, ciorna cu dosarul înlocuit de o legătură simbolică, commitul făcut de dirijor după un Codex simulat și cazul în care rămâne „De decis”. Testele vechi trec. Lucrezi într-un worktree și aduci schimbările pe `main` după `_comun.md`. Raportul în jurnal.
