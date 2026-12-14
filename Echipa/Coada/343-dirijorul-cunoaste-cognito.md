Lucrător: claude
Fel: cod
Efort: medium
Prioritate: sistem
Dosar: ~/Desktop/Medicina/Atelier
Schimbă: Echipa/dirijor.py, Echipa/test_dirijor.py, Echipa/Atelier.md, Echipa/Coada/_comun.md

# Sarcina 343: Dirijorul cunoaște aplicația „Cognito” (redenumirea lui Tyto nou, lucrarea 341)

Lucrezi după `_comun.md`, în atelier, în copia ta. Schimbare minimă, fără altă reorganizare și fără să atingi coada, MCP sau panoul dincolo de textele de mai jos.

**De ce.** După 341, aplicația construită de `../Tyto-nou/construieste-nou.sh` se numește „Cognito” (procesul `Cognito`, pachetul `/Applications/Cognito.app`). Dirijorul știe doar `TYTO_PROCESE = ("Tyto", "Tyto nou")` (`tyto_deschis`, r. ~1274), `APLICATII["tyto-nou"][0] = "Tyto nou"` (r. ~257) și mesajele „Închide Tyto și Tyto nou” (`motiv_tyto`, pagina de stare, panoul). Fără schimbare, o instalare viitoare ar putea înlocui `Cognito.app` cât e deschisă, iar mesajele i-ar cere lui Andrei să închidă o aplicație care nu mai există.

1. `TYTO_PROCESE = ("Tyto", "Tyto nou", "Cognito")`. `APLICATII["tyto-nou"]` păstrează cheia `tyto-nou` (antetul `Construiește: tyto-nou` al sarcinilor rămâne valabil) și primește numele „Cognito”; `CONSTRUIRI` acceptă și `cognito` ca sinonim al lui `tyto-nou`.
2. Mesajele: „Închide Tyto și Tyto nou” / „Tyto sau Tyto nou este deschis” → includ „Cognito” (`motiv_tyto`, `noteaza_asteptarile_planului`, punctul din pagina de stare și din panou, rândul din `Coada/_comun.md` despre instalare).
3. Teste: în `test_dirijor.py`, `tyto_deschis` cu un `pgrep` simulat care găsește „Cognito” întoarce True, iar numele din `APLICATII["tyto-nou"]` e „Cognito”; toate testele vechi trec (`test_dirijor.py`, `test_atelier.py`).
4. `Atelier.md`: un rând la aplicații: Cognito (fost Tyto nou), construită de `../Tyto-nou/construieste-nou.sh`.

**Ce nu intră:** construirea sau instalarea aplicației (344), schimbări în coadă, în MCP sau în `muta_medicina.py`.

**Raportul:** diff-ul pe scurt, testele înainte și după, și rândul: „panoul cozii trebuie repornit ca să vadă aplicația Cognito” (o face Octopus). `PENTRU ANDREI: nimic nou`. Apoi `REZULTAT:`.
