"""Sarcina 184: o lucrare nu se oprește pentru ce au scris alții cât a rulat (Octopus, altă lucrare, rapoartele din
jurnal) și se oprește în continuare pentru ce a scris ea fără drept (în afara lui „Schimbă:”, în Sistem/, Harta/,
în atelier). Totul pe depozite de probă în /tmp, cu un Codex simulat."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from threading import Event
import unittest
from unittest.mock import patch

import dirijor

os.environ.update({"COGNITO_FARA_ANUNT": "1", "COGNITO_FARA_PANOU": "1", "COGNITO_CODEXBAR": ""})

# Codexul simulat: notează unde și cum a fost pornit, rulează „lucrul” probei în dosarul lui, apoi răspunde ca CLI-ul.
AGENT = r"""
import json, os, sys
from pathlib import Path
with open(os.environ["PROBA_APELURI"], "a") as f:
    f.write(json.dumps({"cwd": os.getcwd(), "argv": sys.argv[1:]}) + "\n")
exec(Path(os.environ["PROBA_LUCRU"]).read_text())
print(json.dumps({"type": "thread.started", "thread_id": "sesiune-codex"}))
print(json.dumps({"type": "item.completed", "item": {"type": "agent_message",
                  "text": "Gata.\nPENTRU ANDREI: probă.\nREZULTAT: " + os.environ.get("PROBA_REZULTAT", "făcut")}}))
print(json.dumps({"type": "turn.completed", "usage": {"input_tokens": 1, "output_tokens": 1}}))
"""

RAPORT = """
from datetime import datetime
_j = Path("Echipa/Jurnal.md")
_j.write_text(_j.read_text() + f"\\n## {datetime.now():%Y-%m-%d %H:%M} — Codex → Claude (Octopus): sarcina {NR}\\nraport {NR}\\n")
"""


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


def depozit(repo, fisiere, ignorate):
    repo.mkdir(parents=True, exist_ok=True)
    (repo / ".gitignore").write_text(ignorate)
    for rel, text in fisiere.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text)
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.name", "Probă")
    git(repo, "config", "user.email", "proba@cognito.invalid")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "început")


class Baza(unittest.TestCase):
    ATELIER = False

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="cognito-184-", dir="/tmp")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.cognito = self.tmp / "Cognito"
        fisiere = {"Protocoale/Nucleu.md": "nucleu\n", "Harta/Harta.md": "harta\n", "Texte/vechi.md": "vechi\n",
                   "Lucru/explicatii/c1.md": "explicație\n"}
        if not self.ATELIER:
            fisiere.update({"Echipa/Jurnal.md": "# Jurnal\n", "Echipa/De_facut.md": "plan\n",
                            "Echipa/Coada/_comun.md": "Reguli de probă.\n", "Echipa/dirijor.py": "# cod\n"})
        depozit(self.cognito, fisiere, "Lucru/*\n!Lucru/explicatii/\nEchipa/Coada/stare/\nEchipa/Consum.tsv\n"
                                       "Echipa/Stare.md\n*.lock\n__pycache__/\n")
        (self.cognito / "Lucru/clona").mkdir()
        (self.cognito / "Lucru/clona/vechi.txt").write_text("al clonei\n")
        self.atelier = None
        if self.ATELIER:
            self.atelier = self.tmp / "Atelier"
            depozit(self.atelier, {"Echipa/Jurnal.md": "# Jurnalul atelierului\n", "Echipa/De_facut.md": "plan\n",
                                   "Echipa/Coada/_comun.md": "Reguli de probă.\n", "Echipa/dirijor.py": "# cod\n",
                                   dirijor.MARCAJ_ATELIER: "Atelierul de probă.\n"},
                    "Echipa/Coada/stare/\nEchipa/Consum.tsv\nEchipa/Stare.md\n*.lock\n__pycache__/\n")
            for p in (patch.object(dirijor, "COGNITO_CONFIGURAT", str(self.cognito)),
                      patch.object(dirijor, "COGNITO", self.cognito),
                      patch.object(dirijor, "SCRIPT", self.atelier / "Echipa/dirijor.py")):
                p.start()
                self.addCleanup(p.stop)
        self.d = dirijor.Dirijor(self.cognito)
        self.d.stari.mkdir(parents=True, exist_ok=True)
        binare = self.tmp / "bin"
        binare.mkdir()
        (binare / "codex").write_text(f"#!{sys.executable}\n" + AGENT)
        (binare / "codex").chmod(0o700)
        self.apeluri = self.tmp / "apeluri.jsonl"
        self.lucru = self.tmp / "lucru.py"
        env = patch.dict(os.environ, {"PATH": f"{binare}:{os.environ['PATH']}", "PROBA_APELURI": str(self.apeluri),
                                      "PROBA_LUCRU": str(self.lucru)})
        env.start()
        self.addCleanup(env.stop)

    def sarcina(self, nr, lucru, schimba="", extra=""):
        (self.d.coada / f"{nr}-proba.md").write_text(
            f"Lucrător: codex\nEfort: high\nDosar: {self.cognito}\n"
            + (f"Schimbă: {schimba}\n" if schimba else "") + extra + f"\n# Probă {nr}\n")
        self.lucru.write_text(f"NR = {nr!r}\nCOGNITO = Path({str(self.cognito)!r})\n"
                              + (f"ATELIER = Path({str(self.atelier)!r})\n" if self.atelier else "") + lucru)

    def ultimul_apel(self):
        return json.loads(self.apeluri.read_text().splitlines()[-1])

    def stare(self, nr):
        return self.d.citeste_stare(nr)

    def fisiere_commit(self, repo, ref="HEAD"):
        return git(repo, "show", "--name-only", "--format=", ref).split()


class ProbeOpririFalse(Baza):
    @patch.object(dirijor, "RAPOARTE_SEPARATE", False)   # drumul vechi (raportul în jurnal), sarcina 318
    def test_commit_strain_aparut_in_timpul_lucrarii_nu_o_opreste(self):
        # Cazurile 158 și 165: cât lucra Codex, altă lucrare și-a adus commitul pe `main` (fast-forward). Lucrarea
        # se publică și comite doar ce e al ei, peste commitul străin.
        self.sarcina("1", RAPORT + """
