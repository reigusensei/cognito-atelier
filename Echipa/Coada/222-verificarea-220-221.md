Depinde de: 221
Dosar: ~/Desktop/Medicina/Cognito
Efort: medium
Lucrător: codex
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 222: Verificarea de la alt furnizor: proba de rezistență (220) de Claude și ajutorul din panou (221) de Codex

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul); nu repari nimic. Aduci ramura `ajutor` a lui Claude (calea Git-ului e în raportul 221) în clona ta și o verifici pe o ramură separată. Nu atingi coada reală și nici `Sistem/`, `Harta/`, `Materii/`.

**De ce.** Claude (221) a pus în panou un „Ce înseamnă” pentru fiecare card de la „De decis”. Textul trebuie să spună adevărul despre ce face fiecare buton, pentru că Andrei va apăsa după el.

**Ce verifici:** inventarul cardurilor e complet față de cod (cauți un card care lipsește); pentru fiecare buton, textul spune exact ce face comanda din spatele lui (reia, `--forteaza`, `--fara-commit`, `inchide` și celelalte), mai ales unde o alegere poate publica ceva nedorit; nicio acțiune nouă; pagina se generează pentru fiecare fel de card.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
