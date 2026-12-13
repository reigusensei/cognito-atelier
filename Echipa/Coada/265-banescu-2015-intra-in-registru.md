Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Scrie în Sistem: da
Bază separată: da

# Sarcina 265: Bănescu 2015 (cartea de curs de Genetică) intră în registru, cu ciornele primului capitol

Citești: `Texte/Banescu 2015/README.md`; `Texte/Pascanu 2005/README.md` și primele rânduri din `Semnalari.tsv`, ca model; `Echipa/Import/FISA.md` și `Echipa/Import/EXPLICATII.md` (în atelier); din `Sistem/pregateste.py` și `Sistem/pachet_verificare.py`, cum se găsesc textul și scanul unei surse; cum e înregistrată sursa `pascanu2005` (`python3 Sistem/registru.py sursa lista`, `sectiune lista --sursa pascanu2005`); din Git-ul lui Cognito, ultimele sarcini de producție, de verificare și de explicații ale unui capitol din Pașcanu (`git log --oneline -- Echipa/Coada`), ca model de antet. Din `Protocoale/Apis_v1.35.md`, doar ce trebuie ca să scrii ciorna termenilor.

**De ce.** Andrei (13.12, 16:02): cât timp GPT lucrează la designul aplicației, Claude se ocupă de cartea de genetică: Apis, grile. Cartea: `Biblioteca/Anul II/Genetica/Banescu 2015 - Notiuni de genetica fundamentala si genetica medicala.pdf`. Textul pe pagini e în `Texte/Banescu 2015/` (pagina din PDF = pagina tipărită + 6).

1. **Cuprinsul:** citești titlurile și paginile capitolelor și ale subcapitolelor de pe imaginile paginilor de cuprins (p. 1–4 tipărite), nu din textul OCR, care e stricat acolo. Verifici începutul fiecărui capitol pe pagina lui.
2. **Registrul**, pe baza ta separată (antetul) și prin comenzile lui `registru.py`: sursa (`banescu2015`, cu fișierul din Biblioteca), secțiunile (capitolele și subcapitolele, cu paginile tipărite) și textul paginilor pentru căutare. Apoi `python3 Sistem/registru.py verifica`. Importul îl face dirijorul.
3. **`Texte/Banescu 2015/Semnalari.tsv`**, ca la Pașcanu: rândurile cu cifre, simboluri, exponenți sau citire incertă.
4. **Proba, pe o copie:** `pregateste.py` face pachetul primului capitol (text și scanuri) fără erori. Dacă ceva din drumul de producție ține doar de Pașcanu (nume, decalaj de pagini, cadre duble), repari în worktree și spui în raport.
5. **Ciornele primului capitol**, în `Echipa/Coada/ciorne/` (atelierul), citibile de dirijor, nepornite:
   - producția (`Tip: productie`, `Lucrător: claude`, `Sursa`, `Pagini`, `Profil: banescu2015-c1-profil`; `Părți`, dacă un capitol de curs nu încape într-un răspuns);
   - verificarea oarbă a grilelor (`Tip: verificare`, `Lucrător: codex`, alt furnizor decât producătorul);
   - explicațiile („de ce” și „capcana”), după `EXPLICATII.md`, cu verificarea lor la Codex;
   - termenii Apis ai capitolului (un lot în registrul Apis, după `Apis_v1.35.md`). Pornești de la candidații modelului local pentru pp. 5–54, dacă sunt în `Echipa/Coada/stare/139/` și acoperă capitolul; altfel, din text.
6. **Datele de examen:** dacă producția cere module care nu există în `Materii/Genetica medicala/Harta materiei.md`, ciorna cere capitolul fără partea de date, iar asta se spune în raport. Harta materiei nu o modifici.

**Ce nu intră:** producția însăși, alte cărți, schimbări în aplicație.

Raportul în jurnal, cel mult 10 rânduri: lista capitolelor cu paginile lor, câte secțiuni au intrat, ce ai reparat în drumul de producție, cât de mare e primul capitol față de un capitol din Pașcanu, numele ciornelor. Lucrezi într-un worktree pentru cod și aduci schimbările pe `main` după `_comun.md`. Apoi `PENTRU ANDREI:` și `REZULTAT:`.
