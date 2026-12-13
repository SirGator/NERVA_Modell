"""E9a development control. Test a receptor for each self-observed sensory pattern."""
import argparse
import json
from pathlib import Path
import subprocess

from echo.audit import require
from observatory import journal
from . import fields, visual

FEATURES = ("position", "joint", "separate")
CONTROLS = ("delta", "no_self", "inverted", "frozen")


def recognize(effects, size):
    # Sort by sensory channel pattern, independent of motor wiring.
    prototypes = sorted(set(map(tuple, effects)))
    require(len(prototypes) == len(effects) and all(prototypes), "calibration collision")
    return {p: size+i for i, p in enumerate(prototypes)}


def project(feature, cells, signal, prototypes):
    require(feature in FEATURES, "unknown encoding")
    token = prototypes.get(tuple(signal))
    if token is None or feature == "position":
        return cells
    if feature == "joint":
        return cells+[token]
    return [token]


def calibration(lab, guest, rect, effects):
    folder = lab/"08"/guest
    meta = json.loads((folder/"meta.json").read_text())
    blank = fields.image(folder, meta["blank"])
    sense = visual.channels(folder)
    positions = {}
    for key in meta["templates"]:
        signal = tuple(sense(meta["blank"], key))
        positions[signal] = fields.encode(blank, fields.image(folder, key), rect)
    require(set(positions) == set(map(tuple, effects)), "unmatched calibration response")
    return positions


def episode(rows, effects, size, codes, positions, arm, feature, control):
    require(control in CONTROLS, "unknown control")
    rule = "delta" if control == "no_self" else control
    request, probes = visual.episode(rows, effects, arm, rule)
    proto = recognize(effects, size)
    extended = {r["stimulus"]: project(feature, codes[r["stimulus"]], r["net"]["views"][1], proto)
                for r in rows}
    fields.prepare(request, rows, "pairs", size+len(proto), extended, arm)
    if control != "no_self":
        request["lessons"][:0] = [dict(cue=project(feature, positions[p], p, proto), effect=list(p))
                                   for p in proto]
    return request, probes


def evaluate(lab, binary):
    result = dict(binary=journal.fingerprint(binary), guests={})
    for guest in visual.GUESTS:
        rows, mapping, effects, hashes = visual.recording(lab, guest)
        rect, size, codes = fields.field_codes(lab, guest, rows)
        positions = calibration(lab, guest, rect, effects)
        runs = {}
        for arm in visual.mixed.ARMS:
            runs[arm] = {}
            for feature in FEATURES:
                trials = {}
                for control in CONTROLS:
                    request, probes = episode(rows, effects, size, codes, positions, arm, feature, control)
                    reply = json.loads(subprocess.check_output([binary], input=journal.compact(request)+"\n",
                                                               text=True))
                    error = visual.verify(fields.expanded(request), reply)
                    keys = [None if r["port"] is None else mapping[r["port"]] for r in reply["probes"]]
                    trials[control] = dict(scores=visual.scores(probes, keys), error=error, output=reply)
                runs[arm][feature] = trials
        result["guests"][guest] = dict(hashes=hashes, runs=runs)
    require(journal.fingerprint(binary) == result["binary"], "binary changed")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.lab.resolve(), args.binary.resolve()), allow_nan=False, indent=2))
