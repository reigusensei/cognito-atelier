"""Probe pentru datele și pagina panoului, cu cereri și DOM fără socket."""

import csv
from datetime import datetime
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import dirijor
import estimari


DOM = r"""
const assert = require("node:assert/strict");
const vm = require("node:vm");
const {pagina, date} = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
class Node {
  classList = { add() {}, toggle() {} };
  constructor() { this.copii = []; this.textContent = ""; }
  append(x) { this.copii.push(x); }
  replaceChildren(...copii) { this.copii = copii; }
  setAttribute() {}
  addEventListener(nume, apel) { this[nume] = apel; }
  text() { return [this.textContent, ...this.copii.map(c => c instanceof Node ? c.text() : c)].join(" "); }
}
const noduri = new Map();
const document = {
  createElement: () => new Node(),
  getElementById(id) {
    if (!noduri.has(id)) noduri.set(id, new Node());
    return noduri.get(id);
  },
  querySelectorAll: () => [],
};
const cereri = [];
const evenimente = {};
const context = {Node, document, setInterval() {}, location: {hash: ""},
  addEventListener: (nume, apel) => { evenimente[nume] = apel; },
  fetch: async (url, optiuni) => {
    cereri.push([url, optiuni?.method || "GET"]);
    return {ok: true, json: async () => date};
  }};
const script = pagina.match(/<script nonce="[^"]+">([\s\S]+?)<\/script>/)[1];
vm.runInNewContext(script, context);
setImmediate(() => {
  const text = id => document.getElementById(id).text();
  assert.match(text("coada"), /Durată rămasă · 4–8 min/);
  assert.match(text("coada"), /Cotă 5 ore · 4–4 pp/);
  assert.match(text("coada"), /Tokeni cu cache · 100–104 tokeni/);
  assert.match(text("coada"), /Tokeni fără cache · 20–24 tokeni/);
  assert.match(text("coada"), /Propun Claude/);
  assert.match(text("agenti"), /prea puține date · 0–12 pp\/oră/);
  assert.doesNotMatch(text("agenti"), /La 0% între|ajunge până la reset/i);
  assert.match(text("agenti"), /Fable la limită până la/);
  assert.match(text("de-facut"), /Fable la limită până la/);
  assert.match(text("agenti"), /reset/);
  assert.match(text("abateri"), /Durată · 1\/1 comparate/);
  assert.deepEqual(cereri, [["/date", "GET"]]);
});
"""


