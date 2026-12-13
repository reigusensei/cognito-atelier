"""Starea de coordonare a atelierului. Nicio tranzacție nu ține deschis un apel extern."""
import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager, closing
import csv
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import re
import sqlite3
from statistics import median
import time
from uuid import uuid4

NUMAR = re.compile(r"[0-9]+[a-z]?")
FISIER = re.compile(r"([0-9]+[a-z]?)-.+\.md")
FISIERE_STARE = ("limite", "liberi", "repaus", "copii", "anuntate", "date_ok", "tablou")
LISTE = ("incercari", "incercari_anterioare")
CONSUM_VECHI = ("data", "sarcina", "lucrator", "efort", "tokeni", "minute")
APLICATIE_SQLITE = 0x41544442
VERSIUNE_SCHEMA = 1
SCHEMA = """
CREATE TABLE IF NOT EXISTS sarcini (
    nr TEXT PRIMARY KEY, fisier TEXT, titlu TEXT, antet TEXT, faza TEXT, lucrator TEXT, model TEXT, efort TEXT,
    depinde_de TEXT NOT NULL DEFAULT '[]', banda TEXT, creat REAL, publicat REAL,
    in_coada INTEGER NOT NULL DEFAULT 0, eroare_antet TEXT, stare TEXT
);
CREATE TABLE IF NOT EXISTS incercari (
    cheie TEXT PRIMARY KEY, nr TEXT REFERENCES sarcini(nr), lista TEXT, pozitie INTEGER,
    date TEXT, consum TEXT
);
CREATE INDEX IF NOT EXISTS incercari_sarcina ON incercari(nr, lista, pozitie);
CREATE TABLE IF NOT EXISTS asteptari (
    id INTEGER PRIMARY KEY, nr TEXT NOT NULL REFERENCES sarcini(nr), motiv TEXT,
    de_la REAL NOT NULL, pana_la REAL, date TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS asteptare_curenta ON asteptari(nr) WHERE pana_la IS NULL;
CREATE TABLE IF NOT EXISTS cote (
    id INTEGER PRIMARY KEY, agent TEXT NOT NULL, citita REAL NOT NULL, date TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS limite (cheie TEXT PRIMARY KEY, date TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS rapoarte (
    id TEXT NOT NULL UNIQUE, nr TEXT NOT NULL REFERENCES sarcini(nr), date TEXT NOT NULL, text TEXT
);
CREATE TABLE IF NOT EXISTS decizii (
    id INTEGER PRIMARY KEY, cheie TEXT NOT NULL, nr TEXT REFERENCES sarcini(nr), date TEXT NOT NULL,
    de_la REAL NOT NULL, pana_la REAL, rezolvare TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS decizie_curenta ON decizii(cheie) WHERE pana_la IS NULL;
CREATE TABLE IF NOT EXISTS evenimente (
    id INTEGER PRIMARY KEY, la REAL NOT NULL, tip TEXT NOT NULL, nr TEXT REFERENCES sarcini(nr),
    date TEXT NOT NULL, cheie TEXT UNIQUE
);
CREATE INDEX IF NOT EXISTS evenimente_tip ON evenimente(tip,id);
CREATE TRIGGER IF NOT EXISTS evenimente_fara_actualizare BEFORE UPDATE ON evenimente
BEGIN SELECT RAISE(ABORT, 'Evenimentele sunt permanente'); END;
CREATE TRIGGER IF NOT EXISTS evenimente_fara_stergere BEFORE DELETE ON evenimente
BEGIN SELECT RAISE(ABORT, 'Evenimentele sunt permanente'); END;
CREATE TABLE IF NOT EXISTS coordonare (cheie TEXT PRIMARY KEY, date TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS executii (
    nr TEXT PRIMARY KEY REFERENCES sarcini(nr), token TEXT NOT NULL UNIQUE, grup TEXT NOT NULL,
    banda TEXT NOT NULL, agent TEXT, rezervat REAL NOT NULL, pueue_id TEXT, pornita REAL, incheiata REAL
);
CREATE TABLE IF NOT EXISTS cereri (nr TEXT PRIMARY KEY REFERENCES sarcini(nr));
CREATE UNIQUE INDEX IF NOT EXISTS executie_grup ON executii(grup);
CREATE UNIQUE INDEX IF NOT EXISTS executie_agent ON executii(agent) WHERE agent IS NOT NULL;
"""


