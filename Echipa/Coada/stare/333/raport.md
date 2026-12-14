# Sarcina 333: explicațiile grilelor corectate, Bănescu 2015 cap. 3–4
- Trecute din prima: 8 din 14. Îndreptate: 6 (c3-g32, c4-g06, g26, g27, g29, g30). Scoase: 0.
- Lipsă: `Lucru/explicatii-verificare/banescu2015-restante-c3-c4.json` (verificarea 332) nu există. Am luat id-urile și numerele întrebărilor din jurnalul de execuție al lui 332 (g32: 2,6; g06: 1,3; g26: 4; g27: 2,3,6; g29: 4; g30: 1,2); motivele sunt pierdute, deci am refăcut judecata pe pagină și scan.
- La întrebarea 1: g06 lega invers XIST de X inactiv și spunea că genele nu se mai exprimă (cartea: majoritatea). La g30 nu am găsit sigur eroarea: am scos ce nu era în pagină („permanentă”). Fără motive, nu pot spune unde nu sunt de acord cu verificatorul.
- Cauza probabilă: `.gitignore` (`Lucru/*`) lasă în afara Gitului `explicatii-verificare/`; fișierul scris de Codex în copie s-a șters cu ea. Lipsesc și `banescu2015-c6.json` și orice `…-reverificare.json`.
- De reparat (Octopus): 334 își va pierde probabil fișierul la fel, iar 335 are nevoie de el și de cel din 332. Pentru 335: trecutele din prima = cele 14 minus lista din `…-indreptate.json`.
- Test: importul pe o copie a bazei: 14 noi, 0 schimbate. Datele reale neatinse.
- Commit doar cu `Lucru/explicatii/banescu2015-restante-c3-c4.json` și `…-indreptate.json`. `Sistem/registru_apis.json` era deja modificat; nu l-am atins.
