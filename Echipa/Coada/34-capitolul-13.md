Lucrător: agy
Efort: high
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 34: producția capitolului XIII din Pașcanu (Posibilități actuale de tratament etiopatogenic în bolile genetice, pp. 159–165)

Excepție de la regulile comune: nu citești nimic altceva decât ce scrie aici și pachetul.

1. Capitolul lipsește din cuprinsul OCR; limitele le-a stabilit sarcina 28 (începe la p. 159, bibliografia la p. 166). Rulezi `python3 Sistem/pregateste.py --sursa pascanu2005 --capitol 159-165` și citești doar `instructiune.md` și `pachet.md` (imaginile din `pagini/`, cât îți trebuie).
2. Scrii `capitol.json`: profilul se numește `pascanu2005-c13-profil`, iar la `generat_de` pui numele modelului tău (Gemini). La p. 159 sursa tipărește „factor VIII/crioprecipitat în hemofilia tip B” și „deficitul de G-6-fosfatază”: păstrezi ce scrie cartea și semnalezi în raport. Rulezi `python3 Sistem/importa.py --proba` până trece, apoi îl aplici. Grilele intră ca nesigure.
3. Raportul în jurnal, după `_comun.md`.