Path("Texte/nou.md").write_text("al lucrării\\n")
# altă lucrare, în dosarul comun: schimbă și comite (ca un fast-forward)
(COGNITO / "Texte/vechi.md").write_text("al altei lucrări\\n")
(COGNITO / "Echipa/strain.py").write_text("strain\\n")
subprocess = __import__("subprocess")
subprocess.run(["git", "-C", str(COGNITO), "add", "-A", "Texte/vechi.md", "Echipa/strain.py"], check=True)
subprocess.run(["git", "-C", str(COGNITO), "commit", "-qm", "Altă lucrare (sarcina 2)"], check=True)
""", schimba="Texte/nou.md")
        strain_inainte = git(self.cognito, "rev-parse", "HEAD")
        self.assertEqual(self.d.ruleaza("1"), 0, self.stare("1").get("motiv"))
        self.assertEqual(self.stare("1")["faza"], "publicat")
        self.assertEqual(git(self.cognito, "log", "-3", "--format=%s").splitlines(),
                         ["Jurnal: raportul lucrării 1 (Probă 1)", "Probă 1 (sarcina 1)", "Altă lucrare (sarcina 2)"])
        self.assertNotEqual(git(self.cognito, "rev-parse", "HEAD~2"), strain_inainte)
        self.assertEqual(self.fisiere_commit(self.cognito, "HEAD~1"), ["Texte/nou.md"])
        self.assertEqual((self.cognito / "Texte/vechi.md").read_text(), "al altei lucrări\n")
        self.assertEqual(git(self.cognito, "status", "--porcelain", "--untracked-files=no"), "")

    @patch.object(dirijor, "RAPOARTE_SEPARATE", False)   # drumul vechi (raportul în jurnal), sarcina 318
    def test_octopus_scrie_planul_protocoalele_si_sarcinile_in_timpul_lucrarii(self):
        # Cazurile 173–180: cât lucra Codex, Octopus a schimbat De_facut.md, un protocol și fișiere din coadă (și
        # le-a lăsat necomise). Lucrarea se publică, iar fișierele lui Octopus rămân ale lui, necomise.
        (self.cognito / "Echipa/De_facut.md").write_text("plan, deja schimbat înainte\n")
        self.sarcina("1", RAPORT + """
