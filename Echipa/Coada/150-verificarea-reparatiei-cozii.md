Lucrător: claude
Efort: medium
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem

# Sarcina 150: verificarea reparației cozii (147), de la alt furnizor, și locul ținut de o lucrare oprită

Citești: `Echipa/Coada/147-coada-nu-mai-sta.md`; raportul sarcinii 147 din `Echipa/Jurnal.md` (12.12, 14:44); `git show c59a9b5`; din `Echipa/De_facut.md`, primul rând de la „Mărunte de sistem” (12.12, 14:30).

**De ce.** Reparația a scris-o GPT; o verifică alt furnizor. Tu nu ești în sandboxul lui Codex, deci poți proba și ce el a simulat.

**Ce verifici**, fiecare cu o probă pe o copie (`--dosar` în `/tmp`), nu din citit:
1. O eroare a lui `pgrep` nu mai apare ca „Tyto deschis”; scrierile în date rămân oprite cât nu se poate verifica.
2. Două porniri simultane nu lasă două daemoane Pueue și nu strică `state.json`; `stare` fără acces la socket citește din `tablou.json` și spune vechimea.
3. O aprobare consemnată (`dirijor.py aproba N`) se aplică și la reluare; cota rămasă nu mai e citită drept cotă consumată.
4. Anunțul de repaus apare o singură dată pentru același motiv.
5. Apis: rezultatele se păstrează pe pagină, reluarea cere doar paginile picate, un lot căzut nu ține următorul.
6. Un răspuns reușit are prioritate față de o reîncercare 429.

**Ce repari** (proba care pică, apoi reparația cea mai mică): o lucrare oprită la reluare („Rularea a fost întreruptă”) nu mai ține locul agentului în Pueue cât așteaptă banda de date pentru paza datelor (văzut pe 12.12, 14:30: sarcina 102 a ținut banda lui Claude 15 minute în spatele sarcinii 147, iar `reia --forteaza` răspundea „rulează acum”). Defectele mici găsite la 1–6 le repari la fel; cele mari le descrii și le lași.

Nu atingi datele și nici protocoalele. Raportul în jurnal, pe puncte, cu „dovedit / infirmat / neverificat”. Lucrezi după `_comun.md`.
