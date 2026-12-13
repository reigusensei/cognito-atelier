Lucrător: agy
Efort: high
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 64: revizia de la alt furnizor a codului de coordonare scris pe 11.12

Excepție de la regulile comune: citești codul întreg de mai jos; modifici doar `Echipa/Jurnal.md`.

Citești: `Echipa/dirijor.py` (mai ales: benzile și lacătele, `reia`, `inchide`, limitele agenților și reluarea singură, `curata_copii`, construirea și instalarea aplicațiilor, commitul aplicației, `Tip: comparatie`, panoul și `do_POST`), `Echipa/Coada/_comun.md`, `Sistem/pachet_verificare.py`.

**De ce.** Tot acest cod l-a scris Claude Code într-o singură zi, cu probe scrise tot de el. Regula echipei cere ca ce scrie un furnizor să fie citit de altul. Cauți defecte reale, nu stil.

Cauți, în această ordine:
1. **Pierderi de date:** orice drum prin care se poate scrie în `Sistem/` (baza, `lexic.json`, banca) de două ori deodată, cu Tyto deschis, sau fără copie de siguranță și verificare după; orice ștergere (copii de lucru, ramuri, fișiere) care poate lua ceva neadus pe `main`.
2. **Coada blocată fără semn:** stări din care o sarcină nu mai pornește și nu apare la „De decis de Andrei”; sarcini dependente care rămân agățate; veghea care moare fără urmă.
3. **Panoul:** o cerere care trece de pază (cod, origine, lista fixă de comenzi), text din sarcini sau din jurnal afișat fără scăpare în pagină.
4. **Mesaje false pentru Andrei:** locuri în care `PENTRU ANDREI:` sau „De făcut de tine” pot spune altceva decât s-a întâmplat.

Pentru fiecare defect: fișierul și rândul, drumul concret prin care se ajunge la el (ce stare, ce comandă), cât de grav e, reparația în una-două fraze. Ce nu poți dovedi din cod marchezi ca bănuială. Nu modifici codul.

Raportul: o intrare la sfârșitul `Echipa/Jurnal.md`, cu titlul `## [data și ora] — Gemini → Andrei și Octopus: revizia codului de coordonare`: primele trei rânduri pe înțelesul lui Andrei (câte defecte, cât de grave, dacă e ceva de oprit acum), apoi lista, cele grave întâi, cel mult douăsprezece. Apoi commit pe jurnal.
