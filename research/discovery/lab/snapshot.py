"""Read-only loading of the four frozen sessions for external checks."""
from hashlib import sha256
import json
from pathlib import Path

from ..engine import digest
from . import combine, conjectures, relations, session


class Snapshot:
    def __init__(self, path):
        folder = Path(path)
        data = {}
        sums = []
        for name in ("extension", "initial", "law", "revised"):
            content = (folder / f"{name}.json").read_bytes()
            data[name] = json.loads(content)
            sums.append(f"{sha256(content).hexdigest()}  {name}.json\n")
        manifest = "".join(sums).encode()
        if manifest != (folder / "SHA256SUMS").read_bytes():
            raise ValueError("the frozen session changed")
        self.fingerprint = sha256(manifest).hexdigest()
        revised = data["revised"]
        if revised["parent"] != digest(data["initial"]):
            raise ValueError("incorrect parent")
        self.library = session.library(revised)
        self.space, self.program = combine.recover(revised, data["extension"])
        self.equations, self.terms = conjectures.recover(revised, data["law"])
        self.rules = list(relations.rules(data["extension"]["implications"]))
