Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 240: Ajutorul din panou, corectat după verificarea 222: ce publică direct fiecare buton și ce poate suprascrie

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Continui pe clona ta din 221 (`Lucru/atelier-221/cognito`, ramura `ajutor`), cu un commit nou. Nu atingi coada reală.

**De ce.** Verificarea 222 (Codex, jurnal 05:06) a dat „nu”: explicațiile ascund publicarea directă și dau o garanție falsă. Citește raportul 222 întreg. Pe scurt:
- „Reia după control” și „Reia” la eroare folosesc `--forteaza`: oprite în publicare, aplicare, promovare sau paza datelor, trec direct la publicare, fără un nou apel al asistentului. „Doar citire” acceptă și schimbările deja făcute.
- „Commit cu tot” poate suprascrie sau șterge fișiere urmărite din dosarul comun, inclusiv din `Harta/` și `Materii/`. „Fără commit” publică și sare salvarea fișierelor lucrării.
- „Octopus le deblochează” apare și când agentul însuși a schimbat nepermis `De_facut.md`.
- „Arhivează jurnalul acum”, „Aprobă pragul” (aprobă și depășirea cotei) și alegerea agentului (mută și ciorna în coadă) au explicații incomplete.

**Ce faci.** Rescrii textele, ca fiecare buton să spună exact ce face, mai ales ce publică fără o nouă verificare și ce fișiere poate suprascrie, și când să nu fie apăsat. Regula „Octopus le deblochează” se aplică doar când fișierele în joc nu au fost scrise de lucrarea însăși (dacă dirijorul poate ști asta; altfel, textul spune „verifică întâi cine a scris fișierul”). Doar text și afișare, cu probe pentru fiecare punct din 222.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commitul și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
