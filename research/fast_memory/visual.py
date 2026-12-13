"""E9a offline readout. Raw cues and efference calibration only in the model input."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess

import numpy as np

from echo import mixed_audit as mixed
from echo.audit import require
from echo.command_audit import visual_change
from observatory import journal, rate_audit


GUESTS = ("7811-normal", "7813-reverse")
MODES = ("frozen", "add", "delta", "inverted")


def channels(folder):
    cache = {}
    seen = set()

    def encode(a, b):
        if (a, b) not in cache:
            for image in (a, b):
                if image not in seen:
                    with rate_audit.frame(folder, image) as frame:
                        require(frame.size == (1280, 800), "incomplete desktop")
                    seen.add(image)
            cache[a, b] = visual_change(*(folder/"frames"/(i+".png") for i in (a, b)))["sensors"]
        return cache[a, b]

    return encode


def recording(lab, guest):
    source, folder = lab/"08"/guest, lab/"09"/guest
    old, past = mixed.archive(source, journal.fingerprint(lab/"08"/"echo"))
    meta, rows = mixed.archive(folder, journal.fingerprint(lab/"08"/"echo-space"))
    table = mixed.schedule(meta, rows)
    require(all(meta[k] == old[k] for k in ("seed", "layout", "blank", "templates")),
            "different calibration environment")
    mixed.lesson.check_units(old, past)
    self_view = channels(source)
    responses = {}
    for row in past:
        if row["stage"] != "calibration" or row["port"] is None:
            continue
        mixed.lesson.verify_motor(row, table)
        seen = self_view(row["before"], row["answer"])
        require(row["before"] == old["blank"] and seen == row["net"]["consequence"]
                and responses.setdefault(row["port"], seen) == seen, "inconsistent motor effect")
    require(set(responses) == {0, 1} and responses[0] != responses[1], "incomplete calibration")
    encode = channels(folder)
    for row in rows:
        cue = encode(row["before"], row["stimulus"])
        effect = encode(row["stimulus"], row["demonstration"])
        require(row["before"] == meta["blank"] == row["after"] and
                row["net"]["views"] == [[], cue, effect] and
                bool(effect) == (row["phase"] == "lesson"), "unmatched demonstration or help in test")
    return rows, table, [responses[0], responses[1]], dict(
        training=meta["hashes"]["journal.jsonl"], calibration=old["hashes"]["journal.jsonl"])


def episode(rows, effects, arm, mode):
    """No task strings, action labels, scores, timestamps, or folder names leave this function."""
    training = [r for r in rows if r["phase"] == "lesson" and
                (r["arm"] == arm or (arm.endswith("12") and r["arm"] == arm[0]+"5"))]
    probes = [r for r in rows if r["arm"] == arm and r["phase"] == "blind"]
    lessons = [dict(cue=r["net"]["views"][1], effect=r["net"]["views"][2]) for r in training]
    require(len(probes) == 56 and len(training) == (24 if arm.endswith("12") else (9 if arm[0] == "x" else 10)),
            "incomplete episode")
    return dict(inputs=1152, effects=effects[::-1] if mode == "inverted" else effects,
                rule="delta" if mode == "inverted" else mode, lessons=lessons,
                probes=[r["net"]["views"][1] for r in probes]), probes


def winner(scores):
    peak = max(scores)
    tolerance = 1e-6 * max(1., abs(peak))
    winners = [i for i, v in enumerate(scores) if peak-v <= tolerance and peak > 1e-6]
    return winners[0] if len(winners) == 1 else None


def verify(request, response):
    """Independent double-precision matrix reference, including every pre-write response."""
    effects = request["effects"]
    weights = np.zeros((request["inputs"], len(effects)))
    errors = []

    def compare(observed, expected):
        v = np.asarray(observed)
        require(v.shape == expected.shape and np.all(np.isfinite(v)), "invalid drive")
        errors.append(float(np.max(np.abs(v-expected))))

    for lesson, actual in zip(request["lessons"], response["training"], strict=True):
        cells = lesson["cue"]
        overlap = [len(set(v) & set(lesson["effect"])) for v in effects]
        port = winner(overlap)
        require(actual["overlap"] == overlap and port is not None and actual["port"] == port,
                "demonstrated effect not recognized")
        old = weights[cells].sum(axis=0)
        compare(actual["before"], old)
        if request["rule"] != "frozen":
            target = np.eye(len(effects))[port]
            weights[cells] += (target - (old if request["rule"] == "delta" else 0))/len(cells)
        compare(actual["after"], weights[cells].sum(axis=0))
        if request["rule"] == "delta":
            compare(actual["after"], target)
    for cells, actual in zip(request["probes"], response["probes"], strict=True):
        ref = weights[cells].sum(axis=0)
        compare(actual["scores"], ref)
        require(winner(actual["scores"]) == actual["port"] == winner(ref), "readout or rounding changed choice")
    require(max(errors) < 1e-4, "voltage differs from independent reference")
    return max(errors)


def group(row):
    text = row["cue"]
    if not text.strip():
        return "spaces"
    if text in ("a", "d"):
        return "own"
    if text.strip()[0] in mixed.NEW:
        return "new"
    return "earlier"


def scores(probes, choices):
    totals, hits, silent = Counter(), Counter(), Counter()
    for r, prediction in zip(probes, choices, strict=True):
        g = group(r)
        totals[g] += 1
        hits[g] += int(g != "spaces" and r["expected"] == prediction)
        silent[g] += int(prediction is None)
    require(totals == {"new": 28, "earlier": 24, "own": 2, "spaces": 2}, "wrong evaluation population")
    return dict(new=hits["new"], earlier=hits["earlier"], own=hits["own"],
                silent_scored=sum(silent[k] for k in ("new", "earlier", "own")), silent_spaces=silent["spaces"])


def evaluate(lab, binary):
    result = dict(binary=journal.fingerprint(binary), guests={})
    for guest in GUESTS:
        rows, table, effects, hashes = recording(lab, guest)
        records = {}
        for arm in mixed.ARMS:
            records[arm] = {}
            for mode in MODES:
                request, probes = episode(rows, effects, arm, mode)
                reply = json.loads(subprocess.check_output([binary], input=journal.compact(request)+"\n", text=True))
                error = verify(request, reply)
                keys = [None if r["port"] is None else table[r["port"]] for r in reply["probes"]]
                records[arm][mode] = dict(scores=scores(probes, keys), error=error, output=reply)
            records[arm]["recorded"] = scores(probes, [r["sent"] for r in probes])
        result["guests"][guest] = dict(hashes=hashes, runs=records)
    require(journal.fingerprint(binary) == result["binary"], "binary changed during experiment")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.lab.resolve(), args.binary.resolve()), allow_nan=False, indent=2))