(COGNITO / "Echipa/De_facut.md").write_text("plan, schimbat de Octopus în timpul lucrării\\n")
(COGNITO / "Protocoale/Nucleu.md").write_text("nucleu nou\\n")
(COGNITO / "Echipa/Coada/7-alta.md").write_text("Lucrător: codex\\n\\n# Altă sarcină\\n")
""")
        self.assertEqual(self.d.ruleaza("1"), 0, self.stare("1").get("motiv"))
        self.assertEqual(self.stare("1")["faza"], "publicat")
        self.assertEqual(self.fisiere_commit(self.cognito), ["Echipa/Jurnal.md"])     # doar raportul ei
        stare_git = git(self.cognito, "status", "--porcelain").splitlines()
        for rand in (" M Echipa/De_facut.md", " M Protocoale/Nucleu.md", "?? Echipa/Coada/7-alta.md"):
            self.assertIn(rand, stare_git)
        self.assertEqual((self.cognito / "Echipa/De_facut.md").read_text(),
                         "plan, schimbat de Octopus în timpul lucrării\n")

    @patch.object(dirijor, "RAPOARTE_SEPARATE", False)   # drumul vechi (raportul în jurnal), sarcina 318
    def test_toate_trei_deodata_si_lucrul_din_lucru_ramane(self):
        # Cele trei cazuri reale în aceeași lucrare: rapoarte necomise în jurnal, Octopus în plan și un commit
        # străin. Plus Lucru/: clona reală e legată în copie, iar un dosar nou din copie trece în Lucru/ real.
        (self.cognito / "Echipa/Jurnal.md").write_text(
            "# Jurnal\n\n## 2026-12-12 18:00 — Codex → Claude (Octopus): sarcina 9\nraport 9\n")
        self.sarcina("1", RAPORT + """
