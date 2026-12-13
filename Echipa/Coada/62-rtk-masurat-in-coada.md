Lucrător: claude
Efort: medium
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem
Depinde de: 60

# Sarcina 62: RTK măsurat în coadă — baza lui de evidență într-un loc în care sandboxul poate scrie

Citești: din `Echipa/dirijor.py`, `setari_claude`, pornirea sesiunilor `claude` și scrierea lui `tablou.json`; din `Echipa/Jurnal.md`, rândul „RTK” din raportul sarcinii 55.

**De ce.** Andrei a instalat RTK pe 11.12 (`rtk init -g`). Cârligul lui rescrie comenzile din sesiunile cozii (în logul sarcinii 58 agentul a ajuns să scrie `rtk bypass grep`), dar evidența nu se scrie: în sandbox, `rtk` dă „Failed to initialize tracking database: unable to open database file”, iar `rtk gain`, rulat de Andrei în Terminal, răspunde „No tracking data yet”. Fără cifre nu știm dacă RTK ajută sau încurcă.

1. **Evidența:** sesiunile `claude` pornite de dirijor primesc `RTK_DB_PATH` (variabila documentată de RTK pentru locul bazei) spre un fișier dintr-un director în care sandboxul are voie să scrie și care nu intră în Git (de exemplu `Lucru/rtk/`). Verifici pe o comandă reală că `rtk` nu mai dă eroarea de bază.
2. **Cifrele la vedere:** dirijorul citește totalul RTK (comenzi, tokeni la intrare, tokeni scutiți) din aceeași bază, din afara sandboxului, și îl pune în `tablou.json` și în `Stare.md`; panoul îl arată într-un rând, lângă agenți. Dacă `rtk` lipsește sau baza e goală, rândul nu apare.
3. **Ocolirile:** în rezultatul fiecărei sarcini `claude`, dirijorul numără din log de câte ori agentul a scris `rtk bypass` sau `rtk proxy` și trece numărul în `Consum.tsv` (coloană nouă la sfârșit). Așa se vede dacă RTK ascunde lucruri de care agentul are nevoie.
4. **Proba legată de coada reală:** `test_ciorna_capitolului_xiii_se_citeste` caută ciorna comparației în `Coada/ciorne/` din folderul real și pică de când ciorna 59 a fost pornită. O faci să-și scrie singură fișierul de probă.

**Ce nu intră:** schimbarea configurării RTK a lui Andrei din afara folderului, dezactivarea cârligului, RTK pentru `codex` și `agy`.

Teste: sesiunea primește `RTK_DB_PATH`; rândul din tablou apare cu o bază de probă și lipsește fără ea; numărătoarea ocolirilor pe un log de probă. Testele vechi trec. Lucrezi într-un worktree și aduci schimbările pe `main` după `_comun.md`. Raportul în jurnal, cu cifrele RTK ale acestei sarcini.
