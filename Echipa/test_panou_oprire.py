"""Probe pentru oprirea panoului, fără porturi și socketuri Unix."""

import json
import os
from pathlib import Path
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
