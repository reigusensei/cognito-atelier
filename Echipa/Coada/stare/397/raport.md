Publicarea verifică diferențele din index numai pentru fișierele lucrării. Când sunt deja în Git, publică raportul cu rândul cerut și fără un commit gol.
Fișierele identice și deja comise în dosarul comun trec verificarea de conflict. Proba păstrează în index o schimbare pregătită pentru altă lucrare.
MCP `reia` acceptă opțional `fara_commit` și `forteaza`, inclusiv împreună. Panoul folosește opțiunile existente `--fara-commit` și `--forteaza`. `reia_dupa_control` rămâne disponibilă.
Înainte de remediere, probele noi au reprodus oprirea publicării și lipsa câmpurilor din schema MCP.
După remediere, 36 de probe țintite au trecut, inclusiv instalarea listei `unelte.json` într-un dosar temporar.
Fișiere schimbate în Echipa/: `dirijor.py`, `mcp_cognito.py`, `test_dirijor.py`, `test_mcp_cognito.py`.
Panoul trebuie repornit. Claude Desktop recitește lista uneltelor la repornire.
Suitele în copii temporare, înainte și după (`python3 -m unittest test_dirijor test_mcp_cognito`): 266, respectiv 268 de teste trecute.
Puntea (`python3 -m unittest test_punte_mcp`): 25 trecute și 2 sărite în ambele rulări, deoarece sandboxul blochează socketurile Unix.