def serial(date):
    # Păstrăm ordinea motivelor pentru departajarea așteptărilor cu aceeași durată.
    return json.dumps(date, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def amprenta(date):
    text = json.dumps(date, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(text.encode()).hexdigest()


def obiect(rand, implicit=None):
    return json.loads(rand) if rand is not None else implicit


def cheie_consum(rand):
    ident = rand.get("incercare")
    if ident not in (None, "", "?"):
        return f"id:{ident}"
    return f"tsv:{amprenta({k: v for k, v in rand.items() if v not in (None, '')})}"


class TextCitibil:
    """Vedere în memorie pentru cititoarele de istoric folosite și de dirijorul vechi."""
    def __init__(self, text):
        self.text = text

    def is_file(self):
        return bool(self.text)

    exists = is_file

    def open(self, mode="r", *, encoding=None, newline=None):
        return io.StringIO(self.text, newline=newline)

    def read_text(self, encoding=None):
        return self.text


class Baza:
    def __init__(self, cale):
        self.cale = Path(cale)

    def conexiune(self, mod):
        db = sqlite3.connect(f"{self.cale.resolve().as_uri()}?mode={mod}", uri=True,
                             timeout=5, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout=5000")
        db.execute("PRAGMA foreign_keys=ON")
        return db

    @contextmanager
    def tranzactie(self):
        with closing(self.conexiune("rw")) as db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            try:
                yield db
                db.commit()
            except BaseException:
                db.rollback()
                raise

    def citeste(self, sql, args=()):
        with closing(self.conexiune("ro")) as db:
            return db.execute(sql, args).fetchall()

    @staticmethod
    def eveniment(db, tip, nr=None, date=None, cheie=None):
        db.execute("INSERT INTO evenimente(la,tip,nr,date,cheie) VALUES(?,?,?,?,?) "
                   "ON CONFLICT(cheie) DO NOTHING", (time.time(), tip, nr, serial(date), cheie))

    @staticmethod
    def asigura_sarcina(db, nr):
        db.execute("INSERT INTO sarcini(nr) VALUES(?) ON CONFLICT(nr) DO NOTHING", (nr,))

    @staticmethod
    def valoare(db, cheie, implicit=None):
        rand = db.execute("SELECT date FROM coordonare WHERE cheie=?", (cheie,)).fetchone()
        return obiect(rand[0], implicit) if rand else implicit

    @staticmethod
    def pune_valoare(db, cheie, date):
        db.execute("INSERT INTO coordonare VALUES(?,?) ON CONFLICT(cheie) DO UPDATE SET date=excluded.date "
                   "WHERE date<>excluded.date", (cheie, serial(date)))

    def configuratie(self, cheie, implicit=None):
        with closing(self.conexiune("ro")) as db:
            return self.valoare(db, cheie, implicit)

    def configureaza(self, cheie, date):
        with self.tranzactie() as db:
            if self.valoare(db, cheie) != date:
                self.pune_valoare(db, cheie, date)
                self.eveniment(db, cheie, date=date if cheie != "tablou" else None)

    def verifica_importul(self):
        if self.cale.is_file():
            with closing(self.conexiune("ro")) as db:
                if db.execute("PRAGMA application_id").fetchone()[0] != APLICATIE_SQLITE or (
                        db.execute("PRAGMA user_version").fetchone()[0] != VERSIUNE_SCHEMA):
                    raise RuntimeError(f"{self.cale} nu are schema așteptată pentru atelier.db.")
                if self.valoare(db, "import") is not None:
                    return
        raise RuntimeError(f"Lipsește importul în {self.cale}. Rulează atelier_db.py importa pe o copie.")

    def pregateste_importul(self):
        with closing(self.conexiune("rwc")) as db:
            aplicatie = db.execute("PRAGMA application_id").fetchone()[0]
            if aplicatie == APLICATIE_SQLITE:
                if db.execute("PRAGMA user_version").fetchone()[0] != VERSIUNE_SCHEMA:
                    raise ValueError(f"{self.cale} are o altă versiune a schemei.")
                return
            if aplicatie or db.execute("SELECT 1 FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchone():
                raise ValueError(f"{self.cale} conține deja date ale altei aplicații. Folosește o bază nouă (--db).")
            if db.execute("PRAGMA journal_mode=WAL").fetchone()[0] != "wal":
                raise RuntimeError("SQLite nu a putut activa WAL.")
            db.executescript(f"BEGIN IMMEDIATE; {SCHEMA} PRAGMA application_id={APLICATIE_SQLITE};"
                             f"PRAGMA user_version={VERSIUNE_SCHEMA}; COMMIT;")

    @staticmethod
    def _definitie(db, nr, date):
        Baza.asigura_sarcina(db, nr)
        return db.execute("""
            UPDATE sarcini SET fisier=?, titlu=?, antet=?, depinde_de=?, in_coada=1, eroare_antet=?,
                creat=coalesce(creat, ?),
                lucrator=coalesce(json_extract(stare,'$.lucrator'), ?),
                model=coalesce(json_extract(stare,'$.model'), ?),
                efort=coalesce(json_extract(stare,'$.efort'), ?),
                banda=coalesce(json_extract(stare,'$.banda'), ?)
            WHERE nr=? AND (in_coada=0 OR fisier IS NOT ? OR titlu IS NOT ? OR antet IS NOT ?
                                          OR eroare_antet IS NOT ? OR depinde_de IS NOT ?)
        """, (date["fisier"], date["titlu"], serial(date["antet"]), serial(date["depinde"]),
              date["eroare"], date["creat"], date["lucrator"], date["model"], date["efort"], date["banda"], nr,
              date["fisier"], date["titlu"], serial(date["antet"]), date["eroare"], serial(date["depinde"]))).rowcount

    def sincronizeaza(self, definitii):
        with self.tranzactie() as db:
            for nr, date in definitii.items():
                if self._definitie(db, nr, date):
                    self.eveniment(db, "antet", nr, date["fisier"])
            for nr, in db.execute("SELECT nr FROM sarcini WHERE in_coada=1").fetchall():
                if nr not in definitii:
                    db.execute("UPDATE sarcini SET in_coada=0 WHERE nr=?", (nr,))
                    self.eveniment(db, "iesita_din_coada", nr)

    def definitii(self):
        return {r["nr"]: dict(r) for r in self.citeste(
            "SELECT nr, fisier, titlu, antet, depinde_de, eroare_antet FROM sarcini WHERE in_coada=1")}

    def numere(self):
        return [r[0] for r in self.citeste("SELECT nr FROM sarcini WHERE in_coada=1")]

    def sarcina(self, nr):
        randuri = self.citeste("SELECT fisier,titlu,antet,depinde_de,eroare_antet FROM sarcini WHERE nr=? AND in_coada=1",
                              (nr,))
        return dict(randuri[0]) if randuri else None

    @staticmethod
    def _stari(db, nr=None):
        conditie = " AND nr=?" if nr is not None else ""
        args = (nr,) if nr is not None else ()
        stari = {r["nr"]: json.loads(r["stare"]) for r in db.execute(
            "SELECT nr,stare FROM sarcini WHERE stare IS NOT NULL" + conditie, args)}
        for r in db.execute("SELECT nr,lista,date FROM incercari WHERE lista IS NOT NULL" + conditie
                            + " ORDER BY nr,lista,pozitie", args):
            stari[r["nr"]].setdefault(r["lista"], []).append(json.loads(r["date"]))
        return stari

    def stari(self, nr=None):
        with closing(self.conexiune("ro")) as db:
            db.execute("BEGIN")
            return self._stari(db, nr)

    @staticmethod
    def _salveaza(db, nr, stare):
        Baza.asigura_sarcina(db, nr)
        faza = stare.get("faza")
        antet, faza_veche, stare_veche = db.execute(
            "SELECT antet,faza,stare FROM sarcini WHERE nr=?", (nr,)).fetchone()
        antet = obiect(antet, {})
        corp = {k: [] if k in LISTE else v for k, v in stare.items()}
        db.execute("""UPDATE sarcini SET stare=?,faza=?,lucrator=?,model=?,efort=?,banda=?,publicat=? WHERE nr=?""",
                   (serial(corp), faza, stare.get("lucrator", antet.get("Lucrător")),
                    stare.get("model", antet.get("Model")), stare.get("efort", antet.get("Efort")),
                    stare.get("banda", banda_antet(antet)), stare.get("publicat_la"), nr))
        chei = set()
        for lista in LISTE:
            for pozitie, incercare in enumerate(stare.get(lista, ())):
                ident = incercare.get("id")
                cheie = f"id:{ident}" if ident else f"veche:{nr}:{amprenta(incercare)}"
                anterior = db.execute("SELECT nr FROM incercari WHERE cheie=?", (cheie,)).fetchone()
                if cheie in chei or (anterior and anterior["nr"] != nr):
                    cheie += f":{nr}:{lista}:{pozitie}"
                chei.add(cheie)
                db.execute("""
                    INSERT INTO incercari(cheie,nr,lista,pozitie,date) VALUES(?,?,?,?,?)
                    ON CONFLICT(cheie) DO UPDATE SET lista=excluded.lista, pozitie=excluded.pozitie,date=excluded.date
                """, (cheie, nr, lista, pozitie, serial(incercare)))
        for cheie, in db.execute("SELECT cheie FROM incercari WHERE nr=? AND lista IS NOT NULL", (nr,)).fetchall():
            if cheie not in chei:
                db.execute("UPDATE incercari SET lista=NULL WHERE cheie=?", (cheie,))
        veche = obiect(stare_veche, {})
        if faza != faza_veche or any(veche.get(k) != stare.get(k) for k in ("motiv", "amanare", "reluare")):
            Baza.eveniment(db, "stare", nr, {k: stare.get(k) for k in ("faza", "motiv", "amanare", "reluare")})
        if faza != "neconfirmat" or stare.get("aprobare_in_asteptare"):
            rezolvare = ("închisă: " + stare["inchisa"] if stare.get("inchisa")
                         else "publicată" if faza == "publicat" else "reluată")
            db.execute("UPDATE decizii SET pana_la=?,rezolvare=? WHERE nr=? AND pana_la IS NULL "
                       "AND (cheie=? OR ?='publicat')", (time.time(), rezolvare, nr, f"stare:{nr}", faza))
        else:
            Baza._decizie(db, f"stare:{nr}", nr, {"fel": "stare", "sarcina": nr,
                                                  "text": stare.get("motiv") or "Stare neconfirmată."})
        if faza in ("publicat", "neconfirmat"):
            db.execute("DELETE FROM cereri WHERE nr=?", (nr,))
            Baza._inchide_asteptarea(db, nr, time.time())

    def salveaza(self, nr, stare, randuri=(), rezultate=(), *, pornire=None, asteptare=None, limite=None):
        with self.tranzactie() as db:
            if pornire:
                la, motiv_text = pornire
                rec = self._inchide_asteptarea(db, nr, la)
                durata = max(0, la - rec.get("de_la", la))
                stare = {**stare, "asteptare_rulare": [round(durata, 1), motiv_text(rec, la)]}
            self._salveaza(db, nr, stare)
            if asteptare:
                self._asteapta(db, nr, *asteptare)
            if n := self._consum(db, randuri):
                self.eveniment(db, "consum", nr, n)
            self._rezultate(db, rezultate)
            if limite:
                self._schimba_limite(db, limite)
        return stare

    def asteptare(self, nr):
        randuri = self.citeste("SELECT date FROM asteptari WHERE nr=? AND pana_la IS NULL", (nr,))
        return json.loads(randuri[0][0]) if randuri else {}

    def asteapta(self, nr, motiv, acum):
        with self.tranzactie() as db:
            self._asteapta(db, nr, motiv, acum)

    @staticmethod
    def _asteapta(db, nr, motiv, acum):
        Baza.asigura_sarcina(db, nr)
        if db.execute("SELECT faza FROM sarcini WHERE nr=?", (nr,)).fetchone()[0] in ("publicat", "neconfirmat"):
            return
        rand = db.execute("SELECT date FROM asteptari WHERE nr=? AND pana_la IS NULL", (nr,)).fetchone()
        rec = json.loads(rand[0]) if rand else {"de_la": acum, "motive": {}, "curent": None}
        curent = rec.get("curent")
        if curent and curent[0] == motiv:
            return
        if curent:
            rec["motive"][curent[0]] = rec["motive"].get(curent[0], 0) + max(0, acum - curent[1])
        rec["curent"] = [motiv, acum]
        if rand:
            db.execute("UPDATE asteptari SET motiv=?,date=? WHERE nr=? AND pana_la IS NULL",
                       (motiv, serial(rec), nr))
        else:
            db.execute("INSERT INTO asteptari(nr,motiv,de_la,date) VALUES(?,?,?,?)",
                       (nr, motiv, acum, serial(rec)))
        Baza.eveniment(db, "asteptare", nr, rec["curent"])

    @staticmethod
    def _inchide_asteptarea(db, nr, acum):
        rand = db.execute("SELECT date FROM asteptari WHERE nr=? AND pana_la IS NULL", (nr,)).fetchone()
        if rand is None:
            return {}
        db.execute("UPDATE asteptari SET pana_la=max(de_la,?) WHERE nr=? AND pana_la IS NULL", (acum, nr))
        Baza.eveniment(db, "asteptare_incheiata", nr, acum)
        return json.loads(rand[0])

    def inchide_asteptarea(self, nr, acum):
        with self.tranzactie() as db:
            return self._inchide_asteptarea(db, nr, acum)

    def asteptari(self):
        return [r[0] for r in self.citeste("SELECT nr FROM asteptari WHERE pana_la IS NULL ORDER BY de_la,nr")]

    @staticmethod
    def _consum(db, randuri):
        adaugate = 0
        for rand in randuri:
            adaugate += Baza._rand_consum(db, cheie_consum(rand), rand)
        return adaugate

    @staticmethod
    def _rand_consum(db, cheie, rand):
        nr = rand.get("sarcina", "").split("-", 1)[0]
        nr = nr if NUMAR.fullmatch(nr) else None
        if nr:
            Baza.asigura_sarcina(db, nr)
        return db.execute("""
            INSERT INTO incercari(cheie,nr,consum) VALUES(?,?,?)
            ON CONFLICT(cheie) DO UPDATE SET consum=excluded.consum WHERE consum IS NULL
        """, (cheie, nr, serial(rand))).rowcount

    def inregistreaza_consum(self, randuri, rezultate):
        with self.tranzactie() as db:
            if numar := self._consum(db, randuri):
                self.eveniment(db, "consum", date=numar)
            self._rezultate(db, rezultate)

    def consum(self):
        # Ordinea de import se păstrează chiar dacă încercările au existat întâi în stări.
        return [json.loads(r[0]) for r in self.citeste(
            "SELECT consum FROM incercari WHERE consum IS NOT NULL ORDER BY rowid")]

    def sursa_consum(self, antet):
        iesire = io.StringIO(newline="")
        scriitor = csv.DictWriter(iesire, fieldnames=antet, delimiter="\t", lineterminator="\n", extrasaction="ignore")
        scriitor.writeheader()
        scriitor.writerows(self.consum())
        return TextCitibil(iesire.getvalue())

    @staticmethod
    def _schimba_limite(db, functie):
        vechi = {k: json.loads(v) for k, v in db.execute("SELECT cheie,date FROM limite")}
        noi = dict(vechi)
        functie(noi)
        if noi != vechi:
            for k in vechi.keys() - noi.keys():
                db.execute("DELETE FROM limite WHERE cheie=?", (k,))
            db.executemany("INSERT INTO limite VALUES(?,?) ON CONFLICT(cheie) DO UPDATE SET date=excluded.date",
                           [(k, serial(v)) for k, v in noi.items() if vechi.get(k) != v])
            Baza.eveniment(db, "limite", date=noi)

    def schimba_limite(self, functie):
        with self.tranzactie() as db:
            self._schimba_limite(db, functie)

    def limite(self):
        return {k: json.loads(v) for k, v in self.citeste("SELECT cheie,date FROM limite")}

    def cote(self):
        return [json.loads(r[0]) for r in self.citeste("SELECT date FROM cote ORDER BY id")]

    @staticmethod
    def _cota(db, rand):
        return db.execute("INSERT INTO cote(agent,citita,date) VALUES(?,?,?) ON CONFLICT(date) DO NOTHING",
                          (rand["agent"], rand["citita"], serial(rand))).rowcount

    def noteaza_cote(self, randuri):
        with self.tranzactie() as db:
            n = sum(self._cota(db, rand) for rand in randuri)
            if n:
                self.eveniment(db, "cote", date=n)

    def istoric_estimari(self):
        return [json.loads(r[0]) for r in self.citeste("SELECT date FROM evenimente WHERE tip='estimare' ORDER BY id")]

    def noteaza_estimare(self, rand):
        with self.tranzactie() as db:
            self.eveniment(db, "estimare", date=rand, cheie=f"estimare:{rand['id']}")

    @staticmethod
    def _rezultate(db, rezultate):
        for e in rezultate:
            if not db.execute("SELECT 1 FROM evenimente WHERE cheie=?", (f"estimare:{e['id']}",)).fetchone():
                continue
            cheie = f"rezultat_estimare:{e['id']}"
            anterior = db.execute(
                "SELECT date FROM evenimente WHERE tip='estimare' AND cheie GLOB ? ORDER BY id DESC LIMIT 1",
                (cheie + ":*",)).fetchone()
            if anterior:
                v = json.loads(anterior[0])
                valori = {**e["valori"], **{k: x for k, x in v["valori"].items() if x is not None}}
                if (e["rezultat"], valori) == (v["rezultat"], v["valori"]):
                    continue
                e = {**e, "valori": valori, "la": max(e["la"], v["la"])}
            Baza.eveniment(db, "estimare", date=e, cheie=f"{cheie}:{amprenta(e)}")

    def noteaza_rezultate(self, randuri):
        with self.tranzactie() as db:
            self._rezultate(db, randuri)

    @staticmethod
    def _raport(db, rand, continut):
        nr = rand["sarcina"]
        Baza.asigura_sarcina(db, nr)
        ident = rand.get("id") or amprenta(rand)
        return db.execute("INSERT INTO rapoarte VALUES(?,?,?,?) ON CONFLICT(id) DO NOTHING",
                          (ident, nr, serial(rand), continut)).rowcount

    def adauga_rapoarte(self, randuri, texte):
        with self.tranzactie() as db:
            noi = [r for r in randuri if self._raport(db, r, texte.get(r["sarcina"]))]
            for r in noi:
                self.eveniment(db, "raport", r["sarcina"], r.get("id"))
            return noi

    def rapoarte(self):
        return [json.loads(r[0]) for r in self.citeste("SELECT date FROM rapoarte ORDER BY rowid")]

    def text_raport(self, nr):
        randuri = self.citeste("SELECT text FROM rapoarte WHERE nr=? AND text IS NOT NULL ORDER BY rowid DESC LIMIT 1",
                              (nr,))
        return randuri[0][0] if randuri else self.configuratie(f"raport:{nr}")

    @staticmethod
    def _decizie(db, cheie, nr, date):
        if nr:
            Baza.asigura_sarcina(db, nr)
        veche = db.execute("SELECT date FROM decizii WHERE cheie=? AND pana_la IS NULL", (cheie,)).fetchone()
        text = serial(date)
        if veche is None:
            db.execute("INSERT INTO decizii(cheie,nr,date,de_la) VALUES(?,?,?,?)", (cheie, nr, text, time.time()))
            Baza.eveniment(db, "decizie", nr, cheie)
        elif veche[0] != text:
            db.execute("UPDATE decizii SET date=? WHERE cheie=? AND pana_la IS NULL", (text, cheie))

    @staticmethod
    def _decizii(db, randuri):
        chei = set()
        for r in randuri:
            cheie = f"tablou:{r['fel']}:{r.get('sarcina') or ''}"
            if cheie in chei:
                cheie += ":" + amprenta(r)
            chei.add(cheie)
            Baza._decizie(db, cheie, r.get("sarcina"), r)
        for id_, cheie, nr in db.execute(
                "SELECT id,cheie,nr FROM decizii WHERE pana_la IS NULL AND cheie LIKE 'tablou:%'").fetchall():
            if cheie not in chei:
                db.execute("UPDATE decizii SET pana_la=?,rezolvare='condiție dispărută' WHERE id=?",
                           (time.time(), id_))
                Baza.eveniment(db, "decizie_rezolvata", nr, cheie)

    def tablou(self, date):
        with self.tranzactie() as db:
            self._decizii(db, date.get("de_decis", []))
            self.pune_valoare(db, "tablou", date)

    def dependente_publicate(self, nr):
        return bool(self.citeste("""
            SELECT 1 FROM sarcini s WHERE s.nr=? AND NOT EXISTS (
                SELECT 1 FROM json_each(s.depinde_de) d LEFT JOIN sarcini p ON p.nr=d.value
                WHERE p.faza IS NOT 'publicat')
        """, (nr,)))

    def cerute(self):
        return {r[0] for r in self.citeste("SELECT nr FROM cereri")}

    def cere_pornire(self, nr_uri):
        with self.tranzactie() as db:
            for nr in sorted(nr_uri):
                if db.execute("INSERT INTO cereri VALUES(?) ON CONFLICT DO NOTHING", (nr,)).rowcount:
                    self.eveniment(db, "cerere_pornire", nr)

    def suspenda_cereri(self):
        with self.tranzactie() as db:
            if db.execute("DELETE FROM cereri").rowcount:
                self.eveniment(db, "cereri_suspendate")

    def incheie_executia(self, nr, token):
        with self.tranzactie() as db:
            db.execute("UPDATE executii SET incheiata=? WHERE nr=? AND token=?", (time.time(), nr, token))

    def executii(self):
        return {r["nr"]: dict(r) for r in self.citeste("SELECT * FROM executii")}

    def rezerva(self, nr, grup, banda, agent):
        with self.tranzactie() as db:
            token = uuid4().hex
            n = db.execute("""
                INSERT INTO executii(nr,token,grup,banda,agent,rezervat)
                SELECT nr,?,?,?,?,? FROM sarcini s WHERE nr=? AND in_coada=1 AND faza IS NOT 'publicat'
                AND NOT EXISTS (SELECT 1 FROM json_each(s.depinde_de) d LEFT JOIN sarcini p ON p.nr=d.value
                                WHERE p.faza IS NOT 'publicat')
                ON CONFLICT DO NOTHING
            """, (token, grup, banda, agent or None, time.time(), nr)).rowcount
            if n:
                self.eveniment(db, "rezervata", nr, {"token": token, "banda": banda})
                return token
        return None

    def trimisa(self, nr, token, id_):
        with self.tranzactie() as db:
            if db.execute("UPDATE executii SET pueue_id=? WHERE nr=? AND token=? AND pueue_id IS NOT ?",
                          (id_, nr, token, id_)).rowcount:
                self.eveniment(db, "trimisa", nr, {"token": token, "id": id_})

    def revendica(self, nr, token, banda):
        with self.tranzactie() as db:
            n = db.execute("""
                UPDATE executii SET pornita=? WHERE nr=? AND token=? AND banda=? AND pornita IS NULL
                AND EXISTS (SELECT 1 FROM sarcini s WHERE s.nr=executii.nr AND s.in_coada=1
                            AND s.faza IS NOT 'publicat' AND NOT EXISTS (
                                SELECT 1 FROM json_each(s.depinde_de) d LEFT JOIN sarcini p ON p.nr=d.value
                                WHERE p.faza IS NOT 'publicat'))
            """, (time.time(), nr, token, banda)).rowcount
            if n:
                self.eveniment(db, "pornita", nr, token)
            return bool(n)

    def termina(self, nr, token, intrerupta=None):
        with self.tranzactie() as db:
            if not db.execute("DELETE FROM executii WHERE nr=? AND token=?", (nr, token)).rowcount:
                return
            stare = self._stari(db, nr).get(nr, {})
            if intrerupta and stare.get("faza") not in ("publicat", "neconfirmat"):
                faza = stare.get("faza")
                stare.update(faza="neconfirmat", motiv=intrerupta, fara_scrieri=False,
                             eroare={"faza": faza, "text": intrerupta, "ora": time.time()})
                self._salveaza(db, nr, stare)
            self.eveniment(db, "executie_incheiata", nr, {"token": token, "intrerupta": intrerupta})

    def statistici(self):
        with closing(self.conexiune("ro")) as db:
            db.execute("BEGIN")
            stari = self._stari(db)
            sarcini = {r["nr"]: dict(r) for r in db.execute("SELECT nr,antet,lucrator FROM sarcini")}
            rulari = [dict(r) for r in db.execute("SELECT nr,lista,date,consum FROM incercari")]
            estimari = {}
            for r, in db.execute("SELECT date FROM evenimente WHERE tip='estimare'"):
                e = json.loads(r)
                if e.get("tip") == "estimare" and isinstance(e.get("profil"), dict):
                    estimari.setdefault(e.get("id"), e["profil"].get("fel"))

        def numar(x, converteste=float):
            try:
                n = converteste(x)
                return n if math.isfinite(n) and n >= 0 else None
            except (TypeError, ValueError, OverflowError):
                return None

        def distributie(valori):
            valori = sorted(v for v in valori if v is not None)
            return {"n": len(valori), "mediana": round(median(valori), 2) if valori else None,
                    "p95": round(valori[math.ceil(0.95 * len(valori)) - 1], 2) if valori else None}

        acceptate = {nr for nr, st in stari.items() if st.get("faza") == "publicat" and not st.get("inchisa")}
        date_fel = defaultdict(lambda: {"durata": [], "asteptare": []})
        agenti = defaultdict(Counter)
        costuri = defaultdict(list)
        # TSV-ul vechi putea consemna un total pe lucrare. Starea păstrează separat durata fiecărei
        # încercări din acel total. Împerechem numai totalurile identificate chiar în starea lucrării.
        rezumate = {nr: tuple(st["consum"].split("\t")) for nr, st in stari.items()
                    if isinstance(st.get("consum"), str)}
        totaluri = {}
        for r in rulari:
            tsv = obiect(r["consum"], {})
            nr = r["nr"]
            if nr not in totaluri and tsv and tuple(tsv.get(k, "") for k in CONSUM_VECHI) == rezumate.get(nr):
                totaluri[nr] = r
        for r in rulari:
            tsv = obiect(r["consum"], {})
            i = obiect(r["date"], {})
            if not tsv and not i:
                continue
            nr = r["nr"]
            antet = obiect(sarcini.get(nr, {}).get("antet"), {})
            st = stari.get(nr, {})
            if r is totaluri.get(nr) and any(not i.get("id") for i in st.get("incercari", ())):
                costuri[nr].append(numar(tsv.get("tokeni"), int))
                continue
            fel = (i.get("fel") or estimari.get(i.get("id") or tsv.get("incercare"))
                   or st.get("fel") or antet.get("Fel") or antet.get("Tip") or "Necunoscut")
            durata, asteptare = numar(i.get("durata")), numar(i.get("asteptare"))
            date_fel[fel]["durata"].append(durata / 60 if durata is not None else numar(tsv.get("minute")))
            date_fel[fel]["asteptare"].append(asteptare / 60 if asteptare is not None
                                               else numar(tsv.get("asteptare_min")))
            agent = i.get("lucrator") or tsv.get("lucrator") or sarcini.get(nr, {}).get("lucrator")
            rezultat = i.get("rezultat") or tsv.get("rezultat")
            if agent:
                agenti[agent]["rulari"] += 1
                if rezultat not in (None, "", "?"):
                    agenti[agent]["cu_rezultat"] += 1
                    if rezultat in ("produs", "chei_fixate", "parte_gata", "gata", "publicat", "succes"):
                        agenti[agent]["reusite"] += 1
            if nr and not (nr in totaluri and i and not i.get("id") and r["lista"] == "incercari"):
                tokeni = numar(i.get("tokeni"), int)
                costuri[nr].append(tokeni if tokeni is not None else numar(tsv.get("tokeni"), int))

        verificate = Counter()
        for nr, st in stari.items():
            if nr in acceptate and (agent := st.get("lucrator") or sarcini[nr]["lucrator"]):
                agenti[agent]["publicate"] += 1
            promovare = st.get("promovare")
            if not isinstance(promovare, dict):
                continue
            verificate["lucrari"] += 1
            verificate["grile"] += len(promovare.get("promovate") or ()) + len(promovare.get("arbitraj") or ())
            verificate["arbitraj"] += len(promovare.get("arbitraj") or ())
            gasite = promovare.get("observatii_verificator")
            if gasite is not None:
                verificate["constatari"] += gasite
                verificate["lucrari_cu_constatari_masurate"] += 1
            else:
                motive = (promovare.get("arbitraj") or {}).values()
                if all(isinstance(m, list) for m in motive):
                    verificate["constatari"] += sum(
                        any(isinstance(x, str) and x.startswith(("cheia oarbă ", "verdict ")) for x in m)
                        for m in motive)
                    verificate["lucrari_cu_constatari_masurate"] += 1
        masurate = [sum(costuri[nr]) for nr in acceptate if costuri[nr] and None not in costuri[nr]]
        return {
            "feluri": [{"fel": f, **{k: distributie(v) for k, v in masuri.items()}}
                       for f, masuri in sorted(date_fel.items())],
            "agenti": [{"agent": a, **dict.fromkeys(("rulari", "cu_rezultat", "reusite", "publicate"), 0), **n}
                       for a, n in sorted(agenti.items())],
            "tokeni": {"publicate": len(acceptate), "masurate": len(masurate), "total": sum(masurate),
                       "pe_rezultat": round(sum(masurate) / len(masurate)) if masurate else None},
            "verificator": dict(verificate),
        }


def banda_antet(antet):
    return "date" if (antet.get("Scrie în Sistem", "").lower() == "da" or antet.get("Date") == "sqlite") else "lucru"


def text_antet(cale):
    linii = []
    with cale.open(encoding="utf-8-sig") as f:
        for linie in f:
            linii.append(linie)
            if linie.lstrip().startswith("#"):
                break
    return "".join(linii)


def definitii_coada(coada, citeste=text_antet):
    fisiere = defaultdict(list)
    for f in sorted(coada.glob("*.md")):
        if m := FISIER.fullmatch(f.name):
            fisiere[m[1]].append(f)
    rezultat = {}
    for nr, gasite in fisiere.items():
        f = gasite[0]
        antet, titlu, eroare = {}, "", None
        if len(gasite) > 1:
            eroare = f"Sarcina {nr} trebuie să aibă un singur fișier în Coada/."
        else:
            try:
                for linie in citeste(f).splitlines():
                    if linie.lstrip().startswith("#"):
                        titlu = linie.lstrip().lstrip("#").strip()
                        break
                    camp, sep, valoare = linie.partition(":")
                    if sep and camp:
                        antet[camp] = valoare.strip()
            except (OSError, UnicodeError) as e:
                eroare = f"Antetul sarcinii {nr} nu se poate citi ({e})."
        try:
            atribute = f.stat()
            creat = getattr(atribute, "st_birthtime", atribute.st_mtime)
        except FileNotFoundError:
            continue
        rezultat[nr] = {"fisier": f.name, "titlu": titlu, "antet": antet, "eroare": eroare,
                        "creat": creat, "depinde": re.findall(r"[^,\s]+", antet.get("Depinde de", "")),
                        "lucrator": antet.get("Lucrător"), "model": antet.get("Model"), "efort": antet.get("Efort"),
                        "banda": banda_antet(antet)}
    for nr, d in rezultat.items():
        if d["antet"].get("Tip") == "apis-local":
            d["depinde"] = [dep for dep in d["depinde"]
                           if dep == nr or rezultat.get(dep, {}).get("antet", {}).get("Tip") != "apis-local"]
    return rezultat


def date_import(din, consum):
    """Citește instantaneul înainte de a lua lacătul de scriere. Erorile rămân în raport."""
    diferente, surse = [], {}

    def text(cale):
        brut = cale.read_bytes()
        surse[str(cale.relative_to(din.parent.parent)) if cale.is_relative_to(din.parent.parent)
              else str(cale)] = sha256(brut).hexdigest()
        return brut.decode("utf-8-sig")

    def citeste(cale, implicit):
        try:
            date = json.loads(text(cale))
            serial(date)
            if not isinstance(date, type(implicit)):
                raise ValueError(f"se aștepta {type(implicit).__name__}")
            return date
        except (OSError, ValueError, RecursionError) as e:
            diferente.append(f"{cale.name} ({cale.parent.name}): {e}")
            return implicit

    def jsonl(cale):
        if not cale.is_file():
            return []
        rezultat = []
        for poz, linie in enumerate(text(cale).splitlines(), 1):
            try:
                date = json.loads(linie)
                if not isinstance(date, dict):
                    raise ValueError("se aștepta un obiect")
                serial(date)
                rezultat.append(date)
            except (ValueError, RecursionError) as e:
                diferente.append(f"{cale.name}, rândul {poz}: {e}")
        return rezultat

    def antet(cale):
        text = text_antet(cale)
        surse[str(cale.relative_to(din.parent.parent))] = amprenta(text)
        return text

    definitii = definitii_coada(din.parent, antet)
    stari = {}
    for f in sorted(din.glob("*/stare.json")):
        nr = f.parent.name
        if not NUMAR.fullmatch(nr):
            continue
        n = len(diferente)
        stare = citeste(f, {})
        try:
            for k in LISTE:
                if k in stare and (not isinstance(stare[k], list) or not all(isinstance(i, dict) for i in stare[k])):
                    raise ValueError(f"{k} nu e o listă de obiecte")
            for k in ("eroare", "oprita_de_andrei", "commit", "construire", "prag_pilot", "atribuire",
                      "inlocuit", "copie", "copie_baza"):
                if k in stare and not isinstance(stare[k], dict):
                    raise ValueError(f"{k} nu e un obiect")
            for k in ("inceput", "reluare", "terminat", "publicat_la"):
                v = stare.get(k)
                if (v is not None or k == "reluare" and k in stare) and (
                        type(v) not in (int, float) or not math.isfinite(v) or v < 0):
                    raise ValueError(f"{k} nu e un moment valid")
        except ValueError as e:
            diferente.append(f"Sarcina {nr}: {e}")
        if len(diferente) != n:
            stare = {"faza": "neconfirmat", "stare_stricata": diferente[-1]}
        stari[nr] = stare
    asteptari = {}
    for f in sorted(din.glob("*/asteptare.json")):
        nr = f.parent.name
        if not NUMAR.fullmatch(nr):
            continue
        r = citeste(f, {})
        curent = r.get("curent")
        if (type(r.get("de_la")) in (int, float) and isinstance(r.get("motive"), dict)
                and isinstance(curent, list) and len(curent) == 2 and isinstance(curent[0], str)
                and type(curent[1]) in (int, float)):
            asteptari[nr] = r
        else:
            diferente.append(f"Sarcina {nr}: așteptare fără început, motive sau interval curent valid.")
    setari = {k: citeste(din / (k + ".json"), [] if k == "anuntate" else {})
              for k in (*FISIERE_STARE, "agenti") if (din / (k + ".json")).is_file()}
    cote = []
    for r in jsonl(din / "cote.jsonl"):
        if isinstance(r.get("agent"), str) and type(r.get("citita")) in (int, float):
            cote.append(r)
        else:
            diferente.append("Citire de cotă fără agent sau moment.")
    estimari = jsonl(din / "estimari.jsonl")
    rapoarte = []
    for r in jsonl(consum.parent / "Rapoarte.jsonl"):
        nr = r.get("sarcina")
        if not isinstance(nr, str) or not NUMAR.fullmatch(nr):
            diferente.append("Raport fără număr de sarcină.")
            continue
        cale = din / nr / "raport.md"
        rapoarte.append((r, text(cale) if cale.is_file() and r.get("fel") != "capitol" else None))
    # Un raport poate fi scris deja, chiar înainte de publicare sau de indexarea din sarcina 318.
    texte = {f.parent.name: text(f) for f in sorted(din.glob("*/raport.md")) if NUMAR.fullmatch(f.parent.name)}
    antet_tsv = []
    randuri = []
    if consum.is_file():
        cititor = csv.DictReader(io.StringIO(text(consum)), delimiter="\t")
        antet_tsv = cititor.fieldnames or []
        if not set(("data", "sarcina", "lucrator", "efort", "tokeni", "minute")).issubset(antet_tsv):
            raise ValueError(f"Antet necunoscut în {consum}.")
        for r in cititor:
            if None in r:
                diferente.append(f"Consum.tsv, rândul {cititor.line_num}: coloane suplimentare.")
                r["_coloane_suplimentare"] = r.pop(None)
            randuri.append({k: v if v is not None else "" for k, v in r.items()})
    return (amprenta(surse), diferente, definitii, stari, asteptari, setari, cote, estimari, rapoarte,
            texte, antet_tsv, randuri)


def importa(din, consum, cale=None):
    din, consum = Path(din).resolve(), Path(consum).resolve()
    if not din.is_dir():
        raise ValueError(f"Lipsește dosarul sursă {din}.")
    baza = Baza(cale or din / "atelier.db")
    (amprenta_surse, diferente, definitii, stari, asteptari, setari, cote, estimari,
     rapoarte, texte, antet_tsv, randuri) = date_import(din, consum)
    baza.pregateste_importul()
    with baza.tranzactie() as db:
        import_vechi = baza.valoare(db, "import")
        if import_vechi:
            if import_vechi["amprenta"] != amprenta_surse:
                raise ValueError("Sursele diferă de importul inițial. Folosește o bază nouă (--db).")
            return {**import_vechi, "scrieri": 0}
        for nr, d in definitii.items():
            baza._definitie(db, nr, d)
        # Importăm consumul întâi ca numărul de rând (rowid) să păstreze ordinea TSV.
        chei = Counter()
        for r in randuri:
            ident = r.get("incercare")
            cheie = cheie_consum(r)
            chei[cheie] += 1
            if chei[cheie] > 1:
                if ident not in (None, "", "?"):
                    diferente.append(f"Consum.tsv: ID de încercare repetat ({ident}); se păstrează ambele rânduri.")
                cheie += f":import:{chei[cheie]}"
            baza._rand_consum(db, cheie, r)
        for nr, stare in stari.items():
            baza._salveaza(db, nr, stare)
        for nr, r in asteptari.items():
            baza.asigura_sarcina(db, nr)
            db.execute("INSERT INTO asteptari(nr,motiv,de_la,date) VALUES(?,?,?,?)",
                       (nr, r["curent"][0], r["de_la"], serial(r)))
        baza._schimba_limite(db, lambda valori: valori.update(setari.pop("limite", {})))
        for k, v in setari.items():
            baza.pune_valoare(db, k, v)
        if isinstance(setari.get("tablou", {}).get("de_decis"), list):
            baza._decizii(db, [r for r in setari["tablou"]["de_decis"] if isinstance(r, dict) and "fel" in r])
        for r in cote:
            baza._cota(db, r)
        for e in estimari:
            ident, tip = e.get("id"), e.get("tip")
            cheie = f"estimare:{ident}" if tip == "estimare" and ident else amprenta(e)
            if tip == "rezultat" and ident:
                cheie = f"rezultat_estimare:{ident}:{amprenta(e)}"
            baza.eveniment(db, "estimare", date=e, cheie=cheie)
        for r, t in rapoarte:
            if not baza._raport(db, r, t):
                diferente.append(f"Rapoarte.jsonl: ID repetat la sarcina {r['sarcina']}.")
        # Aceste texte sunt disponibile din bază și când indexul de publicare lipsește.
        for nr, t in texte.items():
            baza.pune_valoare(db, f"raport:{nr}", t)
        baza.pune_valoare(db, "coloane_consum", antet_tsv)
        cu_id_nepereche = dict(db.execute("""
            SELECT 'doar_stare', count(*) FROM incercari WHERE cheie LIKE 'id:%' AND date IS NOT NULL AND consum IS NULL
            UNION ALL
            SELECT 'doar_consum', count(*) FROM incercari WHERE cheie LIKE 'id:%' AND consum IS NOT NULL AND date IS NULL
        """))
        raport = {"amprenta": amprenta_surse, "definitii": len(definitii), "stari": len(stari),
                  "consum": len(randuri), "asteptari": len(asteptari), "cote": len(cote), "estimari": len(estimari),
                  "rapoarte": len(rapoarte), "texte_rapoarte": len(texte), "nepereche": cu_id_nepereche,
                  "fara_fisier": sorted(stari.keys() - definitii.keys()),
                  "in_lucru": sorted(nr for nr, st in stari.items() if st.get("faza") == "in_lucru"),
                  "diferente": diferente,
                  "antete_cu_erori": {nr: d["eroare"] for nr, d in definitii.items() if d["eroare"]}}
        baza.pune_valoare(db, "import", raport)
        baza.eveniment(db, "import", date=raport)
    return {**raport, "scrieri": 1}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="comanda", required=True)
    opt = sub.add_parser("importa")
    opt.add_argument("--din", type=Path, required=True)
    opt.add_argument("--consum", type=Path, required=True)
    opt.add_argument("--db", type=Path, help="implicit atelier.db în dosarul dat prin --din")
    args = parser.parse_args()
    try:
        raport = importa(args.din, args.consum, args.db)
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as e:
        parser.exit(1, f"Import atelier: {e}\n")
    print(json.dumps(raport, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
