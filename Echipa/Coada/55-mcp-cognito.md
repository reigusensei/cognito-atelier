Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Depinde de: 57

# Sarcina 55: MCP Cognito — coada văzută și condusă ca unelte, din orice asistent

Citești: din `Echipa/dirijor.py`, acțiunile panoului (lista fixă de comenzi, din sarcina 47) și scrierea lui `tablou.json`; `Echipa/Coada/_comun.md`; antetul a două sarcini din `Echipa/Coada/` ca model. Dacă la sfârșitul acestui fișier există secțiunea „Observațiile celui de-al doilea cititor”, ții cont de ele unde nu contrazic sarcina și spui în raport ce ai făcut cu fiecare.

**De ce.** Octopus lucrează din chat, într-o mașină separată: vede fișierele, dar nu poate rula `dirijor.py` pe Mac. De aceea Andrei a lipit azi comenzi în Terminal. Panoul i-a dat lui Andrei butoane; MCP Cognito le dă asistenților aceleași acțiuni, ca unelte.

1. **Serverul:** `Echipa/mcp_cognito.py`, MCP prin stdio, scris doar cu biblioteca standard Python (fără pachete de instalat). Verifici versiunea de protocol pe care o cer Claude Desktop și Claude Code instalate pe acest Mac și o scrii în raport.
2. **Unelte de citit:** `stare` (ce e în `tablou.json`: agenții, cotele, coada, ce așteaptă decizia lui Andrei, ultimele lucrări), `sarcina` (antetul, starea și rândul pentru Andrei ale unei sarcini), `jurnal` (titlurile ultimelor N intrări și, la cerere, o intrare întreagă).
3. **Unelte de acțiune**, aceleași ca butoanele panoului și prin aceeași listă fixă de comenzi: pornește coada, oprește coada, pornește o ciornă, reia, reia după control, închide cu motiv. În plus `sarcina_noua`: scrie o ciornă în `Echipa/Coada/ciorne/` din antet și text, doar dacă dirijorul o poate citi ca sarcină; nu o pornește.
4. **Paza:** nicio unealtă nu rulează comenzi libere și nu scrie în afara `Echipa/Coada/ciorne/`. Uneltele de acțiune sunt marcate ca atare în descriere, ca aplicația să ceară acordul lui Andrei la fiecare apel.
5. **Legarea:** scrii în raport, gata de copiat, blocul de configurare pentru Claude Desktop și comanda pentru Claude Code (`claude mcp add …`). Nu modifici tu configurările din afara folderului.
6. **RTK:** Andrei a instalat azi RTK (`rtk init -g`). La sfârșit rulezi `rtk gain` și pui cifrele în raport; spui dacă vreo comandă rescrisă de RTK ți-a ascuns ceva de care aveai nevoie.

**Ce nu intră:** alt orchestrator, unelte care ating `Sistem/`, schimbări în panou.

Teste: o probă care pornește serverul ca proces, face `initialize`, `tools/list` și `tools/call` pentru `stare` și pentru o acțiune pe o copie (`--dosar`), și verifică refuzul unei ciorne care nu se poate citi. Testele vechi trec. Lucrezi într-un worktree și aduci schimbările pe `main` după `_comun.md`. Raportul în jurnal.

## Observațiile celui de-al doilea cititor
- **Riscuri pentru date/Mac:** `sarcina_noua` trebuie să refuze suprascrierea fișierelor existente și orice cale cu `..` sau în afara `Echipa/Coada/ciorne/`; pentru confirmarea acțiunilor în client nu ajunge textul din descriere — setează și `annotations` MCP (`readOnlyHint: false` pe acțiuni, `true` pe citiri).
- **Neprobabil în sandbox:** citirea versiunii din Claude Desktop (aflat în afara workspace-ului) și conectarea reală din Claude Desktop/Code nu se pot proba din sandbox; serverul ar trebui să negocieze versiunea cerută de client la `initialize` (ex. `2025-03-26` / `2024-11-05`).
- **Neprobabil (RTK):** `rtk gain` poate fi blocat de sandbox și raportează global pe Mac, nu izolat pe această sarcină — notează explicit în raport dacă comanda a eșuat sau include alte sesiuni.
- **Lipsește ca să nu se revină la Terminal:** Claude Desktop pornește serverele MCP fără `PATH`-ul de shell; `mcp_cognito.py` (și blocul de configurare din raport) trebuie să includă `/opt/homebrew/bin` și `~/.local/bin` pentru `pueue`/`dirijor.py`, `stare` să reîmprospăteze sau să arate vechimea lui `tablou.json`, iar raportul să precizeze că MCP stdio merge din Claude Desktop/Code, nu din browser (`claude.ai`).
- **În plus:** punctul 6 (`rtk gain`) nu ține de serverul MCP și amestecă două verificări; păstrează-l doar ca raportare opțională, fără să întârzie sau să blocheze sarcina.
