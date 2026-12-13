Doar citire: da
Dosar: ~/Desktop/Medicina/Atelier
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 252: Verificarea de la alt furnizor a livrării de după mutare (ramura aplicare, adusă în atelier)

Lucrezi după `_comun.md`. Excepție: în atelier modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic și nu atingi coada reală sau panoul real. Cognito doar îl citești. Lucrezi pe copii în `/tmp`. Ai cel mult 90 de minute; la termen raportezi ce ai, cu „neverificat” la rest.

**De ce.** Atelierul rulează de azi codul cu care s-a făcut mutarea (`final`, `297abb5`), plus două commituri ale atelierului (ajutorul cu comanda nouă, planul). Lucrul de după mutare a rămas pe clona lui Codex, ramura `aplicare` (`47cc395`, 20 de commituri peste `final`, 19 fișiere din `Echipa/`): sfatul în panou (estimările și agentul propus), motivul adevărat al așteptării, cardurile „De decis”, recuperarea importului, procesele desprinse, `.claude/`, `Eligibili:`/`Verifică:`, limitele pe model, MCP doar citire pentru agenți, rotirea care păstrează rapoartele, `muta_atelier.py` după 248. Regula care se aplică: `~/Desktop/Medicina/Cognito/Protocoale/Sistem_echipa.md`, doar punctul „Verificările și livrările”.

**Candidatul (fix).** `Echipa/Import/livrare-dupa-mutare.patch` (sha256 începe cu `82caa89abe5b3495`): diferența `final..aplicare`, limitată la `Echipa/`, pusă de Octopus peste atelierul de acum. Singurele conflicte au fost două texte de ajutor (în `dirijor.py`, mesajul rotirii jurnalului; în `mcp_cognito.py`, docstringul), rezolvate cu textul din `aplicare` și comanda atelierului (`COGNITO_ROOT=… python3 $HOME/Desktop/Medicina/Atelier/Echipa/…`). Ramura `ora` nu intră: se ciocnește cu `aplicare` în șase locuri din `dirijor.py` și merge la lotul de mărunte.

**Ce faci.**
1. Clonezi atelierul în `/tmp` (`git clone ~/Desktop/Medicina/Atelier`), verifici amprenta patchului și îl aplici (`git apply --check`, apoi `git apply`). Compari cu `git -C ~/Desktop/Medicina/Cognito/Lucru/atelier-175/cognito diff final aplicare -- Echipa` că, în afara celor două texte, nu s-a pierdut și nu s-a adăugat nimic.
2. Rulezi suitele, întâi pe atelierul neschimbat, apoi pe candidat, cu `COGNITO_ROOT` spre o copie din `/tmp` a lui Cognito (doar ce cer testele): `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s Echipa`, plus `test_estimari` și `test_impartire` din rădăcină. Raportezi doar picăturile noi față de atelierul neschimbat.
   Știut de Octopus, dintr-o probă pe Linux: cinci probe noi pică, toate în `ProbeJurnal` (`test_208_adaugarea_intrerupta_se_reia_o_singura_data`, `test_208_raportul_asteapta_rotirea_in_alt_proces`, `test_208_scrierea_pe_inode_initial_dupa_inlocuire_si_sigkill`): procesul pornit de probă refuză cu `AtelierGresit`, pentru că rulează fără `COGNITO_ROOT`. Spui, cu dovadă, dacă e doar proba sau dacă și în folosirea reală (raportul adăugat de un agent din coadă, `adauga-raport`, veghea) codul nou ajunge să ruleze fără `COGNITO_ROOT` și deci refuză.
3. Panoul copiei, pe un port liber, cu o coadă de test și agenți simulați (ca în `Echipa/Atelier.md`, „Probe”): panoul arată sfatul; `mcp_cognito.py --doar-citire` dă `stare` fără scrieri; o lucrare simulată se publică și raportul ei ajunge în jurnal. Dacă sandboxul refuză porturile sau socketurile, scrii „neverificat”.
4. Cauți doar defectele care opresc livrarea: date sau progres pierdute, revenire imposibilă (revenirea e un `git revert` al commitului de livrare în atelier), coada oprită, o funcție esențială stricată (panoul, MCP, publicarea, raportul în jurnal). Fiecare cu pașii de reproducere și proba care pică. Restul, într-un singur rând „pentru lotul de mărunte”.

Raportul în jurnal, cel mult 10 rânduri, cu „dovedit / infirmat / neverificat”, testele (înainte și după) și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
