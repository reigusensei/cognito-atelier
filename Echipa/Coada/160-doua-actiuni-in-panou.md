Lucrător: claude
Fel: cod
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Depinde de: 158, 159

# Sarcina 160: „oprește doar lucrarea asta”, „arhivează jurnalul acum” și acțiunile MCP doar la Octopus

Citești: din `Echipa/dirijor.py`: `Panou.argumente`, `Panou.actioneaza`, `ACTIUNI_PANOU`, `reia`, `inchide`, `fara_rulare`, `opreste_la_eroare`; din `Echipa/mcp_cognito.py`: `actiune` și uneltele `reia`, `inchide`; `Echipa/panou.html`, lista cozii; raportul sarcinii 158 din `Echipa/Jurnal.md`.

**De ce (Andrei, 12.12, 17:22).** Pe 12.12, o lucrare blocată a ținut locul lui Claude 15 minute; din panou și din MCP se putea doar opri toată coada, iar `reia` și `inchide` răspundeau „rulează acum”. Rotirea jurnalului nu se poate porni decât din Terminal. Iar regula „Pornirile” (doar Octopus pornește și oprește lucrări) e ținută azi doar de protocol, nu și de unealtă.

1. **„Oprește lucrarea”** (panou: buton la fiecare lucrare care rulează, cu confirmare; MCP: unealta `opreste_sarcina`, cu numărul): oprește doar jobul acelei lucrări (procesul ei și copiii lui), fără să atingă restul cozii. Lucrarea ajunge la „De decis” ca oprită de Andrei, cu „poate avea scrieri” după aceleași reguli ca o cădere; dacă ținea banda de date, paza datelor se face înainte ca banda să fie dată altcuiva. Veghea nu se poate opri așa.
2. **„Arhivează jurnalul acum”** (panou: un buton, cu confirmare, care arată întâi ce ar muta, din `--proba`; MCP: unealta `roteste_jurnalul`, cu `proba` implicit adevărat): cheamă `roteste-jurnalul` și întoarce textul rezultatului. **Rotirea rămâne doar la cerere** (decizia lui Andrei, 12.12, 18:14, după verdictul „nu” din sarcina 158): veghea nu mai rotește niciodată singură, nici după o rotire de mână reușită (scoți `roteste_la_veghe` din trecerea veghei sau îl lași să facă doar commitul rămas și recuperarea din `jurnal-vechi`). Pentru că pierderile găsite de Codex cer un scriitor în timpul rotirii, rotirea la cerere refuză, cu motivul spus, și când `Jurnal.md` s-a schimbat în ultimele 2 minute, pe lângă cazurile în care refuză deja (o sarcină rulează sau e gata să pornească). Fișierele din `Coada/stare/jurnal-vechi/` nu se mai șterg după 24 h: se păstrează până la următoarea rotire reușită, care întâi recuperează din ele.
3. **Acțiunile din MCP, doar la Octopus** (regula „Pornirile” din `Protocoale/Sistem_echipa.md`, Andrei, 12.12, 17:31). Serverul MCP Cognito primește un mod „doar citire”, în care oferă numai uneltele care nu schimbă nimic (`stare`, `sarcina`, `jurnal`) și refuză restul chiar dacă sunt chemate. Afli cum e legat fiecare client (sarcinile 55, 60 și 66: Claude Code, Codex, Claude Desktop și puntea din `~/.cognito/`) și faci ca legăturile lui Codex și ale sesiunilor Claude Code din coadă să fie „doar citire”; legătura folosită de Octopus (puntea) și panoul lui Andrei rămân întregi. Ce nu poți schimba din sandbox (fișiere de configurare din afara folderului) lași ca pași exacți în raport, pe care îi face dirijorul la `--leaga` sau Andrei o singură dată.
4. Aceleași paze ca la celelalte acțiuni (lista închisă, codul paginii, originea); uneltele MCP sunt marcate ca acțiuni care cer acordul lui Andrei.

Probele, pe o copie: oprirea unei lucrări false care rulează lasă celelalte joburi neatinse și eliberează banda agentului; oprirea uneia care ține banda de date; `reia` după oprire merge; rotirea de probă nu scrie nimic; rotirea la cerere refuză cu jurnalul schimbat acum un minut; veghea nu rotește singură nici după o rotire de mână; serverul în modul „doar citire” nu oferă și refuză acțiunile. Testele vechi trec. Nu atingi datele și nici protocoalele; rândurile pentru Ghid (panoul) le descrii în raport. Lucrezi după `_comun.md`.
