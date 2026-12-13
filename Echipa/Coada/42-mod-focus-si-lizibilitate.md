Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 49
Construiește: tyto-nou

# Sarcina 42: modul focus și lizibilitatea în Tyto nou

Acordul lui Andrei: 11.12, 20:27. Pornește după sarcinile firului 1 (sistemul AI are prioritate). Instalarea o face dirijorul, după `REZULTAT: făcut`; tu construiești doar cu `--fara-instalare`.

Citești: `../Tyto-nou/AGENTS.md` („Cum lucrăm”, „Testele”), `../Tyto-nou/INTERFATA.md` și, din `../Tyto-nou/nou.html`, ecranul de Start, ecranul de grile și caseta de dicționar deschisă dintr-un termen.

**De ce.** Proba lui Andrei din 11.12 (`Sistem/semnalari.jsonl`, `Sistem/idei.jsonl`):
- Start: „Interfața nu-mi place. Este seacă, mică, greu de privit și incomfortabilă.”
- Grile: „Mod focus în care se ascund meniurile și rămâi concentrat doar pe grilă. Pe lângă că ocupă o cantitate mică din ecran, e și încărcat cu multe denumiri.”
- Caseta de dicționar (deschisă din „cromozom Y”): ideea îi place; aranjarea e greu de citit și cere atenție ca să vezi unde ești și ce citești.

1. **Modul focus pe ecranul de grile.** Un buton și o tastă îl pornesc și îl opresc; `Esc` iese. În focus rămân doar enunțul, variantele, butonul de răspuns și, după răspuns, verdictul cu explicația. Meniurile, etichetele și contoarele se ascund; progresul rundei rămâne ca o linie subțire. Grila ocupă lățimea de citit a ferestrei, cu literă mai mare. Alegerea se păstrează între runde.
2. **Caseta de dicționar.** O singură coloană, în ordine fixă: termenul, sensul pe scurt, apoi restul. Termenul din care s-a deschis rămâne marcat în grilă cât e caseta deschisă.
3. **Start.** Două variante statice, cu literă și spațiere mai mari, salvate ca imagini în `Echipa/Imagini/`. Nu schimbi ecranul de Start până nu alege Andrei una.

4. **Pornirea.** Cât se citesc datele, fereastra arată „Se încarcă…”, nu un ecran gol (11.12, 20:15: Andrei a văzut o fereastră goală la prima pornire după instalare; la a doua încercare s-a deschis).

5. **„Discută grila”.** Pe ecranul de verdict, un buton care pune în clipboard grila, bifele lui Andrei, cheia și explicația, ca întrebare gata de lipit, și deschide aplicația de chat aleasă în setări. Ideea lui Andrei din 11.12, 20:23 (`Sistem/idei.jsonl`, la `c1:g046`): explicația nu i-a ajuns și a vrut să întrebe mai departe.

**Ce nu intră:** logica rundelor (`runde.js`), datele, tema de culori.

Testele vechi trec toate; adaugi teste pentru modul focus (pornire, oprire, păstrarea alegerii). Pui în raport imaginile „înainte” și „după” pentru punctele 1 și 2. Raportul în jurnal, după `_comun.md`.
