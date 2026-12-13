Dosar: ~/Desktop/Medicina/Cognito
Efort: high
Lucrător: claude
Prioritate: sistem
Schimbă: Echipa/Jurnal.md

# Sarcina 231: Sănătatea Git-ului: fișierele .lock rămase, legăturile dure, fsck, mărimea și refacerea sigură, înainte să blocheze o publicare

Lucrezi după `_comun.md`. Excepție: în Cognito modifici doar `Echipa/Jurnal.md` (raportul). Clonă nouă: `git clone Lucru/atelier-175/cognito Lucru/atelier-231/cognito`, ramură nouă `git-sanatate`, pornită din `aplicare` dacă există, altfel din `final`. În Git-ul real al lui Cognito doar citești (`fsck`, `count-objects`, `stat`), fără nicio scriere.

**De ce (problemă anticipată).** Git-ul lui Cognito e publicarea și recuperarea întregului sistem. Pe 12–13.12 au apărut: `.lock` lăsate de scrieri din VM, a doua legătură dură pe `.git/logs/HEAD` (de la Drive), multe commituri pe zi de la cozi.

**Ce faci.**
1. Starea reală, doar citire: `git fsck --full`, mărimea, numărul de obiecte, fișierele cu mai multe legături dure în `.git`, `.lock` rămase.
2. Pe clonă: ce face publicarea dirijorului când găsește un `.lock` vechi, un index stricat sau o referință ruptă; refacerea sigură pentru fiecare (cu probe), fără `--force` pe nimic din afara clonei.
3. O verificare `dirijor.py git` (pe clonă) care spune starea și ce e de făcut, plus un card în panou când ceva e greșit.

Raportul în jurnal, cel mult 8 rânduri, cu „dovedit / infirmat / neverificat”, commiturile și un rând final: „se poate aplica: da / nu, din cauza …”. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
