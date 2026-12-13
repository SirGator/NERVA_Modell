"""One record per explicit teaching address. Observations never learn from retrievals."""

from hashlib import sha256
import json
from pathlib import Path
import sqlite3

import numpy as np
from passage_memory import corpus as c, encode
from . import background, care, encoding as enc, infer, native

RULES = ("einfach", "mittel", "adaptiv")


def pack(v):
    return json.dumps(v, allow_nan=False, ensure_ascii=False, separators=(",", ":"))


def transition(trace, previous, value, force, rule=None):
    """Learn a target with its own local uncertainty, independently of other addresses."""
    value = enc.answer(value)
    c.check(rule is None or (force and rule in RULES), "Ungültige Lernregel.")
    if rule is None:
        rule = RULES[0] if previous is None else previous.get("rule", RULES[0])
    c.check(rule in RULES, "Unbekannte gespeicherte Lernregel.")
    reset = previous is None or force
    if reset:
        options, state, obs = [value], None, []
    else:
        options, state = list(previous["options"]), previous["state"]
        if value not in options:
            if len(options) == 2:
                # The model is binary. A third distinct observation starts a
                # new comparison with the currently selected answer as its anchor.
                options = [options[state["active"]]]
                state = None
                reset = True
            options.append(value)
        obs = [options.index(value)]
    request = (
        dict(kind="step")
        if rule == "einfach"
        else dict(kind="adapt", equal_weights=rule == "mittel")
    )
    updated = native.request(trace, before=state, observations=obs, **request)
    new = updated["state"]
    c.check(new["active"] < len(options), "Unbekannte Ausgabe der Schaltung.")
    record = dict(options=options, state=new, rule=rule)
    return record, reset


def current(record):
    return record["options"][record["state"]["active"]]


def seal(k, vect, payload):
    return sha256(k.encode("utf-8") + b"\x00" + vect + payload.encode("utf-8")).hexdigest()


def unpack(k, blob, payload, checksum):
    c.check(
        seal(k, blob, payload) == checksum and len(blob) == enc.DIM * 2, "Beschädigter Eintrag."
    )
    return json.loads(payload)


class Memory:
    def __init__(self, path, trace, create=False):
        self.trace = trace
        self.cached = None
        if path is not None:
            path = Path(path)
            c.check(
                not path.is_symlink() and (path.is_file() or create),
                "Speicher fehlt. Zuerst eine Antwort lehren.",
            )
        self.db = sqlite3.connect(":memory:" if path is None else path, timeout=10)
        try:
            self.db.execute("PRAGMA trusted_schema=OFF")
            version = pack(
                dict(
                    version=1,
                    encoder=encode.FILES,
                    trace=native.digest(trace),
                    addressing=native.digest(Path(enc.__file__)),
                )
            )
            with self.db:
                self.db.execute("BEGIN IMMEDIATE" if create else "BEGIN")
                schemas = {
                    r[0]
                    for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")
                }
                if not schemas and create:
                    self.db.execute("CREATE TABLE model(version TEXT NOT NULL)")
                    self.db.execute("INSERT INTO model VALUES (?)", (version,))
                    self.db.execute(
                        "CREATE TABLE notes(key TEXT PRIMARY KEY, vector BLOB NOT NULL, "
                        "payload TEXT NOT NULL, checksum TEXT NOT NULL) WITHOUT ROWID"
                    )
                else:
                    c.check(
                        schemas == {"model", "notes"}
                        and list(self.db.execute("SELECT version FROM model")) == [(version,)],
                        "Anderer Speichertyp, Encoder oder Änderungsregel.",
                    )
        except Exception:
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def lookup(self, k):
        row = self.db.execute(
            "SELECT vector,payload,checksum FROM notes WHERE key=?", (k,)
        ).fetchone()
        return None if row is None else unpack(k, *row)

    def store(self, question, value, encoder, force, rule=None):
        k = enc.key(question)
        vector = encoder(k)
        enc.valid(vector[None])
        blob = vector.tobytes()
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            old = self.lookup(k)
            record, reset = transition(self.trace, old, value, force, rule)
            text = pack(record)
            self.db.execute(
                "INSERT INTO notes VALUES(?,?,?,?) ON CONFLICT(key) DO UPDATE SET "
                "vector=excluded.vector,payload=excluded.payload,checksum=excluded.checksum",
                (k, blob, text, seal(k, blob, text)),
            )
        self.cached = None
        active = current(record)
        return dict(
            question=question,
            answer=active,
            source="taught" if force else "observed",
            rule=record["rule"],
            changed=old is None or current(old) != active,
            accepted=active == enc.answer(value),
            reset=reset,
        )

    def index(self, surround):
        tick = self.db.execute("PRAGMA data_version").fetchone()[0]
        if self.cached is not None and self.cached[:2] == (tick, surround):
            return self.cached[2:]
        keys, answers, rows = [], [], []
        for k, blob, payload, checksum in self.db.execute(
            "SELECT key,vector,payload,checksum FROM notes ORDER BY key"
        ):
            record = unpack(k, blob, payload, checksum)
            keys.append(k)
            answers.append(current(record))
            rows.append(np.frombuffer(blob, dtype="<i2"))
        bank = surround.combine(keys, np.stack(rows)) if keys else None
        self.cached = (tick, surround, bank, answers)
        return bank, answers


class Reader:
    def __init__(self, memory, encoder, binary, gate, threshold, background_path):
        self.memory = memory
        self.encoder = encoder
        self.binary = binary
        self.rules = infer.gate(gate, binary)
        self.care = care.threshold(gate, threshold)
        self.background_path = background_path
        self.surround = None

    def recall(self, question, mode="vorsichtig"):
        k = enc.key(question)
        c.check(mode in ("exakt", "vorsichtig", "weit"), "Unbekannter Modus.")
        with self.memory.db:
            self.memory.db.execute("BEGIN")
            literal = self.memory.lookup(k)
            if literal is not None:
                return dict(key=k, answer=current(literal), exact=True)
            if mode == "exakt":
                return None
            if self.surround is None:
                self.surround = background.Background(self.background_path)
            bank, answers = self.memory.index(self.surround)
        if bank is None:
            return None
        (item,) = bank.retrieve([k], self.encoder(k)[None])
        rule = self.rules["learned"]
        (score,) = native.score(self.binary, [item["x"]], rule["weights"])
        cut = rule["cut"] if mode == "weit" else self.care
        idx = background.decide(item, score, "learned", cut, len(answers))
        if idx is None or (
            mode == "vorsichtig" and not self.surround.compatible(k, bank.keys[idx])
        ):
            return None
        return dict(key=bank.keys[idx], answer=answers[idx], exact=False, potential=score, cut=cut)

    def ask(self, question, mode="vorsichtig", source=None):
        match = self.recall(question, mode)
        if match is not None and (match["exact"] or source is None):
            return dict(
                question=question,
                answer=match["answer"],
                source="exact" if match["exact"] else "similar",
                memory=match,
            )
        if source is not None:
            document = source(question)
            return dict(
                question=question,
                answer=document["answer"],
                source="document",
                document=document,
                memory=match,
            )
        return dict(question=question, answer=None, source="unknown", memory=None)
