Sarcina 356 (Claude): lotul Apis are acum `acoperire` structurată. Commit ffadfc9 pe main (Sistem/apis.py, Sistem/test_apis.py nou).
- `apis.py lot "Genetică medicală" --surse "…" --sursa pascanu2005 --pagini 51-57 [--sursa pascanu2005 --pagini 58-78]` → `acoperire: [{"sursa", "pagina_de", "pagina_la"}, …]`. `51` = o pagină; se acceptă `-` sau `–`. Sursa e verificată în `surse` din cognito.db (citire, doar-citire). Perechile se potrivesc în ordinea dată.
- Un lot nou fără perechi → EROARE, cu exemplul comenzii. Un lot gol reluat trece fără perechi doar dacă are deja acoperire. `--reface` păstrează acoperirea dacă nu dai alta.
- `apis.py lot "Genetică medicală" --nr 6 --sursa pascanu2005 --pagini 51-57` pune sau înlocuiește acoperirea lotului 6. Elementele rămân neatinse. Merge și cu `--surse` (descrierea), dar nu cu `--reface` sau `--presupune`.
- `apis.py loturi` arată „— Pașcanu 2005, p. 51–57; Bănescu 2015, p. 5 —” înaintea textului `surse`. Numele = ultimul cuvânt al primului autor, plus anul. Fără cognito.db apare id-ul sursei.
- Cerința „lot nou ⇒ acoperire” stă în comanda `lot` (`cere_acoperire=True`), nu în `lot_nou` ca bibliotecă. Altfel picau 7 probe vechi din test_scripturi_date.py, care apelează `lot_nou` direct.
- Probe: înainte 102 OK (test_registru, test_pregateste, test_scripturi_date). După: 110 OK, cu cele 8 noi din `cd Sistem && python3 -m unittest test_apis` (acoperire, lipsă, sursă inexistentă, pagini greșite, --nr, --reface, loturi, registru vechi neschimbat).
- Probă pe o copie a datelor reale în /tmp: --nr pe loturile 6 și 7 a pus acoperirea și elementele au rămas identice. registru_apis.json real nu a fost atins.
- Deschis: Octopus pune acoperirea loturilor vechi cu `--nr`. Progres citește `acoperire` într-o lucrare următoare.
- Protocol: Apis v1.36 §6 descrie deja comanda. Ar mai putea pomeni `--nr N` pentru loturile vechi (de hotărât de Octopus).
