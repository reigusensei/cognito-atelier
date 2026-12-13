Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Depinde de: 55

# Sarcina 56: comparația verificatorilor — același pachet, agenți și eforturi diferite, fără să atingă datele

Citești: din `Echipa/dirijor.py`, fluxul `Tip: verificare` (etapa „chei fixate”) și `Tip: productie`; `Sistem/pachet_verificare.py` (doar interfața); raportul sarcinii 49 din `Echipa/Jurnal.md`. Dacă la sfârșitul acestui fișier există secțiunea „Observațiile celui de-al doilea cititor”, ții cont de ele unde nu contrazic sarcina.

**De ce.** Verificarea rulează azi la efort mare, cu agentul care se nimerește, fără nicio cifră care să spună cine verifică mai bine și mai ieftin. Unealta din comunitate pentru asta e Promptfoo; aici facem același lucru cu ce avem, ca să meargă pe abonamente și fără instalări.

1. **Tip nou de sarcină, `Tip: comparatie`:** antetul dă `Profil` (un capitol deja verificat) și lista de configurații (`agy`, `claude` cu `Efort` și `Model` diferite, `codex`). Dirijorul, din afara sandboxului, rulează pentru fiecare configurație doar etapa oarbă („cheile din sursă”) pe același pachet. Nu promovează, nu scrie în `Sistem/` și nu schimbă starea niciunei grile.
2. **Rezultatul:** un tabel în `Lucru/comparatii/` și în raport: pe configurație, câte chei coincid cu cheia verificată din bază, tokenii pe categorii, durata. Grilele la care configurațiile diferă sunt listate cu pagina.
3. **Limite:** o configurație al cărei agent e la limită se sare și se notează; sarcina nu așteaptă.

**Ce nu intră:** schimbarea regulilor de verificare, instalarea Promptfoo. Tu nu rulezi comparația reală (n-ai rețea): o pornește coada, cu o sarcină de comparație pe care o lași ca ciornă, pentru capitolul XIII, cu trei configurații.

Teste cu lucrători simulați: comparația nu scrie în date, tabelul iese, agentul la limită e sărit. Testele vechi trec. Lucrezi într-un worktree și aduci schimbările pe `main` după `_comun.md`. Raportul în jurnal.

## Observațiile celui de-al doilea cititor
- **Riscuri pentru date/Mac:** cheile verificate și pachetul trebuie citite dintr-o copie temporară a `Sistem/cognito.db` (nu direct pe baza live, pentru a evita blocajele WAL cu Tyto), iar fiecare configurație rulată într-un director temporar separat, fără acces la bază și fără să vadă rezultatele celorlalte.
- **Risc de concurență:** o comparație folosește mai mulți agenți (`agy`, `claude`, `codex`), dar intră într-o singură bandă Pueue; dirijorul trebuie să ia `agent-<agent>.lock` pentru fiecare configurație (sau să o sară/amâne dacă agentul lucrează deja), ca să nu ruleze două sesiuni pe același agent.
- **Neprobabil în sandbox:** rularea reală cu rețea, parsarea tokenilor reali pe categorii și combinarea `Model:` + `Efort:` pe etapa de verificare (în sarcina 46b `Model:` era permis doar la text liber) rămân neprobate până la rularea ciornei reale.
- **Lipsește ca să nu se revină la Terminal:** antetul pentru `Tip: comparatie` (inclusiv câmpul `Lucrător:` și generarea automată a liniei `PENTRU ANDREI:` din rezultate) trebuie acceptat de panou/`ciorna N`, iar ciorna lăsată pentru capitolul XIII validată cu parserul dirijorului ca să pornească dintr-un clic.
- **În plus:** `Depinde de: 55` nu are dependență tehnică (comparația nu folosește MCP); dacă 55 ajunge la „De decis”, blochează inutil 56.
