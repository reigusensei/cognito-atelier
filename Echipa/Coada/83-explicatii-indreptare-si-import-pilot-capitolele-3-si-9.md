Lucrător: claude
Efort: medium
Scrie în Sistem: da
Depinde de: 81, 71, 78, 120
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 83: explicațiile îndreptate după verificare și importate — pilot capitolele 3 si 9

Citești: `Echipa/Import/EXPLICATII.md` („Drumul unui capitol”, pasul 3); din `Lucru/explicatii/` și `Lucru/explicatii-verificare/`, fișierele `pascanu2005-c3.json` și `pascanu2005-c9.json`; din `Echipa/Jurnal.md`, primele rânduri ale intrărilor „Gemini → Andrei și Octopus: verificarea reparațiilor” și „Gemini → Andrei și Octopus: revizia scripturilor de date”.

**Paza, înainte de orice:** dacă vreuna dintre cele două intrări ale lui Gemini spune că nu e sigur să se scrie în date sau că importul explicațiilor are un defect grav, sau dacă vreuna lipsește, nu imporți nimic. Îndrepți doar fișierele (pasul 1), faci commit și încheii cu `REZULTAT: nefăcut — importul așteaptă reparațiile la date`.

1. **Îndreptarea.** Pentru fiecare explicație cu `"trece": false`: dacă pică la 2, 3, 4 sau 6, o rescrii după motivul lui Gemini, cu pagina în față. Dacă pică la 1 sau 5, o corectezi doar dacă pagina lămurește fără dubiu; altfel pui la loc explicația veche a acelui id, din Git (versiunea fișierului de dinaintea rescrierii). Dacă nu ești de acord cu Gemini, lași explicația ta și spui de ce în raport.
2. **Importul**, cu Tyto și Tyto nou închise:
   `python3 Sistem/registru.py explicatii importa Lucru/explicatii/pascanu2005-c3.json`
   `python3 Sistem/registru.py explicatii importa Lucru/explicatii/pascanu2005-c9.json`
   apoi `python3 Sistem/registru.py verifica`.
3. Nu atingi grilele și nimic altceva din `Sistem/`.

Raportul în jurnal: câte au trecut din prima, câte ai îndreptat, câte au rămas cu explicația veche (cu id-urile), unde nu ești de acord cu Gemini, ce au întors comenzile. Commit pe fișiere (`git add -f`) și pe jurnal.
