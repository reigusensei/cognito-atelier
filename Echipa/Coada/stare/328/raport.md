# Sarcina 328: importul explicațiilor Bănescu 2015, capitolul 5

- Au intrat 52 din 52: 51 trecute din prima la verificare și `banescu2015-c5-g45`, îndreptată (sarcina 311) și trecută la reverificare (sarcina 327). Fără explicație nouă: niciuna.
- `registru.py explicatii importa Lucru/explicatii/banescu2015-c5.json` → „OK: 52 noi, 0 schimbate, 0 neschimbate.”
- `registru.py verifica` → „OK: 2 surse, 220 secțiuni, 651 cerințe, 685 itemi, 19 profiluri, 643 explicații.”
- Am scris doar în `cognito.db`, fără commit (baza nu e în Git). Grilele nu le-am atins.
- Problemă deschisă (dirijor): `Lucru/explicatii-verificare/banescu2015-c5-reverificare.json` lipsește din Cognito. Sarcina 327 l-a scris în copia ei, dar `Lucru/*` e în `.gitignore`, deci fișierul n-a ajuns în commit, iar copia a fost ștearsă la publicare. M-am bazat pe rezultatul consemnat în `Coada/stare/327/raport.md` și `rezultat.md` (1 reverificată, 1 trece, 0 picate). Nu am refăcut fișierul. Dirijorul ar trebui să aducă în Cognito, la publicare, fișierele din `Lucru/` declarate în câmpul „Schimbă:”, sau sarcinile de verificare să scrie direct în Cognito.
