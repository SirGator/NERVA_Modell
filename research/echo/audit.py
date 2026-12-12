"""Reconstruct sensorimotor evidence without calling the VM or the live process."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import random
import tempfile

from observatory import journal
from .run import BINARY, KEYS, circuit, schedule

ARMS = ("plastic", "frozen", "no_copy", "late", "block", "swapped", "fixed_field")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def winner(drive):
    require(len(drive) == len(KEYS) and all(math.isfinite(x) for x in drive), "invalid drive")
    peak = max(drive)
    return drive.index(peak) if peak > 0 and drive.count(peak) == 1 else None


def verify_actions(folder, rows, meta):
    events = list(map(json.loads, (folder / "actions.jsonl").read_text().splitlines()))
    require(len(events) % 2 == 0, "missing key release")
    taps = []
    end = meta["clock"]
    for a, b in zip(events[::2], events[1::2], strict=True):
        require(a["origin"] == b["origin"] and a["type"] == b["type"] == "keys"
                and end <= a["t"] < b["t"] and a["values"] and not b["values"], "bad key transition")
        taps.append((a["origin"], a["values"], a["t"], b["t"]))
        end = b["t"]
    table = KEYS if meta["layout"] == "normal" else KEYS[::-1]
    require(meta["layout"] in ("normal", "reverse"), "unknown layout")
    cursor = 0

    def event(source, keys, start, stop):
        nonlocal cursor
        require(cursor < len(taps), "missing key tap")
        origin, actual, down, up = taps[cursor]
        require(source == origin and actual == keys and start <= down <= up <= stop,
                f"timing or key mismatch at tap {cursor}")
        cursor += 1

    last = meta["clock"]
    noise = meta.get("noise", False)
    if noise:
        processes = [i for i in range(1, len(rows)) if rows[i]["pid"] != rows[i-1]["pid"]]
        require(processes == [312] and meta["restart_at"] == 312, "restart boundary")
        require(journal.fingerprint(folder / "midway.nvm") == meta["checkpoint"], "changed checkpoint")
    for i, ((phase, index), row) in enumerate(zip(schedule(meta["seed"], noise), rows, strict=True)):
        require(row["i"] == i, "row order")
        practice = phase == "practice"
        net = row["net"]
        origin = "exploration" if practice else "extern"
        lower = row["t"]
        if noise and practice:
            origin = "spontaneous"
            index = winner(row["noise"]["drive"])
            require(row["noise"]["choice"] == index, "spontaneous readout")
            lower = row["proposed"]
            require(row["t"] <= lower <= row["seen"], "decision time")
        port = index if practice else net["choice"]
        require(port is None or type(port) is int and 0 <= port < len(KEYS), "invalid port")
        if not practice:
            require(winner(net["drive"]) == port, "test readout")
        expected = None if practice else KEYS[index]
        sent = None if port is None else table[port]
        require((row["phase"], row["expected"], row["sent"], row["port"]) ==
                (phase, expected, sent, port), f"schedule or readout at {i}")
        require(last <= row["t"] <= row["seen"] <= row["decided"] <= row["captured"], "observation order")
        if i and phase != rows[i-1]["phase"]:
            for _ in range(5 if phase == "shift" else 3):
                event("extern", ["spc"] if phase == "shift" else ["ctrl", "minus"], last, row["t"])
        if not practice or sent is not None:
            event(origin, [sent if practice else expected], lower, row["seen"])
            event("extern", ["backspace"], row["decided"], row["captured"])
        if not practice and sent:
            event("neuronal", [sent], row["decided"], row["captured"])
            event("extern", ["backspace"], row["captured"],
                  rows[i+1]["t"] if i+1 < len(rows) else end)
        last = row["captured"]
        require(net["start"] == 50000*i+1 and net["end"] == 50000*(i+1), "simulation gap")
        if not practice:
            require(not (net["formed"] or net["removed"] or net["movement"]), "plastic test")
    require(cursor == len(taps), "extra inputs")
    return len(taps)


def summarize(rows, codes):
    result = {}
    for phase in ("shift", "zoom"):
        pairs = [(r["expected"], k) for r, k in zip(rows, codes, strict=True) if r["phase"] == phase]
        require(sorted(x for x, _ in pairs) == list(KEYS), "test does not cover keyboard")
        result[phase] = dict(correct=sum(x == y for x, y in pairs), silent=sum(y is None for x, y in pairs),
                             outputs="".join(y or "-" for x, y in sorted(pairs)))
    return result


def audit(folder, binary=BINARY, arms=ARMS, settings=None):
    meta = json.loads((folder / "meta.json").read_text())
    require(meta.get("completed"), "incomplete experiment")
    if settings is None:
        require(journal.fingerprint(binary) == meta["binary"], "use the archived binary")
    for filename in ["journal.jsonl", "clock.jsonl", "actions.jsonl", "guest.mp4"]:
        require(meta["hashes"][filename] == journal.fingerprint(folder / filename), filename)
    rows = list(journal.entries(folder))
    taps = verify_actions(folder, rows, meta)
    table = KEYS if meta["layout"] == "normal" else KEYS[::-1]
    rng = random.Random(meta["seed"] + 991)
    counts = defaultdict(Counter)
    practice = defaultdict(set)
    noise = meta.get("noise", False)
    exposures = Counter()
    for r in rows:
        phase = r["phase"]
        counts[phase]["observations"] += 1
        counts[phase]["visible_change"] += r["before"] != r["after"]
        counts[phase]["stimulus_matches_answer"] += r["after"] == r["answer"]
        counts[phase]["returned_to_start"] += r["before"] == r["answer"]
        if phase == "practice" and r["port"] is not None:
            exposures[r["port"]] += 1
            practice[r["port"]].add(tuple(r["net"]["active"]))
        if phase != "practice":
            counts[phase]["pixel_key_disagreement"] += (
                (r["expected"] == r["sent"]) != (r["after"] == r["answer"]))
    if not noise:
        require(len(practice) == 26, "incomplete practice")
    with tempfile.TemporaryDirectory() as temp:
        images = {}
        for r in rows:
            for field in ("before", "after", "answer"):
                key = r[field]
                if key not in images:
                    images[key] = Path(temp) / (key + ".ppm")
                    journal.restore_frame(folder, key, images[key])

        def replay(arm):
            outputs = []
            options = settings or {"depression": meta.get("depression", 0.04)}
            steps = 208 if arm == "early" else 624
            selected = rows
            if noise:
                options = dict(options, noise_seed=meta["seed"], noise_steps=steps)
                selected = rows[:steps] + rows[624:]
            if arm == "early" and not noise:
                raise ValueError("the short exposure comparison requires spontaneous activity")
            model_arm = "plastic" if arm in ("swapped", "early") else arm
            with circuit(binary, model_arm, **options) as (query, _):
                for r in selected:
                    practicing = r["phase"] == "practice"
                    if noise and practicing:
                        proposal = query.exploration()
                        if arm in ("plastic", "early"):
                            require(proposal == r["noise"], f'noise divergence at {r["i"]}')
                    copy = r["port"] if practicing else None
                    if arm == "swapped" and copy is not None:
                        copy = len(KEYS)-1-copy
                    net = query(images[r["before"]], images[r["after"]], copy)
                    if arm == "plastic" and settings is None:
                        require(net == r["net"], f'replay diverged at {r["i"]}')
                    if not practicing:
                        require(not (net["formed"] or net["removed"] or net["movement"]), "unfrozen probe")
                    outputs.append(None if net["choice"] is None else table[net["choice"]])
            return arm, summarize(selected, outputs)

        if noise:
            arms = (*arms, "early")
        with ThreadPoolExecutor(max_workers=4) as pool:
            scores = dict(pool.map(replay, arms))
    scores["random"] = summarize(rows, [rng.choice(KEYS) for _ in rows])
    return dict(seed=meta["seed"], layout=meta["layout"], digest=meta["hashes"]["journal.jsonl"],
                binary=journal.fingerprint(binary), taps=taps, images=len(images), pixels=counts,
                exposures=[exposures[i] for i in range(len(KEYS))],
                patterns_per_port=[len(practice[i]) for i in range(len(KEYS))], scores=scores,
                totals={k: sum(r["net"][k] for r in rows) for k in ("increase", "decrease", "formed", "movement")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--binary", type=Path, default=BINARY)
    args = parser.parse_args()
    for path in args.folders:
        report = audit(path, args.binary.resolve())
        print(journal.compact(report), flush=True)
