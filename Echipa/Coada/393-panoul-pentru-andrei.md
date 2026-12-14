Eligibili: codex, claude
Fel: cod
Efort: high
Prioritate: sistem
Depinde de: 368
Dosar: ~/Desktop/Medicina/Atelier
Schimbă: Echipa/dirijor.py, Echipa/panou.html, Echipa/test_dirijor.py, Echipa/test_panou_oprire.py, Echipa/test_sfat_panou.py, Echipa/Atelier.md

# Sarcina 393: Panoul pentru Andrei: pagina implicită în română simplă, fără cifre tehnice; deciziile cozii merg la Octopus, nu la Andrei

Lucrezi după `_comun.md`, în atelier, în copia ta. Nu schimbi logica cozii, doar ce se arată, cui i se adresează un punct și cum se formulează.

**De ce (Andrei, 14.12, 16:57–16:59, cu capturi).** „Astea manuale nu prea au sens, că tot voi îmi ziceți ce să fac, că eu nu le înțeleg. Și datele afișate la fel: majoritatea sunt inutile pentru mine și nu-mi zic nimic.” Cardurile n-au numărul sarcinii, așteptările spun „altceva”, cotele au texte ciudate („rămas la citire”), iar sub fiecare lucrare apar estimări, abateri, tokeni și intervale.

1. **Pagina implicită (Andrei):** trei blocuri, în română simplă, fără termeni de programare și fără numere de sarcini la vedere: (a) **Acum** — ce lucrează fiecare agent, într-o propoziție (titlul întreg al lucrării), și cât mai durează aproximativ („câteva minute” / „sub o oră” / „peste o oră”); (b) **Gata azi** — rândurile „Pentru Andrei” ale lucrărilor publicate (fără „nimic nou”), cele mai noi sus; (c) **De făcut de tine** — doar punctele care chiar cer mâna lui (închide Cognito pentru instalare; o decizie de conținut; o comandă în Terminal), fiecare cu un singur buton sau o singură instrucțiune. Nimic din: estimări, abateri, tokeni, intervale, cote în pp, Git, ramuri, copii, commituri.
2. **Pagina „Detalii” (Octopus):** tot ce e azi pe pagină, neschimbat, pe o filă separată, cu numărul și titlul întreg pe fiecare card, dependența numită (număr + titlu) la așteptări, cotele ca procente sau „necunoscută”.
3. **Cine decide:** punctele de felul „oprită la jumătate”, „reia commitul / fără commit / commit cu tot”, „copia de lucru n-a fost ștearsă”, „ramura are lucru neadus”, „agentul liber” sunt ale lui Octopus: apar la „Detalii” și în `Stare.md` la „De decis de Octopus”; la Andrei ajung doar dacă Octopus le marchează explicit pentru el (prin unealta MCP, cu un rând în română) sau dacă trec 24 de ore fără Octopus. `Stare.md` păstrează ambele liste, cu titlurile „De făcut de Andrei” și „De decis de Octopus”.
4. **Probe:** pagina implicită nu conține cuvintele din lista interzisă (token, estimat, abatere, commit, ramură, worktree, pp); un punct de instalare ajunge la Andrei, unul de commit la Octopus; „Detalii” arată numărul sarcinii.
5. `Atelier.md`: secțiunea panoului, pe scurt.

Raportul: diff-ul pe scurt, testele înainte și după, „panoul trebuie repornit”. `PENTRU ANDREI:` panoul îți arată doar ce rulează, ce e gata și ce ai tu de făcut, în cuvinte simple; restul e sub „Detalii”. Apoi `REZULTAT:`.
