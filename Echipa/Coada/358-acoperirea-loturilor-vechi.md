Eligibili: codex, claude
Fel: import
Efort: low
Scrie în Sistem: da
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 358: acoperirea (sursa și paginile) la cele 27 de loturi Apis existente, cu `apis.py lot --nr`

Lucrezi după `_comun.md`. Scrii în `Sistem/registru_apis.json` doar prin `apis.py lot "…" --nr N --sursa ID --pagini DE-LA` (sarcina 356); scrierea în JSON așteaptă aplicația Cognito închisă (dirijorul te ține până atunci). Nu atingi elementele loturilor. Întâi `python3 Sistem/apis.py loturi` (înainte), la final la fel (după), în raport.

**De ce.** Loturile vechi au sursele doar ca text; aplicația are nevoie de `acoperire` ca să lege lexicul de capitol (Nucleu v1.33 §1, Tyto v1.36 §6). Paginile de mai jos sunt citite de Octopus din textul `surse` al fiecărui lot (14.12, 15:45). Caietul Csép 2021 și LP-ul de Farmacologie nu sunt surse în registrul SQLite: rămân doar în text.

**Comenzile** (materia exact „Genetică medicală”; id-urile surselor: `pascanu2005`, `banescu2015`):
- nr 1: `--sursa pascanu2005 --pagini 7-10` (caietul rămâne în text)
- nr 2: `--sursa pascanu2005 --pagini 7-20`
- nr 3: `--sursa pascanu2005 --pagini 21-29`
- nr 4: `--sursa pascanu2005 --pagini 30-40`
- nr 5: `--sursa pascanu2005 --pagini 41-50`
- nr 6: `--sursa pascanu2005 --pagini 51-57`
- nr 7: `--sursa pascanu2005 --pagini 58-78`
- nr 8: `--sursa pascanu2005 --pagini 79-85`
- nr 9: `--sursa pascanu2005 --pagini 86-96`
- nr 10: `--sursa pascanu2005 --pagini 97-114`
- nr 11: `--sursa pascanu2005 --pagini 115-129`
- nr 12: `--sursa pascanu2005 --pagini 130-148`
- nr 13: `--sursa pascanu2005 --pagini 149-158`
- nr 14: `--sursa pascanu2005 --pagini 159-165`
- nr 15 și 16: `--sursa banescu2015 --pagini 5-16`
- nr 17 și 18: `--sursa banescu2015 --pagini 19-44`
- nr 19 și 20: `--sursa banescu2015 --pagini 47-64`
- nr 21 și 22: `--sursa banescu2015 --pagini 67-82`
- nr 23: `--sursa banescu2015 --pagini 84-121`; nr 24: `--sursa banescu2015 --pagini 84-124`
- nr 25 și 26: `--sursa banescu2015 --pagini 125-132`
- Farmacologie, nr 1: fără acoperire (sursa nu e în registru); o numești în raport.
Dacă o comandă refuză, o sari și o numești; nu forțezi. Dacă `apis.py lot --nr` nu acceptă forma de mai sus, citești `python3 Sistem/apis.py --help` și folosești forma lui, fără alte schimbări.

**Raportul:** `loturi` înainte și după (doar rândurile schimbate), ce a refuzat. `PENTRU ANDREI: nimic nou`. Apoi `REZULTAT:`.
