Lucrător: claude
Efort: high
Dosar: ~/Desktop/Medicina/Cognito
Prioritate: sistem

# Sarcina 157: Rotirea jurnalului păstrează toate intrările, inclusiv scrierile simultane

Citește sarcinile 154 și 156, raportul Codex din `Echipa/Jurnal.md` de la 17:09 și codul de rotire din `Echipa/dirijor.py`. Lucrează după `_comun.md`.

Repară defectele confirmate în 156 și adaugă probe de regresie pe copii:
1. O intrare adăugată de un scriitor care ține jurnalul vechi deschis, inclusiv după înlocuirea căii și spre finalul rotirii, se păstrează. Verifică traseele reale care scriu în jurnal și explică în raport ce garantează soluția. Dacă nu poți garanta păstrarea intrării cu scriitorii existenți, păstrează rotirea dezactivată și raportează ce mai lipsește.
2. Păstrează fiecare intrare octet cu octet, inclusiv finalul fără rând nou și spațiile finale. Un titlu datat într-un bloc de cod sau un subtitlu din corp rămâne parte din intrarea lui. Verifică formele istorice de titlu și pragul duminică–luni.
3. Rezistă la întrerupere și reluare fără pierderi sau dubluri. Respinge arhiva existentă trunchiată și păstrează distincte intrările care diferă prin text. Verifică rezultatul final pe copia jurnalului actual.
4. Izolează proba `test_153_felul_alege_modelul_din_tabel_iar_antetul_bate_tabelul` de selecția de modele din producție și rulează suita completă relevantă.

Lasă rotirea automată dezactivată. Probezi numai pe copii, fără să rulezi rotirea pe jurnalul activ, fără să modifici protocoalele sau să revii la setările de modele anterioare. În raport, spune ce a trecut și ce rămâne de verificat de Codex înaintea activării.
