Lucrător: claude
Efort: medium
Depinde de: 127
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 128: banca de date — propunerea de remapare a itemilor din Pașcanu V–XIII pe modulele lor

Citești: `Materii/Genetica medicala/Harta materiei.md` (ramurile 10–18, modulele 51–78, adăugate pe 12.12); `Sistem/date.json` dintr-o copie în `/tmp` (nu scrii în `Sistem/`); din `Protocoale/Tyto_v1.35.md`, §7, paragraful „Trecerea în bancă”.

**De ce.** Datele capitolelor V–XIII din Pașcanu au intrat în bancă sub module cu alt subiect (tot capitolul XII, screeningul prenatal, stă sub modulul 14 „Analiza la microscop”; capitolul XIII și mare parte din VI sub 48 „Bolile genetice: impactul și clasificarea”), pentru că harta materiei n-avea modulele lor. Acum le are.

**Ce faci.** Pentru fiecare item din banca Genetică al cărui id începe cu `pascanu2005-` sau a cărui `sursa` e Pașcanu 2005 cu pagina tipărită între 51 și 165, propui modulul după pagina din `sursa` (pagina tipărită, nu cea din PDF), cu tabelul:

| Pagini | Modul |
|---|---|
| 51–53 | 51 |
| 54 (trisomia X, polisomii) și 54–56 (Klinefelter) | 52 |
| 56–57 | 53 |
| 58–59 | 54 |
| 60–65 (deleții, inelari, duplicații, inversii, izocromozomi, marker) | 55 |
| 65–70 (translocații reciproce, robertsoniene, inserții) | 56 |
| 70–71 (anomalii cromatidice, dicentrici) | 57 |
| 71–74 (Cri du chat, anti-Down, Wolf-Hirschhorn, microdeleții) | 58 |
| 74–78 (cancer) | 59 |
| 79–85 | 60 |
| 86–96 | 61, cu două excepții: originea cromatinei X și compensarea de doză rămân la 33b; cromatina X și cromatina Y ca noțiuni rămân la 34 |
| 97–100 | 62 |
| 100–106 | 63 |
| 106–112 | 64 |
| 112–114 | 65 |
| 115–120 (AB0, Rh) | 66 |
| 120–122 (MNSs, Xg, grupele din secreții) și 125–127 (grupele serice, enzimatice, sensibilitatea gustativă) | 67 |
| 122–125 (grupele tisulare, HLA) | 68 |
| 127–129 (aplicațiile practice ale cap. X) | după subiectul itemului: 66, 67 sau 68 |
| 130–135 (generalități, PCR, Southern) | 69 |
| 135–137, 139 (ASO, microarray, RFLP) | 70 |
| 138 (SSCP, clivarea chimică) | 71 |
| 140 (analiza de înlănțuire) | 72 |
| 141–148 (secvențierea, cartografierea, identificarea genelor, studiul ARN) | 73 |
| 149–150 | 74 |
| 150–155 | 75 |
| 156–158 | 76 |
| 159–160 | 77 |
| 161–165 | 78 |

Când două rânduri acoperă aceeași pagină, alegi după subiectul itemului (întrebarea și `context`). Un item din capitolele X și XI care e chiar despre genotip, dominanță, ereditate sau despre denaturare și hibridizare poate rămâne la 42, 46 sau 28b; îl treci cu `"pastrat": true` și motivul. Un item fără `sursa` sau fără pagină îl treci la `"de_decis"`, cu întrebarea lui, fără să ghicești.

**Rezultatul:** `Lucru/banca-remapare/propunere.json`: `{"itemi": [{"id": "…", "modul_vechi": "…", "modul_nou": "…", "pagina": 149, "pastrat": false, "motiv": "…"}], "de_decis": [{"id": "…", "intrebare": "…"}]}` și, alături, `propunere.md`: câte itemi pe fiecare modul nou și lista „de decis”. Nu rulezi `tyto.py banca adauga`; nu schimbi nimic în `Sistem/`. Raportul în jurnal. `PENTRU ANDREI:` câte date se mută și câte au rămas de hotărât de el.
