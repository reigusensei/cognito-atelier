Lucrător: codex
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 289
Schimbă: Lucru/explicatii-verificare/banescu2015-restante-c1-c2.json

# Sarcina 290: explicațiile grilelor corectate din capitolele 1 și 2 din Bănescu 2015, verificate de alt furnizor

Excepție de la regulile comune: modifici doar `Lucru/explicatii-verificare/banescu2015-restante-c1-c2.json` și raportul; nu rulezi nimic care scrie în `Sistem/`.

Citești: `Echipa/Import/EXPLICATII.md` (întreg); `Lucru/explicatii/banescu2015-restante-c1-c2.json`; grilele lor (`python3 Sistem/registru.py --dosar COPIE item arata ID`, pe o copie în `/tmp`); paginile citate, din `Texte/Banescu 2015/`, cu `Semnalari.tsv`, iar unde textul nu ajunge, scanul.

**De ce.** Explicațiile le-a scris Claude (sarcina 289). Înainte să ajungă în aplicație, le verifică alt furnizor.

1. Fiecărei explicații îi pui cele șase întrebări din `EXPLICATII.md`. Ești sever la 1 și 5 (o restrângere, un exemplu făcut regulă, o cifră schimbată) și la 2, 3, 4 și 6 (o explicație care doar repetă cheia pică).
2. Scrii `Lucru/explicatii-verificare/banescu2015-restante-c1-c2.json`: `[{"id", "trece": true|false, "pica": [numerele întrebărilor], "motiv": "…"}]`, cu toate id-urile, în aceeași ordine; la o greșeală de fapt, cu pagina tipărită.
3. Nu corectezi explicațiile.

Raportul: câte trec toate șase, câte pică la fiecare întrebare, greșelile de fapt (1 și 5) cu id-ul și pagina, cele mai slabe trei. Lucrezi după `_comun.md`.
