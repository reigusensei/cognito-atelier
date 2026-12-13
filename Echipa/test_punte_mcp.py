#!/usr/bin/env python3
"""Proba punții MCP pentru Claude Desktop (sarcina 60): puntea ca proces, cu HOME de probă și fără voie să atingă
dosarul Cognito de probă sau Echipa/ (paza: un audit hook care refuză orice deschidere de acolo), panoul de probă
servind apelurile cu codul din mcp_cognito.py.

Unde sandboxul refuză ascultarea pe un socket (EPERM), proba cap-la-cap se sare, iar legătura punte–panou trece
printr-un socketpair, cu aceeași cerere și același server."""
import errno
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import ANY, patch

from test_sprijin import ECHIPA_PROBA, ECHIPA_SURSA

ECHIPA = ECHIPA_PROBA
sys.path.insert(0, str(ECHIPA))
import dirijor  # noqa: E402
import mcp_cognito  # noqa: E402

PYTHON = "/usr/bin/python3" if Path("/usr/bin/python3").exists() else sys.executable
PAZA = """import os, runpy, sys
interzise = tuple(p for p in sys.argv[1].split(os.pathsep) if p)
socket_propriu = sys.argv[2]
def paza(ev, args):
    if ev == "socket.connect" and args[1] != socket_propriu:
        sys.stderr.write("ACCES INTERZIS: socket.connect %r\\n" % (args[1],))
        sys.stderr.flush()
        raise PermissionError(1, "Socket din afara probei")
    if ev in ("open", "os.listdir", "os.scandir", "os.chdir", "os.mkdir", "os.rename", "os.remove"):
        for a in args:
            if isinstance(a, tuple):
                a = a[0] if a else None
            if isinstance(a, (str, bytes, os.PathLike)):
                cale = os.path.abspath(os.fsdecode(a))
                if any(cale == p or cale.startswith(p + os.sep) for p in interzise):
                    sys.stderr.write("ACCES INTERZIS: %s %s\\n" % (ev, cale))
                    sys.stderr.flush()
                    raise PermissionError(1, "Operation not permitted", cale)
sys.addaudithook(paza)
sys.argv = sys.argv[3:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def poate_asculta(dosar):
    """Sarcina 144: și connect(), nu doar bind(); unele sandboxuri lasă legarea, dar refuză conectarea (EPERM)."""
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        s.bind(str(dosar / "proba.sock"))
        s.listen(1)
        c.settimeout(2)
        c.connect(str(dosar / "proba.sock"))
        return True
    except PermissionError:
        return False
    finally:
        c.close()
        s.close()
        (dosar / "proba.sock").unlink(missing_ok=True)


class ProbePunte(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="cognito-punte-", dir="/tmp")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.dosar = self.tmp / "Cognito"
        self.home = self.tmp / "home"
        self.home.mkdir()
        self.coada = self.dosar / "Echipa/Coada"
        (self.coada / "ciorne").mkdir(parents=True)
        (self.coada / "stare").mkdir()
        (self.coada / "_comun.md").write_text("Reguli de probă.\n", encoding="utf-8")
        (self.coada / "stare/tablou.json").write_text(json.dumps({
            "actualizat": "2026-12-11T21:00:00+02:00", "pauza": False,
            "de_decis": [{"fel": "reia", "sarcina": "8", "titlu": "Fără scrieri", "text": "`8-x` a eșuat"}],
            "coada": {"stare": "Running", "automat": False, "joburi": []}}), encoding="utf-8")
        (self.coada / "8-x.md").write_text(
            f"Lucrător: claude\nEfort: high\nDosar: {self.dosar}\n\n# Sarcina 8: X\n\nText.\n", encoding="utf-8")
        (self.coada / "ciorne/12-o-ciorna.md").write_text(
            f"Lucrător: codex\nEfort: high\nDosar: {self.dosar}\n\n# Sarcina 12: O ciornă\n", encoding="utf-8")
        (self.dosar / "Echipa/Jurnal.md").write_text("# Jurnal\n\n## 2026-12-11 — A → B: unu\nText unu.\n",
                                                     encoding="utf-8")
        binare = self.tmp / "bin"
        binare.mkdir()
        for nume, sursa in (("pueue", "import sys; print('pueue lipsește în probă', file=sys.stderr); sys.exit(1)"),
                            ("pueued", "import sys; sys.exit(1)"), ("agy", "import sys; sys.exit(1)"),
                            ("ccusage", "print('{}')"), ("osascript", "pass"), ("pgrep", "raise SystemExit(1)")):
            (binare / nume).write_text(f"#!{sys.executable}\n{sursa}\n")
            (binare / nume).chmod(0o700)
        # HOME de probă și configurare locală, independent de atelierul din care rulează suita.
        self.binare = binare
        self.cale_fara_claude = f"{binare}:/usr/bin:/bin"          # pgrep de probă: Claude Desktop e închis
        mediu = patch.dict(os.environ, {"PATH": f"{binare}:{os.environ['PATH']}", "COGNITO_FARA_ANUNT": "1",
                                        "COGNITO_FARA_PANOU": "1", "COGNITO_CODEXBAR": "", "HOME": str(self.home)})
        mediu.start()
        self.addCleanup(mediu.stop)
        for cheie in ("COGNITO_PUNTE", "COGNITO_ROOT", "COGNITO_ECHIPA"):
            os.environ.pop(cheie, None)
        # Copia de probă a punții stă în afara HOME de probă: un ~/.cognito/ apărut acolo ar fi o scăpare.
        self.punte = mcp_cognito.instaleaza_punte(self.tmp / "punte")
        self.addCleanup(lambda: self.assertFalse((self.home / ".cognito").exists(), "proba a atins ~/.cognito/"))
        self.d = dirijor.Dirijor(self.dosar)
        self.panou = dirijor.Panou(self.d, "cod-pagina", 0)
        reimprospatare = patch.object(dirijor.Panou, "reimprospateaza")
        reimprospatare.start()
        self.addCleanup(reimprospatare.stop)
        self.paza = self.tmp / "paza.py"
        self.paza.write_text(PAZA, encoding="utf-8")

    # --- puntea ca proces --------------------------------------------------------------------
    def porneste_puntea(self, *argumente, script=None, cale="/usr/bin:/bin"):
        interzise = os.pathsep.join((str(self.dosar), str(ECHIPA), str(ECHIPA.parent)))
        p = subprocess.Popen([PYTHON, "-I", str(self.paza), interzise, str(self.punte / "mcp.sock"),
                              str(script or self.punte / "punte_mcp.py"),
                              *(argumente or ("--octopus",))],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             cwd=self.home, env={"HOME": str(self.home), "PATH": cale})

        def opreste():
            p.stdin.close()
            if p.poll() is None:
                try:
                    p.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()
            p.stdout.close()
            err = p.stderr.read().decode()
            p.stderr.close()
            self.assertNotIn("ACCES INTERZIS", err)
        self.addCleanup(opreste)
        p.id_ = 0
        return p

    def cere(self, p, metoda, params=None):
        p.id_ += 1
        p.stdin.write((json.dumps({"jsonrpc": "2.0", "id": p.id_, "method": metoda,
                                   **({"params": params} if params is not None else {})}) + "\n").encode())
        p.stdin.flush()
        linie = p.stdout.readline()
        self.assertTrue(linie, p.stderr.read().decode() if p.poll() is not None else "fără răspuns")
        r = json.loads(linie)
        self.assertEqual(p.id_, r["id"])
        return r

    def unealta(self, p, nume, **argumente):
        r = self.cere(p, "tools/call", {"name": nume, "arguments": argumente})["result"]
        return r["isError"], r["content"][0]["text"]

    def test_instalarea(self):
        self.assertEqual(0o700, stat.S_IMODE(self.punte.stat().st_mode))
        for nume in ("punte_mcp.py", "unelte.json", "cod"):
            self.assertEqual(0o600, stat.S_IMODE((self.punte / nume).stat().st_mode), nume)
        self.assertEqual((ECHIPA / "punte_mcp.py").read_bytes(), (self.punte / "punte_mcp.py").read_bytes())
        self.assertEqual(mcp_cognito.UNELTE, json.loads((self.punte / "unelte.json").read_text())["tools"])
        cod = (self.punte / "cod").read_text()
        (self.punte / "punte_mcp.py").write_text("# veche\n")
        os.chmod(self.punte, 0o755)
        mcp_cognito.instaleaza_punte(self.punte)
        self.assertEqual((ECHIPA / "punte_mcp.py").read_bytes(), (self.punte / "punte_mcp.py").read_bytes())
        self.assertEqual(cod, (self.punte / "cod").read_text())                 # codul rămâne
        self.assertEqual(0o700, stat.S_IMODE(self.punte.stat().st_mode))
        (self.tmp / "legatura").symlink_to(self.tmp / "altundeva", target_is_directory=True)
        (self.tmp / "altundeva").mkdir()
        with self.assertRaises(OSError):
            mcp_cognito.instaleaza_punte(self.tmp / "legatura")
        self.assertEqual([], list((self.tmp / "altundeva").iterdir()))
        self.assertFalse((self.home / "Library").exists())                     # configurația Claude neatinsă

    def test_puntea_fara_panou(self):
        p = self.porneste_puntea()
        self.assertEqual(-32601, self.cere(p, "server/discover")["error"]["code"])
        r = self.cere(p, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                        "clientInfo": {"name": "proba", "version": "0"}})["result"]
        self.assertEqual(("2025-06-18", "cognito"), (r["protocolVersion"], r["serverInfo"]["name"]))
        self.assertEqual(mcp_cognito.INSTRUCTIUNI, r["instructions"])
        self.assertEqual("2025-11-25", self.cere(p, "initialize", {"protocolVersion": "1999"})["result"]
                         ["protocolVersion"])
        self.assertEqual({}, self.cere(p, "ping")["result"])
        self.assertEqual(mcp_cognito.UNELTE, self.cere(p, "tools/list")["result"]["tools"])
        eroare, text = self.unealta(p, "stare")
        self.assertTrue(eroare)
        self.assertTrue(text.startswith("Coada e oprită; pornește-o din panou sau din Terminal"), text)
        self.assertEqual(-32602, self.cere(p, "tools/call", {"name": "bash", "arguments": {}})["error"]["code"])
        p.stdin.write(b"nu e json\n")
        p.stdin.flush()
        self.assertEqual(-32700, json.loads(p.stdout.readline())["error"]["code"])
        # Fără lista uneltelor și fără cod (panoul n-a pornit niciodată): puntea tot răspunde.
        (self.punte / "unelte.json").unlink()
        (self.punte / "cod").unlink()
        self.assertEqual("2025-06-18", self.cere(p, "initialize", {"protocolVersion": "2025-06-18"})["result"]
                         ["protocolVersion"])
        self.assertEqual([], self.cere(p, "tools/list")["result"]["tools"])
        self.assertTrue(self.unealta(p, "stare")[1].startswith("Coada e oprită"))

    def test_puntea_mesaje_stricate(self):
        """Sarcina 66: aceleași intrări stricate ca la mcp_cognito.py; puntea răspunde cu eroare și continuă."""
        p = self.porneste_puntea()
        adanc = 1
        for _ in range(40):
            adanc = [adanc]
        for caz, (date, cod, id_) in {
                "name listă": (b'{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":["stare"]}}',
                               -32602, 5),
                "id cu surogat izolat": (b'{"jsonrpc":"2.0","id":"\\ud800","method":"ping"}', -32600, None),
                "id obiect": (b'{"jsonrpc":"2.0","id":{"a":1},"method":"ping"}', -32600, None),
                "imbricare peste interpretor": (b"[" * 200000 + b"]" * 200000, -32700, None),
                "imbricare peste limită": (json.dumps({"jsonrpc": "2.0", "id": 8, "method": "ping",
                                                       "params": {"x": adanc}}).encode(), -32600, None),
                "mesaj prea mare": (b'{"x":"' + b"a" * (5 * 1024 * 1024) + b'"}', -32600, None)}.items():
            p.stdin.write(date + b"\n")
            p.stdin.flush()
            r = json.loads(p.stdout.readline())
            self.assertEqual((cod, id_), (r["error"]["code"], r.get("id")), caz)
            self.assertEqual({}, self.cere(p, "ping")["result"], caz)
        self.assertIsNone(p.poll())

    def test_panoul_cereri_stricate(self):
        """Sarcina 66: și partea panoului a punții (ServerPunte) refuză curat cererile stricate."""
        server = self.server_punte()
        cod = (self.punte / "cod").read_text().strip()
        self.assertEqual({"eroare": "Cod lipsă sau greșit."}, self.trimite_brut(server, b"[" * 200000 + b"\n"))
        self.assertEqual({"eroare": "Cerere nevalidă."}, self.trimite_brut(
            server, json.dumps({"cod": cod, "unealta": "jurnal", "argumente": {"\ud800": 1}}).encode() + b"\n"))
        self.assertEqual({"eroare": "Unealtă necunoscută: ['jurnal']."}, self.trimite_brut(
            server, json.dumps({"cod": cod, "unealta": ["jurnal"], "argumente": {}}).encode() + b"\n"))
        r = self.trimite_brut(server, json.dumps({"cod": cod, "unealta": "sarcina_noua", "argumente": {
            "numar": "59", "nume": "x", "antet": {"Lucrător": "claude", "Dosar": ".."}, "titlu": "t",
            "text": "t"}}).encode() + b"\n")
        self.assertTrue(r["rezultat"]["isError"])
        self.assertIn("doar dosarul Cognito", r["rezultat"]["content"][0]["text"])
        self.assertEqual(["12-o-ciorna.md"], [x.name for x in (self.coada / "ciorne").iterdir()])
        self.assertIsNone(self.panou.ultima)

    # --- legătura punte–panou, fără ascultare (socketpair) ----------------------------------
    def server_punte(self):
        cognito = mcp_cognito.Cognito(self.dosar, self.panou)
        self.assertIs(self.panou, cognito.panou)                              # același lacăt ca pagina
        # Sarcina 118: codul stă în memoria serverului (cel scris de porneste_punte în cod).
        cod = (self.punte / "cod").read_text().strip()
        server = mcp_cognito.ServerPunte(self.punte / "mcp.sock", cognito, cod, leaga=False)
        self.addCleanup(server.server_close)
        return server

    def trimite_brut(self, server, date):
        client, capat = socket.socketpair()
        # Ca serverul adevărat (shutdown_request): după răspuns, capătul lui se închide.
        fir = threading.Thread(target=lambda: (server.finish_request(capat, ""), capat.close()))
        fir.start()
        # Sarcina 69: fără excepții înghițite. Și la cererea prea mare, serverul citește restul înainte să
        # închidă, deci scrierea se termină și răspunsul vine fără ECONNRESET (pe Linux, un socket Unix închis
        # cu date necitite îi dă clientului ECONNRESET după răspuns).
        client.sendall(date)
        try:
            client.shutdown(socket.SHUT_WR)
        except OSError as e:
            # Sarcina 118: cu codul în memorie, serverul răspunde și închide uneori înaintea acestui rând; pe
            # macOS, shutdown dă atunci ENOTCONN. Răspunsul e deja în socket și se citește mai jos.
            if e.errno != errno.ENOTCONN:
                raise
        raspuns = b""
        while True:
            bucata = client.recv(65536)
            if not bucata:
                break
            raspuns += bucata
        fir.join()
        client.close()
        return json.loads(raspuns)

    def modul_punte(self):
        spec = importlib.util.spec_from_file_location("punte_proba", self.punte / "punte_mcp.py")
        modul = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modul)
        return modul

    def test_legatura_prin_socketpair(self):
        server = self.server_punte()
        punte = self.modul_punte()
        self.assertEqual(str(self.punte / "mcp.sock"), punte.SOCKET)

        class Client:
            def __init__(self, *a, **k):
                self.s, capat = socket.socketpair()
                threading.Thread(target=lambda: (server.finish_request(capat, ""), capat.close())).start()

            def connect(self, adresa):
                assert adresa == punte.SOCKET

            def __getattr__(self, nume):
                return getattr(self.s, nume)

        # Socketul nu există pe disc (sandboxul nu lasă ascultarea): verificarea lui se sare aici.
        with patch.object(punte, "socket_nou", Client), patch.object(punte, "problema_socket", lambda: None):
            r = punte.apel_panou("stare", {"reimprospateaza": False})
            self.assertFalse(r["isError"], r)
            self.assertEqual("8", json.loads(r["content"][0]["text"])["de_decis"][0]["sarcina"])
            r = punte.apel_panou("jurnal", {"n": 1})
            self.assertIn("unu", r["content"][0]["text"])
            r = punte.apel_panou("porneste_ciorna", {"sarcina": "12"})            # acțiune, prin panou
            self.assertFalse(r["isError"], r)
            self.assertIn("Ciorna 12 a intrat în coadă", json.loads(r["content"][0]["text"])["text"])
            self.assertTrue((self.coada / "12-o-ciorna.md").is_file())
            self.assertEqual("ciorna", self.panou.ultima["actiune"])
            # Paza panoului rămâne aceeași.
            r = punte.apel_panou("reia", {"sarcina": "12"})
            self.assertTrue(r["isError"])
            self.assertIn("nu așteaptă această decizie", r["content"][0]["text"])
            self.assertTrue(punte.apel_panou("porneste_coada", {"sarcina": "8"})["isError"])
            self.assertTrue(punte.apel_panou("stare", {"comanda": "rm -rf /"})["isError"])
            r = punte.apel_panou("sarcina_noua", {"numar": "59", "nume": "../../Sistem/x", "antet": {"Lucrător": "x"},
                                                  "titlu": "t", "text": "t"})
            self.assertTrue(r["isError"])
            self.assertFalse((self.coada / "ciorne/59-x.md").exists())
            r = punte.apel_panou("bash", {})
            self.assertTrue(r["isError"])
            self.assertIn("Unealtă necunoscută", r["content"][0]["text"])
            # Cod greșit în punte: panoul refuză, nu execută.
            (self.tmp / "cod-gresit").write_text("x" * 43)
            (self.tmp / "cod-gresit").chmod(0o600)
            with patch.object(punte, "COD", str(self.tmp / "cod-gresit")):
                r = punte.apel_panou("opreste_coada", {})
            self.assertTrue(r["isError"])
            self.assertIn("Cod lipsă sau greșit", r["content"][0]["text"])
        self.assertEqual("ciorna", self.panou.ultima["actiune"])                # opreste_coada n-a rulat

    def test_refuzuri_fara_cod(self):
        server = self.server_punte()
        cod = (self.punte / "cod").read_text().strip()
        actiune = {"unealta": "opreste_coada", "argumente": {}}
        for caz, cerere in (("fără cod", actiune), ("cod greșit", {**actiune, "cod": cod[:-1] + "!"}),
                            ("cod gol", {**actiune, "cod": ""}), ("cod nu e text", {**actiune, "cod": [cod]})):
            self.assertEqual({"eroare": "Cod lipsă sau greșit."},
                             self.trimite_brut(server, json.dumps(cerere).encode() + b"\n"), caz)
        self.assertEqual({"eroare": "Cod lipsă sau greșit."}, self.trimite_brut(server, b"nu e json\n"))
        mare = json.dumps({"cod": cod, "unealta": "jurnal", "argumente": {"x": "a" * (2 * 1024 * 1024)}})
        self.assertEqual({"eroare": "Cerere prea mare."}, self.trimite_brut(server, mare.encode() + b"\n"))
        # Sarcina 118: codul e cel din memorie; un cod pus între timp pe disc nu trece.
        (self.punte / "cod").write_text("y" * 43 + "\n")
        self.assertEqual({"eroare": "Cod lipsă sau greșit."},
                         self.trimite_brut(server, json.dumps({**actiune, "cod": "y" * 43}).encode() + b"\n"))
        (self.punte / "cod").unlink()
        self.assertIsNone(self.panou.ultima)
        r = self.trimite_brut(server, json.dumps({"cod": cod, "unealta": "jurnal", "argumente": {"n": 1}}).encode()
                              + b"\n")
        self.assertFalse(r["rezultat"]["isError"], r)

    # --- legarea lui Claude Desktop -----------------------------------------------------------
    def test_leaga(self):
        config = self.home / "Library/Application Support/Claude/claude_desktop_config.json"
        config.parent.mkdir(parents=True)
        vechi = {"globalShortcut": "Alt+Space",
                 "mcpServers": {"altul": {"command": "node", "args": ["x.js"]},
                                "cognito": {"command": "/usr/bin/python3", "args": ["/Users/x/Desktop/mcp.py"],
                                            "env": {"PATH": "/usr/bin"}}}}
        config.write_text(json.dumps(vechi), encoding="utf-8")
        config.chmod(0o644)
        p = self.porneste_puntea("--leaga", cale=self.cale_fara_claude)
        self.assertEqual(0, p.wait(timeout=30), p.stderr.read().decode())
        nou = json.loads(config.read_text(encoding="utf-8"))
        self.assertEqual({"command": PYTHON if PYTHON == "/usr/bin/python3" else nou["mcpServers"]["cognito"]
                          ["command"], "args": [str(self.punte / "punte_mcp.py"), "--octopus"]}, nou["mcpServers"]["cognito"])
        self.assertEqual(vechi["mcpServers"]["altul"], nou["mcpServers"]["altul"])
        self.assertEqual("Alt+Space", nou["globalShortcut"])
        self.assertEqual(vechi, json.loads(Path(f"{config}.inainte-de-punte").read_text()))
        self.assertEqual(0o644, stat.S_IMODE(config.stat().st_mode))
        config.write_text("{ stricat")
        p = self.porneste_puntea("--leaga", cale=self.cale_fara_claude)
        self.assertEqual(1, p.wait(timeout=30))
        self.assertEqual("{ stricat", config.read_text())
        config.unlink()
        p = self.porneste_puntea("--leaga", cale=self.cale_fara_claude)
        self.assertEqual(0, p.wait(timeout=30))
        self.assertEqual(["cognito"], list(json.loads(config.read_text())["mcpServers"]))

    # --- panoul: puntea doar pentru Cognito-ul adevărat sau la cerere -------------------------
    def test_panoul_de_proba_nu_atinge_cognito_real(self):
        with patch.dict(os.environ, {"HOME": str(self.tmp / "alt-home")}):
            os.environ.pop("COGNITO_PUNTE", None)
            self.assertIsNone(self.d.porneste_punte(self.panou))
        self.assertFalse((self.tmp / "alt-home").exists())

    def test_dosarul_puntii_se_citeste_la_fiecare_pornire(self):
        """Sarcina 69: COGNITO_PUNTE și HOME se citesc la apel, nu la importul modulului (altfel proba cap-la-cap
        asculta în ~/.cognito/ real, iar pe Linux citea drepturile socketului ei rămas: 755)."""
        self.assertEqual(self.home / ".cognito", mcp_cognito.dosar_punte_implicit())   # HOME de acum
        with patch.dict(os.environ, {"COGNITO_PUNTE": str(self.tmp / "alta-punte")}):
            self.assertEqual(self.tmp / "alta-punte", mcp_cognito.dosar_punte_implicit())
            self.assertEqual(self.tmp / "alta-punte", mcp_cognito.instaleaza_punte())
        self.assertFalse((self.home / ".cognito").exists())

    def test_cererea_prea_mare_primeste_raspunsul_intreg(self):
        """Sarcina 69: și prin clientul punții, o cerere peste limită primește „Cerere prea mare.”, nu o
        legătură ruptă."""
        server = self.server_punte()
        punte = self.modul_punte()

        class Client:
            def __init__(self, *a, **k):
                self.s, capat = socket.socketpair()
                threading.Thread(target=lambda: (server.finish_request(capat, ""), capat.close())).start()

            def connect(self, adresa):
                pass

            def __getattr__(self, nume):
                return getattr(self.s, nume)

        with patch.object(punte, "socket_nou", Client):
            r = punte.apel_panou("jurnal", {"x": "a" * (2 * 1024 * 1024)})
        self.assertTrue(r["isError"])
        self.assertIn("Cerere prea mare", r["content"][0]["text"])

    def test_semnatura_panoului_urmareste_puntea(self):
        self.assertEqual(3, len(dirijor.FISIERE_PANOU))
        self.assertIn(ECHIPA_SURSA / "punte_mcp.py", dirijor.FISIERE_PANOU)
        self.assertIn(ECHIPA_SURSA / "mcp_cognito.py", dirijor.FISIERE_PANOU)

    # --- cap la cap, cu socketul real (sărită unde sandboxul refuză ascultarea) ---------------
    def test_pornirea_refuzata_pastreaza_codul_panoului_activ(self):
        cale = self.punte / "mcp.sock"
        cale.touch()
        server = self.server_punte()
        cod = self.punte / "cod"
        inainte = cod.read_bytes()
        # Simulăm socketul deja ocupat și în sandbox. Cererea trece prin serverul probei.
        with patch.object(mcp_cognito.stat, "S_ISSOCK", return_value=True), \
                patch.object(mcp_cognito.socket, "socket") as socket_activ:
            with self.assertRaisesRegex(OSError, "ascultă deja alt panou"):
                mcp_cognito.porneste_punte(self.panou, self.punte)
            socket_activ.return_value.connect.assert_called_once_with(str(cale))
        cerere = {"cod": cod.read_text().strip(), "unealta": "jurnal", "argumente": {"n": 1}}
        raspuns = self.trimite_brut(server, json.dumps(cerere).encode() + b"\n")
        self.assertIn("rezultat", raspuns)
        self.assertFalse(raspuns["rezultat"]["isError"], raspuns)
        self.assertEqual(inainte, cod.read_bytes())

    def test_cap_la_cap(self):
        if not poate_asculta(self.tmp):
            self.skipTest("sandboxul refuză ascultarea pe un socket Unix (EPERM)")
        cale = self.punte / "mcp.sock"
        ramas = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)              # socket rămas de la un panou oprit
        ramas.bind(str(cale))
        ramas.close()
        vechi = os.umask(0)                                                    # drepturile nu depind de umask
        try:
            with patch.dict(os.environ, {"COGNITO_PUNTE": str(self.punte)}):
                opreste = self.d.porneste_punte(self.panou)
        finally:
            os.umask(vechi)
        self.assertIsNotNone(opreste)
        try:
            self.assertTrue(stat.S_ISSOCK(os.lstat(cale).st_mode))
            self.assertEqual(0o600, stat.S_IMODE(os.lstat(cale).st_mode))
            self.assertFalse((self.home / ".cognito").exists())
            with self.assertRaisesRegex(OSError, "ascultă deja alt panou"):
                mcp_cognito.porneste_punte(self.panou, self.punte)
            p, q = self.porneste_puntea(), self.porneste_puntea()              # două instanțe deodată
            self.assertEqual(mcp_cognito.UNELTE, self.cere(p, "tools/list")["result"]["tools"])
            eroare, text = self.unealta(p, "stare", reimprospateaza=False)
            self.assertFalse(eroare, text)
            self.assertFalse(self.unealta(q, "jurnal", n=1)[0])
            eroare, text = self.unealta(q, "porneste_ciorna", sarcina="12")
            self.assertFalse(eroare, text)
            self.assertTrue((self.coada / "12-o-ciorna.md").is_file())
        finally:
            opreste()
        self.assertFalse(cale.exists())
        eroare, text = self.unealta(p, "stare")
        self.assertTrue(eroare)
        self.assertTrue(text.startswith("Coada e oprită"), text)

    # --- sarcina 118: revizia punții (observațiile lui Gemini) ---------------------------------
    def test_118_2_instalarea_repara_fisierele_inlocuite(self):
        """Fișierele din dosarul punții: legătură simbolică, drepturi slăbite, a doua legătură fizică, FIFO, cod
        cu UTF-8 stricat. Toate se rescriu ca fișiere 0600 ale tale, fără să se atingă ținta și fără blocare."""
        strain = self.tmp / "strain.json"
        strain.write_bytes((self.punte / "unelte.json").read_bytes())          # conținut „la zi”, dar străin
        (self.punte / "unelte.json").unlink()
        (self.punte / "unelte.json").symlink_to(strain)
        (self.punte / "punte_mcp.py").chmod(0o644)
        os.link(self.punte / "cod", self.tmp / "cod-dublu")                      # a doua legătură fizică
        def ruleaza():
            mcp_cognito.instaleaza_punte(self.punte)
        for pregateste in (lambda: None,
                           lambda: ((self.punte / "cod").unlink(), (self.punte / "cod").write_bytes(b"\xff" * 40),
                                    (self.punte / "cod").chmod(0o600)),
                           lambda: ((self.punte / "cod").unlink(), (self.tmp / "cod-tinta").write_text("z" * 40),
                                    (self.punte / "cod").symlink_to(self.tmp / "cod-tinta")),
                           lambda: ((self.punte / "unelte.json").unlink(), os.mkfifo(self.punte / "unelte.json"))):
            pregateste()
            fir = threading.Thread(target=ruleaza, daemon=True)
            fir.start()
            fir.join(10)
            self.assertFalse(fir.is_alive(), "instaleaza_punte s-a blocat")
            for nume in ("punte_mcp.py", "unelte.json", "cod"):
                st = os.lstat(self.punte / nume)
                self.assertTrue(stat.S_ISREG(st.st_mode), nume)
                self.assertEqual((0o600, 1), (stat.S_IMODE(st.st_mode), st.st_nlink), nume)
            cod = (self.punte / "cod").read_text(encoding="utf-8").strip()
            self.assertGreaterEqual(len(cod), 32)
        self.assertEqual("z" * 40, (self.tmp / "cod-tinta").read_text())
        self.assertNotEqual((self.tmp / "cod-dublu").read_text().strip(), (self.punte / "cod").read_text().strip())

    def test_118_2_panoul_nu_cade_la_cod_stricat(self):
        (self.punte / "cod").write_bytes(b"\xff" * 40)
        with patch.object(mcp_cognito, "porneste_punte", side_effect=UnicodeDecodeError("utf-8", b"", 0, 1, "x")), \
                patch.dict(os.environ, {"COGNITO_PUNTE": str(self.punte)}):
            self.assertIsNone(self.d.porneste_punte(self.panou))                  # panoul merge mai departe

    def apeluri_socket(self, punte):
        """Clientul de probă: ține minte unde s-ar fi conectat puntea și ce ar fi trimis."""
        apeluri = []

        class Client:
            def __init__(self, *a, **k):
                pass

            def settimeout(self, t):
                pass

            def connect(self, adresa):
                apeluri.append(adresa)
                raise ConnectionRefusedError(61, "refuzat")

            def close(self):
                pass
        return apeluri, patch.object(punte, "socket_nou", Client)

    def test_118_3_puntea_verifica_dosarul_codul_si_socketul(self):
        punte = self.modul_punte()
        apeluri, client = self.apeluri_socket(punte)
        sock = self.punte / "mcp.sock"
        cazuri = (
            ("socket legătură simbolică", lambda: sock.symlink_to(self.tmp / "alt.sock")),
            ("socket fișier obișnuit", lambda: sock.write_text("")),
            ("dosar 0755", lambda: (sock.write_text(""), os.chmod(self.punte, 0o755))),
            ("cod legătură simbolică", lambda: ((self.punte / "cod").rename(self.tmp / "cod-mutat"),
                                               (self.punte / "cod").symlink_to(self.tmp / "cod-mutat"))),
            ("cod 0644", lambda: (self.punte / "cod").chmod(0o644)))
        for caz, strica in cazuri:
            mcp_cognito.instaleaza_punte(self.punte)                              # pornește de la starea bună
            for f in (sock, self.tmp / "cod-mutat"):
                if f.is_symlink() or f.exists():
                    f.unlink()
            strica()
            with client:
                r = punte.apel_panou("stare", {})
            self.assertTrue(r["isError"], caz)
            self.assertIn("Puntea refuză", r["content"][0]["text"], caz)
            self.assertEqual([], apeluri, caz)                                    # nimic trimis
            os.chmod(self.punte, 0o700)
        # Fără socket: panoul e oprit, mesajul obișnuit.
        mcp_cognito.instaleaza_punte(self.punte)
        sock.unlink(missing_ok=True)
        with client:
            self.assertTrue(punte.apel_panou("stare", {})["content"][0]["text"].startswith("Coada e oprită"))

    def test_118_3_si_4_porneste_punte_cod_nou_si_umask(self):
        """Fiecare pornire scrie un cod nou (0600) și îl dă serverului; socketul se leagă cu umask 0177."""
        create = []

        class ServerFals:
            def __init__(self, cale, cognito, cod, leaga=True):
                self.cod = cod
                create.append((cod, os.umask(0o022)))
                os.umask(create[-1][1])
                Path(cale).write_text("")

            def serve_forever(self):
                pass

            def shutdown(self):
                pass

            def server_close(self):
                pass
        with patch.object(mcp_cognito, "ServerPunte", ServerFals):
            for _ in range(2):
                opreste = mcp_cognito.porneste_punte(self.panou, self.punte)
                cod = (self.punte / "cod").read_text().strip()
                self.assertEqual(cod, create[-1][0])
                self.assertGreaterEqual(len(cod), 32)
                self.assertEqual(0o600, stat.S_IMODE((self.punte / "cod").stat().st_mode))
                self.assertEqual(0o177, create[-1][1])
                opreste()
        self.assertNotEqual(create[0][0], create[1][0])

    def test_118_3_socket_strain_inlocuit_de_panoul_cu_lacat(self):
        if not poate_asculta(self.tmp):
            self.skipTest("sandboxul refuză ascultarea pe un socket Unix (EPERM)")
        strain = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        strain.bind(str(self.punte / "mcp.sock"))
        strain.listen(1)
        self.addCleanup(strain.close)
        with self.assertRaises(OSError):
            mcp_cognito.porneste_punte(self.panou, self.punte)
        opreste = mcp_cognito.porneste_punte(self.panou, self.punte, inlocuieste=True)
        self.addCleanup(opreste)
        self.assertEqual(0o600, stat.S_IMODE(os.lstat(self.punte / "mcp.sock").st_mode))
        p = self.porneste_puntea()
        self.assertFalse(self.unealta(p, "jurnal", n=1)[0])

    def test_144_3a_inlocuieste_si_legatura_sau_fisierul_de_la_socket(self):
        """Panoul cu lacăt înlocuiește la mcp.sock și o legătură simbolică sau un fișier obișnuit (ținta legăturii
        rămâne neatinsă); fără `inlocuieste`, le lasă în pace, ca înainte."""
        class ServerFals:
            def __init__(self, cale, cognito, cod, leaga=True):
                Path(cale).write_text("")

            def serve_forever(self):
                pass

            def shutdown(self):
                pass

            def server_close(self):
                pass
        sock, tinta = self.punte / "mcp.sock", self.tmp / "tinta"
        tinta.write_text("neatins")
        for strica in (lambda: sock.symlink_to(tinta), lambda: sock.write_text("fals")):
            sock.unlink(missing_ok=True)
            strica()
            with patch.object(mcp_cognito, "ServerPunte", ServerFals):
                with self.assertRaises(OSError):
                    mcp_cognito.porneste_punte(self.panou, self.punte)
                opreste = mcp_cognito.porneste_punte(self.panou, self.punte, inlocuieste=True)
            self.assertFalse(sock.is_symlink())
            self.assertEqual("", sock.read_text())                                # e al serverului nou
            opreste()
            self.assertEqual("neatins", tinta.read_text())

    def test_144_3b_socketul_citibil_de_altii_si_numar_nefinit(self):
        punte = self.modul_punte()
        # Sandboxul poate refuza bind(), deci socketul îl simulează lstat: un socket al tău, dar 0666.
        with patch.object(punte.os, "lstat", lambda c: os.stat_result(
                (stat.S_IFSOCK | 0o666, 0, 0, 1, os.getuid(), os.getgid(), 0, 0, 0, 0))):
            self.assertIn("nu e un socket", punte.problema_socket())
        with patch.object(punte.os, "lstat", lambda c: os.stat_result(
                (stat.S_IFSOCK | 0o600, 0, 0, 1, os.getuid(), os.getgid(), 0, 0, 0, 0))):
            self.assertIsNone(punte.problema_socket())
        for modul in (punte, mcp_cognito):
            self.assertTrue(modul.problema_json({"params": {"x": float("inf")}}), modul.__name__)
            self.assertTrue(modul.problema_json([float("nan")]), modul.__name__)
            self.assertIsNone(modul.problema_json({"params": {"x": 1.5}}), modul.__name__)
        p = self.porneste_puntea()
        p.stdin.write(b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"x":1e999}}\n')
        p.stdin.flush()
        r = json.loads(p.stdout.readline())
        self.assertEqual((-32600, None), (r["error"]["code"], r["id"]))

    def test_144_3c_poate_asculta_cere_si_connect(self):
        """Unde bind() merge, dar connect() dă EPERM, probele cu socket real se sar."""
        def refuza(self_, adresa):
            raise PermissionError(errno.EPERM, "Operation not permitted")
        with patch.object(socket.socket, "bind", lambda s, a: None), \
                patch.object(socket.socket, "listen", lambda s, *a: None), \
                patch.object(socket.socket, "connect", refuza):
            self.assertFalse(poate_asculta(self.tmp))

    def test_118_5_copia_de_siguranta_privata_si_neatinsa(self):
        config = self.home / "Library/Application Support/Claude/claude_desktop_config.json"
        config.parent.mkdir(parents=True)
        original = json.dumps({"mcpServers": {"altul": {"command": "node", "env": {"CHEIE": "secret"}}}})
        config.write_text(original)
        config.chmod(0o600)
        copie = Path(f"{config}.inainte-de-punte")
        for _ in range(2):
            p = self.porneste_puntea("--leaga", cale=self.cale_fara_claude)
            self.assertEqual(0, p.wait(timeout=30), p.stderr.read().decode())
            self.assertEqual(original, copie.read_text())                        # a doua rulare n-o suprascrie
            self.assertEqual(0o600, stat.S_IMODE(copie.stat().st_mode))
        copie.unlink()
        (self.tmp / "tinta").write_text("neatins")
        copie.symlink_to(self.tmp / "tinta")
        p = self.porneste_puntea("--leaga", cale=self.cale_fara_claude)
        p.wait(timeout=30)
        self.assertEqual("neatins", (self.tmp / "tinta").read_text())

    def test_118_6_leaga_refuza_ce_poate_strica_configuratia(self):
        config = self.home / "Library/Application Support/Claude/claude_desktop_config.json"
        config.parent.mkdir(parents=True)
        config.write_text('{"mcpServers": {}}')
        # Din Desktop (copia din Echipa/, fără unelte.json): calea scrisă n-ar merge în Claude Desktop.
        echipa = self.home / "Desktop/Cognito/Echipa"
        echipa.mkdir(parents=True)
        shutil.copy(self.punte / "punte_mcp.py", echipa / "punte_mcp.py")
        p = self.porneste_puntea("--leaga", script=echipa / "punte_mcp.py", cale=self.cale_fara_claude)
        self.assertEqual(1, p.wait(timeout=30))
        self.assertEqual('{"mcpServers": {}}', config.read_text())
        # Claude Desktop deschis (pgrep de probă îl găsește).
        (self.tmp / "bin-deschis").mkdir()
        (self.tmp / "bin-deschis/pgrep").write_text(f"#!{sys.executable}\nraise SystemExit(0)\n")
        (self.tmp / "bin-deschis/pgrep").chmod(0o700)
        p = self.porneste_puntea("--leaga", cale=f"{self.tmp / 'bin-deschis'}:/usr/bin:/bin")
        self.assertEqual(1, p.wait(timeout=30))
        self.assertIn("Claude Desktop", p.stderr.read().decode())
        self.assertEqual('{"mcpServers": {}}', config.read_text())
        # Configurația e legătură simbolică (și ruptă): rămâne legătură, ținta neatinsă.
        tinta = self.tmp / "config-real.json"
        tinta.write_text('{"mcpServers": {}}')
        config.unlink()
        config.symlink_to(tinta)
        for _ in range(2):
            p = self.porneste_puntea("--leaga", cale=self.cale_fara_claude)
            self.assertEqual(1, p.wait(timeout=30))
            self.assertTrue(config.is_symlink())
            tinta.unlink(missing_ok=True)
        config.unlink()
        # Schimbată între citire și scriere (salvarea aplicației): nu se suprascrie.
        config.write_text('{"mcpServers": {}}')
        punte = self.modul_punte()
        mkstemp = tempfile.mkstemp

        def mkstemp_cu_salvare(*a, **k):
            config.write_text('{"mcpServers": {}, "salvat": 1}')
            return mkstemp(*a, **k)
        with patch.object(punte, "claude_desktop_deschis", lambda: False), \
                patch.object(punte.tempfile, "mkstemp", mkstemp_cu_salvare):
            self.assertEqual(1, punte.leaga())
        self.assertEqual('{"mcpServers": {}, "salvat": 1}', config.read_text())
        self.assertEqual([config.name, f"{config.name}.inainte-de-punte"],
                         sorted(x.name for x in config.parent.iterdir()))

    def test_118_7_nan_si_infinity(self):
        p = self.porneste_puntea()
        def strict(text):
            return json.loads(text, parse_constant=lambda c: self.fail(f"constantă {c} în ieșire"))
        for date, cod in ((b'{"jsonrpc":"2.0","id":NaN,"method":"ping"}', -32700),
                          (b'{"jsonrpc":"2.0","id":Infinity,"method":"ping"}', -32700),
                          (b'{"jsonrpc":"2.0","id":1e999,"method":"ping"}', -32600),
                          (b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"x":-Infinity}}', -32700)):
            p.stdin.write(date + b"\n")
            p.stdin.flush()
            r = strict(p.stdout.readline())
            self.assertEqual((cod, None), (r["error"]["code"], r["id"]), date)
        self.assertFalse(self.modul_punte().id_valid(float("nan")))
        self.assertFalse(mcp_cognito.id_valid(float("inf")))
        server = self.server_punte()
        cod = (self.punte / "cod").read_text().strip()
        self.assertEqual({"eroare": "Cod lipsă sau greșit."}, self.trimite_brut(
            server, ('{"cod": "%s", "unealta": "jurnal", "argumente": {"n": NaN}}\n' % cod).encode()))

    def test_118_8_params_si_arguments_de_tip_gresit(self):
        p = self.porneste_puntea()
        for params in ([], "", 0, False):
            r = self.cere(p, "ping", params)
            self.assertEqual(-32602, r["error"]["code"], params)
            self.assertIn("params", r["error"]["message"])
        server = self.server_punte()
        cod = (self.punte / "cod").read_text().strip()
        for argumente in ([], "", 0, False):
            r = self.trimite_brut(server, json.dumps({"cod": cod, "unealta": "jurnal", "argumente": argumente})
                                  .encode() + b"\n")
            self.assertTrue(r["rezultat"]["isError"], argumente)
        r = mcp_cognito.Server(mcp_cognito.Cognito(self.dosar, self.panou), None, None).raspuns(
            {"jsonrpc": "2.0", "id": 1, "method": "ping", "params": []})
        self.assertEqual(-32602, r["error"]["code"])

    def test_208_puntea_ofera_actiuni_doar_cu_optiunea_lui_octopus(self):
        punte = self.modul_punte()
        for octopus, restrictie, actiuni in ((False, "0", False), (True, "1", False), (True, "0", True)):
            with self.subTest(octopus=octopus, restrictie=restrictie):
                with patch.dict(os.environ, {"COGNITO_MCP_DOAR_CITIRE": restrictie}):
                    proces = punte.Punte(None, None, octopus=octopus)
                with patch.object(punte, "apel_panou", return_value={"isError": False}) as apel:
                    r = proces.raspuns({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
                    nume = {u["name"] for u in r["result"]["tools"]}
                    r = proces.raspuns({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                                        "params": {"name": "opreste_coada"}})
                    if actiuni:
                        self.assertIn("opreste_coada", nume)
                        self.assertIn("result", r)
                        apel.assert_called_once_with("opreste_coada", {}, ANY)
                    else:
                        self.assertEqual({"stare", "sarcina", "jurnal", "jurnal_scrie"}, nume)
                        self.assertEqual(-32602, r["error"]["code"])
                        apel.assert_not_called()

    def test_118_9_limitele(self):
        punte = self.modul_punte()
        apeluri, client = self.apeluri_socket(punte)
        with client:                                                              # peste 1 MB: nici nu pleacă
            r = punte.apel_panou("jurnal", {"x": "a" * (1024 * 1024 + 10)})
        self.assertIn("Cerere prea mare", r["content"][0]["text"])
        self.assertEqual([], apeluri)
        # UTF-8 stricat în cererea către panou: refuzată, nu „reparată”.
        server = self.server_punte()
        cod = (self.punte / "cod").read_text().strip()
        r = self.trimite_brut(server, b'{"cod": "' + cod.encode() + b'", "unealta": "jurnal", '
                              b'"argumente": {"n": 1}, "x": "\xff"}\n')
        self.assertNotIn("rezultat", r)
        # Apeluri simultane în punte: peste limită, refuz pe loc, restul se termină.
        poarta = threading.Event()
        punte.LIMITA_APELURI = 2

        def apel_lent(nume, argumente, legatura=None):
            poarta.wait(10)
            return {"content": [{"type": "text", "text": "gata"}], "isError": False}
        iesire = IesireLinii()
        mesaje = b"".join(json.dumps({"jsonrpc": "2.0", "id": i, "method": "tools/call",
                                      "params": {"name": "stare", "arguments": {}}}).encode() + b"\n"
                          for i in range(5))
        with patch.object(punte, "apel_panou", apel_lent):
            fir = threading.Thread(target=punte.Punte(io.BytesIO(mesaje), iesire).ruleaza)
            fir.start()
            iesire.asteapta(3)
            poarta.set()
            fir.join(10)
        raspunsuri = {r["id"]: r for r in iesire.mesaje()}
        self.assertEqual(5, len(raspunsuri))
        self.assertEqual(3, sum("error" in r for r in raspunsuri.values()))
        # La fel în serverul MCP din Echipa/.
        poarta.clear()
        iesire = IesireLinii()
        srv = mcp_cognito.Server(mcp_cognito.Cognito(self.dosar, self.panou), io.BytesIO(mesaje), iesire)
        with patch.object(mcp_cognito, "LIMITA_APELURI", 2), \
                patch.object(srv, "apel_unealta", lambda params, context=None: apel_lent(None, None)):
            fir = threading.Thread(target=srv.ruleaza)
            fir.start()
            iesire.asteapta(3)
            poarta.set()
            fir.join(10)
        self.assertEqual(3, sum("error" in r for r in iesire.mesaje()))
        # Conexiuni simultane la panou: peste limită, refuz pe loc.
        poarta.clear()
        server.locuri = threading.BoundedSemaphore(1)
        clienti = []
        with patch.object(server.mcp, "apel_unealta", lambda params, context=None: apel_lent(None, None)):
            for _ in range(2):
                client_, capat = socket.socketpair()
                client_.sendall(json.dumps({"cod": cod, "unealta": "jurnal", "argumente": {}}).encode() + b"\n")
                client_.shutdown(socket.SHUT_WR)
                server.process_request(capat, "")
                clienti.append(client_)
            client_.settimeout(5)
            self.assertIn(b"Prea multe", client_.recv(65536))
            poarta.set()
            clienti[0].settimeout(10)
            self.assertIn(b"rezultat", clienti[0].recv(65536))
        for c in clienti:
            c.close()


class IesireLinii:
    """Ieșire de probă pentru Punte/Server: adună liniile scrise."""

    def __init__(self):
        self.date = b""
        self.cond = threading.Condition()

    def write(self, b):
        with self.cond:
            self.date += b
            self.cond.notify_all()

    def flush(self):
        pass

    def mesaje(self):
        return [json.loads(x) for x in self.date.splitlines() if x.strip()]

    def asteapta(self, n):
        with self.cond:
            assert self.cond.wait_for(lambda: self.date.count(b"\n") >= n, 10), self.date


if __name__ == "__main__":
    unittest.main()
