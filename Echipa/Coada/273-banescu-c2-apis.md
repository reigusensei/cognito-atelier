Lucrător: codex
Efort: high
Scrie în Sistem: da
Date separate: registru_apis.json
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 273: termenii Apis ai capitolului 2 din Bănescu 2015 (Gena, pp. 19–44), un lot nou

Citești: `Protocoale/Apis_v1.35.md` (§§2–7); din `~/Desktop/Medicina/Atelier/Echipa/Coada/stare/139/candidati.json`, doar candidații cu apariții la pp. 19–44; pp. 19–44 din `Texte/Banescu 2015/`, cu `Semnalari.tsv`, iar unde textul nu ajunge, scanul paginii (pagina PDF = pagina tipărită + 6).

**De ce.** Capitolul 2 al cărții de curs intră în producție, în paralel cu pilotul pe capitolul 1 (Andrei, 13.12, 19:54). Termenii intră înainte, ca lot separat, ca producția să refolosească ID-urile din registru. Lotul capitolului 1 (sarcina 266) e deja în registru: ce e acolo nu se mai adaugă.

1. Pornești de la cei circa 380 de candidați ai modelului local pentru pp. 19–44 (de la „Bibliografie selectivă”, p. 45, nu mai e material). Lista e zgomotoasă: titluri de subcapitol, fragmente de propoziție, OCR stricat și termeni deja în registru sub altă formă (`apis.py cauta`). Păstrezi doar ce trece criteriile din §2, adaugi ce lipsește din text și scrii în ordinea de citire (§3), după verificarea din §5.
2. Lotul: `python3 Sistem/apis.py lot "Genetică medicală" --surse "Bănescu 2015, cap. 2, pp. 19–44 (PDF 25–50)"`, apoi `apis.py adauga` pe bucăți, câte una pe subcapitol (șase: `banescu2015:c2:s1`–`s6`, §6). Apoi fișele (§7) pentru elementele noi și completate ale lotului.
3. Figurile și tabelele le confrunți cu scanul, unde `Semnalari.tsv` are „tabel sau figură”: figurile 1–6 (pp. 22, 26, 28, 30, 32, 36: structura genei, dogma centrală, elongarea, maturarea ARN, codul genetic, translația) și tabelele II–IV (pp. 40, 42, 44).

Raportul: numărul lotului, elementele noi, completările și capcanele; câți candidați ai respins, pe motive; ce ai adăugat din text. Lucrezi după `_comun.md`.

**Notă de la Octopus:** lucrarea rulează pe o copie a registrului Apis. Dacă nu poți scrie raportul în jurnal, îl pui întreg în răspunsul final, înainte de `PENTRU ANDREI:`. Nu raportezi „nefăcut” din cauza asta.
