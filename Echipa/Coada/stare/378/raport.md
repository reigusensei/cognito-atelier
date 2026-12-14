# Pașcanu 2005, capitolele II–III (p. 21–40)
Au trecut 95 de explicații din prima și una la reverificare (`pascanu2005:c2:g032`). Nicio explicație nu a picat la reverificare și nu a necesitat revenire la forma veche din Git.
- `python3 Sistem/registru.py explicatii importa Lucru/explicatii/pascanu2005-c2.json` → OK, 0 noi, 25 schimbate, 23 neschimbate.
- `python3 Sistem/registru.py explicatii importa Lucru/explicatii/pascanu2005-c3.json` → OK, 0 noi, 29 schimbate, 19 neschimbate.
- `python3 Sistem/registru.py verifica` → OK, toate verificările au trecut (2 surse, 220 secțiuni, 651 cerințe, 685 itemi, 21 profiluri, 674 explicații).
Testul pe o copie temporară a dat aceleași rezultate. În baza de lucru, toate cele 96 de explicații coincid cu sursele, iar cei 685 de itemi coincid cu forma de dinaintea importului.
Date actualizate în `Sistem/cognito.db`. Nicio schimbare de protocol necesară.