class SfatPanou(unittest.TestCase):
    def setUp(self):
        dosar = tempfile.TemporaryDirectory(prefix="cognito-sfat-")
        self.addCleanup(dosar.cleanup)
        self.d = dirijor.Dirijor(Path(dosar.name))
        self.d.stari.mkdir(parents=True)
        self.acum = estimari.moment("2026-12-13T21:40")

    @unittest.skipUnless(shutil.which("node"), "Proba paginii cere Node.")
    def test_393_pagina_implicita_si_detaliile(self):
        titlu = "O explicație completă care păstrează și ultimele cuvinte ale unui titlu lung"
        date = {
            "agenti": [
                {"agent": "codex", "nume": "Codex", "cote": {"sesiune": {"ramas": 73}},
                 "acum": {"stare": "lucreaza", "sarcina": "17", "titlu": titlu, "eticheta": "17-proba"}},
                {"agent": "claude", "nume": "Claude", "acum": {"stare": "lucreaza", "sarcina": "18",
                                                             "titlu": "Sarcina 18: tokeni în ramură"}},
            ],
            "gata_azi": ["Textul nou este în aplicație.", "Titlul vechi a fost îndreptat. "
                         "Consum estimat 8 k de tokeni, cotă rămasă 2 k (20%). Capitolele pot porni."],
            "de_facut_andrei": ["Închide Cognito ca să putem instala aplicația.", "În Terminal: `open /tmp/commit.txt`"],
            "de_decis": [{"fel": "commit", "sarcina": "19", "titlu": "Verificarea", "id_decizie": "0123456789ab"}],
            "coada": {"joburi": [{"sarcina": "20", "titlu": "Explicații pentru bancă", "stare": "Locked",
                                  "dependente": [{"sarcina": "17", "titlu": titlu}]}]},
            "sfat": {"marimi": {}, "lucrari": {"17-proba": {"estimari": {"minute": {"interval": [10, 30]}}}}},
        }
        proba = DOM[:DOM.index("setImmediate")] + r"""
setImmediate(async () => {
  const nod = id => document.getElementById(id);
  assert.equal(nod("vedere-andrei").hidden, false);
  assert.equal(nod("vedere-coada").hidden, true);
  assert.equal(nod("pagina-statistici").hidden, true);
  const acum = nod("acum-andrei").text();
  assert.ok(acum.includes(date.agenti[0].acum.titlu));
  assert.match(acum, /sub o oră/);
  assert.match(acum, /încă nu știm când termină/);
  assert.deepEqual(nod("gata-azi").copii.map(x => x.text().trim()),
    ["Textul nou este în aplicație.", "Titlul vechi a fost îndreptat. Capitolele pot porni."]);
  const [instalare, terminal] = nod("de-facut-andrei").copii;
  assert.equal(instalare.text().trim(), date.de_facut_andrei[0]);
  assert.equal(terminal.text().trim(), "Copiază comanda pentru Terminal");
  let copiata;
  context.navigator = {clipboard: {writeText: async comanda => { copiata = comanda; }}};
  await terminal.copii[0].copii[0].click();
  assert.equal(copiata, "open /tmp/commit.txt");
  assert.doesNotMatch([acum, nod("gata-azi").text(), nod("de-facut-andrei").text()].join(" "),
    /token|estimat|abater|commit|ramur|worktree|\bpp\b|\b(?:17|18|19|20)\b/i);

  context.location.hash = "#detalii";
  evenimente.hashchange();
  assert.equal(nod("vedere-andrei").hidden, true);
  assert.equal(nod("vedere-coada").hidden, false);
  assert.match(nod("de-facut").text(), /19 · Verificarea.*Reia commitul/);
  assert.match(nod("coada").text(), /20 · Explicații pentru bancă.*Așteaptă 17 · O explicație completă/);
  assert.match(nod("agenti").text(), /73%/);
  assert.match(nod("agenti").text(), /necunoscută/);
  context.location.hash = "";
  evenimente.hashchange();
  assert.equal(nod("vedere-andrei").hidden, false);
  assert.equal(nod("vedere-coada").hidden, true);
});
"""
        r = subprocess.run(["node", "-e", proba], capture_output=True, text=True, timeout=15,
                           input=json.dumps({"pagina": dirijor.PAGINA_PANOU.read_text(), "date": date}))
        self.assertEqual(r.returncode, 0, r.stderr)

    @unittest.skipUnless(shutil.which("node"), "Proba paginii cere Node.")
    def test_cardul_de_decis_descrie_fisierele_si_actiunile(self):
        (self.d.coada / "1-raport.md").write_text(
            f"Lucrător: codex\nDosar: {self.d.radacina}\nSchimbă: Echipa/Jurnal.md\n# Raport\n")
        self.d.salveaza("1", {"faza": "neconfirmat", "commit": {"esuat": {
            "codex": True, "depozit": str(self.d.radacina), "fisiere": ["Echipa/Jurnal.md"],
            "motiv": "În jurnal sunt intrări ale mai multor lucrări.",
        }}})
        self.d._tablou = {}
        self.d.de_decis()
        date = self.d._tablou
        proba = DOM[:DOM.index("setImmediate")] + r"""
setImmediate(() => {
  const text = document.getElementById("de-facut").text();
  assert.match(text, /raportul lucrării din jurnal/i);
  assert.match(text, /Echipa\/Jurnal\.md/);
  assert.match(text, /intrări ale mai multor lucrări/);
  assert.match(text, /Reia commitul.*Commit cu tot.*Fără commit/s);
  assert.doesNotMatch(text, /construită|schimbărilor aplicației/);
  const mesaj = vm.runInNewContext('INTREBARI.fara_commit(date.de_decis[0])[1]', context);
  assert.match(mesaj, /raportul/i);
  assert.doesNotMatch(mesaj, /aplicației/);
});
"""
        intrare = json.dumps({"pagina": dirijor.PAGINA_PANOU.read_text(), "date": date})
        r = subprocess.run(["node", "-e", proba], input=intrare, text=True, capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_codexbar_pastreaza_textul_la_ora_citirii(self):
        text = "Resets 10:20pm (Europe/Bucharest) · 3h 20m of 5h"
        citita = estimari.moment("2026-12-13T21:35")
        usage = {"updatedAt": "2026-12-13T21:35:00+02:00",
                 "primary": {"resetDescription": text, "window": {"usedPercent": 13, "windowMinutes": 300}},
                 "secondary": {"usedPercent": 15, "windowMinutes": 10080, "resetDescription": text,
                               "resetsAt": "2026-12-14T23:20:00+02:00"}}
        raspuns = SimpleNamespace(stdout=json.dumps([{"provider": "claude", "usage": usage}]))
        with patch.object(dirijor, "cale_codexbar", return_value="codexbar"), \
                patch.object(dirijor, "comanda", return_value=raspuns):
            cote = dirijor.cote_codexbar()
        self.d.noteaza_cotele(cote, self.acum)
        self.d.noteaza_cotele(cote, self.acum + 60)
        cale = self.d.stari / dirijor.COTE_ISTORIC
        rand, = estimari.obiecte_jsonl(cale)
        self.assertEqual(rand["citita"], citita)
        self.assertEqual(rand["sesiune"]["resetDescription"], text)
        self.assertNotIn("resetDescription", rand["saptamana"])
        lectura, = estimari.citeste_cote(cale)["claude"]
        self.assertEqual(lectura.ferestre["sesiune"].reset, estimari.moment("2026-12-13T22:20"))
        tarziu = estimari.moment("2026-12-13T22:25")
        self.assertEqual(estimari.proiecteaza_agent([lectura], tarziu)["sesiune"]["stare"], "reset_trecut")

    def pregateste(self):
        date = {"coada": {"verificata": True, "joburi": [
            {"id": 2, "stare": "Queued", "eticheta": "2-lucrare", "sarcina": "2"},
            {"id": 1, "stare": "Running", "eticheta": "1-lucrare", "sarcina": "1"},
        ]}, "agenti": []}
        for nr, antet in ((1, "Lucrător: codex\n"), (2, "Eligibili: claude, codex\n")):
            (self.d.coada / f"{nr}-lucrare.md").write_text(
                f"Dosar: {self.d.radacina}\nFel: cod\n{antet}\n# Lucrare de probă\n", encoding="utf-8")
        inceput = self.acum - 60
        self.d.salveaza("1", {"faza": "in_lucru", "inceput": inceput,
                             "lucrator": "codex", "log": "activa.log"})
        with (self.d.echipa / "Consum.tsv").open("w", encoding="utf-8", newline="") as f:
            scriitor = csv.DictWriter(f, fieldnames=dirijor.COLOANE.split("\t"), delimiter="\t")
            scriitor.writeheader()
            for agent in ("claude", "codex"):
                reset = self.acum + (2700 if agent == "claude" else 6000)

                def citire(la, sesiune, saptamana):
                    return dirijor.cota("CodexBar", citita=la,
                                        sesiune={"ramas": sesiune, "reset": reset},
                                        saptamana={"ramas": saptamana, "reset": reset + 86400})

                for i in range(5):
                    start = self.acum - (7 - i) * 1800
                    scriitor.writerow({"data": datetime.fromtimestamp(start, estimari.ZONA).isoformat(),
                                        "sarcina": "8-cod", "lucrator": agent, "efort": "medium",
                                        "model": "implicit", "minute": 5+i, "incercare": f"{agent}-{i}",
                                        "tokeni": 100+i, "cache": 80, "rezultat": "produs"})
                    for la, delta in ((start - 60, 0), (start + (7+i) * 60, 4)):
                        self.d.noteaza_cotele({agent: citire(la, 96-delta, 95-delta)}, la)
                for i in range(3):
                    la = self.acum - (2-i) * 600
                    cota = citire(la, 100-i if agent == "claude" else 60-20*i, 64-15*i)
                    self.d.noteaza_cotele({agent: cota}, la)
                date["agenti"].append({"agent": agent, "nume": agent.title(), "cote": cota})
        cale = self.d.stari / "tablou.json"
        cale.write_text(json.dumps(date), encoding="utf-8")
        self.panou = dirijor.Panou(self.d, "proba", 8747)

    def cere(self, cale):
        cerere = object.__new__(dirijor.CererePanou)
        cerere.server = SimpleNamespace(panou=self.panou)
        cerere.headers = {"Host": "localhost:8747"}
        cerere.path = cale
        with patch.object(cerere, "raspunde") as raspunde, \
                patch.object(self.panou, "reimprospateaza") as reimprospatare, \
                patch.object(dirijor.time, "time", return_value=self.acum):
            cerere.do_GET()
        if cale == "/date":
            reimprospatare.assert_called_once_with()
        cod, corp, *_ = raspunde.call_args.args
        self.assertEqual(cod, 200)
        return corp

    def test_estimarea_rezultatul_si_cota_completata_o_singura_data(self):
        self.pregateste()
        s = self.d.sarcina("1")
        st = {"inceput": self.acum - 1800, "log": "scor.log", "lucrator": "codex"}
        self.d.noteaza_estimare(s, st)
        cale = self.d.stari / dirijor.ESTIMARI_ISTORIC
        rulari, _ = self.d.date_estimari(self.acum)
        proba = next(r for r in rulari if r.id == "codex-4")
        self.assertEqual(proba.valori["sesiune"], 4)
        self.d.noteaza_rezultate_estimari([
            estimari.eveniment_rezultat("scor", self.acum-800, "produs", {"minute": 8, "tokeni": 104}),
        ])
        proba.id = "scor"
        self.d.completeaza_estimari([proba], self.acum)
        self.d.completeaza_estimari([proba], self.acum + 10)
        evenimente = list(estimari.obiecte_jsonl(cale))
        self.assertEqual([e["tip"] for e in evenimente], ["estimare", "rezultat", "rezultat"])
        self.assertEqual(evenimente[-1]["valori"]["minute"], 8)
        self.assertEqual(evenimente[-1]["valori"]["sesiune"], 4)
        date = self.cere("/date")
        self.assertEqual(date["sfat"]["abateri"]["minute"]["ultimele_20"]["comparate"], 1)
        self.assertEqual(date["sfat"]["lucrari"]["1-lucrare"]["estimari"]["minute"]["interval"], [4, 8])
        self.assertIn("Propun Claude", date["sfat"]["lucrari"]["2-lucrare"]["recomandare"])
        self.assertTrue(self.d.sarcina("2").asteapta_agent)

    def test_atribuirea_cere_confirmare_si_pastreaza_sfatul(self):
        self.pregateste()
        date = self.panou.tablou()
        date["agenti"][0]["cote"]["sesiune"]["ramas"] = 4
        (self.d.stari / "tablou.json").write_text(json.dumps(date))
        (self.d.coada / "3-lucrare.md").write_text("Eligibili: claude, codex\nFel: cod\n# A doua\n")
        (self.d.coada / "4-dependenta.md").write_text("Lucrător: claude\nDepinde de: 2\n# Dependență\n")
        (self.d.coada / "5-veche.md").write_text("Lucrător: codex\n# Sarcină veche\n")
        self.d._tablou = date
        with patch.object(dirijor.time, "time", return_value=self.acum), \
                patch.object(self.d, "urmareste_agentii_liberi", return_value=[]), \
                patch.object(self.d, "anunta_decizii"):
            randuri = self.d.de_decis()
            fise = {d["sarcina"]: d for d in date["de_decis"] if d["fel"] == "atribuire"}
            self.assertEqual([fise[nr]["propus"] for nr in ("2", "3")], ["claude", "codex"])
            self.assertEqual(fise["2"]["intervale"]["claude"]["sesiune"], [4, 4])
            self.assertEqual(fise["2"]["intervale"]["claude"]["minute"], [5, 9])
            self.assertIn("Durată 5–9 min", " ".join(randuri))
            plan, _ = self.d.gata_de_pornire()
            self.assertEqual(plan, ["1", "5"])
            for operatiune in (lambda: self.d.adauga(["4"]), lambda: self.d.ruleaza("2"),
                               lambda: self.d.reia("2", forteaza=True)):
                with self.assertRaisesRegex(ValueError, "așteaptă confirmarea"):
                    operatiune()
            self.assertFalse(self.d.citeste_stare("2"))
            args = self.panou.argumente({"actiune": "confirma_agent", "sarcina": "2", "agent": "codex"})
            self.assertEqual(args, ["confirma-agent", "2", "--agent=codex", "--motiv="])
            with patch.object(self.d, "dupa_intrarea_in_coada") as planifica:
                self.d.confirma_agent("2", "codex", "Claude este prins cu altă lucrare.")
            planifica.assert_called_once_with()
            atribuire = self.d.citeste_stare("2")["atribuire"]
            self.assertEqual((atribuire["agent"], atribuire["propus"]), ("codex", "claude"))
            self.assertEqual(atribuire["motiv"], "Claude este prins cu altă lucrare.")
            self.assertIn("Propun Claude", atribuire["motiv_propunere"])
            self.assertEqual(self.d.sarcina("2").lucrator, "codex")
            self.assertEqual(self.d.gata_de_pornire()[0], ["1", "2", "4", "5"])
            with self.assertRaisesRegex(ValueError, "nu așteaptă confirmarea"):
                self.d.confirma_agent("2", "claude")

    @unittest.skipUnless(shutil.which("node"), "Proba redării panoului cere Node.js.")
    def test_panoul_trimite_agentul_ales_dupa_confirmare(self):
        date = {"de_decis": [{
            "fel": "atribuire", "sarcina": "2", "titlu": "Verificarea", "propus": "codex",
            "motiv": "Propun Codex pentru că este singurul agent eligibil de la alt furnizor.",
            "eligibili": ["codex"], "intervale": {"codex": {"minute": [5, 9], "sesiune": [3, 5]}},
        }], "ciorne": [{"sarcina": "2", "titlu": "Verificarea", "alegere_agent": True}]}
        proba = DOM[:DOM.index("setImmediate")].replace(
            'cereri.push([url, optiuni?.method || "GET"]);', 'cereri.push([url, optiuni?.body]);'
        ) + r"""
Node.prototype.focus = function() {};
Node.prototype.showModal = function() {};
setImmediate(() => {
  const deFacut = document.getElementById("de-facut");
  assert.match(deFacut.text(), /Propun Codex/);
  assert.match(deFacut.text(), /Durată · 5–9 min/);
  assert.match(deFacut.text(), /Cotă 5 ore · 3–5 pp/);
  assert.doesNotMatch(deFacut.text(), /Alege Claude/);
  assert.doesNotMatch(document.getElementById("coada").text(), /Pornește/);
  function buton(nod) {
    if (nod.click && nod.text() === " Alege Codex") return nod;
    for (const copil of nod.copii) {
      if (copil instanceof Node) {
        const gasit = buton(copil);
        if (gasit) return gasit;
      }
    }
  }
  buton(deFacut).click();
  assert.equal(cereri.length, 1);
  assert.match(document.getElementById("confirma-titlu").text(), /Alegi Codex/);
  const dlg = document.getElementById("confirma");
  dlg.returnValue = "da";
  dlg.onclose();
  assert.equal(cereri[1][0], "/actiune");
  assert.deepEqual(JSON.parse(cereri[1][1]),
    {actiune: "confirma_agent", sarcina: "2", motiv: null, agent: "codex"});
});
"""
        pagina = dirijor.PAGINA_PANOU.read_text().replace("__NONCE__", "proba")
        r = subprocess.run(["node", "-e", proba], input=json.dumps({"pagina": pagina, "date": date}),
                           text=True, capture_output=True, timeout=15)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_sfatul_pentru_o_verificare_de_cod_cere_alt_furnizor(self):
        self.pregateste()
        (self.d.coada / "3-verificarea-1.md").write_text("Eligibili: claude, codex\nFel: cod\n# Probă\n")
        self.d.salveaza("1", {"faza": "publicat", "lucrator": "claude", "model": "opus"})
        candidati = self.d.sarcini_de_atribuit()
        fisa = self.d.sfaturi_atribuire(self.panou.tablou(), candidati)["3-verificarea-1"]
        self.assertEqual(fisa["eligibili"], ["codex"])

    def test_starea_stricata_nu_opreste_alte_lucrari_sau_datele(self):
        self.pregateste()
        pentru_proba = {
            "3": b"[1]", "4": b'{"incercari":null}', "5": b'{"incercari":"text"}',
            "6": b'{"eroare":"text","inceput":100,"log":"x.log"}',
            "7": b'{', "8": b'\xff', "9": b'{"incercari":[{"inceput":1,"durata":"text"}]}',
        }
        for nr, date in pentru_proba.items():
            (self.d.coada / f"{nr}-proba.md").write_text("Lucrător: codex\n# Probă\n")
            cale = self.d.marcaj(nr)
            cale.parent.mkdir()
            cale.write_bytes(date)
        (self.d.coada / "10-dependenta.md").write_text("Lucrător: codex\nDepinde de: 3\n# Dependență\n")
        s = self.d.sarcina("1")
        self.assertEqual(self.d.gata_de_pornire()[0], ["1"])
        with self.assertRaisesRegex(ValueError, "stare.json"):
            self.d.reia("3", forteaza=True)
        self.d.noteaza_estimare(s, {"inceput": self.acum, "log": "bun.log"})
        date = self.cere("/date")
        self.assertIn("lucrari", date["sfat"])
        self.assertEqual(len(list(estimari.obiecte_jsonl(self.d.stari / dirijor.ESTIMARI_ISTORIC))), 1)
        self.assertIn("stare.json", "\n".join(self.d.de_decis()))
        for nr, continut in pentru_proba.items():
            self.assertEqual(self.d.marcaj(nr).read_bytes(), continut)

    def test_recupereaza_rezultatul_din_stare_inainte_de_consum(self):
        self.pregateste()
        s = self.d.sarcina("1")
        st = {"inceput": self.acum - 780, "log": "recuperata.log", "lucrator": "codex"}
        self.d.noteaza_estimare(s, st)
        self.d.salveaza("1", dict(st, faza="produs", incercari=[
            {"id": "recuperata", "inceput": st["inceput"], "durata": 60, "rezultat": "produs",
             "model": "implicit", "tokeni": 50, "cache": 40},
        ]))
        rulari, _ = self.d.date_estimari(self.acum)
        self.d.completeaza_estimari(rulari, self.acum)
        estimare, rezultat = estimari.obiecte_jsonl(self.d.stari / dirijor.ESTIMARI_ISTORIC)
        self.assertEqual(estimare["id"], rezultat["id"])
        self.assertEqual(rezultat["valori"]["minute"], 1)
        self.assertEqual(rezultat["valori"]["tokeni_fara_cache"], 10)

    def test_estimeaza_si_lucrarea_amanata_din_lista(self):
        self.pregateste()
        tablou = self.d.stari / "tablou.json"
        date = json.loads(tablou.read_text(encoding="utf-8"))
        date["coada"]["joburi"][0]["stare"] = "limită, reia la 14.12 01:00"
        tablou.write_text(json.dumps(date), encoding="utf-8")
        self.assertIn("2-lucrare", self.cere("/date")["sfat"]["lucrari"])
        self.panou.nota_stare = "Tablou salvat"
        fise = self.cere("/date")["sfat"]["lucrari"]
        self.assertNotIn("recomandare", fise["2-lucrare"])
        self.assertFalse(fise["1-lucrare"]["in_lucru"])

    @unittest.skipUnless(shutil.which("node"), "Proba redării panoului cere Node.js.")
    def test_pagina_generata_reda_sfatul_fara_actiuni(self):
        self.pregateste()
        s = self.d.sarcina("1")
        self.d.noteaza_estimare(s, {"inceput": self.acum - 750, "log": "scor.log"})
        self.d.noteaza_rezultate_estimari([
            estimari.eveniment_rezultat("scor", self.acum-150, "produs", {"minute": 10}),
        ])
        pagina = self.cere("/").decode("utf-8")
        self.assertIn('const COD = "proba"', pagina)
        self.assertNotIn("__NONCE__", pagina)
        date = self.cere("/date")
        limita = {"model": "fable", "pana_la": self.acum + 3600, "text": "Claude, model Fable la limită până la 22:40"}
        date["agenti"][0]["limite_modele"] = [limita]
        date["de_decis"] = [dict(limita, fel="limita_model")]
        # O pagină nouă poate primi întâi răspunsul unui dirijor care încă se repornește.
        date["sfat"]["agenti"]["codex"]["sesiune"].update(
            zero_interval=[self.acum + 3600, self.acum + 7200], ajunge_la_reset=False)
        proba = subprocess.run(["node", "-e", DOM], text=True, capture_output=True, timeout=15,
                               input=json.dumps({"pagina": pagina, "date": date}))
        self.assertEqual(proba.returncode, 0, proba.stderr)