(COGNITO / "Echipa/De_facut.md").write_text("plan nou\\n")
(COGNITO / "Texte/strain.md").write_text("strain\\n")
__import__("subprocess").run(["git", "-C", str(COGNITO), "add", "Texte/strain.md"], check=True)
__import__("subprocess").run(["git", "-C", str(COGNITO), "commit", "-qm", "Commit străin"], check=True)
Path("Lucru/clona/nou.txt").write_text("în clona reală\\n")
Path("Lucru/proba-1").mkdir()
Path("Lucru/proba-1/log.txt").write_text("proba\\n")
Path("Lucru/explicatii/c2.md").write_text("explicație nouă\\n")
""", schimba="Lucru/explicatii/")
        self.assertEqual(self.d.ruleaza("1"), 0, self.stare("1").get("motiv"))
        apel = self.ultimul_apel()
        copie = self.d.marcaj("1").parent / "copie"
        self.assertEqual(Path(apel["cwd"]).resolve(), copie.resolve())
        argv = apel["argv"]
        self.assertEqual(Path(argv[argv.index("-C") + 1]).resolve(), copie.resolve())
        adaugate = [argv[i + 1] for i, x in enumerate(argv) if x == "--add-dir"]
        self.assertEqual(adaugate, [str((self.cognito / "Lucru/clona").resolve())])
        self.assertIn("lucrezi în copia ta de Git", argv[-1])
        self.assertEqual((self.cognito / "Lucru/clona/nou.txt").read_text(), "în clona reală\n")
        self.assertEqual((self.cognito / "Lucru/proba-1/log.txt").read_text(), "proba\n")
        self.assertEqual(self.fisiere_commit(self.cognito, "HEAD~1"), ["Lucru/explicatii/c2.md"])
        self.assertEqual(self.fisiere_commit(self.cognito), ["Echipa/Jurnal.md"])
        comis = git(self.cognito, "show", "HEAD:Echipa/Jurnal.md")
        self.assertIn("sarcina 1\nraport 1\n", comis)
        self.assertNotIn("raport 9", comis)
        self.assertFalse(copie.exists())
        self.assertNotIn("copie", git(self.cognito, "worktree", "list"))

    # --- Paza: ce scrie lucrarea fără drept o oprește în continuare --------------------------------------------
    @patch.object(dirijor, "RAPOARTE_SEPARATE", False)   # drumul vechi (raportul în jurnal), sarcina 318
    def test_scrierile_nepermise_ale_lucrarii_o_opresc(self):
        cazuri = {
            "fișier în afara lui Schimbă": ('Path("Protocoale/Nucleu.md").write_text("schimbat de lucrare\\n")\n',
                                            "Protocoale/Nucleu.md"),
            "Harta/": ('Path("Harta/Harta.md").write_text("scrisă de lucrare\\n")\n', "Harta/Harta.md"),
            "Sistem/": ('Path("Sistem").mkdir(exist_ok=True)\nPath("Sistem/nou.py").write_text("x\\n")\n',
                        "Sistem/nou.py"),
            "Echipa/ (cod)": ('Path("Echipa/dirijor.py").write_text("# stricat\\n")\n', "Echipa/dirijor.py"),
            "fișier șters": ('Path("Texte/vechi.md").unlink()\n', "Texte/vechi.md"),
        }
        for i, (nume, (lucru, fisier)) in enumerate(cazuri.items(), start=1):
            with self.subTest(nume):
                nr = str(i)
                self.sarcina(nr, RAPORT + lucru, schimba="Texte/nou.md")
                head = git(self.cognito, "rev-parse", "HEAD")
                self.assertEqual(self.d.ruleaza(nr), 1)
                st = self.stare(nr)
                self.assertEqual(st["faza"], "neconfirmat")
                self.assertIn(fisier, st["commit"]["esuat"]["fisiere"])
                self.assertIn("nu le avea în „Schimbă:”", st["motiv"])
                self.assertEqual(git(self.cognito, "rev-parse", "HEAD"), head)            # nimic comis
                self.assertEqual(git(self.cognito, "status", "--porcelain", "--", "Protocoale", "Harta", "Sistem",
                                     "Texte", "Echipa/dirijor.py"), "")                   # nimic adus
                self.assertTrue((self.d.marcaj(nr).parent / "copie" / fisier).exists() or fisier == "Texte/vechi.md")
                self.assertIn(f"sarcina {nr}\nraport {nr}\n", (self.cognito / "Echipa/Jurnal.md").read_text())

    def test_baza_scrisa_in_copie_o_opreste(self):
        sistem = self.cognito / "Sistem"
        sistem.mkdir()
        import sqlite3
        with sqlite3.connect(sistem / "cognito.db") as con:
            con.execute("CREATE TABLE t (x)")
        (self.cognito / ".gitignore").write_text((self.cognito / ".gitignore").read_text() + "*.db\n*.db-wal\n*.db-shm\n")
        (sistem / "idei.jsonl").write_text("{}\n")
        git(self.cognito, "add", "-A")
        git(self.cognito, "commit", "-qm", "Sistem")
        self.sarcina("1", RAPORT + """
import sqlite3
with sqlite3.connect("Sistem/cognito.db") as con:
    con.execute("INSERT INTO t VALUES (1)")
