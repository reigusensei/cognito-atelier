Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 16: „Anulează citirea” și reluarea exactă, ca Tyto nou să devină singura aplicație

Citești: `../Tyto-nou/AGENTS.md` („Cum lucrăm”, „Testele”), din `Sistem/registru.py` comenzile `citiri`, iar din `../Tyto-nou/nou.html` codul pentru „Testează-mă”, „Continuă” și „Am citit”.

1. **Anulează citirea.** Comanda `registru.py citiri anuleaza` (o cerință sau o listă, cu urmă în `modificari`) și, în aplicație, butonul „Anulează” imediat după „Am citit”.
2. **Cele 59 de citiri de la capitolul I.** Andrei le-a marcat din greșeală pe 10.12; sunt toate citirile din bază. Rulezi anularea întâi pe o copie. Pe baza reală o rulezi doar cu Tyto închisă. Lista celor anulate o pui în raport.
3. **Reluarea exactă.** „Continuă” reia ultima activitate, oricare ar fi: o rundă (Lexic, Date, Grile), lectura unui lot (cu poziția) sau o fișă de Dicționar. Acum, funcția care salvează poziția lecturii e goală. Proba, pentru fiecare dintre cele trei: închizi aplicația la mijloc și, la redeschidere, „Continuă” duce în același loc.
4. **Ce mai lipsește până la o singură aplicație.** Scrii în raport lista a ce face `Aplicatia/index.html` și nu face încă `nou.html`. Nu implementezi lista.

Testele pe copii; toate testele vechi trec, inclusiv `test_nou.cjs` și `test_paritate.cjs`. Nu construi și nu instala aplicația cât „Tyto nou” e deschisă (Andrei face o probă în ea): lași construirea la sfârșit și verifici întâi că e închisă; dacă nu e, spui în raport că a rămas de construit. Commit pe `interfata-noua`. Raportul în jurnal, după `_comun.md`.
