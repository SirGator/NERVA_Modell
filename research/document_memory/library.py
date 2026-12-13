"""Local UTF-8 documents with stable source locations and optional vector reuse."""
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
import os
from pathlib import Path
import re
import sqlite3

import numpy as np

from passage_memory import corpus as c, encode


SUFFIXES = {".txt", ".md"}
NEWLINE = re.compile(r"\r\n|\n|\r")


def sources(paths):
    found = {}
    for path in paths:
        c.check(not path.is_symlink(), "Symbolischer Link als Quelle ausgeschlossen.")
        if path.is_file():
            c.check(path.suffix.lower() in SUFFIXES, f"{path} ist keine .txt- oder .md-Datei.")
            found.setdefault(path.resolve(), path)
            continue
        c.check(path.is_dir(), f"Quelle fehlt oder ist keine normale Datei. {path}")
        def fail(error):
            raise error
        for base, dirs, files in os.walk(path, onerror=fail, followlinks=False):
            dirs[:] = sorted(d for d in dirs if not d.startswith(".") and
                             not (Path(base)/d).is_symlink())
            for name in sorted(files):
                f = Path(base)/name
                if (not name.startswith(".") and f.suffix.lower() in SUFFIXES and
                        not f.is_symlink() and f.is_file()):
                    found.setdefault(f.resolve(), f)
    c.check(found, "Keine .txt- oder .md-Datei gefunden.")
    return [found[key] for key in sorted(found)]


@dataclass(frozen=True)
class Source:
    path: Path
    raw: str
    offset: int

    def locate(self, row):
        start, end = self.offset+row["start"], self.offset+row["end"]
        c.check(0 <= start < end <= len(self.raw) and self.raw[start:end] == row["answer"],
                "Die Antwort lässt sich in der Quelle nicht bestätigen.")
        line = 1+sum(1 for _ in NEWLINE.finditer(self.raw, 0, start))
        last = line+sum(1 for _ in NEWLINE.finditer(self.raw, start, end))
        return dict(path=str(self.path), start=start, end=end, line=line, end_line=last)


def chunks(raw, width=240, overlap=48):
    c.check(0 <= overlap < width, "Fenster überlappen zu stark.")
    words = c.words(raw)
    for i in range(0, len(words), width-overlap):
        j = min(i+width, len(words))
        start, end = words[i][1], words[j-1][2]
        yield raw[start:end], start
        if j == len(words):
            break


def collect(paths):
    references = {}
    for path in sources(paths):
        raw = path.read_bytes().decode("utf-8")
        for text, offset in chunks(raw):
            references.setdefault(text, []).append(Source(path, raw, offset))
    c.check(references, "Alle Quellen sind leer.")
    texts = sorted(references, key=c.digest)
    return texts, [references[t] for t in texts]


class Vectors:
    """Optional content-addressed cache for sources only. Questions stay in RAM."""
    def __init__(self, encoder, folder):
        self.encoder = encoder
        self.db = None
        self.memory = lru_cache(maxsize=256)(encoder)
        if folder is not None:
            folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            version = c.digest(repr((encode.FILES, encode.WINDOW, encode.STRIDE, c.WORD.pattern,
                                      sha256(Path(encode.__file__).read_bytes()).hexdigest())))
            path = folder / ("nerva-"+version[:16]+".sqlite3")
            c.check(not path.is_symlink(), "Ungültiger Speicherpfad.")
            self.db = sqlite3.connect(path)
            self.db.execute("CREATE TABLE IF NOT EXISTS passages "
                            "(key TEXT PRIMARY KEY, digest TEXT NOT NULL, data BLOB NOT NULL)")

    def get(self, text):
        if self.db is None:
            return self.memory(text)
        key = c.digest(text)
        item = self.db.execute("SELECT digest,data FROM passages WHERE key=?", (key,)).fetchone()
        if item is not None:
            checksum, data = item
            c.check(checksum == sha256(data).hexdigest(), "Beschädigte Wortvektoren.")
            vector = np.frombuffer(data, dtype="<f2").reshape(-1,384).copy()
            c.check(vector.shape[0] == len(c.words(text)) and np.isfinite(vector).all(),
                    "Ungültige Wortvektoren.")
            return vector
        vector = self.encoder(text)
        data = vector.astype("<f2", copy=False).tobytes()
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO passages VALUES(?,?,?)",
                            (key, sha256(data).hexdigest(), data))
        return vector

    def close(self):
        if self.db is not None:
            self.db.close()