""")
        with patch.object(dirijor, "tyto_deschis", return_value=False), \
             patch.object(self.d, "pazeste_datele", return_value=True):
            self.assertEqual(self.d.ruleaza("1"), 1)
        st = self.stare("1")
        self.assertTrue(any(f.startswith("Sistem/cognito.db") for f in st["commit"]["esuat"]["fisiere"]), st["motiv"])
        with sqlite3.connect(sistem / "cognito.db") as con:
            self.assertEqual(con.execute("SELECT count(*) FROM t").fetchone(), (0,))

    @patch.object(dirijor, "RAPOARTE_SEPARATE", False)   # drumul vechi (raportul în jurnal), sarcina 318
    def test_raportul_lucrarii_oprite_ajunge_in_jurnal_o_singura_data(self):
        # Lucrarea care se oprește singură („nefăcut”) își lasă raportul în jurnal, ca Octopus să-l citească; un
        # raport fără titlu de intrare primește unul. La reluare și publicare nu se dublează.
        self.sarcina("1", 'Path("Echipa/Jurnal.md").write_text(Path("Echipa/Jurnal.md").read_text() + "\\nam lucrat\\n")\n')
        with patch.dict(os.environ, {"PROBA_REZULTAT": "nefăcut — probă"}):
            self.assertEqual(self.d.ruleaza("1"), 1)
        jurnal = (self.cognito / "Echipa/Jurnal.md").read_text()
        self.assertIn("sarcina 1 (titlul l-a pus dirijorul)\n\nam lucrat\n", jurnal)
        st = self.stare("1")
        with patch.object(self.d, "adauga"):
            self.d.reia("1", forteaza=True)
        self.lucru.write_text("pass\n")
        self.assertEqual(self.d.ruleaza("1"), 0, self.stare("1").get("motiv"))
        jurnal = (self.cognito / "Echipa/Jurnal.md").read_text()
        self.assertEqual(jurnal.count("am lucrat"), 1)
        self.assertIn("am lucrat", git(self.cognito, "show", "HEAD:Echipa/Jurnal.md"))
        self.assertEqual(st["faza"], "neconfirmat")

    def test_fisier_de_adus_schimbat_si_de_altcineva_nu_se_suprascrie(self):
        self.sarcina("1", RAPORT + """
