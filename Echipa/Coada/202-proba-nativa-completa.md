Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 202: Proba nativă completată cu ce n-acoperă încă: două publicări reale deodată și întreruperea reală a lui `muta` și `revino`

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în `Lucru/atelier-183/proba_nativa.py` (aceeași cale, aceeași comandă) și în clona ta, `Lucru/atelier-175/cognito`. Ramura `final` (`39b287a`) nu o schimbi. Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Verificarea 197 (Fable, jurnal 00:59) a spus „se poate aplica: da” ramurii `final`, cu proba nativă rulată de Andrei pe Mac ca ultim pas înainte de mutare. A găsit că proba nu acoperă: două lucrări reale publicate deodată prin Pueue și întreruperea reală a lui `muta` și `revino`. Le-ai cerut și tu la 23:37. Andrei rulează proba o singură dată, deci trebuie să fie completă.

**Ce faci.**
1. Adaugi în probă, pe `final`, cu servicii native: (a) două lucrări reale (una Codex simulat în copie, una Claude simulat în dosarul comun) publicate deodată prin Pueue în același Git; fiecare commit are doar fișierele lucrării lui, iar rapoartele se comit separat. (b) SIGKILL la `muta` după pornirea panoului nou, apoi `revino`: totul identic și niciun serviciu al atelierului rămas pornit. (c) SIGKILL la `revino` după oprirea serviciilor atelierului, apoi `revino` din nou: se termină. Fiecare condiție, verdict separat; la eșec, dovezile în `Lucru/atelier-183/diagnostic/`.
2. Siguranța probei: nu atinge niciodată `~/.cognito/mcp.sock` și nici daemonul Pueue real, inclusiv fără `--punte-veche`; prima linie arată commitul probat (`Atelier 39b287a (final)`).
3. Ramura `atelier` a clonei o muți pe `final` (`git branch -f atelier final`), ca o mutare fără `--ref` să nu mai instaleze `e5e09af`.
4. Dai în raport, pe câte un rând: comanda probei și comanda exactă a mutării reale (`muta` cu `--ref refs/heads/final` și opțiunile din `Atelier.md`), plus `muta --proba`, care trebuie să arate „Cod din 39b287a”.

Suita pe ambele versiuni de Python/SQLite.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat” și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
