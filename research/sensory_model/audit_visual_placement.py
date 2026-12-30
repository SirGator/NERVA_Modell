"""Rebuild sensory rates, projections and key choices independently from archived pulses."""

import json
import random
import subprocess
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack

import numpy as np

from sensory_field.inputs import read as recordings
from sensory_organization.inputs import HASHES, SOURCES
from sensory_organization.trials import digest, encode, read

from .cohort import batches, records

SEEDS = range(31620, 31644)
VIEWS = ("base", "zoom", "font", "zoom2", "joint", "bold")
NAMES = ("cortical", "hippocampal")
MODIFIERS = {58, 70, 71, 72, 73, 74, 75, 77}
TIMES = {100: "trials", 1000: "20", 5000: "100"}


@cache
def stimuli():
    fields = {}
    for source in ("still", "stimuli"):
        path = SOURCES / (source + ".json.gz")
        if sha256(path.read_bytes()).hexdigest() != HASHES[source]:
            raise ValueError("different source")
        fields[source] = recordings(path)[1]
    result = []
    for view in VIEWS:
        h = fields["stimuli"][view, "h"]["changes"]
        left = min(p % 1280 for p, _ in h) - 5
        top = min(p // 1280 for p, _ in h) - 2
        for sign in "imcxwgry":
            pixels = np.zeros((32, 32), dtype=int)
            for i, channel in fields["still"][view, sign]["changes"]:
                y, x = divmod(i, 1280)
                if (
                    not left <= x < left + 32
                    or not top <= y < top + 32
                    or len(set(channel)) != 1
                    or not 1 <= channel[0] <= 255
                    or pixels[y - top, x - left]
                ):
                    raise ValueError("unmatched RGB contrast")
                pixels[y - top, x - left] = channel[0]
            result.append(pixels.ravel().tolist())
    return result + [[0] * 1024]


def job(seed, profile):
    rng = random.Random("placement/" + str(seed))
    order = []
    for _ in range(4):
        order.extend(rng.sample([j for j in range(24) if j % 8 < 4], 12))
    return {
        "architecture": profile.capitalize(),
        "seed": seed,
        "rule": "Pair",
        "neuromodulation": False,
        "lessons": order + [48, 48],
        "pictures": stimuli(),
    }


def sensor_trains(job):
    pixels = np.array(job["pictures"], dtype=int).reshape(-1, 16, 2, 16, 2)
    rates = pixels.sum(axis=(2, 4)).astype(np.float32) / np.float32(1020)
    rates = (rates * np.float32(120)).astype(np.float64)
    phase = np.zeros((16, 16))
    previous = 0
    history = []
    for j in job["lessons"]:
        at_end = int(((phase + rates[j] * 49999) // 1000000).sum()) * 3
        history.append(at_end - previous)
        phase += rates[j] * 50000
        previous = at_end
    inputs = [3 * int(((phase + w * 49999) // 1000000).sum()) - previous for w in rates]
    return history, inputs


def keys(events):
    """ISO-105 modifiers are independent. An ordinary tie needs a unique earliest spike."""
    counts = Counter(c for c, _ in events)
    held = sorted(MODIFIERS.intersection(counts))
    ordinary = {
        c: (counts[c], -min(t for j, t in events if j == c)) for c in counts if c not in MODIFIERS
    }
    if ordinary:
        best = max(ordinary.values())
        leaders = [k for k, s in ordinary.items() if s == best]
        if len(leaders) == 1:
            held += leaders
    return held


def decode(bits):
    return unpack("<f", pack("<I", bits))[0]


def validate_graph(graph):
    if graph["processing"] != list(range(768, 1024)) or graph["visual"] != 768:
        raise ValueError("changed model size")
    groups = {"inner": defaultdict(list), "visual": defaultdict(list), "motor": defaultdict(list)}
    for index, (edge, src, dst, delay, negative, enabled) in enumerate(graph["edges"]):
        if (
            index != edge
            or not enabled
            or not 0 <= src < 1024
            or not 768 <= dst < 1129
            or not 500 <= delay <= 2000
            or (src < 768 and dst >= 1024)
        ):
            raise ValueError("different visual graph")
        name = "motor" if dst >= 1024 else "inner" if src >= 768 else "visual"
        groups[name][dst, negative].append(edge)
    if {k: sum(map(len, g.values())) for k, g in groups.items()} != {
        "inner": 1024,
        "visual": 3072,
        "motor": 840,
    }:
        raise ValueError("unmatched projection sizes")
    return groups


def positions(original, initial, groups, key, seed):
    expected = original.copy()
    report = {}
    if key.startswith("reset_"):
        side = key[6:]
        for name, rows in groups.items():
            if side in ("all", name):
                for ids in rows.values():
                    for i in ids:
                        expected[i] = initial[i]
    else:
        treatment, side = key.split("_") if key != "reference" else ("reference", "visual")
        rows = groups[side]
        report = {
            "groups": len(rows),
            "contacts": sum(map(len, rows.values())),
            "movable": sum(len(r) for r in rows.values() if len(r) > 1),
        }
        for (target, _), ids in rows.items():
            if len(ids) < 2 or treatment == "reference":
                continue
            if treatment == "mean":
                avg = sum(decode(original[i]) for i in ids) / len(ids)
                bits = unpack("<I", pack("<f", avg))[0]
                for i in ids:
                    expected[i] = bits
            else:
                jump = 1 + (seed + 3 * target) % (len(ids) - 1)
                for i, j in zip(ids, ids[jump:] + ids[:jump], strict=True):
                    expected[i] = original[j]
    report["changed"] = sum(a != b for a, b in zip(original, expected, strict=True))
    return expected, report


def panel(trials, inputs, pause, totals):
    start = 2400001 + 1000 * pause
    rows = []
    for i, (trial, n) in enumerate(zip(trials, inputs, strict=True)):
        if (
            trial["start"] != start
            or trial["end"] != start + 49999
            or trial["input"] != n
            or keys(trial["motor"]) != trial["keys"]
        ):
            raise ValueError("unmatched timing, receptor or motor response")
        row = {"keys": frozenset(trial["keys"])}
        for name, lo, hi in (("motor", 0, 105), ("core", 768, 1024)):
            events = trial[name]
            series = Counter((t, c) for c, t in events)
            if len(series) != len(events) or any(
                not start <= t <= start + 49999 or not lo <= c < hi for t, c in series
            ):
                raise ValueError("invalid or duplicate pulse")
            row[name] = series
            row[name + "_count"] = Counter(c for c, t in events)
            totals[name] += len(events)
        totals["images"] += 1
        if i == 48:
            totals["blank_active"] += bool(trial["core"] or trial["motor"] or trial["keys"])
        else:
            rows.append(row)
    return rows


def differences(a, b):
    out = Counter()
    for i, (left, right) in enumerate(zip(a, b, strict=True)):
        for field in left:
            out[field] += left[field] != right[field]
            if field in ("keys", "motor", "core") and i // 8 >= 3 and i % 8 >= 4:
                out[field + "_novel"] += left[field] != right[field]
    return out


def replay(entry, expected, totals):
    r = entry["records"]
    z = r["response"]
    seed = expected["seed"]
    profile = expected["architecture"]
    cfg = z["config"]
    if (
        r["request"] != digest(expected)
        or z["seed"] != seed
        or cfg["seed"] != seed
        or z["architecture"] != profile
        or cfg["architecture"] != profile
        or cfg["keyboard"] != "Full"
        or cfg["kind"] != "Recurrent"
        or cfg["processing_neurons"] != 256
        or not cfg["learning"]
        or cfg["neuromodulation"] != expected["neuromodulation"]
        or z["rule"] != expected["rule"]
        or any(cfg[k] for k in ("feedback", "development", "homeostasis"))
        or z["sensor"]
        != {"mode": "Rgb", "coding": "Deterministic", "max_rate_hz": 120.0, "resolution": 16}
    ):
        raise ValueError("different model configuration")
    groups = validate_graph(z["graph"])
    history, inputs = sensor_trains(expected)
    if z["frozen"]["plans"]["reference"]["weights"] != z["initial"]:
        raise ValueError("the control learned")
    answers = {}
    totals["networks"] += 1
    result = {}
    for mode in ("learned", "frozen"):
        r = z[mode]
        names = {"reference", "rotate_visual", "rotate_inner", "mean_visual", "mean_inner"}
        if mode == "learned":
            names.update({"reset_visual", "reset_inner", "reset_motor", "reset_all"})
        if (
            set(r["plans"]) != names
            or [e[0] for e in r["history"]] != history
            or (mode == "frozen" and any(e[3] for e in r["history"]))
        ):
            raise ValueError("unmatched learning or intervention")
        base = r["plans"]["reference"]["weights"]
        if len(base) != 4936 or any(not 0 <= decode(v) <= 2 for v in base):
            raise ValueError("unexpected learned weights")
        for key, d in r["plans"].items():
            if positions(base, z["initial"], groups, key, seed) != (d["weights"], d["report"]):
                raise ValueError("different placement or contact report")
            totals["contacts"] += len(base)
            for ms, tag in TIMES.items():
                if ms == 100 or key in ("reference", "reset_all"):
                    answers[mode, key, ms] = panel(d[tag], inputs, ms, totals)
            if key in ("reference", "reset_all") and len(d["rest"]) != 98:
                raise ValueError("missing interval")
        for key in names - {"reference"}:
            values = differences(answers[mode, "reference", 100], answers[mode, key, 100])
            values["changed"] = r["plans"][key]["report"]["changed"]
            result[mode + "_" + key] = values
    for ms in TIMES:
        base = answers["frozen", "reference", ms]
        for tag, key in (("learning", "reference"), ("reset", "reset_all")):
            result[f"{tag}_{ms}"] = differences(answers["learned", key, ms], base)
    result["observed"] = {
        "updates": sum(e[-1] for e in z["learned"]["history"]),
        "silent_spikes": sum(
            a + b
            for mode in ("frozen", "learned")
            for v in z[mode]["plans"].values()
            for a, b in v.get("rest", [])
        ),
    }
    return result


def judgments(starts):
    def test(profile, metric, key1, key2, minimum, wins):
        gains = []
        for r in starts.values():
            a = r[profile]
            gains.append(a[key1][metric] - a[key2][metric])
        n = len([g for g in gains if g >= 1])
        return {
            "cases": 1152,
            "gain": sum(gains),
            "wins": n,
            "passed": n >= wins and sum(gains) >= minimum,
        }

    out = {"residual": test("hippocampal", "core", "reset_100", "reset_1000", 58, 10)}
    for k in NAMES:
        out[k + "_motor"] = test(k, "motor", "learning_5000", "reset_5000", 116, 16)
        for tag in ("frozen", "learned"):
            out[k + "_" + tag] = test(
                k, "keys", tag + "_rotate_visual", tag + "_rotate_inner", 58, 16
            )
    return out


def reproduce(row, task, binary):
    actual = json.loads(subprocess.check_output([binary], input=encode(task)))
    if actual != row["records"]["response"]:
        raise ValueError("different native replay")


def audit(rows, x, binary=None):
    counters = Counter()
    starts = {}
    totals = {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        for expected, (n, group) in zip(SEEDS, batches(rows), strict=True):
            if (
                n != expected
                or len(group) != 2
                or {item["description"]["name"] for item in group} != set(NAMES)
            ):
                raise ValueError("missing or duplicate condition")
            starts[str(n)] = {}
            running = []
            for row in group:
                name = row["description"]["name"]
                task = job(n, name)
                if binary is not None:
                    running.append(pool.submit(reproduce, row, task, binary))
                counts = replay(row, task, counters)
                starts[str(n)][name] = counts
                for field, values in counts.items():
                    totals.setdefault(name, {}).setdefault(field, Counter()).update(values)
            for result in running:
                result.result()
    if starts != x["starts"] or totals != x["means"] or judgments(starts) != x["decisions"]:
        raise ValueError("different paired counts or decisions")
    if binary is not None:
        counters["identical_replays"] = counters["networks"]
    return dict(counters)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument(
        "--binary", type=Path, help="Also rerun all networks and compare their full records"
    )
    args = p.parse_args()
    print(audit(records(args.archive), read(args.estimates), args.binary))
