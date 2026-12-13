Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Scrie în Sistem: da
Depinde de: 113

# Sarcina 115: Bănescu 2015 (cartea de curs de Genetică) intră în registru, gata de producție

Citești: `Texte/Banescu 2015/README.md`; `Texte/Pascanu 2005/README.md` și primele rânduri din `Semnalari.tsv`, ca model; `Echipa/Import/FISA.md`; din `Sistem/pregateste.py` și `Sistem/pachet_verificare.py`, cum se găsesc textul și scanul unei surse; cum e înregistrată sursa `pascanu2005` (`python3 Sistem/registru.py sursa lista`, `sectiune lista --sursa pascanu2005`); din Git, ultimele două sarcini de producție și de verificare ale unui capitol din Pașcanu (`git log --oneline -- Echipa/Coada`), ca model de antet.

**De ce.** Andrei a cerut pe 12.12 ca în coadă să intre și cartea de curs: `Biblioteca/Anul II/Genetica/Banescu 2015 - Notiuni de genetica fundamentala si genetica medicala.pdf`. Textul pe pagini e deja scos de Octopus în `Texte/Banescu 2015/` (pagina din PDF = pagina tipărită + 6). Ca dirijorul să poată produce capitole din ea, cartea trebuie să existe în registru, cu cuprinsul ei.

1. **Cuprinsul:** citești titlurile și paginile capitolelor și ale subcapitolelor de pe imaginile paginilor de cuprins (p. 1–4 tipărite), nu din textul OCR, care e stricat acolo. Verifici începutul fiecărui capitol pe pagina lui.
2. **Registrul**, cu Tyto și Tyto nou închise și prin comenzile lui `registru.py`: sursa (`banescu2015`, cu fișierul din Biblioteca), secțiunile (capitolele și subcapitolele, cu paginile tipărite) și textul paginilor pentru căutare. Apoi `python3 Sistem/registru.py verifica`.
3. **`Texte/Banescu 2015/Semnalari.tsv`**, ca la Pașcanu: rândurile cu cifre, simboluri, exponenți sau citire incertă.
4. **Proba, pe o copie:** `pregateste.py` face pachetul primului capitol (text și scanuri) fără erori. Dacă ceva din drumul de producție ține doar de Pașcanu (nume, decalaj de pagini, cadre duble), repari și spui în raport.
5. **Ciornele primului capitol**, în `Echipa/Coada/ciorne/`, citibile de dirijor: producția (`Tip: productie`, cu `Lucrător: claude`, `Sursa`, `Pagini`, `Profil: banescu2015-c1-profil`; `Părți`, dacă un capitol de curs nu încape într-un răspuns) și verificarea oarbă a grilelor lui (`Tip: verificare`, cu `agy`). Nu le pornești.
6. **Datele de examen:** dacă producția cere module care nu există în `Materii/Genetica medicala/Harta materiei.md`, ciorna cere capitolul fără partea de date (cerințe, grile și termeni), iar asta se spune în raport. Harta materiei nu o modifici.

**Ce nu intră:** producția însăși, alte cărți, schimbări în aplicație.

Raportul în jurnal: lista capitolelor cu paginile lor, câte secțiuni au intrat, ce ai reparat în drumul de producție, cât de mare e primul capitol față de un capitol din Pașcanu. Lucrezi într-un worktree pentru cod și aduci schimbările pe `main` după `_comun.md`.
