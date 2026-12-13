Lucrător: claude
Efort: low
Depinde de: 81
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 82: pragul pilotului de explicații — merită rescrise și celelalte capitole?

Citești doar: `Lucru/explicatii-verificare/pascanu2005-c3.json` și `Lucru/explicatii-verificare/pascanu2005-c9.json`; `Echipa/Consum.tsv` (rândurile sarcinilor 80, 81 și 83, dacă există) și din `Echipa/Stare.md` rândul lui Claude (cota rămasă).

**De ce.** Înainte ca rescrierea să pornească pe celelalte unsprezece capitole, se vede pe două dacă standardul nou ține. Hotărârea e mecanică, nu de gust.

Numeri, pe cele două fișiere la un loc: câte explicații au `"trece": true` și câte pică la întrebarea 1 sau 5 (greșeli de fapt).

- Dacă cel puțin 80% trec și cel mult două pică la 1 sau 5: `REZULTAT: făcut`.
- Altfel: `REZULTAT: nefăcut — pilotul sub prag: [cifrele]`. Celelalte capitole nu pornesc; hotărăște Andrei.
- **Decizia lui Andrei (12.12, 04:26), după prima rulare (54/72 = 75%, 0 greșeli de fapt):** primul prag se consideră trecut, pentru că îndreptarea (83) a completat cele 18. Dacă cifrele sunt aceleași, nu mai oprești pentru primul prag; hotărăște doar al doilea prag, consumul.

**Al doilea prag, consumul.** Din `Consum.tsv` iei tokenii sarcinilor pilotului care au rulat (scrierea 80, verificarea 81, îndreptarea și importul 83, dacă e gata) și înmulțești cu 10 (celelalte capitole: 84–113, câte trei sarcini pe capitol, zece grupuri). Dacă estimarea pentru Claude depășește ce arată `Stare.md` ca rămas din cota lui săptămânală (procentul, aplicat la consumul ultimelor 7 zile din același rând), rezultatul e `REZULTAT: nefăcut — pilotul trece, dar consumul estimat ([cifra]) depășește cota rămasă ([cifra])`: capitolele așteaptă la „De decis”, iar Andrei alege câte pornesc. Scrii amândouă cifrele în raport și în `PENTRU ANDREI:`, chiar când pragul trece.

Nu modifici niciun fișier în afară de jurnal. Raportul în jurnal, în trei rânduri, cu cifrele. `PENTRU ANDREI:` spune câte explicații din câte au trecut verificarea și dacă celelalte capitole au pornit.