Path("Texte/vechi.md").write_text("al lucrării\\n")
(COGNITO / "Texte/vechi.md").write_text("al lui Octopus\\n")
""", schimba="Texte/vechi.md")
        self.assertEqual(self.d.ruleaza("1"), 1)
        st = self.stare("1")
        self.assertEqual(st["commit"]["esuat"]["fisiere"], ["Texte/vechi.md"])
        self.assertIn("schimbate între timp și în dosarul comun", st["motiv"])
        self.assertEqual((self.cognito / "Texte/vechi.md").read_text(), "al lui Octopus\n")

    def test_text_liber_fara_git_nu_porneste(self):
        extern = self.tmp / "Fără Git"
        (extern / "Harta").mkdir(parents=True)
        for nr, extra in (("1", ""), ("2", "Doar citire: da\n")):
            with self.subTest(nr=nr):
                self.sarcina(nr, 'Path("Harta/nepermis.txt").write_text("scris")', extra=extra)
                task = self.d.coada / f"{nr}-proba.md"
                task.write_text(task.read_text().replace(str(self.cognito), str(extern)))
                self.assertEqual(self.d.ruleaza(nr), 1)
                self.assertIn("cere un dosar într-un depozit Git", self.stare(nr)["motiv"])
        self.assertFalse(self.apeluri.exists())
        self.assertEqual(list((extern / "Harta").iterdir()), [])

    def test_publicari_simultane_in_acelasi_git(self):
        for comun in (False, True):
            with self.subTest(aceeasi_cale=comun):
                publica = {}
                fisiere = {}
                for nr in ("1", "2"):
                    rel = f"Texte/publica-{int(comun)}-{1 if comun else nr}.md"
                    fisiere[nr] = rel
                    self.sarcina(nr, "", schimba=rel)
                    sarcina = self.d.sarcina(nr)
                    stare = {"rezultat": "REZULTAT: făcut", "incercari": []}
                    self.d.marcaj(nr).parent.mkdir(parents=True, exist_ok=True)
                    copie = self.d.pregateste_copia_lucrarii(sarcina, stare)
                    (copie / rel).write_text(f"conținut {nr}\n")
                    jurnal = copie / "Echipa/Jurnal.md"
                    with jurnal.open("a") as f:
                        f.write(f"\n## 2026-12-12 22:00 — Codex → Claude: sarcina {nr}\n"
                                f"raportul {nr}, cazul {comun}\n")
                    publica[nr] = (sarcina, stare)

                oprita, a_intrat, continua = Event(), Event(), Event()
                git_real = dirijor.git_depozit
                lacat_real = dirijor.lacat_publicare_git

                def git_controlat(top, *args, **kw):
                    if args[0] == "commit" and "Probă 1 (sarcina 1)" in args:
                        oprita.set()
                        self.assertTrue(continua.wait(10))
                    return git_real(top, *args, **kw)

                @contextmanager
                def lacat_controlat(top):
                    if oprita.is_set():
                        a_intrat.set()
                    with lacat_real(top):
                        yield

                cu_git = patch.object(dirijor, "git_depozit", git_controlat)
                cu_lacat = patch.object(dirijor, "lacat_publicare_git", lacat_controlat)
                with cu_git, cu_lacat, ThreadPoolExecutor(max_workers=2) as lucratori:
                    unu = lucratori.submit(self.d.publica, *publica["1"])
                    self.assertTrue(oprita.wait(10))
                    doi = lucratori.submit(self.d.publica, *publica["2"])
                    try:
                        self.assertTrue(a_intrat.wait(10))
                        self.assertFalse(doi.done())
                    finally:
                        continua.set()
                    self.assertEqual(unu.result(timeout=15), 0)
                    self.assertEqual(doi.result(timeout=15), int(comun))
                self.assertEqual((self.cognito / fisiere["1"]).read_text(), "conținut 1\n")
                if comun:
                    self.assertIn("schimbate între timp", publica["2"][1]["motiv"])
                else:
                    self.assertEqual((self.cognito / fisiere["2"]).read_text(), "conținut 2\n")
                    cap = publica["2"][1]["raport_comis"]
                    raport = git(self.cognito, "show", cap, "--", "Echipa/Jurnal.md")
                    self.assertIn("+raportul 2, cazul False", raport)
                    self.assertNotIn("+raportul 1, cazul False", raport)
                for nr in ("1", "2"):
                    stare = publica[nr][1]
                    cap = stare.get("commit", {}).get("gata", {}).get(str(self.cognito))
                    if cap:
                        self.assertEqual(git(self.cognito, "show", cap["commit"] + ":" + fisiere[nr]),
                                         f"conținut {nr}\n")
                    self.d.inchide_copia(nr, stare)
                    for fisier in self.d.marcaj(nr).parent.glob("rezultat.md"):
                        fisier.unlink()


class ProbeAtelier(Baza):
    ATELIER = True

    @patch.object(dirijor, "RAPOARTE_SEPARATE", False)   # drumul vechi (raportul în jurnal), sarcina 318
    def test_jurnalul_atelierului_se_comite_dupa_fiecare_lucrare_pe_cognito(self):
        # Varianta din atelier (raportul 179): după o lucrare pe Cognito, jurnalul atelierului rămânea necomis și
        # următoarea lucrare l-ar fi găsit schimbat. Acum fiecare publicare își comite raportul acolo.
        jurnal = self.atelier / "Echipa/Jurnal.md"
        for nr in ("1", "2"):
            self.sarcina(nr, RAPORT + f'Path("Texte/{nr}.md").write_text("{nr}\\n")\n', schimba=f"Texte/{nr}.md")
            self.assertEqual(self.d.ruleaza(nr), 0, self.stare(nr).get("motiv"))
            self.assertEqual(git(self.atelier, "log", "-1", "--format=%s").strip(),
                             f"Jurnal: raportul lucrării {nr} (Probă {nr})")
            self.assertEqual(git(self.atelier, "status", "--porcelain", "--", "Echipa/Jurnal.md"), "")
            self.assertEqual(self.fisiere_commit(self.cognito), [f"Texte/{nr}.md"])
        self.assertIn("sarcina 1\nraport 1\n", jurnal.read_text())
        self.assertIn("sarcina 2\nraport 2\n", jurnal.read_text())
        argv = self.ultimul_apel()["argv"]
        self.assertNotIn(str(self.atelier), [argv[i + 1] for i, x in enumerate(argv) if x == "--add-dir"])
        self.assertIn(f"Echipa/ adevărată (coada, imaginile) e în atelier, la `{self.atelier / 'Echipa'}`", argv[-1])
        self.assertFalse((self.cognito / "Echipa").exists())          # jurnalul copiei nu ajunge în Cognito

    @patch.object(dirijor, "RAPOARTE_SEPARATE", False)   # drumul vechi (raportul în jurnal), sarcina 318
    def test_octopus_in_atelier_nu_opreste_lucrarea(self):
        self.sarcina("1", RAPORT + """
