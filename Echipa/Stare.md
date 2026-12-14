# Stare Cognito

**De făcut de Andrei** — Nimic.

**De decis de Octopus**

- **Coada așteaptă:** Nu mai sunt sarcini de pornit. Poți porni o ciornă sau adăuga o sarcină. · Cod pentru trimitere: `1d60740bc751`.
- **Claude e liber de la 19:27, cu cotă multă** (5 h: 68% · săpt.: 40%). Octopus alege dacă îi dă ceva din `Echipa/De_facut.md`. (regula „Agentul liber”) · Cod pentru trimitere: `b72c55106407`.
- **GPT/Codex e liber de la 19:31, cu cotă multă** (săpt.: 77%). Octopus alege dacă îi dă ceva din `Echipa/De_facut.md`. (regula „Agentul liber”) · Cod pentru trimitere: `2c32651c743b`.

Actualizată la 14.12.2026 22:01.

- Coada/stare ocupă 414.4 MiB. Niciun fișier curățat până acum.
- Grile (SQLite, 22:01:29 +0200) — 681 verificate, 3 nesigure.
- Cerințe — 648/651 cu itemi verificați, 15 testate, 0 confirmate.
- Încercări: 17 azi · 290 în 7 zile.
- Loturi Apis (Tyto, 22:01:30 +0200)
  - în pauză (1) Farmacologie #1.
  - deschis (2) Genetică medicală #1, Genetică medicală #2.
  - în așteptare (24) Genetică medicală #3, Genetică medicală #4, Genetică medicală #5, Genetică medicală #6 și altele.
- Predări (22:01:30 +0200) — nicio fișă.

| Agent | Acum | Ultima sarcină terminată | Tokeni azi · 7 zile | Cotă rămasă |
|---|---|---|---|---|
| Claude | liber | `398-selectia-nevazutele-intai` · publicat (19:27) · model claude-opus-5-5 (din tabel, fel cod) | 91.5 M · 877.2 M | 5 h: 68% (reset 15.12 00:20) · săpt.: 40% (reset 20.12 10:00) |
| GPT/Codex | liber | `399-reverificarea-ideilor-de-invatat` · publicat (19:29) · model implicit | 139.6 M · 666.5 M | săpt.: 77% (reset 19.12 20:44) |
| Gemini/agy | liber | `207-verificarea-202-si-206` · publicat (13.12 04:42) · model implicit | 23.9 M · 148.2 M | săpt.: 5% (reset 17.12 14:26) |
| Model local | liber | `139-apis-local-banescu-p5-54` · publicat (12.12 18:06) · model apis-local-v2:latest | 0 · 417 k (doar coada) | locală, fără cotă |

RTK în coadă: 5549 comenzi, 2.6 M tokeni la intrare, 1.1 M scutiți (41%).

Banda de date: liberă.

**Ultimele lucrări, pe scurt**

- 19:56 · GPT/Codex · Reverificarea ideilor de învățat după reparația 398; la „da”, dirijorul instalează Cognito.app: „Sigur / ghicesc”, rundele amestecate cu nevăzutele întâi și vocabularul în „trecut” se instalează când închizi Cognito. După instalare, redeschizi aplicația. Cognito s-a instalat din nou. Capturile de ecran ale aplicației sunt în Echipa/Imagini.
- 18:48 · GPT/Codex · Instalarea lecturii noi (commit b097306, scris de Codex la cererea lui Andrei), acum: Lectura nouă, organizată pe materii, cu căutare și filtre, se instalează când închizi Cognito. După instalare, redeschide aplicația. Cognito s-a instalat din nou. Capturile de ecran ale aplicației sunt în Echipa/Imagini.
- 18:19 · dirijorul · Pașcanu, capitolul 1: Pașcanu, capitolul 1: explicațiile sunt în aplicație
- 18:19 · GPT/Codex · Importul explicațiilor rescrise din Pașcanu 2005, capitolul I (p. 7–20), după reverificare: Explicațiile grilelor din Pașcanu, capitolul I (p. 7–20), sunt rescrise în aplicație și arată de ce răspunsul e corect și unde e capcana.
- 18:09 · închisă de Andrei · Verificarea de la alt furnizor a ideilor de învățat (389, 390, 391); la „da”, dirijorul instalează Cognito.app: Lucrarea a fost închisă fără rezultat nou; nu ai nimic de făcut.

- **Coada Pueue** (Running, ambele benzi, pornire automată, veghe activă, 22:01:29 +0200): #388 392-verificarea-ideilor-de-invatat — Failed; #366 367-verificarea-lotului-semnalarilor — Failed; #308 352-verificarea-progresului — Failed; #18 265-banescu-2015-intra-in-registru · scriere — DependencyFailed; alte sarcini — 170.
- **Consum coadă, ultimele 7 zile** — 1199016115 tokeni în 518 rulări (agy 74714805, claude 642133292, codex 481751107, ollama 416911), 41 fără număr de tokeni.
- **Consum pe model, 7 zile** — agy/implicit 38× 55.3 M (6.8 M fără cache), 194 min, săpt. −0.7%/rulare; agy/necunoscut 21× 19.4 M (2.2 M fără cache), 94 min, cota nu se știe; claude/claude-opus-5-5 195× 543.5 M (24.7 M fără cache), 1596 min, 5 h −4.2%/rulare, săpt. −0.5%/rulare; claude/necunoscut 28× 43.0 M (2.1 M fără cache), 77 min, cota nu se știe; claude/claude-sonnet-5-5 18× 12.3 M (1.7 M fără cache), 36 min, 5 h −4.0%/rulare, săpt. −1.0%/rulare; claude/claude-fable-5-2 6× 43.0 M (1.3 M fără cache), 138 min, cota nu se știe; claude/claude-haiku-5-5 4× 289 k (289 k fără cache), 2 min, cota nu se știe; codex/implicit 150× 417.9 M (16.2 M fără cache), 960 min, 5 h −11.2%/rulare, săpt. −0.5%/rulare; codex/gpt-6.2-sol 23× 54.9 M (2.3 M fără cache), 116 min, săpt. −0.0%/rulare; codex/necunoscut 19× 8.9 M (154 k fără cache), 96 min, cota nu se știe; ollama/implicit 12× 160 k, 113 min; ollama/apis-local-v2:latest 4× 256 k, 135 min. Detalii: `dirijor.py consum-modele`.
