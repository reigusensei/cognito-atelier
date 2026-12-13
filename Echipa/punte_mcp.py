#!/usr/bin/env python3
"""Puntea MCP Cognito pentru Claude Desktop (sarcina 60), doar cu biblioteca standard (merge și cu Python 3.9).

Claude Desktop pornește serverele MCP fără dreptul aplicației la folderele protejate de macOS (Desktop, Documents),
așa că nu poate rula `Echipa/mcp_cognito.py` din Desktop. Puntea stă în ~/.cognito/ (copia o pune și o ține la zi
panoul dirijorului, la pornire) și nu citește nimic din Desktop: răspunde singură la `initialize` și `tools/list`
(lista uneltelor, din `unelte.json`, scrisă tot de panou) și trimite fiecare apel de unealtă panoului, prin socketul
Unix `mcp.sock` din același folder (drepturi doar pentru utilizator), cu codul din `cod` (0600). Panoul îl execută cu
codul lui `mcp_cognito.py` și întoarce rezultatul. Dacă panoul nu rulează, apelul întoarce un mesaj clar.

    /usr/bin/python3 ~/.cognito/punte_mcp.py --octopus  # legătura privilegiată din Claude Desktop
    /usr/bin/python3 ~/.cognito/punte_mcp.py --leaga  # o dată, cu Claude Desktop închis: `cognito` trece pe punte
"""
import errno
import hashlib
import json
import math
import os
import socket
import stat
import subprocess
import sys
import tempfile
import threading

def dosar_configurat(implicit):
    ales = os.environ.get("COGNITO_PUNTE")
    radacina = os.environ.get("COGNITO_ROOT")
    if ales:
        return os.path.expanduser(ales)
    if radacina:
        # Puntea instalată poate calcula numele fără să deschidă folderul Cognito.
        radacina = os.path.abspath(os.path.expanduser(radacina))
        sufix = hashlib.sha256(os.fsencode(radacina)).hexdigest()[:16]
        return os.path.expanduser(f"~/.cognito-{sufix}")
    return os.path.expanduser(implicit)


DOSAR = dosar_configurat(os.path.dirname(os.path.abspath(__file__)))
SOCKET = os.path.join(DOSAR, "mcp.sock")
COD = os.path.join(DOSAR, "cod")
UNELTE = os.path.join(DOSAR, "unelte.json")
VERSIUNI = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
OPRITA = "Coada e oprită; pornește-o din panou sau din Terminal (`COGNITO_ROOT=$HOME/Desktop/Medicina/Cognito python3 $HOME/Desktop/Medicina/Atelier/Echipa/dirijor.py panou`)."
TIMP_LEGATURA = 10                 # secunde pentru conectare și trimiterea cererii
TIMP_APEL = 1000                   # o acțiune a panoului poate dura până la 900 s
LIMITA_RASPUNS = 8 * 1024 * 1024
CONFIG_DESKTOP = "~/Library/Application Support/Claude/claude_desktop_config.json"
# Sarcina 66: aceleași limite ca în mcp_cognito.py; puntea nu importă nimic din Cognito, deci le are pe ale ei.
LIMITA_MESAJ = 4 * 1024 * 1024
ADANCIME_MAXIMA = 32
# Sarcina 118: cererea către panou are aceeași limită ca ServerPunte (LIMITA_CERERE_PUNTE din mcp_cognito.py),
# iar apelurile de unelte simultane sunt cel mult LIMITA_APELURI; peste ea, refuz pe loc.
LIMITA_CERERE_PANOU = 1024 * 1024
LIMITA_APELURI = 8
REFUZ = "Puntea refuză legătura cu panoul: %s. Pornește din nou panoul (`COGNITO_ROOT=$HOME/Desktop/Medicina/Cognito python3 $HOME/Desktop/Medicina/Atelier/Echipa/dirijor.py panou`)."


def constanta_nefinita(nume):
    """Sarcina 118: NaN și Infinity nu sunt JSON (RFC 8259); json.loads le-ar primi."""
    raise ValueError(f"constantă nepermisă: {nume}")


def json_strict(text):
    return json.loads(text, parse_constant=constanta_nefinita)


