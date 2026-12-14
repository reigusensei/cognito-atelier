# Pașcanu 2005, capitolul IV (p. 41–50)
Din 56 de explicații, 39 au trecut la prima verificare și 13 la reverificare. Dintre cele 52 aprobate, 23 au înlocuit explicațiile din bază și 29 coincideau deja cu ele.
Au păstrat explicația veche patru grile: `pascanu2005:c4:g009`, `pascanu2005:c4:g015`, `pascanu2005:c4:g023`, `pascanu2005:c4:g026`.
Cele patru explicații au fost readuse la forma din `193c7b6` în fișierul temporar de import. Forma din Git coincidea cu cea din baza inițială.
`python3 Sistem/registru.py explicatii importa /tmp/cognito-383-kcqcwwh3/pascanu2005-c4.json` a raportat 0 noi, 23 schimbate și 33 neschimbate.
`python3 Sistem/registru.py verifica` a trecut: 2 surse, 220 secțiuni, 651 cerințe, 685 itemi, 21 profiluri și 674 explicații.
Testul pe copie a dat aceleași rezultate și a confirmat că toate grilele au rămas identice. În baza folosită de aplicație, toate cele 56 de explicații coincid cu fișierul de import, iar grilele capitolului coincid cu cele din copie.
Date actualizate în `Sistem/cognito.db`.
