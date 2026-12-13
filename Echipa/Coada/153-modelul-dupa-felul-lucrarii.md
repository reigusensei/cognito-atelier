Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Depinde de: 150

# Sarcina 153: modelul ales după felul lucrării, consumul pe model și anunțul „agent liber”

Citești: din `Echipa/dirijor.py`, citirea antetului (`Lucrător`, `Efort`, `Model`), `cli`, scrierea în `Consum.tsv`, cotele (CodexBar) și anunțurile (`anunta`, punctele de la „De decis”, anunțul de repaus din sarcina 147); `Protocoale/Sistem_echipa.md`, punctele „Coada”, „Cota” și „Agentul liber”; `Echipa/panou.html`, rândul agenților.

**De ce (Andrei, 12.12, 14:38–15:00).** (1) Vrea ca modelul să se aleagă singur, după felul lucrării, nu de mână la fiecare sarcină. (2) Nu știm cât cântărește fiecare model în cotă. (3) Regula nouă: când un agent rămâne liber și are multă cotă, Andrei e întrebat.

1. **Felul lucrării.** Câmp nou în antet, `Fel:`, cu listă închisă: `cod`, `verificare-cod`, `explicatii`, `import`, `raport` (sarcinile cu `Tip:` își păstrează tipul drept fel). Un tabel într-un singur fișier (`Echipa/modele.json`), citit de dirijor: pentru fiecare lucrător și fel, modelul și efortul implicite. `Model:` și `Efort:` din antet rămân peste tabel. Fără `Fel:` sau fără rând în tabel, comportamentul de azi. Tabelul pornește cu valorile de azi (nimic nu se schimbă la instalare); cifrele le pune Octopus, cu acordul lui Andrei, după măsurători. `Stare.md` și panoul arată modelul ales și de unde vine (antet sau tabel).
2. **Consumul pe model.** Comandă nouă, `dirijor.py consum-modele`: din `Consum.tsv`, pe lucrător și model, pe 7 zile: rulări, tokeni, tokeni în afara cache-ului, minute. Unde există citiri CodexBar înainte și după o rulare, și cât a scăzut cota în procente; unde nu, spune că nu se știe. Rezultatul intră și în `Stare.md`, pe un rând.
3. **Agentul liber.** Când un agent stă liber 5 minute și are cota peste prag în ambele ferestre (pragurile în `modele.json`; la pornire 50% pe 5 ore și 30% pe săptămână; agenții fără fereastră de 5 ore se judecă după cea săptămânală), apare un punct la „De decis de Andrei” și o singură notificare: cine e liber, cu câtă cotă. Nu se repetă cât agentul rămâne liber; dispare când primește de lucru. Modelul local nu se anunță.

Probele, pe o copie (`--dosar` în `/tmp`): antetul bate tabelul; fel necunoscut e refuzat cu mesaj clar; fără `Fel:` nimic nu se schimbă; `consum-modele` pe un `Consum.tsv` de probă; anunțul apare o dată și dispare. Testele vechi trec. Nu atingi datele și nici protocoalele; schimbările de protocol necesare (punctul „Coada” din `Sistem_echipa.md`, pentru `Fel:`) le descrii în raport. Lucrezi după `_comun.md`.
