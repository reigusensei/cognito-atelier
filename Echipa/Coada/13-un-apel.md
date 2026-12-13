Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 13: verificarea într-un apel și promovarea automată a grilelor

Citești: `Echipa/dirijor.py` (verificarea: `PROMPT_VERIFICARE`, `PROMPT_CHEI`, `PROMPT_COMPARA`, `pregateste_etapa`, `ruleaza`, `publica`), `Sistem/pachet_verificare.py` (`pregateste`, `dezvaluie`, `aplica`) și, din `Echipa/De_facut.md`, secțiunea „Deciziile din 11.12”.

**De ce.** Verificarea capitolului V (32 de grile, sarcina 11) a făcut 147 de pași într-o sesiune `agy` și a costat 811.110 tokeni: verificatorul citește fișiere și editează `verdicte.json` pas cu pas, iar fiecare pas retrimite contextul.

1. **Un apel pe etapă.** Dirijorul pune în prompt textul din `pachet.md` și atașează imaginile; modelul răspunde o singură dată, cu JSON pe schema lui `verdicte.json`, iar dirijorul scrie fișierul. Modelul nu primește unelte de citire sau de editare. Verifici întâi ce permite `agy` (`agy --help`: schemă JSON, imagini atașate, mod fără unelte); dacă nu permite, o spui în raport și alegi varianta cea mai apropiată. Cele două etape rămân (întâi cheile din sursă, apoi propunerea). La JSON nevalid: o singură retrimitere, doar cu lista erorilor.
2. **Promovarea automată.** Cheia oarbă coincide cu cheia propunerii, verdictul e „ok” și nu există semnale (format, OCR, pagină): dirijorul aplică prin `pachet_verificare.py aplica` (face o singură copie a bazei pe lot). Orice altceva rămâne nesigur și apare în `rezultat.md`, în lista „de arbitrat”, cu motivul. Verificatorul trebuie să fie de la alt furnizor decât producătorul (`generat_de`); altfel sarcina se refuză.
3. **Verificatorul nu mai e doar `agy`.** `Tip: verificare` acceptă `agy`, `claude` sau `codex`, cu regula de la punctul 2.
4. **Consumul.** În `Consum.tsv`: tokenii pe apel și numărul de apeluri.

Testele pe copii; testele vechi trec (`Echipa/test_dirijor.py`, `Aplicatia/test_registru.py`, `Sistem/test_pregateste.py`). `predare.py` nu se dezvoltă. La final, dacă `Echipa/PAUZA` e ridicată, o probă reală: verificarea capitolului VI (`Profil: pascanu2005-c6-profil`, 41 de grile) cu `agy`, cu cifrele ei lângă cele de la capitolul V. Raportul în jurnal, după `_comun.md`, cu textul exact propus pentru Nucleu §3 („Echipa”); protocolul îl modifică Octopus.
