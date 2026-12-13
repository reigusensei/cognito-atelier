Lucrător: claude
Efort: high
Scrie în Sistem: da
Date separate: registru_apis.json
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 272

# Sarcina 266: termenii Apis ai capitolului 1 din Bănescu 2015 (Structura ADN, pp. 5–18), un lot nou

Citești: `Protocoale/Apis_v1.35.md` (§§2–7); din `~/Desktop/Medicina/Atelier/Echipa/Coada/stare/139/candidati.json`, doar candidații cu apariții la pp. 5–16; pp. 5–16 din `Texte/Banescu 2015/`, cu `Semnalari.tsv`, iar unde textul nu ajunge, scanul paginii (pagina PDF = pagina tipărită + 6).

**De ce.** Capitolul 1 al cărții de curs intră în producție (sarcina 267). Termenii lui intră înainte, ca lot separat, ca producția să refolosească ID-urile din registru în loc să-și facă singură lotul.

1. Pornești de la cei 152 de candidați ai modelului local pentru pp. 5–16 (pp. 16–18 de la „Bibliografie selectivă” încolo nu sunt material). Lista e zgomotoasă: titluri de subcapitol, fragmente de propoziție, OCR stricat („D-—2deoxiribozei”, „YV dextrogiră”, „HI” în loc de H1) și termeni deja în registru sub altă formă (`apis.py cauta`). Păstrezi doar ce trece criteriile din §2, adaugi ce lipsește din text și scrii în ordinea de citire (§3), după verificarea din §5.
2. Lotul: `python3 Sistem/apis.py lot "Genetică medicală" --surse "Bănescu 2015, cap. 1, pp. 5–16 (PDF 11–22)"`, apoi `apis.py adauga` pe bucăți, câte una pe subcapitol (cinci, §6). Apoi fișele (§7) pentru elementele noi și completate ale lotului.
3. Cifrele și formulele le iei de pe scan unde `Semnalari.tsv` are „Verificare vizuală”: p. 7 și p. 13 (G≡C, nu G=C; (A+G)/(T+C)=1; histona H1, 17–28 kDa).

Raportul: numărul lotului, elementele noi, completările și capcanele; câți candidați ai respins, pe motive; ce ai adăugat din text. Lucrezi după `_comun.md`.

**Notă de la Octopus:** lucrarea rulează pe o copie a registrului Apis. Dacă nu poți scrie raportul în jurnal, îl pui întreg în răspunsul final, înainte de `PENTRU ANDREI:`. Nu raportezi „nefăcut” din cauza asta.
