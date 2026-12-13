Lucrător: claude
Efort: medium
Scrie în Sistem: da
Fel: cod
Dosar: ~/Desktop/Medicina/Cognito
Schimbă: Sistem/apis.py, Sistem/import_json_copie.py, Sistem/importa.py, Sistem/test_scripturi_date.py, Sistem/test_import_json_copie.py

# Sarcina 325: Remediul după reproba 305 — eticheta lotului se rescrie și în `adaos` și `sens` la renumerotare

Lucrezi după `_comun.md`; testele pe copii; atingi doar codul din `Sistem/`. Regula „Verificările și livrările”: un singur remediu, cu proba care picase.

**Defectul (Codex, jurnal 22:50, sarcina 305):** la renumerotarea lotului la import (304), `aparitii[].lot` trece la numărul nou, dar `aparitii[].adaos` și `sens` păstrează eticheta generată „[lotul N]” cu numărul vechi; `apis.py fise --lot` arată eticheta greșită, iar `apis.py verifica` nu o prinde. Locurile: `Sistem/apis.py:601` generează eticheta; `Sistem/import_json_copie.py:259` rescrie doar câmpurile de legătură.

**Ce faci.** Eticheta se generează dintr-un singur loc (funcție în `apis.py`), iar renumerotarea o rescrie peste tot unde apare (`adaos`, `sens`, orice alt câmp care o conține), în `import_json_copie.py` și în `importa.py` dacă e și acolo; `apis.py verifica` semnalează o etichetă de lot care nu corespunde cu `aparitii[].lot`. Proba lui Codex (două copii cu același număr de lot, a doua cu o completare) trece: `apis.py fise --lot 3` arată eticheta nouă; `verifica` prinde o etichetă veche pusă dinadins. Suita `Sistem` întreagă.

Raportul în jurnal, cel mult 6 rânduri. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
