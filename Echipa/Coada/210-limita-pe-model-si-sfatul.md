Depinde de: 206
Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 210: Limita pe model, nu pe agent, și cele patru condiții ale verificării 199 pentru sfatul din panou — pe o ramură de după mutare

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Lucrezi în clona ta, `Lucru/atelier-175/cognito`, pe o ramură nouă `dupa-mutare-2`, pornită din `dupa-mutare` (`72deafb`), cu câte un commit pe punct. `final` nu o atingi. Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** (1) La 03:22 (13.12), lucrarea 203 a lui Claude pe Fable a atins limita separată „Fable only”; dirijorul a pus atunci tot agentul `claude` la limită până la 10:00, deși Claude pe Opus avea 87% din fereastra de 5 ore și 26% pe săptămână. Toate lucrările lui Claude stau șase ore degeaba. (2) Verificarea 199 (Claude, jurnal 03:27) a spus „da, după mutare” sfatului din panou, cu condiții.

**Ce faci**, fiecare cu proba care îl reproduce întâi:
1. **Limita pe model:** când mesajul limitei sau citirea CodexBar arată o fereastră a unui singur model (de pildă „Fable only”, `extraRateWindows`), se amână doar lucrările care cer acel model; celelalte lucrări ale agentului merg mai departe. Panoul și „De decis” spun ce model e la limită și până când. Fără informație despre model, comportamentul de azi rămâne.
2. **Sfatul (199):** `panou.html` intră în codul atelierului (`COD_ECHIPA`), ca sfatul să se vadă după mutare; „la 0%” și „ajunge” se ascund până când intervalul ține cont și de schimbarea ritmului, nu doar de rotunjire (pe istoricul real, Claude a căzut în interval de 7 ori din 20, Codex niciodată); un `stare.json` stricat nu mai dărâmă pornirea și `/date`; o sarcină `verificarea-N` cu `Fel: cod` e recunoscută ca verificare.

Suita pe ambele versiuni; probele mutării și ale întoarcerii trec și pe ramura asta.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
