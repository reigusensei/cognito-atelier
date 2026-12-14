Eligibili: codex, claude
Fel: cod
Efort: medium
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Atelier
Schimbă: Echipa/dirijor.py, Echipa/test_dirijor.py, Echipa/Atelier.md

# Sarcina 360: la publicare, dirijorul păstrează fișierele din `Lucru/` scrise de lucrare (ignorate de Git), în loc să le piardă odată cu copia

Lucrezi după `_comun.md`, în atelier, în copia ta. Schimbare minimă.

**De ce.** `Lucru/*` e ignorat de Git în Cognito; o lucrare care scrie acolo (verdictele verificării 316: `Lucru/explicatii-verificare/banescu2015-c6.json`; 332: `…-restante-c3-c4.json`) pierde fișierul când dirijorul șterge copia la publicare — semnalat de Claude Code pe 14.12, 04:40 (jurnal, id 295), repetat la 332 (16:05). Lanțurile de explicații depind de aceste fișiere.

1. La publicare (și la „Fără commit”), înainte de ștergerea copiei: fișierele din `Lucru/` nou create sau modificate în copie față de dosarul comun se copiază în dosarul comun (fără suprascriere a unui fișier mai nou de acolo; la conflict, copia primește sufixul `.din-copie-N` și raportul o numește). Doar `Lucru/`; datele (`Sistem/`) rămân pe regulile lor.
2. Rândul pentru Andrei/raportul publicării numește fișierele aduse.
3. Probe: fișier nou în `Lucru/` → ajunge în dosarul comun; fișier identic → nimic; fișier mai nou în comun → sufix; o lucrare fără `Lucru/` → neschimbat.
4. `Atelier.md`: un rând la publicare.

Raportul: diff-ul pe scurt, testele înainte și după. `PENTRU ANDREI: nimic nou`. Apoi `REZULTAT:`.
