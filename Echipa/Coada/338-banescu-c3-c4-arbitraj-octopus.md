Lucrător: claude
Fel: import
Efort: low
Scrie în Sistem: da
Date: sqlite
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 338: cele patru grile rămase nesigure din capitolele 3 și 4 din Bănescu 2015 intră în bancă (arbitrajul lui Octopus)

Lucrezi după `_comun.md`. Nu schimbi nimic la grile; doar le treci în „verificat”, cu nota arbitrajului.

**De ce.** După corecturi (298, 300) și reverificare (299, 301), patru grile au rămas „nesigure” deși verificatorul (Codex) a confirmat cheia la fiecare și a mai cerut doar precizări de formulare, care sunt deja în text (`Lucru/corecturi/banescu2015-c3-arbitraj.json`, `banescu2015-c4-arbitraj.json`). Octopus le-a citit pe 14.12, 00:45, cu paginile 60–61 și 74–82: cheile AD (c3-g30), BCE (c3-g33), BDE (c4-g31), ABE (c4-g32) sunt corecte față de carte și față de literatura de bază (replicarea și repararea ADNmt; criteriile clinice ale bolilor mitocondriale; metilarea 15q11-q13 și UBE3A în sindromul Angelman; originea parentală a deleției 15q11-q13).

**Ce faci**, cu Tyto și Tyto nou închise nu mai e nevoie (lucrarea scrie doar în `cognito.db`):
```
python3 Sistem/registru.py item verifica banescu2015-c3-g30 --de codex --nota "Arbitraj Octopus, 14.12: verdictul Codex (299) confirmă cheia AD; justificarea E e susținută de tabelul de la p. 60 și de p. 61."
python3 Sistem/registru.py item verifica banescu2015-c3-g33 --de codex --nota "Arbitraj Octopus, 14.12: verdictul Codex (299) confirmă cheia BCE; «de obicei» din B păstrează sensul textului (p. 61)."
python3 Sistem/registru.py item verifica banescu2015-c4-g31 --de codex --nota "Arbitraj Octopus, 14.12: verdictul Codex (301) confirmă cheia BDE; B numește deja variantele patogene de secvență ale UBE3A (pp. 81–82)."
python3 Sistem/registru.py item verifica banescu2015-c4-g32 --de codex --nota "Arbitraj Octopus, 14.12: verdictul Codex (301) confirmă cheia ABE; B limitează mecanismul la expresia neuronală a UBE3A (pp. 80–81; SNRPN p. 74)."
python3 Sistem/registru.py verifica
python3 Sistem/registru.py explicatii lipsa
```
Dacă o comandă refuză (starea nu mai e „nesigur”, amprenta s-a schimbat), o sari și o numești în raport; nu forțezi.

Raportul: ce a întors fiecare comandă și lista `explicatii lipsa` (grilele verificate fără explicație, pentru lanțul următor). Apoi `PENTRU ANDREI:` și `REZULTAT:`.
