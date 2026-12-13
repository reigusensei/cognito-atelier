Dosar: ~/Desktop/Medicina/Atelier
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/dirijor.py, Echipa/impartire.py, Echipa/test_echilibrare.py

# Sarcina 257: Remediul unic pentru împărțire: agentul fără cotă nu mai e ales, tabloul vechi nu mai ține lucrarea

Lucrezi după `_comun.md`, în atelier. Nu atingi coada reală; probele pe copii, ca în 253. Regula: `~/Desktop/Medicina/Cognito/Protocoale/Sistem_echipa.md`, punctul „Verificările și livrările” (un singur remediu, cu probele care picau).

**De ce.** Verificarea 254 (Codex, `Echipa/Jurnal.md`, 13:20) a infirmat împărțirea din 253 în două locuri, cu pașii de reproducere în raport:
1. Cu `Eligibili: claude, codex`, când Claude are resetul mai apropiat în tablou și o limită consemnată, `planifica()` îl fixează pe Claude și lasă lucrarea pe loc, deși Codex are cotă. La fel cu `Eligibili: codex` și fereastra Spark la 0%, deși cota comună e pozitivă.
2. Cu tabloul mai vechi de 30 de minute și panoul închis, două treceri ale veghei nu pornesc o lucrare care încape; ea intră abia după reîmprospătare.

**Ce faci.** (1) Un agent cu limită consemnată sau cu fereastra aplicabilă la 0% nu e ales; lucrarea merge la celălalt agent din `Eligibili:` dacă estimarea încape, altfel la „De decis”, cu motivul. (2) Când tabloul e mai vechi de 30 de minute, veghea îl reîmprospătează înainte să planifice. Fiecare cu proba din 254 care pică înainte și trece după, în `test_echilibrare.py`. Apoi `test_echilibrare`, `test_estimari`, `test_impartire` și `discover -s Echipa` (copie, ca în 253).

Nu schimbi altceva. Verificarea cu `Lucrător:` fix și `Verifică:` (aceeași în 254) și comparația după un 429 (256) merg la lotul următor.

Raportul în jurnal, cel mult 6 rânduri. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