(ATELIER / "Echipa/De_facut.md").write_text("plan schimbat de Octopus\\n")
(ATELIER / "Echipa/Coada/8-alta.md").write_text("Lucrător: codex\\n\\n# Alta\\n")
_j = ATELIER / "Echipa/Jurnal.md"
_j.write_text(_j.read_text() + "\\n## 2026-12-12 21:00 — Claude (Octopus) → Codex: sarcina 8\\nmesaj\\n")
""")
        self.assertEqual(self.d.ruleaza("1"), 0, self.stare("1").get("motiv"))
        comis = git(self.atelier, "show", "HEAD:Echipa/Jurnal.md")
        self.assertIn("sarcina 1\nraport 1\n", comis)
        self.assertNotIn("Codex: sarcina 8", comis)
        self.assertIn(" M Echipa/De_facut.md", git(self.atelier, "status", "--porcelain").splitlines())

    def test_scrierea_lucrarii_in_atelier_o_opreste(self):
        # Verificarea 182: cu Dosar în Cognito, un fișier nedeclarat scris în atelier trecea de pază.
        for nr, rel in (("1", "Echipa/neautorizat.txt"), ("2", "Echipa/dirijor.py")):
            with self.subTest(rel):
                self.sarcina(nr, RAPORT + f'(ATELIER / "{rel}").write_text("scris de lucrare\\n")\n')
                self.assertEqual(self.d.ruleaza(nr), 1)
                st = self.stare(nr)
                self.assertIn(f"atelier: {rel}", st["commit"]["esuat"]["fisiere"])
                self.assertEqual(st["faza"], "neconfirmat")

    def test_doar_citire_cu_scriere_in_atelier_se_opreste(self):
        self.sarcina("1", RAPORT + '(ATELIER / "Echipa/notite.md").write_text("x\\n")\n', extra="Doar citire: da\n")
        self.assertEqual(self.d.ruleaza("1"), 1)
        self.assertIn("atelier: Echipa/notite.md", self.stare("1")["doar_citire_picata"]["fisiere"])


class ProbeJurnalDeComis(unittest.TestCase):
    def test_doar_intrarile_lucrarii_iar_ora_indreptata_inlocuieste_intrarea_comisa(self):
        cap = "# Jurnal\n\n"
        a = "## 2026-12-12 10:00 — Codex → Claude (Octopus): sarcina 1\nunu\n"
        b_vechi = "## 2026-12-12 10:05 — Codex → Claude (Octopus): sarcina 2\ndoi\n"
        b_nou = "## 2026-12-12 10:09 — Codex → Claude (Octopus): sarcina 2\ndoi\n"
        c = "## 2026-12-12 10:07 — Claude (Octopus) → Codex: sarcina 3\ntrei\n"
        head = cap + a + "\n" + b_vechi
        acum = cap + a + "\n" + b_nou + "\n" + c
        a_doua = lambda x: "2" in dirijor.sarcinile_intrarii(x)
        self.assertEqual(dirijor.jurnal_de_comis(head, acum, a_doua), cap + a + "\n" + b_nou + "\n")
        # Ce a schimbat altcineva într-o intrare comisă nu intră; intrarea rămâne cum e în HEAD.
        self.assertEqual(dirijor.jurnal_de_comis(head, cap + a.replace("unu", "UNU") + "\n" + b_vechi, a_doua), head)
        self.assertEqual(dirijor.sarcinile_intrarii("## x — A → B: sarcinile 181 și 182\n"), {"181", "182"})


if __name__ == "__main__":
    unittest.main()
