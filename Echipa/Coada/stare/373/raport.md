# Importul explicațiilor din Pașcanu 2005, capitolul I (p. 7–20)
- 90 de explicații aprobate în baza activă (75 din prima și 15 la reverificare). Nicio explicație respinsă la reverificare, deci niciun ID de restaurat din Git.
- 19 texte actualizate și 71 deja identice cu versiunile aprobate. Nicio explicație adăugată pentru o grilă care nu avea explicație.
- `python3 Sistem/registru.py explicatii importa Lucru/explicatii/pascanu2005-c1-g001-g045.json` → OK, 0 noi, 12 schimbate, 33 neschimbate.
- `python3 Sistem/registru.py explicatii importa Lucru/explicatii/pascanu2005-c1-g046-g090.json` → OK, 0 noi, 7 schimbate, 38 neschimbate.
- `python3 Sistem/registru.py verifica` → OK, toate verificările trecute (2 surse, 220 secțiuni, 651 cerințe, 685 itemi, 21 profiluri, 674 explicații).
- Proba pe copie și citirea ulterioară din baza activă au confirmat cele 90 de texte aprobate și păstrarea grilelor.
- Copia inițială a bazei este în `/tmp/cognito-373.rFr4nTTJ/initial/Sistem/cognito.db`. Importurile au folosit `COGNITO_COPIE_FACUTA=1` ca să evite rotația copiilor existente.
- Fișierul de date modificat este `Sistem/cognito.db`. Nu sunt puncte deschise sau schimbări de protocol necesare.
