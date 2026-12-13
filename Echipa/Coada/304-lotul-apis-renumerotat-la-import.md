Lucrător: claude
Efort: medium
Scrie în Sistem: da
Fel: cod
Dosar: ~/Desktop/Medicina/Cognito
Schimbă: Sistem/importa.py, Sistem/apis.py, Sistem/test_scripturi_date.py, Sistem/test_import_json_copie.py

# Sarcina 304: Lotul Apis se renumerotează singur la import când numărul a fost luat între timp

Lucrezi după `_comun.md`. Testele pe copii (`/tmp`, `--dosar`); nu scrii în datele reale: lucrarea atinge doar codul din `Sistem/`.

**De ce.** O lucrare Apis pe copie ia numărul lotului la copiere; dacă între timp o producție a adăugat un lot aceleiași materii în registrul real, importul controlat refuză totul (azi, lotul capitolului 2, renumerotat de mână de Octopus de la 16 la 17). Din cauza asta loturile Apis nu pot rula în paralel cu producțiile.

**Ce faci.** În importul controlat al lui `registru_apis.json` (`importa.py`), când diferența aduce un lot nou al cărui număr există deja în registrul real: lotul primește următorul număr liber al materiei, iar toate pozițiile și trimiterile din diferență care îl numesc se rescriu la fel (elementele, fișele, `surse`, ce mai leagă lotul); dacă lotul cu același număr din real are același conținut (aceeași sursă și aceleași elemente), diferența e considerată deja importată, fără dublare. Nimic altceva din import nu se schimbă. Raportul importului spune renumerotarea.

**Probe:** două copii pornite din același registru, fiecare cu un lot nou cu același număr, importate pe rând: a doua primește numărul următor, elementele ei își păstrează legăturile, `apis.py verifica` trece; a doua copie cu lot identic cu primul nu dublează nimic. Suita `Sistem` întreagă trece.

Raportul în jurnal, cel mult 8 rânduri. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
