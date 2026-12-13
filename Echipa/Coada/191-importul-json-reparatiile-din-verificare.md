Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 191: Importul controlat pentru fișierele JSON: reparațiile cerute de verificarea 181 (ștergeri, scripturile în copie, poziții, recuperare, Tyto închis)

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, `Lucru/atelier-175/cognito`, pe o ramură nouă `atelier-191`, pornită din `atelier` (`e5e09af`), cu câte un commit pe punct. Claude lucrează în paralel la paza publicării în `Echipa/dirijor.py` (184, ramura `atelier-184`): în `dirijor.py` atingi doar pregătirea copiei și pasul de import, ca ramurile să se unească ușor. Nu atingi coada reală, `Sistem/`, `Harta/`, `Materii/` și nici `Echipa/` din Cognito real.

**De ce.** Verificarea lui Claude (181, jurnal 21:24) a spus „nu” importului JSON (178): o lucrare greșită ar putea șterge termeni la care Andrei are progres. Raportul are probele în `Lucru/atelier-181/`. Andrei cere viteză fără să piardă coerența datelor.

**Ce repari**, fiecare cu proba care îl reproduce întâi:
1. **Ștergerile.** `import_json_copie.imbina` refuză ștergerea elementelor, a loturilor și a itemilor din cele trei fișiere, cu identificatorul, la fel ca „Rând protejat” din SQLite. O copie din care lipsesc termeni nu mai trece. Dacă vezi nevoia unor ștergeri legitime, propui în raport cum s-ar declara; nu o construiești.
2. **Scripturile în copie.** În copia pregătită de dirijor, `apis.py` și `tyto.py` pornesc (le lipsește `Harta/Harta_cunoasterii.md`), ca JSON-ul să se schimbe prin ele, nu de mână. Harta din copie e doar de citit și nu se importă înapoi.
3. **Pozițiile.** Doi termeni adăugați în lucrări simultane nu primesc aceeași poziție în lot după import.
4. **Reordonarea.** O lucrare care doar reordonează nu primește „OK” cu 0 schimbări: ori reordonarea se predă și se aplică, ori e refuzată limpede.
5. **Instantaneul, mărunte:** `cognito.tmp-shm` rămas lângă copie cu Python-ul de sistem; `copiaza` care cade când există doar `-shm`.
6. **Tyto închis la importul cu JSON** (recomandarea (a) din 181; e regula de azi pentru scrierile în `Sistem/`): un import care conține JSON așteaptă Tyto și Tyto nou închise; importul doar-SQLite merge și cu Tyto deschis; lucrul pe copii nu așteaptă niciodată. Commit separat, ca să poată fi scos dacă Andrei hotărăște altfel.
7. **Recuperarea singură.** După o oprire forțată la mijlocul publicării, veghea recuperează starea înaintea oricărui alt pas, fără să aștepte reluarea lucrării; cât starea e pe jumătate, la „De decis” apare că Tyto nu trebuie deschis. Cazul găsit de 181 (răspuns rămas în lexic fără termen) nu se mai poate produce.

Suita pe ambele versiuni de Python/SQLite, plus probele lui Claude din `Lucru/atelier-181/`, care trebuie să treacă acum.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
