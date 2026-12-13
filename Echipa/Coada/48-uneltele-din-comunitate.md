Lucrător: agy
Efort: medium
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 48: uneltele din comunitate — citirea candidaților, fără instalare

Excepție de la regulile comune: nu instalezi nimic, nu rulezi scripturi luate de pe internet și nu modifici niciun fișier în afară de `Echipa/Jurnal.md`. Ai nevoie de acces la web; dacă nu-l ai, te oprești cu `REZULTAT: nefăcut — fără acces la web`.

Citești: `Echipa/De_facut.md`, firul 1 (pașii 4, 5 și 7); din `Echipa/Coada/_comun.md`, primele rânduri, ca să știi cum arată o sarcină din coadă.

**De ce.** Andrei vrea în firul 1 tot ce ține de AI și e făcut deja de comunitate: afișare, control, consum, legături externe. Agenții Cognito nu lucrează într-o fereastră deschisă de om: îi pornește un script (`claude -p`, `codex exec`, `agy`), câte o sesiune pe sarcină. Înainte ca Andrei să instaleze ceva pe Mac, cineva trebuie să citească ce face fiecare unealtă.

Candidații (cauți depozitul oficial al fiecăruia și citești README-ul și scriptul de instalare):
- consum: Claude Token Optimizer (`nadimtuhin/claude-token-optimizer`), Token Optimizer (`alexgreensh/token-optimizer`), RTK (Rust Token Killer);
- alegerea modelului: better-model (npm), `alexei-led/claude-router`, `mralexivy/AutoMode`;
- afișare: CodexBar (`steipete/CodexBar`);
- legături externe: Promptfoo; un server MCP pentru PubMed;
- cel mult două unelte pe care le găsești tu și care se potrivesc mai bine decât cele de sus.

Pentru fiecare, pe un rând de tabel: ce instalează și unde; ce cod rulează la fiecare comandă sau mesaj (hook-uri, proxy); dacă merge în sesiunile fără fereastră pornite de un script; licența și ultima activitate; cum se scoate; cum s-ar proba pe contorul nostru (`Echipa/Consum.tsv`: aceeași sarcină, cu și fără); verdictul tău: „probă”, „nu” sau „mai târziu”, cu motivul într-o propoziție. Cifrele de economie din README le treci ca afirmații ale autorilor, nu ca fapte.

Raportul: o intrare la sfârșitul `Echipa/Jurnal.md`, cu titlul `## [data și ora] — Gemini → Andrei și Octopus: uneltele din comunitate`, cu tabelul și cel mult cinci rânduri de concluzie. Apoi `git add Echipa/Jurnal.md && git commit -m "Jurnal: uneltele din comunitate (Gemini)"`.
