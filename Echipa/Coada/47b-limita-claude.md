Lucrător: claude
Efort: medium
Dosar: ~/Desktop/Medicina/Cognito
Depinde de: 47

# Sarcina 47b: limita lui Claude trebuie recunoscută ca limită, iar rândul pentru Andrei e în română

Citești: `Echipa/Coada/stare/47/stare.json` și ultimele 3 000 de caractere din logul sarcinii 47 de la 20:42 (`d35dae2b4701420aa2716fa465818d62.log`); din `Echipa/dirijor.py`, expresia `LIMITA`, locul unde se citește rezultatul lui `claude` și ramura „limita”.

**De ce.** Pe 11.12, la 20:42, sarcina 47 s-a oprit pentru că Claude a ajuns la limita sesiunii de 5 ore: rezultatul CLI are `"api_error_status":429`, `"api_error_type":"rate_limit_error"`, `"api_error":"usage_limit_reached"`, `"terminal_reason":"api_error"`. Dirijorul n-a recunoscut limita: a pus sarcina la „De decis de Andrei” („Fără rezultat terminal (cod CLI: 1)”), iar sarcinile care depind de ea au căzut. Coada a stat degeaba până a venit Andrei, deși limita se reseta singură la 21:20.

1. **Recunoașterea.** Câmpurile de mai sus din rezultatul lui `claude` înseamnă limită, indiferent de textul mesajului. Sarcina se amână ca la orice limită, cu sesiunea păstrată, și se reia singură. Ora reluării o iei din mesaj, dacă o are; altfel reîncerci la intervalul obișnuit.
2. **Sarcinile dependente** ale unei sarcini amânate la limită rămân în așteptare, nu cad.
3. **Limba.** `_comun.md` cere ca linia `PENTRU ANDREI:` să fie în română (rândul sarcinii 46b a ieșit în engleză).

Testele vechi trec; teste noi cu rezultatul real de la 20:42 pus ca probă. Lucrezi într-un worktree și aduci schimbările pe `main` când nu rulează altă sarcină. Raportul în jurnal, după `_comun.md`.
