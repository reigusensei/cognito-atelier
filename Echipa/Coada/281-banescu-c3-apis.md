Lucrător: codex
Efort: high
Scrie în Sistem: da
Date separate: registru_apis.json
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 275

# Sarcina 281: termenii Apis ai capitolului 3 din Bănescu 2015 (Genomul uman, pp. 47–64), un lot nou

Citești: `Protocoale/Apis_v1.35.md` (§§2–7); din `~/Desktop/Medicina/Atelier/Echipa/Coada/stare/139/candidati.json`, candidații cu apariții la pp. 47–54 (modelul local s-a oprit la p. 54; pentru pp. 55–64 pornești direct din text); pp. 47–64 din `Texte/Banescu 2015/`, cu `Semnalari.tsv`, iar unde textul nu ajunge, scanul paginii (pagina PDF = pagina tipărită + 6).

**De ce.** Capitolul 3 al cărții de curs urmează în producție. Termenii intră înainte, ca lot separat, ca producția să refolosească ID-urile din registru. Loturile capitolelor 1 și 2 (sarcinile 266, 273 și cele ale producțiilor) sunt deja în registru: ce e acolo nu se mai adaugă.

1. Lista candidaților e zgomotoasă (titluri, fragmente, OCR stricat, termeni deja în registru sub altă formă: `apis.py cauta`). Păstrezi doar ce trece criteriile din §2, adaugi ce lipsește din text și scrii în ordinea de citire (§3), după verificarea din §5. Unde începe bibliografia capitolului, materialul se oprește.
2. Lotul: `python3 Sistem/apis.py lot "Genetică medicală" --surse "Bănescu 2015, cap. 3, pp. 47–64 (PDF 53–70)"`, apoi `apis.py adauga` pe bucăți, câte una pe subcapitol (`banescu2015:c3:s1`, `banescu2015:c3:s2`, §6). Apoi fișele (§7) pentru elementele noi și completate ale lotului.
3. Figurile și tabelele le confrunți cu scanul, unde `Semnalari.tsv` are „tabel sau figură”.

Raportul: numărul lotului, elementele noi, completările și capcanele; câți candidați ai respins, pe motive; ce ai adăugat din text. Lucrezi după `_comun.md`.

**Notă de la Octopus:** lucrarea rulează pe o copie a registrului Apis. Dacă nu poți scrie raportul în jurnal, îl pui întreg în răspunsul final, înainte de `PENTRU ANDREI:`. Nu raportezi „nefăcut” din cauza asta.
