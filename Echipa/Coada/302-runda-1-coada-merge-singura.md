Lucrător: codex
Efort: high
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Atelier
Schimbă: Echipa/dirijor.py, Echipa/test_dirijor.py, Echipa/mcp_cognito.py, Echipa/test_mcp_cognito.py, Echipa/impartire.py, Echipa/test_impartire.py, Echipa/estimari.py, Echipa/test_estimari.py, Echipa/Atelier.md, Echipa/Coada/_comun.md

# Sarcina 302: Runda 1 — coada merge singură (limită de timp, reîncercare, Codex producător, scrierile SQLite fără Tyto, antetul verificat la pornire)

Lucrezi după `_comun.md`, în atelier, în copia ta. Nu atingi coada reală; probele le faci pe copii, cum spune `Atelier.md` („Probe”). Regula „Verificările și livrările” din `Protocoale/Sistem_echipa.md`: un commit fix, probele de acceptare de mai jos scrise înainte de cod, fiecare pică înainte și trece după. Analiza din care vin cele cinci puncte: `De_facut.md`, „Firul 1 · Runda 1”.

**De ce.** Din `Consum.tsv`: 2.900 de minute de lucru față de 7.723 de minute de așteptare; o rulare din zece se oprește la „De decis”; un CLI agățat nu e detectat de nimeni; Codex stă cât lanțul unui capitol trece prin Claude; scrierile în date au așteptat aproape două ore cu Tyto deschis azi-noapte; patru opriri de azi au venit din antete greșite descoperite abia la rulare.

## R1. Limită de timp și lucrarea „înțepenită”
1. În `Dirijor._ruleaza`, apelul `subprocess.run(argv, cwd=dosar_cli, stdout=log, ...)` primește `timeout=T` secunde. `T` vine, în ordine, din: câmpul nou de antet `Timp maxim:` (minute; se adaugă în `Sarcina`, `interpreteaza_sarcina` și în `CAMPURI_ANTET` din `mcp_cognito.py`); altfel din `estimari.py`: de două ori p95 al duratelor măsurate pentru profilul lucrării (`profil_estimare`), dacă există cel puțin 5 rulări; altfel un tabel implicit pe fel: cod 90, verificare-cod 60, productie 45, verificare 30, explicatii 30, import 20, raport 30, apis-local 240. Totul tăiat la cel puțin 20 și cel mult 180 de minute (apis-local: 240).
2. La `TimeoutExpired`: oprești procesul și descendenții (`opreste_procesele`, cu același mecanism ca `opreste-lucrarea`), scrii în încercare `rezultat: "timp_depasit"` și durata, iar lucrarea se reia o singură dată automat (în aceeași sesiune, dacă există `sesiune`), ca la supraîncărcare; a doua depășire → `neconfirmat`, cu motivul „a depășit T minute de două ori” și `fara_scrieri` după regulile de acum. Consumul se înregistrează ca la orice încercare.
3. În `motiv_repaus` și în `de_decis`: o lucrare `Running` de peste de două ori durata ei estimată (sau peste `T`) e semnalată în panou și la „De decis” cu fel nou `intepenita` („lucrează de N min, estimat M; oprește-o sau așteaptă”), chiar dacă altceva rulează. Nu o oprește singur: R1.2 o oprește oricum la `T`.

## R2. Clasificarea erorilor și reîncercarea automată
1. În ramura `rezultat == "neconfirmat"` din `_ruleaza`: dacă lucrarea e fără scrieri (verificare, producție, apis-local, `Doar citire`, `Bază separată`, sau `fara_scrieri` dovedit cu amprenta) **și** eroarea e trecătoare, nu se oprește la „De decis”, ci se reia singură: prima dată după 5 minute, a doua după 15 (în aceeași sesiune, ca la `supraincarcare`: `reluare` în stare, lucrarea rămâne în coadă); a treia cădere → `neconfirmat`, cu motivul cumulat și un câmp `moarta: true`, afișat la „De decis” ca „oprită după trei încercări”.
2. „Trecătoare” înseamnă, în jurnalul încercării sau în codul CLI: cod de ieșire diferit de 0 fără linia `REZULTAT:`; jurnal gol; răspuns tăiat (JSON invalid la verificare sau producție); supraîncărcare (regexul `SUPRAINCARCARE`) și 429; „connection”, „ECONNRESET”, „timeout”, „socket hang up”, „fetch failed”, „overloaded”, „server error”, „5xx”. Lista stă într-o constantă `ERORI_TRECATOARE`, lângă `SUPRAINCARCARE`.
3. Permanente, oprire imediată ca acum: `REZULTAT: nefăcut`, antet greșit, fișier sau dosar lipsă, CLI lipsă, `OpritaDeAndrei`.

