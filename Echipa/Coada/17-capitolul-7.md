Lucrător: agy
Efort: high
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 17: producția capitolului VII din Pașcanu (Nomenclatura cromozomilor umani, de la p. 79)

Excepție de la regulile comune: nu citești nimic altceva decât ce scrie aici și pachetul.

1. Verifici limitele capitolului în cuprins (`Texte/Pascanu 2005/p-004.txt`; capitolul VIII începe la p. 86). Rulezi `python3 Sistem/pregateste.py --sursa pascanu2005 --capitol 79-85` (cu limitele corecte) și citești doar `instructiune.md` și `pachet.md` (imaginile din `pagini/`, cât îți trebuie).
2. Scrii `capitol.json`: profilul se numește `pascanu2005-c7-profil`, iar la `generat_de` pui numele modelului tău (Gemini). Rulezi `python3 Sistem/importa.py --proba` până trece, apoi îl aplici cu `python3 Sistem/importa.py capitol.json`. Grilele intră ca nesigure.
3. Raportul în jurnal, după `_comun.md`: câte cerințe, grile, termeni și date au intrat și ce a rămas neclar.