def problema_json(valoare):
    """None dacă mesajul decodat se poate trata; altfel motivul (imbricare prea adâncă, surogat Unicode izolat)."""
    stiva = [(valoare, 1)]
    while stiva:
        v, adancime = stiva.pop()
        if adancime > ADANCIME_MAXIMA:
            return "imbricare mai adâncă de %d" % ADANCIME_MAXIMA
        if isinstance(v, dict):
            stiva.extend((x, adancime + 1) for x in v.values())
            stiva.extend((k, adancime) for k in v)
        elif isinstance(v, list):
            stiva.extend((x, adancime + 1) for x in v)
        elif isinstance(v, str):
            try:
                v.encode("utf-8")
            except UnicodeEncodeError:
                return "text cu surogat Unicode izolat"
        elif isinstance(v, float) and not math.isfinite(v):
            return "număr nefinit"                 # sarcina 144: 1e999 ajunge inf
    return None


def id_valid(id_):
    if isinstance(id_, float):
        return math.isfinite(id_)                  # 1e999 ajunge inf chiar fără constante
    return id_ is None or isinstance(id_, str) or (isinstance(id_, int) and not isinstance(id_, bool))


def linii_limitate(intrare, limita=LIMITA_MESAJ):
    """Liniile intrării; o linie mai lungă decât limita se sare întreagă și apare ca None."""
    while True:
        linie = intrare.readline(limita + 1)
        if not linie:
            return
        if len(linie) > limita and not linie.endswith(b"\n"):
            while True:
                rest = intrare.readline(limita + 1)
                if not rest or rest.endswith(b"\n"):
                    break
            yield None
            continue
        yield linie


def citeste_unelte():
    """Ce a scris panoul la instalare; fără fișier, puntea pornește tot, cu lista goală."""
    try:
        with open(UNELTE, encoding="utf-8") as f:
            date = json_strict(f.read())
    except (OSError, ValueError):
        date = {}
    return date if isinstance(date, dict) else {}


def text_eroare(text):
    return {"content": [{"type": "text", "text": text}], "isError": True}


def socket_nou():
    return socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)


def problema_dosar():
    """Sarcina 118: dosarul punții e al tău, nu e legătură simbolică și nu-l pot citi alții (0700)."""
    try:
        st = os.lstat(DOSAR)
    except OSError as e:
        return f"{DOSAR}: {e.strerror or e}"
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
        return f"{DOSAR} nu e un folder doar al tău (0700)"
    return None


