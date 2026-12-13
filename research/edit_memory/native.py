"""Protocol with the local NERVA gate, plus an independent integer check."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess

from passage_memory import corpus as c


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def request(binary, **task):
    raw = json.dumps(task, allow_nan=False, separators=(",", ":")) + "\n"
    return json.loads(subprocess.check_output([Path(binary).resolve()], input=raw, text=True))


def score(binary, inputs, weights):
    result = request(binary, kind="score", inputs=inputs, weights=weights)
    for x, s in zip(inputs, result, strict=True):
        c.check(
            s == sum(i * j for i, j in zip(x, weights, strict=True)),
            "Schaltung und Ganzzahlkontrolle weichen ab.",
        )
    return result


def decide(record, mode, cut=None):
    if record["exact"] is not None:
        return record["exact"]
    if mode == "exact":
        return None
    if mode == "always":
        return record["semantic"]
    c.check(mode in ("cos", "mixed", "learned") and isinstance(cut, int), "Ungültige Schwelle.")
    if record[mode] < cut:
        return None
    return record["semantic" if mode == "cos" else "hybrid"]
