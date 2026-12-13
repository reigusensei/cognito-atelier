Lucrător: claude
Efort: high
Scrie în Sistem: da
Date separate: registru_apis.json
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 306: termenii Apis ai capitolului 5 din Bănescu 2015 (Variabilitatea genetică, pp. 84–121), un lot nou

Citești: `Protocoale/Apis_v1.35.md` (§§2–7); pp. 84–121 din `Texte/Banescu 2015/`, cu `Semnalari.tsv`, iar unde textul nu ajunge, scanul paginii (pagina PDF = pagina tipărită + 6). Pentru aceste pagini există candidații modelului local (`Coada/stare/140/candidati.json`, pp. 55–104, și `Coada/stare/141/`, pp. 105–154), neverificați: îi poți folosi ca listă de pornire, nu ca adevăr.

**De ce.** Capitolul 5 al cărții de curs urmează în producție (la Codex). Termenii intră înainte, ca lot separat, ca producția să refolosească ID-urile din registru. Loturile capitolelor 1–4 sunt în registru: ce e acolo nu se mai adaugă (`apis.py cauta`).

1. Alegi termenii după criteriile din §2 și scrii în ordinea de citire (§3), după verificarea din §5. Capitolul e lung (de două ori capitolul 4): bibliografia începe la p. 122 („Bibliografie selectivă”), de acolo nu mai e material.
2. Lotul: `python3 Sistem/apis.py lot "Genetică medicală" --surse "Bănescu 2015, cap. 5, pp. 84–121 (PDF 90–127)"`, apoi `apis.py adauga` pe bucăți, câte una pe subcapitol (`banescu2015:c5:s1` Recombinarea genetică, pp. 84–86; `:s2` Mutațiile genetice, pp. 86–108; `:s3` Mutațiile dinamice, pp. 108–112; `:s4` Migrațiile populaționale, pp. 112–113; `:s5` Mecanismele de reparare ale ADN-ului nuclear, pp. 113–121; §6); subcapitolul 2 îl împarți în două bucăți (pp. 86–97 și 98–108). Apoi fișele (§7) pentru elementele noi și completate ale lotului.
3. Figurile și tabelele (XIV–XX) le confrunți cu scanul, unde `Semnalari.tsv` are „tabel sau figură”.

Raportul: numărul lotului, elementele noi, completările și capcanele; ce ai lăsat pe dinafară și de ce. Lucrezi după `_comun.md`.

**Notă de la Octopus:** lucrarea rulează pe o copie a registrului Apis. Dacă nu poți scrie raportul în jurnal, îl pui întreg în răspunsul final, înainte de `PENTRU ANDREI:`. Nu raportezi „nefăcut” din cauza asta.
