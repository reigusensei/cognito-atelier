Lucrător: claude
Efort: medium
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Depinde de: 68

# Sarcina 69: reparațiile din revizia lui Gemini — panoul și mesajele (defectele 11 și 12); probele care nu se pot crede

Citești: din `Echipa/Jurnal.md`, intrarea „Gemini → Andrei și Octopus: revizia codului de coordonare” (11.12, 23:53), punctele 11 și 12; `Echipa/test_punte_mcp.py`; din `Echipa/test_dirijor.py`, `test_tyto_deschis_nu_se_gaseste_pe_sine`.

1. **Defectul 11:** `do_POST` acceptă cereri fără `Origin`; `argumente()` judecă pe un tablou vechi de până la 30 s; un motiv care începe cu `-` strică `inchide`; `"actiune": []` dă o eroare neprinsă.
2. **Defectul 12:** panoul îi cere lui Andrei „Închide Tyto” și în timpul construirii, iar după `opreste` sau după o prăbușire arată agentul ca „lucrează”.
3. **După instalare, dirijorul verifică dacă aplicația pornește** (proba Electron din sarcina 58 ajunge; dacă pică, apare la „De decis de Andrei”, cu ce a văzut).
4. **Probele:**
   a. `test_tyto_deschis_nu_se_gaseste_pe_sine` pică în sandbox la fiecare sarcină, din cauza lui `pgrep`. O faci să nu depindă de lista reală de procese, ca „testele vechi trec” să fie adevărat.
   b. În `test_punte_mcp.py`, `test_cap_la_cap` și `test_refuzuri_fara_cod` au picat când le-a rulat Octopus în afara sandboxului, pe Linux: drepturile socketului (755 în loc de 600) și trimiterea unei cereri prea mari (legătura închisă înainte de sfârșitul scrierii). Lămurești dacă e codul sau proba și repari ce e de reparat; drepturile socketului nu au voie să depindă de `umask`.
   c. Nicio probă a punții nu atinge `~/.cognito/` real.

La 1 și 2: întâi proba care pică, apoi reparația, ca la sarcina 67.

**Ce nu intră:** unelte noi, aspectul panoului.

Raportul în jurnal. Lucrezi într-un worktree și aduci schimbările pe `main` după `_comun.md`.
