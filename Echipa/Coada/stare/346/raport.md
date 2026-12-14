# Sarcina 346: „Schimbă bibliografia” ordonată și grupată pe carte

- **Commit** `8fd715b` „Ordonează și grupează bibliografia pe carte” în `../Tyto-nou` (ramura `interfata-noua`). Fișiere: `fisiere.js`, `nou.html`, `test_grile.cjs`, `test_nou.cjs`.
- `fisiere.js`, `citesteRegistru`: profilurile ies cu SELECT-ul cerut (sursă → prima pagină → nume) și au câmpul nou `sursa` (MIN(pc.sursa)). Doar citire, baza neschimbată.
- `nou.html`: `etichetaSursei` + `grupeProfiluri` înainte de `showStart`; `#profil` are „Toată bibliografia” prima, în afara grupurilor, apoi câte un `<optgroup>` pe sursă, „Alte” la sfârșit pentru profilurile fără sursă.
- **Eticheta „autor_scurt an”:** tabelul `surse` nu are coloana `autor_scurt`, așa că o derivez la afișare: numele de familie al primului autor + an („Ionela Pașcanu, …” 2005 → „Pașcanu 2005”, „Bănescu 2015”).
- **De știut:** ordinea pe sursă e după id-ul sursei, cum cere SELECT-ul, deci pe datele reale grupul „Bănescu 2015” vine înaintea lui „Pașcanu 2005”. În grupul Pașcanu, „Toată cartea” și „Examen până la p. 79” încep de la p. 1 sau 7, deci vin înaintea capitolelor. Index.html (Tyto vechi) citește aceeași `fisiere.js`: lista lui (fără grupuri) are acum aceeași ordine.
- **Probe noi:** `test_grile.cjs`: ordinea din `citesteRegistru` cu 4 profiluri adăugate pe copie (două surse, pagini amestecate, unul fără conținut). `test_nou.cjs`: grupurile din select („Proba 2005”, „Referință 2010”, „Alte”). În `test_grile` am schimbat așteptarea veche a ordinii („Toată proba” e acum înaintea lui „Genetică, examen LP”, fiindcă e fără pagină, adică 0).
- **Teste înainte → după** (copii în `$TMPDIR`, `registru.py` copiat ca la 341): `test_grile` (index.html) 103 → 104 OK; `test_nou` 156/156 → 158/158 (+1 proba nouă, +1 proba „tastele A–D” care apare doar uneori, cum e notat la 341); `test_paritate` 3/3 → 3/3; `test_registru.py` 137 OK.
- `test_electron_nou.cjs` nu pornește în sandbox (Mach port rendezvous: Permission denied). Rămâne pentru dirijor, după instalare.
- `./construieste-nou.sh --fara-instalare` → `~/.tyto-nou-build/app/out/Cognito-darwin-arm64/Cognito.app`. Nimic scris în `Sistem/`. Nu e nevoie de schimbări de protocol.
