Depinde de: 178
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 180: Instantaneul bazei când lipsesc -wal și -shm (după închiderea lui Tyto) — pe clona lucrării 175

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, `Lucru/atelier-175/cognito`, pe ramura `atelier-175`, după commiturile lucrării 178, cu un commit nou, separat. Nu atingi `Echipa/predare.py`, `Sistem/pregateste.py` și locul atelierului: Claude lucrează la ele în paralel (179), în clona lui. Nu atingi `Sistem/` din Cognito real și nici coada care rulează.

**De ce.** Verificarea lui Claude (176, jurnal 20:22, punctul „1 Instantaneu: infirmat”): `import_copie.copiaza` deschide baza cu `mode=ro`. După ce Tyto (Node) închide ultimul conexiunea, `-wal` și `-shm` dispar, iar cu `/usr/bin/python3` (cerut de `Atelier.md`) copia cade cu „unable to open database file”, deci lucrarea ajunge la „De decis”. Minor: cu `-shm` nescriibil, copierea se reia 30 s la 100% CPU și spune greșit „ocupat”. Reparația propusă de Claude: aceeași rezervă ca `registru.conecteaza(doar_citire=True)`.

**Ce faci.**
1. Instantaneul merge cu și fără `-wal`/`-shm`, cu Python-ul de sistem și cu 3.15, și cu Tyto deschis sau închis. Rămâne coerent (backup SQLite) și nu scrie niciodată în baza reală.
2. Fără bucla de 30 s la 100% CPU: o eroare care nu e „ocupat” se spune pe numele ei, imediat.
3. Dacă lucrarea 178 a adus și fișierele JSON în instantaneu, aceleași cazuri trec și pentru ele.
4. Probe pe copii pentru fiecare caz (inclusiv `--fara-wal` din `Lucru/atelier-176/proba_nativa.py`, dacă îl poți rula fără socketuri). Suita trece.

**Partea a doua (adăugată de Octopus, 20:45, cu acordul lui Andrei): starea pe jumătate din importul mixt.** Raportul tău la 178 (20:33): „publicarea e indivizibilă pentru cititorii fără lacăt: pot vedea o stare intermediară până la recuperare”. Închizi fereastra: un import care atinge și baza, și fișierele JSON trebuie să fie văzut de Tyto, Tyto nou și scripturi ori înainte, ori după, niciodată la mijloc (de pildă: cititorii iau același lacăt pentru citire, sau fișierele se publică după un marcaj de generație citit de toți). Alegi soluția cea mai simplă care o garantează și o motivezi. Probă: un cititor care citește în buclă în timpul importului mixt nu vede niciodată o combinație care n-a existat. Dacă `test_neclar.cjs` pică intermitent din cauza asta, spui; dacă nu, îl treci doar în raport.

**Limite.** Fără alte schimbări. Defectele văzute în trecere le treci doar în raport.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commitul nou și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