def problema_socket():
    """None dacă mcp.sock e un socket al tău (nu legătură simbolică); "" dacă lipsește (panoul e oprit)."""
    try:
        st = os.lstat(SOCKET)
    except FileNotFoundError:
        return ""
    except OSError as e:
        return f"{SOCKET}: {e.strerror or e}"
    if not stat.S_ISSOCK(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
        return f"{SOCKET} nu e un socket doar al tău (0600)"
    return None


def citeste_cod():
    """(cod, None) sau (None, motiv). Fișierul `cod` se deschide fără a urma legături simbolice și trebuie să fie
    un fișier obișnuit al tău, pe care alții nu-l pot citi; lipsa lui înseamnă panou oprit (motiv "")."""
    try:
        fd = os.open(COD, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None, ""
    except OSError as e:
        return None, f"{COD}: {e.strerror or e}"
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
            return None, f"{COD} nu e un fișier doar al tău (0600)"
        try:
            cod = os.read(fd, 4096).decode("utf-8").strip()
        except (OSError, ValueError):
            return None, f"{COD} nu se poate citi"
    finally:
        os.close(fd)
    return (cod, None) if cod else (None, "")


def apel_panou(nume, argumente, legatura=None):
    """Rezultatul `tools/call` pentru o unealtă, de la panou; orice eșec al legăturii devine un rezultat cu isError.
    `legatura` (sarcina 318): {sesiune, octopus, client}, pentru lacătul lui Octopus și identitatea din jurnal."""
    try:
        cerere = (json.dumps({"cod": "", "unealta": nume, "argumente": argumente}, ensure_ascii=False,
                             allow_nan=False) + "\n").encode("utf-8")
    except (ValueError, TypeError):
        return text_eroare("Argumentele nu se pot trimite panoului.")
    if len(cerere) + 64 > LIMITA_CERERE_PANOU:
        return text_eroare(f"Cerere prea mare (peste {LIMITA_CERERE_PANOU} octeți).")
    motiv = problema_dosar()
    cod, motiv = (None, motiv) if motiv else citeste_cod()
    if motiv is None:
        motiv = problema_socket()
    if motiv:
        return text_eroare(REFUZ % motiv)
    if motiv == "":
        return text_eroare(OPRITA)
    cerere = dict(legatura or {})
    cerere.update(cod=cod, unealta=nume, argumente=argumente)
    cerere = (json.dumps(cerere, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    s = socket_nou()
    try:
        s.settimeout(TIMP_LEGATURA)
        try:
            s.connect(SOCKET)
        except OSError as e:
            if e.errno in (errno.ENOENT, errno.ECONNREFUSED):
                return text_eroare(OPRITA)
            return text_eroare(f"{OPRITA} Puntea nu ajunge la panou: {e.strerror or e}.")
        try:
            s.sendall(cerere)
            s.shutdown(socket.SHUT_WR)
            s.settimeout(TIMP_APEL)
            bucati, marime = [], 0
            while True:
                bucata = s.recv(65536)
                if not bucata:
                    break
                marime += len(bucata)
                if marime > LIMITA_RASPUNS:
                    return text_eroare("Răspunsul panoului e prea mare.")
                bucati.append(bucata)
        except socket.timeout:
            return text_eroare(f"Panoul n-a răspuns în {TIMP_APEL // 60} minute; acțiunea poate rula încă. "
                               "Verifică cu unealta stare.")
        except OSError as e:
            return text_eroare(f"Legătura cu panoul s-a rupt: {e.strerror or e}. Verifică cu unealta stare.")
    finally:
        s.close()
    try:
        raspuns = json_strict(b"".join(bucati).decode("utf-8"))
    except ValueError:
        raspuns = None
    if isinstance(raspuns, dict) and isinstance(raspuns.get("rezultat"), dict):
        return raspuns["rezultat"]
    if isinstance(raspuns, dict) and isinstance(raspuns.get("eroare"), str):
        return text_eroare(f"Panoul a refuzat cererea: {raspuns['eroare']}")
    return text_eroare("Panoul a întors un răspuns nevalid (poate se repornește); încearcă din nou.")


# Puntea instalată cu Claude Desktop funcționează și separat de celelalte module.
UNELTE_CITIRE_NUME = ("stare", "sarcina", "jurnal")
# Sarcina 318: și legăturile doar pentru citire scriu mesaje în jurnal (sub lacăt, fără să schimbe coada).
UNELTE_FARA_OCTOPUS = UNELTE_CITIRE_NUME + ("jurnal_scrie",)
VAR_MCP_DOAR_CITIRE = "COGNITO_MCP_DOAR_CITIRE"


class Punte:
    def __init__(self, intrare, iesire, *, octopus=False):
        self.intrare = intrare
        self.iesire = iesire
        self.scriere = threading.Lock()
        restrictie = os.environ.get(VAR_MCP_DOAR_CITIRE, "").strip().lower()
        self.doar_citire = not octopus or restrictie in ("1", "da", "true", "yes")
        # Sarcina 318: fiecare proces al punții e o sesiune; panoul ține lacătul lui Octopus pe ea.
        self.sesiune = hashlib.sha256(os.urandom(16)).hexdigest()[:32]
        self.client = None

    def trimite(self, mesaj):
        try:
            date = (json.dumps(mesaj, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
                    + "\n").encode("utf-8")
        except UnicodeEncodeError:
            date = (json.dumps(mesaj, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
                    + "\n").encode("ascii")
        with self.scriere:
            self.iesire.write(date)
            self.iesire.flush()

    @staticmethod
    def eroare(id_, cod, mesaj):
        return {"jsonrpc": "2.0", "id": id_, "error": {"code": cod, "message": mesaj}}

    def raspuns(self, mesaj):
        """Același protocol ca Server.raspuns din mcp_cognito.py; doar tools/call pleacă la panou."""
        if not isinstance(mesaj, dict) or mesaj.get("jsonrpc") != "2.0" or not isinstance(mesaj.get("method"), str):
            if isinstance(mesaj, dict) and "method" not in mesaj and ("result" in mesaj or "error" in mesaj):
                return None
            id_ = mesaj.get("id") if isinstance(mesaj, dict) else None
            return self.eroare(id_ if id_valid(id_) else None, -32600, "Cerere nevalidă.")
        if "id" not in mesaj:
            return None
        id_, metoda, params = mesaj["id"], mesaj["method"], mesaj.get("params")
        params = {} if params is None else params      # sarcina 118: [], "", 0, false sunt tipuri greșite
        if not id_valid(id_):
            return self.eroare(None, -32600, "id trebuie să fie șir, număr sau null.")
        if not isinstance(params, dict):
            return self.eroare(id_, -32602, "params trebuie să fie un obiect.")
        info = citeste_unelte()
        unelte = info.get("tools") or []
        if self.doar_citire:
            unelte = [u for u in unelte if isinstance(u, dict) and u.get("name") in UNELTE_FARA_OCTOPUS]
        if metoda == "initialize":
            client = params.get("clientInfo")
            if isinstance(client, dict) and isinstance(client.get("name"), str):
                self.client = client["name"][:100]
            versiuni = info.get("versiuni") or list(VERSIUNI)
            cerut = params.get("protocolVersion")
            rezultat = {"protocolVersion": cerut if cerut in versiuni else versiuni[0],
                        "capabilities": {"tools": {"listChanged": False}},
                        "serverInfo": info.get("serverInfo") or {"name": "cognito", "title": "MCP Cognito",
                                                                 "version": "1.0"}}
            if self.doar_citire:
                rezultat["instructions"] = ("Coada Cognito, doar citire: stare, sarcina, jurnal; mesajele în jurnal "
                                            "doar cu jurnal_scrie.")
            elif info.get("instructions"):
                rezultat["instructions"] = info["instructions"]
        elif metoda == "ping":
            rezultat = {}
        elif metoda == "tools/list":
            rezultat = {"tools": unelte}
        elif metoda == "tools/call":
            nume = params.get("name")
            if self.doar_citire and nume not in UNELTE_FARA_OCTOPUS:
                return self.eroare(id_, -32602, "Legătura Cognito e doar pentru citire.")
            cunoscute = {u.get("name") for u in unelte if isinstance(u, dict)}
            if not isinstance(nume, str) or (cunoscute and nume not in cunoscute):
                return self.eroare(id_, -32602, f"Unealtă necunoscută: {str(nume)[:100]!r}.")
            argumente = params.get("arguments")
            rezultat = apel_panou(nume, {} if argumente is None else argumente,
                                  {"sesiune": self.sesiune, "octopus": not self.doar_citire, "client": self.client})
        else:
            return self.eroare(id_, -32601, f"Metodă necunoscută: {metoda}.")
        return {"jsonrpc": "2.0", "id": id_, "result": rezultat}

    def raspuns_sigur(self, mesaj):
        try:
            return self.raspuns(mesaj)
        except Exception as e:
            id_ = mesaj.get("id") if isinstance(mesaj, dict) else None
            return self.eroare(id_ if id_valid(id_) and problema_json(id_) is None else None, -32603,
                               "Eroare internă: %s." % type(e).__name__)

    def trateaza(self, mesaj):
        if isinstance(mesaj, list):
            raspunsuri = [r for r in map(self.raspuns_sigur, mesaj) if r is not None] if mesaj else \
                [self.eroare(None, -32600, "Lot gol.")]
            if raspunsuri:
                self.trimite(raspunsuri)
            return
        r = self.raspuns_sigur(mesaj)
        if r is not None:
            self.trimite(r)

    def apel_in_fir(self, mesaj):
        try:
            self.trateaza(mesaj)
        finally:
            self.locuri.release()

    def ruleaza(self):
        fire = []
        self.locuri = threading.BoundedSemaphore(LIMITA_APELURI)
        for linie in linii_limitate(self.intrare):
            if linie is None:
                self.trimite(self.eroare(None, -32600, "Mesaj prea mare (peste %d octeți)." % LIMITA_MESAJ))
                continue
            if not linie.strip():
                continue
            try:
                mesaj = json_strict(linie)
            except (ValueError, RecursionError):
                self.trimite(self.eroare(None, -32700, "JSON nevalid."))
                continue
            motiv = problema_json(mesaj)
            if motiv:
                self.trimite(self.eroare(None, -32600, "Cerere nevalidă: %s." % motiv))
                continue
            if isinstance(mesaj, dict) and mesaj.get("method") == "tools/call":
                if not self.locuri.acquire(blocking=False):
                    id_ = mesaj.get("id")
                    if "id" in mesaj:
                        self.trimite(self.eroare(id_ if id_valid(id_) else None, -32000,
                                                 "Prea multe apeluri deodată (%d); încearcă după ce se termină unul."
                                                 % LIMITA_APELURI))
                    continue
                fir = threading.Thread(target=self.apel_in_fir, args=(mesaj,))
                fir.start()
                fire.append(fir)
                fire = [f for f in fire if f.is_alive()]
            else:
                self.trateaza(mesaj)
        for fir in fire:
            fir.join()


def claude_desktop_deschis():
    """True dacă rulează Claude Desktop (procesul „Claude”); dacă nu se poate afla, False."""
    try:
        return subprocess.run(["pgrep", "-x", "Claude"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              timeout=10).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def problema_legare(cale):
    """Sarcina 118: motivul pentru care `--leaga` nu are voie să scrie, sau None."""
    acasa = os.path.realpath(os.path.expanduser("~"))
    dosar = os.path.realpath(DOSAR)
    if not os.path.isfile(UNELTE) or any(dosar == os.path.join(acasa, d) or dosar.startswith(os.path.join(acasa, d)
                                                                                              + os.sep)
                                         for d in ("Desktop", "Documents", "Downloads")):
        return (f"{DOSAR} nu e copia instalată a punții (Claude Desktop n-o poate rula de acolo). "
                "Rulează: /usr/bin/python3 ~/.cognito/punte_mcp.py --leaga")
    if os.path.islink(cale):
        return f"{cale} e o legătură simbolică; nu o înlocuiesc. Schimbă intrarea `cognito` de mână."
    if claude_desktop_deschis():
        return ("Claude Desktop e deschis și și-ar putea rescrie configurația peste a mea. "
                "Închide-l de tot (⌘Q) și rulează din nou.")
    return None


def copie_de_siguranta(cale, continut):
    """Copia de dinainte, 0600, creată o singură dată (a doua rulare n-o suprascrie) și fără a urma legături.
    Întoarce textul pentru mesaj."""
    copie = cale + ".inainte-de-punte"
    try:
        fd = os.open(copie, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    except FileExistsError:
        return f" Copia de dinainte rămâne cea veche: {copie}."
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(continut)
            f.flush()
            os.fsync(f.fileno())
    except BaseException:
        os.unlink(copie)
        raise
    return f" Copia de dinainte: {copie}."


def leaga():
    """Intrarea `cognito` din claude_desktop_config.json trece pe punte; restul fișierului rămâne cum e.
    Copia de dinainte: claude_desktop_config.json.inainte-de-punte (0600, păstrată de la prima rulare)."""
    cale = os.path.expanduser(CONFIG_DESKTOP)
    motiv = problema_legare(cale)
    if motiv:
        print(motiv + " Nu schimb nimic.", file=sys.stderr)
        return 1
    date, vechi = {}, None
    if os.path.exists(cale):
        with open(cale, "rb") as f:
            vechi = f.read()
        try:
            date = json_strict(vechi.decode("utf-8")) if vechi.strip() else {}
        except ValueError as e:
            print(f"{cale} nu e JSON valid ({e}); nu schimb nimic.", file=sys.stderr)
            return 1
    if not isinstance(date, dict) or not isinstance(date.setdefault("mcpServers", {}), dict):
        print(f"{cale} nu are forma așteptată (mcpServers trebuie să fie un obiect); nu schimb nimic.", file=sys.stderr)
        return 1
    python = "/usr/bin/python3" if os.path.exists("/usr/bin/python3") else sys.executable
    date["mcpServers"]["cognito"] = {"command": python, "args": [os.path.join(DOSAR, "punte_mcp.py"), "--octopus"]}
    os.makedirs(os.path.dirname(cale), exist_ok=True)
    mod, mesaj_copie = 0o600, ""
    if vechi is not None:
        mod = os.stat(cale).st_mode & 0o777
        mesaj_copie = copie_de_siguranta(cale, vechi)
    fd, temporar = tempfile.mkstemp(prefix=".claude_desktop_config.", dir=os.path.dirname(cale))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(date, f, ensure_ascii=False, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.chmod(temporar, mod)
        # Sarcina 118: dacă fișierul s-a schimbat între timp (o salvare a aplicației), nu-l suprascriu.
        try:
            with open(cale, "rb") as f:
                acum = f.read()
        except FileNotFoundError:
            acum = None
        if acum != vechi or os.path.islink(cale):
            os.unlink(temporar)
            print(f"{cale} s-a schimbat cât lucram; nu schimb nimic. Închide Claude Desktop și rulează din nou.",
                  file=sys.stderr)
            return 1
        os.replace(temporar, cale)
    except BaseException:
        if os.path.exists(temporar):
            os.unlink(temporar)
        raise
    print(f"Gata: „cognito” din Claude Desktop pornește acum puntea ({os.path.join(DOSAR, 'punte_mcp.py')})."
          + mesaj_copie + " Deschide Claude Desktop.")
    return 0


def main():
    if sys.argv[1:] == ["--leaga"]:
        return leaga()
    optiuni = sys.argv[1:]
    if optiuni not in ([], ["--octopus"]):
        print(__doc__, file=sys.stderr)
        return 2
    Punte(sys.stdin.buffer, sys.stdout.buffer, octopus=bool(optiuni)).ruleaza()
    return 0


if __name__ == "__main__":
    sys.exit(main())
