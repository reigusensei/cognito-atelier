# Profilul Pașcanu 2005 pentru examen
- Am scris definiția cerută în `/tmp/profil-pascanu-examen.json`.
- `python3 Sistem/registru.py profil adauga /tmp/profil-pascanu-examen.json` → `OK: adăugat pascanu2005-examen-p79.`
- `python3 Sistem/registru.py profil arata pascanu2005-examen-p79` → sursa `pascanu2005`, paginile 1–79, 287 cerințe și 319 itemi. Numărul cerințelor coincide cu estimarea, iar numărul itemilor este cu 1 peste cele 318 grile estimate.
- `python3 Sistem/registru.py verifica` → baza trece toate verificările (2 surse, 220 secțiuni, 651 cerințe, 685 itemi, 21 profiluri, 661 explicații).
- Fișierul de date modificat prin registru este `Sistem/cognito.db`. Verificarea a fost făcută în registru.
