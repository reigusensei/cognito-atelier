Lucrător: codex
Efort: high
Scrie în Sistem: da
Date separate: registru_apis.json
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 306, 307

# Sarcina 312: termenii Apis ai capitolului 6 din Bănescu 2015 (Farmacogenetică. Farmacogenomică, pp. 125–132), un lot nou

Citești: `Protocoale/Apis_v1.35.md` (§§2–7); pp. 125–132 din `Texte/Banescu 2015/`, cu `Semnalari.tsv`, iar unde textul nu ajunge, scanul paginii (pagina PDF = pagina tipărită + 6). Candidații modelului local pentru aceste pagini: `Coada/stare/141/candidati.json` (pp. 105–154), neverificați; listă de pornire, nu adevăr.

**De ce.** Capitolul 6 urmează în producție (la Claude). Termenii intră înainte, ca lot separat. Loturile capitolelor 1–5 sunt în registru: ce e acolo nu se mai adaugă (`apis.py cauta`). Lucrarea pornește după producția capitolului 5, ca numărul lotului să nu se ciocnească.

1. Alegi termenii după criteriile din §2 și scrii în ordinea de citire (§3), după verificarea din §5. Bibliografia începe la p. 132 („Bibliografie selectivă”); de acolo nu mai e material.
2. Lotul: `python3 Sistem/apis.py lot "Genetică medicală" --surse "Bănescu 2015, cap. 6, pp. 125–132 (PDF 131–138)"`, apoi `apis.py adauga` (capitolul e scurt: o bucată pentru pp. 125–129, una pentru tabelele pp. 130–132; §6). Apoi fișele (§7) pentru elementele noi și completate.
3. Tabelele cu medicamente, enzime și alele (pp. 126–128, 131–132) le confrunți cu scanul.

Raportul: numărul lotului, elementele noi, completările și capcanele; ce ai lăsat pe dinafară și de ce. Lucrezi după `_comun.md`.

**Notă de la Octopus:** lucrarea rulează pe o copie a registrului Apis. Dacă nu poți scrie raportul în jurnal, îl pui întreg în răspunsul final, înainte de `PENTRU ANDREI:`. Nu raportezi „nefăcut” din cauza asta.
