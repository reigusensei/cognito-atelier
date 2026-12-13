Lucrător: claude
Efort: high
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Atelier
Depinde de: 323
Schimbă: Echipa/dirijor.py, Echipa/dirijor/, Echipa/test_dirijor.py

# Sarcina 324: Runda 3 — dirijorul împărțit în module, fără schimbare de comportament (ciornă; pornește după trecerea pe baza de coordonare, cu acordul lui Andrei)

Lucrezi după `_comun.md`, în atelier, în copia ta. `dirijor.py` are 9.885 de rânduri și o clasă de 7.158; o reparație citește 550 KB ca să schimbe 20 de rânduri.

Împarți codul în pachetul `Echipa/dirijor/` (`planificare.py`, `rulare.py`, `jurnal.py`, `panou.py`, `git.py`, `estimari` rămâne, `cote.py`, `stare.py`), cu `dirijor.py` ca punct de intrare care păstrează toate comenzile și toate numele publice folosite de `mcp_cognito.py`, `punte_mcp.py`, `predare.py`, `muta_atelier.py` și teste (`dirijor.Dirijor`, constantele). Fără nicio schimbare de comportament: suita existentă trece neatinsă înainte și după, plus o probă care compară ieșirea comenzilor `stare`, `_stare` și `consum-modele` pe o copie, înainte și după. Veghea se repornește singură pe codul nou (`cod_nou_pe_disc` trebuie să urmărească și pachetul).

Raportul, cel mult 8 rânduri. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