## R3. Codex produce; verificatorul rămâne de la alt furnizor
1. `PRODUCATORI` primește `"codex": "GPT (Codex)"`, iar verificarea antetului din `interpreteaza_sarcina` (azi: „Producția cere agy sau claude și efort …”) acceptă și `codex`; unealta MCP `sarcina` trebuie să citească `Coada/ciorne/307-banescu-c5-productie.md` fără eroare. Producția cu `Lucrător: codex` merge pe același drum ca verificarea lui (`cli_verificare`, imaginile atașate ca la `IMAGINI_ATASATE`); `verificator_liber` și `producator` dau, pentru o verificare a unei producții Codex, un verificator Claude sau Gemini. Probă: un pachet simulat produs de `codex` și verificat de `claude`, cu agenți falși în `PATH`.
2. `impartire.py`: `Tip: productie` cu `Eligibili: claude, codex` se împarte după cotă ca orice lucrare lungă; verificarea legată (`Verifică:`) merge la celălalt furnizor decât producătorul ales.

## R4. Scrierile SQLite nu mai așteaptă Tyto
1. Câmp nou de antet `Date: sqlite` (în `Sarcina`, `interpreteaza_sarcina`, `CAMPURI_ANTET`): lucrarea declară că scrie doar în `Sistem/cognito.db`. Pentru ea, `planifica`, `scrie_acum`, `adauga` și `_ruleaza` nu mai cer Tyto închis (SQLite e în WAL cu `busy_timeout`, `Sistem/registru.py`). Pasul de scriere al producțiilor și verificărilor (promovarea, aplicarea) și lucrările `Fel: import` care rulează doar `registru.py` se tratează la fel dacă au câmpul; fără câmp, rămâne ca acum.
2. `tyto_deschis()` care nu poate verifica (`pgrep` cu cod 3, None) nu mai oprește o lucrare `Date: sqlite`; pentru lucrările care scriu JSON (`lexic.json`, `date.json`, `registru_apis.json`), rămâne oprirea de acum, cu motivul „neverificat”, separat de „Tyto deschis”.
3. În `Atelier.md` și `_comun.md`, un rând pentru câmpul nou.

## R5. Antetul verificat înainte de pornire
`probleme_coada` (și, prin ea, unealta MCP `sarcina` și `adauga`) verifică și sensul, nu doar forma, și oprește pornirea cu mesajul exact:
1. `Tip: productie`: `Profil:` care există deja în `profiluri` și al cărui `profil_continut` are altă secțiune de capitol decât cea care cuprinde `Pagini:` → problemă („profilul e al capitolului X”); `Pagini:` care nu cad într-un capitol din `sectiuni` al sursei → problemă.
2. `Bază separată: da` sau `Date separate:` împreună cu `Schimbă:` sau cu `Construiește:` → problemă („o lucrare pe copie de date cere doar date; fișierele merg într-o lucrare separată”).
3. O lucrare cu `Date separate: registru_apis.json` (lot Apis) nu pornește cât o producție (`Tip: productie`) pe aceeași materie e `in_lucru` sau `produs` și nepublicată, dacă nu depinde de ea: motiv de așteptare, nu eroare (până la renumerotarea lotului la import, sarcina 304).
4. `Dosar:` care nu există sau nu e într-un depozit Git → problemă.
5. `Tip: productie` al cărei text cere o formă de id (`-gNN`, `-grila-NN`) diferită de a grilelor deja existente ale sursei în `itemi` → avertisment în raportul lucrării și în `Stare.md`, nu oprire.
Citirea registrului se face doar pe o copie sau în mod `?mode=ro`, niciodată prin scriere.

## Probele de acceptare (scrise înainte, în `test_dirijor.py`, `test_impartire.py`, `test_estimari.py`, `test_mcp_cognito.py`)
- un agent fals care doarme peste `T` e oprit, încercarea are `timp_depasit`, lucrarea se reia o dată și apoi stă la „De decis” cu `intepenita` semnalată între timp;
- un agent fals care iese cu cod 1 fără `REZULTAT:` la o verificare se reia de două ori și a treia oară stă la „De decis” cu `moarta`; același agent la o lucrare cu scrieri stă din prima;
- o producție `codex` cu verificare `claude` trece de pregătire și de promovare pe un pachet simulat; `impartire` nu dă verificarea la același furnizor;
- o lucrare `Date: sqlite` pornește cu Tyto simulat deschis; una cu `Date separate: lexic.json` așteaptă; `pgrep` care dă cod 3 nu oprește lucrarea SQLite;
- cele cinci probleme de antet de la R5, fiecare cu un fișier de sarcină greșit și mesajul așteptat; unealta MCP `sarcina` le arată.
Apoi suitele întregi din copie (`Echipa`, fără `Coada/`), ca în `Atelier.md`; totul verde.

Raportul în jurnal, cel mult 10 rânduri: ce s-a schimbat pe fiecare din R1–R5, probele, ce a rămas neverificat. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
