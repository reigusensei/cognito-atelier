Lucrător: codex
Fel: import
Efort: low
Scrie în Sistem: da
Date: sqlite
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 347: numele profilurilor de bibliografie, uniforme: „Carte an (fel) · capitol · titlu”

Lucrezi după `_comun.md`. Scrii doar în `cognito.db`, prin `registru.py profil corecteaza` (un obiect pe comandă; conținutul profilului nu-l dai, rămâne cel vechi); Tyto și Tyto nou pot rămâne deschise. Nu schimbi id-uri, conținut sau grile.

**De ce (Andrei, 14.12, 13:11, captura listei „Schimbă bibliografia”).** Cele 21 de profiluri au fost numite de sarcini diferite, în stiluri diferite („Capitolul 1. Structura ADN” fără carte; „Genetică, capitolul 1 Pașcanu”; „Pașcanu 2005 — Cap. VII: …”; „Pașcanu 2005 – Capitolul XI (…)”). În listă nu se vede care carte e și ordinea e alfabetică pe aceste nume. Ordinea pe carte și pagină o face aplicația (sarcina 346); aici doar numele.

**Schema:** `Carte an (fel) · cap. N · Titlul capitolului` — numerotarea cum e în carte (romane la Pașcanu, arabe la Bănescu), titlul capitolului cum e în `sectiuni.titlu`, fără „Capitolul”; două profiluri speciale cu cuvântul în loc de capitol. Exact aceste nume (id → nume):

- `pascanu2005-examen-p79` → `Pașcanu 2005 (LP) · Examen · până la p. 79 (cap. I–VI)`
- `pascanu2005-toata-cartea` → `Pașcanu 2005 (LP) · Toată cartea · cap. I–XIII`
- `genetica-c1-pascanu` → `Pașcanu 2005 (LP) · cap. I · Ereditatea la nivel celular – citogenetica umană`
- `genetica-c2-pascanu` → `Pașcanu 2005 (LP) · cap. II · Tehnici de evidențiere a cromozomilor umani`
- `genetica-c3-pascanu` → `Pașcanu 2005 (LP) · cap. III · Cariotipul uman normal`
- `genetica-c4-pascanu` → `Pașcanu 2005 (LP) · cap. IV · Mutații genetice`
- `pascanu2005-c5-turner` → `Pașcanu 2005 (LP) · cap. V · Sindroamele heterozomale cromozomiale`
- `pascanu2005-c6-profil` → `Pașcanu 2005 (LP) · cap. VI · Anomaliile cromozomiale structurale`
- `pascanu2005-c7-profil` → `Pașcanu 2005 (LP) · cap. VII · Nomenclatura cromozomilor umani`
- `pascanu2005-c8-profil` → `Pașcanu 2005 (LP) · cap. VIII · Cromatina sexuală`
- `pascanu2005-c9-profil` → `Pașcanu 2005 (LP) · cap. IX · Constituirea arborelui genealogic`
- `pascanu2005-c10-profil` → `Pașcanu 2005 (LP) · cap. X · Caractere ereditare fiziologice determinate monogenic`
- `pascanu2005-c11-profil` → `Pașcanu 2005 (LP) · cap. XI · Analiza moleculară a materialului genetic`
- `pascanu2005-c12-profil` → `Pașcanu 2005 (LP) · cap. XII · Screening-ul și diagnosticul prenatal`
- `pascanu2005-c13-profil` → `Pașcanu 2005 (LP) · cap. XIII · Tratamentul etiopatogenic în bolile genetice`
- `banescu2015-c1-profil` → `Bănescu 2015 (curs) · cap. 1 · Structura ADN`
- `banescu2015-c2-profil` → `Bănescu 2015 (curs) · cap. 2 · Gena`
- `banescu2015-c3-profil` → `Bănescu 2015 (curs) · cap. 3 · Genomul uman`
- `banescu2015-c4-profil` → `Bănescu 2015 (curs) · cap. 4 · Epigenetică`
- `banescu2015-c5-profil` → `Bănescu 2015 (curs) · cap. 5 · Variabilitatea genetică`
- `banescu2015-c6-profil` → `Bănescu 2015 (curs) · cap. 6 · Farmacogenetică. Farmacogenomică`

**Ce faci:** pentru fiecare rând, un fișier `/tmp/profil-<id>.json` cu `{"id": "<id>", "nume": "<nume>", "motiv": "Sarcina 347: nume uniforme pentru lista de bibliografie (Andrei, 14.12)"}` și `python3 Sistem/registru.py profil corecteaza /tmp/profil-<id>.json`. La final `python3 Sistem/registru.py profil lista` (în raport, lista întreagă) și `python3 Sistem/registru.py verifica`. Dacă o comandă refuză, o sari și o numești în raport; nu forțezi. Numărul de cerințe și itemi al fiecărui profil trebuie să rămână același (comparare înainte/după cu `profil arata` pe două profiluri la alegere).

**Raportul:** lista finală și ce a refuzat. `PENTRU ANDREI:` un rând: lista „Schimbă bibliografia” are acum nume uniforme, cu cartea în față; ordinea pe carte și pagină vine odată cu Cognito. Apoi `REZULTAT:`.
