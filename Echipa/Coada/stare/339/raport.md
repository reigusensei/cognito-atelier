# Mutarea folderului Medicina
- Inventarul Mac a găsit 392 de fișiere și 1.771 de apariții. Starea salvată Pueue are 1.113 apariții. Git a listat 11 copii de lucru legate. [Inventarul JSON pe fișier](/tmp/cognito-339-inventar.json)
- Comenzi: `inventar`, `muta --destinatie ~/Medicina --proba`, `muta`, `verifica`, `revino`. Planul, copiile private și pașii se păstrează în `Cognito/.git/cognito-mutare/`.
- Pe copia temporară au trecut 6 probe, inclusiv replanificarea și publicarea unei lucrări doar pentru citire, repararea Git și reluarea după SIGKILL în ambele sensuri.
- Suita existentă Echipa: 416 probe trecute, 2 sărite din cauza socketurilor. Proba nouă cu Pueue și panou native a fost sărită din aceeași cauză.
- De verificat pe Mac: proba nativă și agentul launchd (plistul instalat lipsește din locul standard). Pe profilul agy consultat, `agy mcp list` nu a afișat servere.
- De făcut manual la mutare: legarea folderului în Claude Desktop, proiectul Cognito din claude.ai și ChatGPT, apoi selectarea lui în Tyto și Tyto nou. Mutarea și revenirea au rulat doar pe copie.
- Fișiere livrate: `Echipa/muta_medicina.py`, `Echipa/test_muta_medicina.py`, `Echipa/Atelier.md`. Publicarea pregătirii nu cere schimbări de protocol.
