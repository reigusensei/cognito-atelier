Depinde de: 184
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 185: Verificarea de la alt furnizor a lucrării 184 (atelierul fără opriri false) și ramura finală pentru mutare

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic. Lucrezi în clona ta, `Lucru/atelier-175/cognito`: aduci ramura `atelier-184` a lui Claude cu `git fetch` (calea Git-ului e în raportul lucrării 184) și o verifici într-o ramură de lucru separată. Nu atingi coada reală, `Sistem/`, `Harta/`, `Materii/` și nici `Echipa/` din Cognito real.

**De ce.** Claude (184) a schimbat paza ca lucrările să nu se mai oprească pentru fișierele schimbate de altcineva și ca jurnalul atelierului să se comită la fiecare publicare. E cod care hotărăște ce intră într-un commit și ce oprește o lucrare, deci îl verifică alt furnizor înainte de mutare.

**Ce verifici**, cu probe pe copii, nu din citit:
1. Cazurile reale din 12.12 (rapoarte necomise ale altora în jurnal; plan, protocol sau fișier de sarcină schimbat de Octopus în timpul lucrării; commit străin apărut între timp) nu mai opresc lucrarea și nu intră în commitul ei.
2. Paza n-a slăbit: cauți o scriere făcută chiar de lucrare (în afara lui `Schimbă:`, în `Sistem/`, `Harta/`, `Materii/`, în `.claude/`, într-un dosar fără Git) care trece neobservată sau e pusă în seama altcuiva. Reiei și cazurile tale din raportul lucrării 174, punctul 2.
3. Două lucrări care se publică în același timp: niciun raport pierdut, niciun commit amestecat.
4. Suita, pe ambele versiuni de Python/SQLite.
5. Dacă trece: unești în `atelier`, fără să rescrii commituri, `atelier-184` și ramurile tale `atelier-191` (reparațiile importului JSON) și `atelier-195` (oprirea panoului și `revino`), și spui commitul final din care se face mutarea. Dacă verificarea 192 a lui Claude (pentru `atelier-191`) e în jurnal cu „nu”, lași `atelier-191` afară și spui. Proba nativă (`Lucru/atelier-183/proba_nativa.py`) o treci pe ramura finală și dai comanda unică pentru Andrei.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
