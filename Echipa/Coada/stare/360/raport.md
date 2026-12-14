La publicare, inclusiv prin „Fără commit”, dirijorul copiază fișierele regulate ignorate din `Lucru/` înainte de a șterge copia și înscrie căile în raport și în rezultat.
Fișierele identice sunt omise. Dacă fișierul comun diferit este mai nou ori are aceeași dată de modificare, varianta din copie primește sufixul `.din-copie-N`.
Probele acoperă fișierul nou, identic, mai vechi în comun, conflictul cu cel mai nou în comun, legătura spre dosarul comun și publicarea fără `Lucru/`.
Verificare pe copii în /tmp cu `python3 -B -m unittest discover -s Echipa -p test_dirijor.py`. Înainte: 229 trecute, 3 sărite. Cele două probe noi reproduc lipsurile înainte și trec după schimbare.
Fișiere schimbate: `Echipa/dirijor.py`, `Echipa/test_dirijor.py`, `Echipa/Atelier.md`.
Nu sunt necesare comenzi noi sau schimbări de protocol. Datele din `Sistem/` nu au fost atinse.
După schimbare: 231 de teste trecute, 3 sărite. O probă izolată suplimentară a confirmat că o actualizare în comun în timpul copierii păstrează ambele variante.
`RTK.md`, indicat în instrucțiuni, lipsește din copia de lucru.
