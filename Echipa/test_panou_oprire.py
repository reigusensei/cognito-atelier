"""Probe pentru panou, fără porturi și socketuri Unix."""

import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import dirijor
import muta_atelier
from test_sprijin import ECHIPA_PROBA


PANOU_SIMULAT = """
import sys
import threading
from pathlib import Path
from unittest.mock import patch
import dirijor

stari = Path(sys.argv[1]) / "Echipa/Coada/stare"

class Server:
    def __init__(self, _adresa, _panou):
        assert not (stari / "panou.json").exists(), "A rămas panou.json de la procesul vechi."
        self.gata = threading.Event()

    def serve_forever(self):
        self.gata.wait()

    def shutdown(self):
        self.gata.set()

    def server_close(self):
        (stari / "http-inchis").touch()

def punte(_dirijor, _panou):
    cale = stari / "punte-activa"
    cale.touch()
    return cale.unlink

with patch.object(dirijor, "ServerPanou", Server), patch.object(dirijor.Dirijor, "porneste_punte", punte):
    sys.exit(dirijor.Dirijor(Path(sys.argv[1])).panou())
"""


class OprirePanou(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.radacina = Path(tmp.name).resolve()
        self.stari = self.radacina / "Echipa/Coada/stare"
        self.stari.mkdir(parents=True)
        self.info = self.stari / "panou.json"

    def porneste(self):
        proc = subprocess.Popen([sys.executable, "-B", "-c", PANOU_SIMULAT, str(self.radacina)],
                                cwd=ECHIPA_PROBA, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True)
        self.addCleanup(proc.stdout.close)
        self.addCleanup(self.incheie, proc)
        termen = time.monotonic() + 5
        while time.monotonic() < termen and proc.poll() is None:
            if self.info.exists() and json.loads(self.info.read_text())["pid"] == proc.pid:
                return proc
            time.sleep(0.02)
        if proc.poll() is not None:
            self.fail(proc.stdout.read())
        self.fail("Panoul simulat nu a publicat panou.json.")

    def incheie(self, proc):
        if proc.poll() is None:
            proc.kill()
        proc.wait(timeout=5)

    def verifica_oprire(self, proc):
        self.assertEqual(proc.wait(timeout=5), 0, proc.stdout.read())
        self.assertTrue((self.stari / "http-inchis").exists())
        self.assertFalse((self.stari / "punte-activa").exists())
        self.assertFalse(self.info.exists())

    def test_semnale_si_fisier_ramas_dupa_sigkill(self):
        vechi = self.porneste()
        vechi.kill()
        vechi.wait(timeout=5)
        self.assertTrue(self.info.exists())
        for semnal in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            with self.subTest(semnal=semnal):
                (self.stari / "http-inchis").unlink(missing_ok=True)
                proc = self.porneste()
                proc.send_signal(semnal)
                self.verifica_oprire(proc)

    def test_opreste_si_callbackul(self):
        proc = self.porneste()
        stare = self.stari / "stare-proba"
        with patch.object(sys, "argv", ["dirijor.py", "--dosar", str(self.radacina), "opreste"]), \
                patch.object(dirijor.Dirijor, "pueue", return_value="pauză") as pueue, \
                patch.object(dirijor.Dirijor, "stare", return_value=stare):
            self.assertEqual(dirijor.main(), 0)
        pueue.assert_called_once_with("pause", "--all")
        self.verifica_oprire(proc)
        with patch.object(dirijor.subprocess, "Popen") as pornire:
            self.assertFalse(dirijor.Dirijor(self.radacina).asigura_panou())
        pornire.assert_not_called()

    def test_mutarea_asteapta_callbackul_si_panoul_detasat(self):
        echipa = self.radacina / "Echipa"
        (self.stari / "panou.log").touch()
        self.info.write_text('{"pid": 88}')
        punte = self.radacina / "p/mcp.sock"
        procese = [{42: "callback"}, {}, {43: "panou"}, {43: "panou"}, {}, {}]
        with patch.object(muta_atelier, "pueue_repaus") as daemon, \
                patch.object(muta_atelier, "procese_servicii", side_effect=procese) as ps, \
                patch.object(muta_atelier.os, "kill") as kill, \
                patch.object(muta_atelier, "curata_socket_inactiv", return_value=True) as curata:
            muta_atelier.opreste_servicii(echipa, self.radacina, punte)
        daemon.assert_called_once_with(echipa, opreste=True)
        self.assertEqual(ps.call_count, len(procese))
        kill.assert_called_once_with(43, signal.SIGTERM)
        curata.assert_called_once_with(punte)
        self.assertTrue((self.stari / "servicii-oprite").exists())
        self.assertFalse(self.info.exists())

    def test_recunoaste_procesele_fara_panou_json(self):
        echipa = self.radacina / "Echipa"
        dirijor_cli = f"/usr/bin/python3 {echipa / 'dirijor.py'} --dosar {self.radacina}"
        linii = [f"42 {os.getuid()} Ss {dirijor_cli} _panou",
                 f"43 {os.getuid()} S {dirijor_cli} _stare",
                 f"44 {os.getuid()} Z {dirijor_cli} _panou",
                 f"45 {os.getuid() + 1} Ss {dirijor_cli} _panou"]
        rezultat = subprocess.CompletedProcess([], 0, "\n".join(linii).encode())
        with patch.object(muta_atelier, "comanda", return_value=rezultat):
            self.assertEqual(muta_atelier.procese_servicii(echipa, self.radacina),
                             {42: "panou", 43: f"{dirijor_cli} _stare"})


class ActiuniPanou(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Proba paginii cere Node.")
    def test_362_raspunsul_apare_langa_decizie_si_tine_pana_la_actualizare(self):
        cod = r"""
const assert = require("node:assert/strict");
const vm = require("node:vm");
const pagina = require("node:fs").readFileSync(process.argv[1], "utf8");
class Nod {
  copii = [];
  atribute = {};
  classList = { add() {}, toggle() {} };
  append(x) { this.copii.push(x); }
  replaceChildren(...x) { this.copii = x; }
  setAttribute(k, v) { this.atribute[k] = v; }
  addEventListener(k, v) { this["on" + k] = v; }
  get textContent() { return this.copii.map(x => x instanceof Nod ? x.textContent : x).join(""); }
  set textContent(x) { this.copii = [x]; }
}
const noduri = new Map();
const document = {
  createElement: () => new Nod(),
  getElementById(id) {
    if (!noduri.has(id)) noduri.set(id, new Nod());
    return noduri.get(id);
  },
  querySelectorAll: () => [],
};
const tablou = { de_decis: [
  { fel: "publicare_imposibila", sarcina: "1", motiv: "Copia nu se poate compara." },
  { fel: "publicare_git", sarcina: "2", text: "Conflict la integrare." },
] };
let raspuns, actualizare = false, cereri = [];
const context = vm.createContext({ assert, Node: Nod, document, tablou, fetch: async (url, opt) => {
  if (url === "/date") return { ok: actualizare, json: async () => tablou };
  cereri.push(JSON.parse(opt.body));
  return raspuns;
} });
vm.runInContext(pagina.match(/<script nonce="__NONCE__">([\s\S]*?)<\/script>/)[1].split("\nincarca();")[0], context);
vm.runInContext('date = tablou; deseneaza = () => document.getElementById("de-facut").replaceChildren(...deciziileCozii()); deseneaza()', context);
const trimite = (cerere, nod) => vm.runInContext("trimite(cerere, 'Se rulează…', punct)",
  Object.assign(context, { cerere, punct: nod }));
const lista = document.getElementById("de-facut");
const [imposibila, reluabila] = lista.copii;
const butoane = punct => punct.copii[0].copii[1].copii.map(x => x.textContent);
const local = punct => punct.copii[1];
(async () => {
  assert.deepEqual(butoane(imposibila), ["Fără commit", "Închide…"]);
  assert.deepEqual(butoane(reluabila), ["Reia commitul"]);
  raspuns = { ok: true, json: async () => ({ ok: false, text: "Copia <veche> nu se poate compara." }) };
  await trimite({ actiune: "reia", sarcina: "2" }, local(reluabila));
  assert.equal(local(reluabila).textContent, "a picat: Copia <veche> nu se poate compara.");
  assert.equal(local(imposibila).atribute.hidden, "");
  assert.equal(cereri[0].sarcina, "2");
  await vm.runInContext("incarca()", context);
  assert.equal(lista.copii[1], reluabila);
  raspuns = { ok: false, status: 409, json: async () => ({ eroare: "Altă acțiune rulează încă." }) };
  await trimite({ actiune: "fara_commit", sarcina: "1" }, local(imposibila));
  assert.equal(local(imposibila).textContent, "a picat: Altă acțiune rulează încă.");
  raspuns = { ok: true, json: async () => ({ ok: true, text: "Raportul se publică." }) };
  await trimite({ actiune: "fara_commit", sarcina: "1" }, local(imposibila));
  assert.equal(local(imposibila).textContent, "reușit: Raportul se publică.");
  assert.equal(local(imposibila).hidden, false);
  actualizare = true;
  await vm.runInContext("incarca()", context);
  assert.notEqual(lista.copii[0], imposibila);
  assert.equal(local(lista.copii[0]).textContent, "");
})().catch(e => { console.error(e); process.exitCode = 1; });
"""
        rezultat = subprocess.run(["node", "-e", cod, str(dirijor.PAGINA_PANOU)], capture_output=True,
                                   text=True, timeout=10)
        self.assertEqual(rezultat.returncode, 0, rezultat.stderr)
