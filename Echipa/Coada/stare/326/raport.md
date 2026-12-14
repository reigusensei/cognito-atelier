Pe `03f665e`, am repetat proba din 305 în `/tmp`: ambele copii au pornit cu lotul #2, iar importul celei cu completarea a renumerotat-o la #3.
`fise --lot 3` arată `[lotul 3]` în toate afișările completării, fără `[lotul 2]`. `verifica` semnalează eticheta veche reintrodusă în `adaos` și `sens`, cu cod de ieșire 0.
`python3 -B -m unittest discover -s Sistem`: 97 de teste trecute. Singurul fișier schimbat în copie este acest raport.
rămâne: nu, din cauza rescrierii etichetei la renumerotare și a depistării ei dacă reapare.
