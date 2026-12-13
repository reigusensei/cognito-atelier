# Importul unui capitol în Cognito

1. Identifică ediția și paginile tipărite. Citește capitolul. Pentru Pașcanu găsești câte un fișier pe pagină în `Texte/Pascanu 2005/`. Caută fragmentele semnalate în `Semnalari.tsv` și verifică pe scanare cifrele, formulele, exponenții și tabelele folosite. Citează materialul și pagina tipărită, cu pagina PDF când diferă. [Nucleu §3](../../Protocoale/Nucleu_v1.25.md#3-reguli-comune)
2. Scrie un singur JSON. Refolosește ID-urile surselor, termenilor și modulelor existente. Pune părinții înaintea subsecțiunilor. Fiecare cerință formulează un lucru verificabil și indică secțiunea, pagina și, unde există, ID-ul Apis. Profilul trebuie să cuprindă toate cerințele și grilele capitolului. `surse` la nivelul de sus este opțional și adaugă surse noi. `texte` este opțional și indexează obiecte cu `sursa` (ID), `pagina` și `text`.
3. Rulează `python3 Sistem/importa.py --proba capitol.json`. Corectează erorile și verifică avertismentele. Aplică prin `python3 Sistem/importa.py capitol.json`, cu Tyto închis. Pentru o copie adaugă `--dosar /cale/copie`. Dacă aplicarea a fost întreruptă, rulează `python3 Sistem/importa.py --recupereaza` înainte să redeschizi Tyto.

## Reguli de conținut

- **Apis.** Scrie intrările în ordinea citirii. Păstrează termenii existenți, iar pentru un adaos real folosește `completare: true`, cu detaliul nou în `sens` și fișa revizuită. Pentru alt sens folosește `alt_sens: true`. Completează `fisa` cu glosă și, pentru termeni și noțiuni, definiție, clasă și categorie. Adaugă `forma_lunga` la abrevieri. Capcanele sunt perechi `A ↔ B`, cu criteriul în `sens`. Lotul poate lipsi când capitolul refolosește dicționarul. [Apis §§2–5, 7](../../Protocoale/Apis_v1.33.md)
- **Grile.** Pornește cu o grilă pe cerință. Alege rangul după raționament și redactează cinci variante plauzibile, judecabile separat, cu 1–4 corecte. Fiecare variantă are verdict, justificare și pagină. `pas_decisiv` arată condiția sau raționamentul care schimbă cheia. Variază pozițiile prin reordonare și urmărește distribuția fără să schimbi cheia de fond. Importul pornește grilele ca `nesigur`. [Tyto §§2–3](../../Protocoale/Tyto_v1.31.md#2-rangurile)
- **Date.** Extrage fapte de memorat, cu context, răspuns scurt, 3 distractori, `leg` și proveniență. `date.module` dă titlurile modulelor noi, care trebuie să existe în Harta materiei. `date.casete` adaugă text pe module. Pentru o dată comună folosește `date.proveniente` cu `id` și `sursa`, sau `ref` spre ID-ul canonic dacă ai nevoie de o intrare în alt modul. `accepta` și `surse` sunt liste opționale. [Tyto §7](../../Protocoale/Tyto_v1.31.md#7-date)

## Exemplu demonstrativ

```json
{
  "materie": "Genetică medicală",
  "surse": [{"id":"exemplu","fisier":"Exemplu local.pdf","autor":"Echipa","titlu":"Exemplu local","fel":"facultate"}],
  "sectiuni": [{"id":"exemplu:c1","sursa":"exemplu","titlu":"Măsurare","pagina_de":1,"pagina_la":1}],
  "lot": {"surse":"Exemplu local, p. 1","elemente":[{
    "element":"lamă etalon","tip":"notiune","sens":"Lamă cu repere la distanțe cunoscute.","sursa":"Exemplu local, p. 1",
    "fisa":{"glosa":"reper pentru măsurători la microscop","definitie":"Plăcuță transparentă cu gradații cunoscute, folosită pentru calibrarea scării unui instrument optic.","clasa":"structură","categorie":"Microscopie"}
  }]},
  "cerinte": [{"id":"exemplu:c1:1","sectiune":"exemplu:c1","pagina":1,"text":"Calculează distanța dintre două repere.","tip":"aplicare","element":"t:lama etalon"}],
  "date": {"itemi":[{
    "id":"exemplu-data-1","modul":"4","tip":"valoare","intrebare":"Care este distanța dintre două repere vecine în exemplul demonstrativ?",
    "raspuns":"0,25 mm","variante":["0,2 mm","0,3 mm","0,5 mm"],"leg":"t:lama etalon","context":"Un interval măsoară 0,25 mm.","sursa":"Exemplu local, p. 1"
  }]},
  "grile": [{"id":"exemplu-grila-1","rang":"C","cerinte":["exemplu:c1:1"],"generat_de":"GPT",
    "enunt":"Ce distanță separă reperele 2 și 6 dacă un interval măsoară 0,25 mm?",
    "pas_decisiv":"Numără intervalele dintre repere: (6 − 2) × 0,25 mm.",
    "variante":[
      {"text":"0,50 mm","corecta":false,"justificare":"Două intervale pleacă de la reperul 4.","pagina":1},
      {"text":"0,75 mm","corecta":false,"justificare":"Trei intervale omit ultimul segment.","pagina":1},
      {"text":"1,00 mm","corecta":true,"justificare":"Între repere sunt patru intervale.","pagina":1},
      {"text":"1,25 mm","corecta":false,"justificare":"Cinci repere delimitează patru intervale.","pagina":1},
      {"text":"1,50 mm","corecta":false,"justificare":"Șase intervale ar porni din reperul 0.","pagina":1}
    ]}],
  "profil": {"id":"exemplu-profil","nume":"Profil demonstrativ","continut":[{"sursa":"exemplu","sectiune":"exemplu:c1"}]}
}
```
