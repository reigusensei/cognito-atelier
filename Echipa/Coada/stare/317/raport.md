# Sarcina 317: explicațiile Bănescu 2015 cap. 6, îndreptate

- Trecute din prima: 10 din 20. Îndreptate: 10 (g03, g10, g12, g13, g14, g15, g16, g17, g20, g22). Rămase fără explicație în urma îndreptării: 0. g09 și g11 nu aveau explicație în lot (grile „nesigur”).
- Dezacord cu verificatorul: niciunul. La g10, g20 și g22 stă forma din carte, pentru examen, plus un rând cu varianta din literatură; la g22 am scos mecanismul inventat pentru benzidină.
- Surse: textul pp. 125–131, scanul pp. 128, 129 și 131, grilele de pe o copie a bazei. Literatura: din cunoștințele mele și referințele verificatorului, fără să le deschid.
- Fișiere (commit 1ace9e9, doar ele): `Lucru/explicatii/banescu2015-c6.json`, `…/banescu2015-c6-indreptate.json`. Fără import, fără scrieri în date.
- Teste: JSON valid, 20 de id-uri în aceeași ordine, schimbate doar cele 10. Comenzi noi: niciuna.
- **Deschis (dirijor):** `Lucru/explicatii-verificare/banescu2015-c6.json` lipsește din Cognito (scris în copia lui 316, ignorat de `.gitignore`, șters la publicare). Am recuperat verdictele din jurnalul de sesiune al lui 316 (`stare/316/93d6…751.log`, item_25 și item_26); nu am refăcut fișierul (e în afara câmpului „Schimbă:”).
- **Înainte de 329:** aceeași pierdere poate lovi `…c6-reverificare.json`, iar 330 citește ambele fișiere. Cele trecute din prima = id-urile care nu sunt în `…c6-indreptate.json`. Trimis lui Octopus (jurnal, intrarea 295, prin `adauga-mesaj`; unealta MCP a fost refuzată de permisiuni).
- Protocol: EXPLICATII pasul 4 (și 329) spune „întrebările 1 și 5 (termenul decisiv)”; termenul decisiv e întrebarea 3, iar 5 sunt erorile de tipar/OCR.
