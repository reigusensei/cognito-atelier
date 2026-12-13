# Stare Cognito

**De decis de Andrei:**

- **Claude e liber de la 12:13, cu cotă multă** (5 h: 67% · săpt.: 98%). Îi dai ceva din `Echipa/De_facut.md` sau rămâne liber? (regula „Agentul liber”)
- **GPT/Codex e liber de la 10:35, cu cotă multă** (săpt.: 90%). Îi dai ceva din `Echipa/De_facut.md` sau rămâne liber? (regula „Agentul liber”)
- **Gemini/agy e liber de la 04:42, cu cotă multă** (săpt.: 14%). Îi dai ceva din `Echipa/De_facut.md` sau rămâne liber? (regula „Agentul liber”)
- Ramura `sarcina-144` a lui `144-reparatii-dupa-verificarea-119` (fără copie de lucru) n-a fost ștearsă: ramura `sarcina-144` are lucru care nu e în `main`: 6 fișiere diferă (de exemplu `Echipa/Jurnal.md`). O aduci pe `main` sau o arunci; până atunci rămâne.

Actualizată la 13.12.2026 12:18.

- Grile (SQLite, 12:18:41 +0200) — 456 verificate, 0 nesigure.
- Cerințe — 425/425 cu itemi verificați, 13 testate, 0 confirmate.
- Încercări: 0 azi · 271 în 7 zile.
- Loturi Apis (Tyto, 12:18:42 +0200)
  - în pauză (1) Farmacologie #1.
  - deschis (2) Genetică medicală #1, Genetică medicală #2.
  - în așteptare (12) Genetică medicală #3, Genetică medicală #4, Genetică medicală #5, Genetică medicală #6 și altele.
- Predări (12:18:42 +0200) — nicio fișă.

| Agent | Acum | Ultima sarcină terminată | Tokeni azi · 7 zile | Cotă rămasă |
|---|---|---|---|---|
| Claude | liber | `246-reparatii-dupa-239` · publicat (10:29) · model claude-opus-5-5 | 152.5 M · 677.5 M | 5 h: 67% · săpt.: 98% |
| GPT/Codex | liber | `247-reverificarea-246` · publicat (10:35) · model implicit | 205.2 M · 406.9 M | săpt.: 90% (reset 19.12 20:44) |
| Gemini/agy | liber | `207-verificarea-202-si-206` · publicat (04:42) · model implicit | 2.4 M · 124.0 M | săpt.: 14% (reset 17.12 14:26) |
| Model local | liber | `139-apis-local-banescu-p5-54` · publicat (12.12 18:06) · model apis-local-v2:latest | 0 · 417 k (doar coada) | locală, fără cotă |

RTK în coadă: 3587 comenzi, 1.7 M tokeni la intrare, 603 k scutiți (36%).

Banda de date: liberă.

**Ultimele lucrări, pe scurt**

- 12:15 · închisă de Andrei · Reverificarea de la alt furnizor a planului mutării corectat (250): Lucrarea a fost închisă fără rezultat nou; nu ai nimic de făcut.
- 12:14 · închisă de Andrei · Reverificarea de la alt furnizor a ieșirii fără atelier din scriptul…: Lucrarea a fost închisă fără rezultat nou; nu ai nimic de făcut.
- 11:24 · închisă de Andrei · Verificarea de la alt furnizor a lucrărilor 215 (graficele din panou)…: Lucrarea a fost închisă fără rezultat nou; nu ai nimic de făcut.
- 11:04 · GPT/Codex · Reverificarea de la alt furnizor a reparațiilor 244 (proba de după…: Mai sunt două lucruri de corectat înainte de aplicare: verificarea poate lăsa fișiere în urmă, iar refacerea poate scoate o modificare recentă din istoricul lucrărilor. Corecțiile îi revin lui Octopus.
- 10:35 · GPT/Codex · Reverificarea de la alt furnizor a reparațiilor 246 (ora, scrierile…: Poți aplica reparația orei. Mai sunt probleme la recuperarea rapoartelor și la verificarea cheilor.

- **Coada Pueue** (Paused, ambele benzi, pornire manuală, stare salvată la 13.12.2026 12:18:41 +0200): #543 249-reverificarea-248 — Failed; #539 223-verificarea-220 — Failed; #535 219-verificarea-215-218 — Failed; #348 143-apis-local-banescu-p205-250 — Failed; alte sarcini — 232.
- **Consum coadă, ultimele 7 zile** — 835039932 tokeni în 304 rulări (agy 74714805, claude 445413217, codex 314494999, ollama 416911), 18 fără număr de tokeni.
- **Consum pe model, 7 zile** — agy/implicit 38× 55.3 M (6.8 M fără cache), 194 min, săpt. −0.7%/rulare; agy/necunoscut 21× 19.4 M (2.2 M fără cache), 94 min, cota nu se știe; claude/claude-opus-5-5 106× 358.5 M (14.1 M fără cache), 1086 min, 5 h −3.0%/rulare, săpt. −0.0%/rulare; claude/necunoscut 28× 43.0 M (2.1 M fără cache), 77 min, cota nu se știe; claude/claude-fable-5-2 6× 43.0 M (1.3 M fără cache), 138 min, cota nu se știe; claude/claude-sonnet-5-5 5× 663 k (369 k fără cache), 4 min, cota nu se știe; claude/claude-haiku-5-5 4× 289 k (289 k fără cache), 2 min, cota nu se știe; codex/implicit 59× 305.1 M (8.6 M fără cache), 657 min, 5 h −11.2%/rulare, săpt. −0.8%/rulare; codex/necunoscut 19× 8.9 M (154 k fără cache), 96 min, cota nu se știe; codex/gpt-6.2-sol 2× 465 k (60 k fără cache), 1 min, cota nu se știe; ollama/implicit 12× 160 k, 113 min; ollama/apis-local-v2:latest 4× 256 k, 135 min. Detalii: `dirijor.py consum-modele`.
