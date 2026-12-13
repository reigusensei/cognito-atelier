Lucrător: codex
Efort: high
Scrie în Sistem: da
Date separate: registru_apis.json
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 282

# Sarcina 292: termenii Apis ai capitolului 4 din Bănescu 2015 (Epigenetică, pp. 67–82), un lot nou

Citești: `Protocoale/Apis_v1.35.md` (§§2–7); pp. 67–82 din `Texte/Banescu 2015/`, cu `Semnalari.tsv`, iar unde textul nu ajunge, scanul paginii (pagina PDF = pagina tipărită + 6). Pentru aceste pagini nu există candidați ai modelului local: pornești direct din text.

**De ce.** Capitolul 4 al cărții de curs urmează în producție. Termenii intră înainte, ca lot separat, ca producția să refolosească ID-urile din registru. Loturile capitolelor 1–3 sunt deja în registru: ce e acolo nu se mai adaugă (`apis.py cauta`).

1. Alegi termenii după criteriile din §2 și scrii în ordinea de citire (§3), după verificarea din §5. De la „Bibliografie selectivă” (p. 82, rândul 14) nu mai e material.
2. Lotul: `python3 Sistem/apis.py lot "Genetică medicală" --surse "Bănescu 2015, cap. 4, pp. 67–82 (PDF 73–88)"`, apoi `apis.py adauga` pe bucăți, câte una pe subcapitol (`banescu2015:c4:s1` Inactivarea cromozomului X, `:s2` Amprentarea, `:s3` Metilarea ADN, §6); ce e înaintea primului subcapitol (pp. 67–68) intră în prima bucată. Apoi fișele (§7) pentru elementele noi și completate ale lotului.
3. Figurile și tabelele le confrunți cu scanul, unde `Semnalari.tsv` are „tabel sau figură”.

Raportul: numărul lotului, elementele noi, completările și capcanele; ce ai lăsat pe dinafară și de ce. Lucrezi după `_comun.md`.

**Notă de la Octopus:** lucrarea rulează pe o copie a registrului Apis. Dacă nu poți scrie raportul în jurnal, îl pui întreg în răspunsul final, înainte de `PENTRU ANDREI:`. Nu raportezi „nefăcut” din cauza asta.
