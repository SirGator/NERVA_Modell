"""Recalled primitives. This file contains no machine programs or phase labels."""
from functools import lru_cache
import json
from pathlib import Path

from .. import language
from ..engine import digest
from ..lab.session import library

NAMES = ("keep", "load", "add", "grid", "steps", "transpose", "ruler", "inverted")
CAPACITY = 15


class Operations:
    def __init__(self):
        path = Path(__file__).resolve().parents[1] / "lab/frozen/revised.json"
        saved = json.loads(path.read_text())
        self.programs = library(saved)
        self.fingerprint = digest(self.programs)

    @lru_cache(maxsize=256)
    def predict(self, state, x):
        args = (state, x)
        p = self.programs
        values = (state, x, state + x,
                  language.number(p["grid"], args),
                  language.number(p["steps"], args),
                  language.number(p["steps"], (x, state)),
                  language.sequence(p["ruler"], args),
                  language.sequence(p["inverted"], args))
        return tuple(min(CAPACITY, n) for n in values)
