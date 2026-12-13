Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 36 (ciornă, nepornită): producția unui capitol în puține apeluri și linterul grilelor

Stă în `Coada/ciorne/`, deci dirijorul n-o ia. Pornește doar după acordul lui Andrei, mutată în `Coada/`.

Citești: `Echipa/dirijor.py` (`cli`, `cli_verificare`, `_ruleaza`, `rezultat_etapa`), `Sistem/pregateste.py`, `Sistem/importa.py` (`--proba`) și `Echipa/Import/FISA.md`.

**De ce.** Producția capitolului XII (sarcina 28, agy): 75 de pași, 28 de apeluri la model, 3.065.940 de tokeni, din care 2.803.946 citiți din cache, 176.192 intrare nouă, 56.049 ieșire. Șase capitole au luat cam 30% din cota săptămânală Gemini. Modelul citește pachetul, scrie `capitol.json` din bucăți și rulează `importa.py --proba` de mai multe ori, iar fiecare pas retrimite tot contextul.

1. **Producția în apeluri fără unelte,** ca la verificare (sarcina 13). Dirijorul rulează `pregateste.py`, pune în prompt `instructiune.md`, `pachet.md` și FISA, cere JSON pe schemă și scrie el `capitol.json`. Rulează el `importa.py --proba`; la erori retrimite doar lista lor, de cel mult două ori, apoi aplică. Dacă un capitol nu încape într-un răspuns, îl împarți pe feluri de conținut (cerințe și grile; termeni Apis; date), cu câte un apel. Măsori întâi cât poate întoarce `agy` într-un răspuns.
2. **Tip nou de sarcină:** `Tip: productie`, cu `Sursa:`, `Pagini:` și `Profil:` în antet, ca fișierul sarcinii să nu mai repete instrucțiunile. Sarcinile vechi, cu text liber, merg ca până acum.
3. **Linter în `importa.py --proba`,** fără model. Avertizează, pe grilă: trimitere la carte, tabel, figură sau pagină în enunț; negație în enunț; cuvinte absolute doar în variantele greșite; variantele corecte mult mai lungi decât cele greșite. Avertismentele ajung la model odată cu erorile, la retrimitere. Pe cele 442 de grile de acum, sondajul Octopus din 11.12 a găsit: cuvinte absolute în 89 de variante greșite față de 20 corecte; 38 de grile cu variantele corecte de peste 1,5 ori mai lungi. Niciun enunț nu trimite la carte și niciunul nu e formulat prin negație.
4. **Măsurătoarea.** Refaci pe o copie capitolul XIII sau XII și pui în raport, lângă cifrele de mai sus: apelurile, intrarea nouă, cache-ul, ieșirea și câte grile trec verificarea.

**Ce nu intră:** schimbări în conținutul deja importat, alt orchestrator, MCP.

Lucrezi într-un `git worktree` și aduci schimbările doar când coada e goală. Testele pe copii, cu lucrători simulați; toate testele vechi trec. Raportul în jurnal, după `_comun.md`.
