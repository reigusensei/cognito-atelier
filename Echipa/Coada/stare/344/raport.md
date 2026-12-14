341 (f75a05d) schimbă numele, textele și identitatea vizuală. Expresia din main.js dă NOU=true pentru Cognito și NOU=false pentru Tyto. fisiere.js și runde.js sunt identice.
Scriptul împachetează nou.html ca index.html în Cognito.app (ro.cognito.app), păstrează ~/.tyto-nou-build/app și tipărește calea în formatul citit de dirijor. Am verificat sintaxa și semnătura pachetului existent.
Pe copii, 341 → 346: test_nou 156/156 → 157/157, test_grile 103/103 → 104/104 cu Pythonul de sistem, test_paritate 3/3 și test_registru.py 137/137 pe ambele. Testul Electron verifică numele și titlul Cognito. L-am verificat în sursă.
Cu Pythonul din Homebrew (SQLite 3.55.0), aceeași probă din test_grile pentru variantele unei revizii vechi eșuează la ambele commituri. Cu Pythonul de sistem (SQLite 3.51.0), trece.
343 (547f012, intrat în main prin 175b626): dirijorul detectează procesul Cognito, îl folosește în configurație și în mesajele de instalare. test_dirijor.py 222/222, test_atelier.py 7/7.
346 (8fd715b): probele confirmă ordinea sursă → prima pagină → nume și câte un grup pe carte în Start, cu „Toată bibliografia” prima. runde.js este identic.
Cele trei commituri nu schimbă Sistem/ sau datele. Am scris doar raportul. Construirea, instalarea și rularea probei Electron îi revin dirijorului.
se poate instala: da
