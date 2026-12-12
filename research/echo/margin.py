"""Measure the assumptions of Research.EchoMargin using a passive terminal replay."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import struct
import subprocess
import tempfile

from .audit import require
from .run import BINARY, KEYS, circuit
from observatory import journal


def exact(value):
    # All published amplitudes in this circuit are binary32.
    return Fraction(struct.unpack("<f", struct.pack("<f", value))[0])


def projection(graph):
    weights = [{} for _ in KEYS]
    anchors = []
    for source, target, weight, plastic, delay in graph["edges"]:
        require(delay == 10 and 0 <= target < len(KEYS), "unexpected projection")
        if plastic:
            require(0 <= source < 1152 and source not in weights[target], "invalid support")
            weights[target][source] = exact(weight)
        else:
            require(source == 1152 + target, "invalid copy edge")
            anchors.append(target)
    require(sorted(anchors) == list(range(len(KEYS))), "missing anchors")
    return weights


def response(net, weights, noise):
    active = set(net["active"])
    require(len(active) <= 80 and net["edges"] == list(map(len, weights))
            and not (net["movement"] or net["formed"] or net["removed"]), "invalid frozen volley")
    require({cell for t, cell in net["spikes"]} == active and len(net["spikes"]) == len(active)
            and all(t == net["start"]+(42000 if noise else 0) for t, _ in net["spikes"]),
            "unexpected spike")
    drive = [sum((p[i] for i in active.intersection(p)), Fraction()) for p in weights]
    measured = [exact(v) for v in net["drive"]]
    return active, drive, measured


def inspect(folder, binary=BINARY):
    meta = json.loads((folder / "meta.json").read_text())
    require(meta.get("completed") and meta["hashes"]["journal.jsonl"] ==
            journal.fingerprint(folder / "journal.jsonl"), "incomplete or altered run")
    rows = list(journal.entries(folder))
    history = [r for r in rows if r["phase"] == "practice"]
    probes = rows[len(history):]
    noise = meta.get("noise", False)
    table = KEYS if meta["layout"] == "normal" else KEYS[::-1]
    require(len(probes) == 52 and all(r["expected"] in KEYS for r in probes), "unexpected test")
    with tempfile.TemporaryDirectory() as temp:
        state = Path(temp) / "frozen-boundary.nvm"
        with circuit(binary, depression=meta.get("depression", 0.04),
                     noise_seed=meta["seed"] if noise else None, noise_steps=len(history),
                     save=state, save_at=len(history)) as (query, _):
            for r in history:
                if noise:
                    require(query.exploration() == r["noise"], "different exploration")
                pair = []
                for key in ("before", "after"):
                    path = Path(temp) / (r[key]+".ppm")
                    if not path.exists():
                        journal.restore_frame(folder, r[key], path)
                    pair.append(path)
                require(query(*pair, r["port"]) == r["net"], "different learning trajectory")
        graph = json.loads(subprocess.check_output([binary, "--inspect", state]))
    require(graph["next"] == probes[0]["net"]["start"], "wrong boundary")
    weights = projection(graph)
    trained = [set() for _ in KEYS]
    for r in history:
        if r["port"] is not None:
            trained[r["port"]].update(r["net"]["active"])
    require([set(p) for p in weights] == trained, "growth differs from activated supports")
    values = [w for p in weights for w in p.values()]
    lo, hi = min(values), max(values)
    require(0 <= lo <= hi <= 1, "weight bounds")
    errors, worst, actual = [], [], []
    for r in probes:
        net = r["net"]
        active, drive, measured = response(net, weights, noise)
        counts = [len(active.intersection(p)) for p in weights]
        errors.extend(abs(x-y) for x, y in zip(drive, measured, strict=True))
        target = table.index(r["expected"])
        others = [p for p in range(len(KEYS)) if p != target]
        worst.append(lo*counts[target] - hi*max(counts[p] for p in others))
        actual.append(measured[target] - max(measured[p] for p in others))
    epsilon = max(errors)
    return dict(seed=meta["seed"], layout=meta["layout"], edges=len(values),
                lower=float(lo), upper=float(hi), max_error=float(epsilon),
                sufficient=sum(v > 2*epsilon for v in worst), min_bound=float(min(worst)),
                measured_wins=sum(m > 0 for m in actual), min_margin=float(min(actual)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    args = parser.parse_args()
    for path in args.folders:
        print(journal.compact(inspect(path)), flush=True)
