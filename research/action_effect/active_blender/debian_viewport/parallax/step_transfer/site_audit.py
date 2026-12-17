"""Exploratory reconstruction of early spatial carriers, with the original B aperture."""

import argparse
from collections import Counter, defaultdict
from itertools import product
from math import exp, expm1
from struct import pack, unpack
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from .. import step_forecast as study
from ..readout import distance
from .capture import ARCHIVE, RESULTS

TILES = tuple(product(range(2, 32, 4), range(2, 20, 4)))
STEPS = (-2, -1, 1, 2)
FOCUS, NEIGHBOUR = (10, 6), (10, 10)


def pixels(site):
    return 40 * site[0] + 20, 40 * site[1] + 20


def inside(site, panel):
    x, y = pixels(site)
    return abs(x - panel["x"]) <= panel["width"] / 2 and abs(y - panel["y"]) <= panel["height"] / 2


def raster(events):
    return {(f["x"], f["y"], f["channel"], f["dx"]) for f in events}


def decode(probe):
    # Invert cohort.rs::phase for known tile and signed output offset.
    events = set()
    for magnitude, field in enumerate(("slow", "fast"), 1):
        for f in probe["early"][field]:
            tx, ty = f["x"], f["y"]
            dt = f["time_us"] - 20_300 - 600
            require(0 <= dt < 6000 and dt % 40 == 0, "off-grid early phase")
            offset = f["direction"] * magnitude
            index, channel = divmod(dt // 40, 6)
            row, col = divmod(index, 5)
            carrier = (tx + col - 2 - offset // 2, ty + row - 2, channel, offset)
            events.add(((tx, ty), carrier))
    require(len(events) == probe["cohort_audit"]["distinct_field_phases"], "phase collision")
    require({item for _, item in events} == raster(probe["forecast"]), "carrier raster mismatch")
    return events


def candidates(probe, tile):
    tx, ty = tile
    for f in probe["prefix"]:
        x, y = f["x"] + f["dx"], f["y"]
        if abs(y - ty) <= 2:
            for n in STEPS:
                if 0 <= x + n < 32 and abs(2*x + n - 2*tx) <= 4:
                    yield f["dx"], (x, y, f["channel"], n)


def receipt(probe, tile):
    # Integer proxy for the local sign and size cells, each +/-0.125, threshold 0.18.
    tx, ty = tile
    counts = Counter(f["dx"] for f in probe["outcome"]
                     if abs(2*f["x"] + f["dx"] - 2*tx) <= 4 and abs(f["y"] - ty) <= 2)
    for sign in (-1, 1):
        if counts[sign] + counts[2*sign] - counts[-sign] - counts[-2*sign] >= 2:
            difference = counts[sign] - counts[2*sign]
            if abs(difference) >= 2:
                return sign if difference > 0 else sign * 2
    return 0


def estimate(weight, confirmed):
    # Real-valued soft update with one f32 rounding. Not a checkpoint weight read.
    if confirmed:
        value = weight - (1 - weight) * expm1(-0.030 / (1 - weight))
    else:
        value = weight * exp(-0.022 / weight) if weight else 0
    return unpack("f", pack("f", value))[0]


def reconstruct(record, training, probes):
    weights = defaultdict(lambda: 0.005)
    pending = {}
    counts = defaultdict(Counter)
    for phase, cases in (("training", training), ("probes", probes)):
        for row, probe in zip(cases, record[phase], strict=True):
            port = row["motor"]
            events = decode(probe)
            active, expected = set(), set()
            gates = teachers = changes = routed = 0
            for tile in TILES:
                ready = list(candidates(probe, tile))
                teacher = receipt(probe, tile)
                teachers += bool(teacher)
                if phase == "training":
                    counts[tile, port][teacher] += 1
                for prior in {v for v, _ in ready}:
                    gates += 1
                    for n in STEPS:
                        index = tile, port, prior, n
                        old = weights[index]
                        if old >= 0.05:
                            active.add((tile, prior, n))
                        if phase == "training":
                            # Previous entry is published on the next arrival, after sending.
                            if index in pending:
                                weights[index] = estimate(old, pending[index])
                                changes += weights[index] != old
                            pending[index] = teacher == n
                for prior, item in ready:
                    if (tile, prior, item[-1]) in active:
                        expected.add((tile, item))
                        routed += 1
            native = probe["cohort_audit"]
            require(native["anchored_features"] == len(probe["prefix"]), "incomplete B anchors")
            require((native["active_teacher_fields"], native["active_routes"], native["routed_events"],
                     probe["gate_count"], probe["weight_changes"], events) ==
                    (teachers, len(active), routed, gates, changes, expected), "local reconstruction mismatch")
    return [{"pixel": pixels(tile), "port": port, "receipt_dx": dict(counts[tile, port]),
             "estimated_weight_by_next_dx": {
                 str(n): [round(weights[tile, port, prior, n], 6) for prior in STEPS] for n in (1, 2)}}
            for tile in (FOCUS, NEIGHBOUR) for port in (1, 2)]


def local_rows(labels, record, dataset):
    apertures = study.anchors(labels, dataset)
    pairs = {}
    for row, probe in zip(labels, record["probes"], strict=True):
        if row["port2"] not in (1, 2):
            continue
        key = study.pair_key(row)
        before = apertures[key]["amber"]
        after = dataset["panels"][row["c"]]["amber"]
        require([t for t in TILES if distance(*pixels(t), before) <= 100] == [FOCUS], "changed aperture")
        events = decode(probe)
        neighbour = {s for t, s in events if t == NEIGHBOUR}
        anchored = {s for s in neighbour if inside(s, before)}
        both = {s for s in anchored if inside((s[0] + s[-1], s[1]), after)}
        actual = raster(probe["outcome"])
        paired = pairs.setdefault(key, {})
        paired[row["port2"]] = {
            "early": len(events),
            "candidate_plus_one": len({s for _, s in candidates(probe, FOCUS) if s[-1] == 1}),
            "focus": sum(t == FOCUS for t, _ in events),
            "focus_late": sum((s["x"], s["y"]) == FOCUS and s["direction"] == 1
                              for field in probe["late"].values() for s in field),
            "neighbour_dx": dict(Counter(s[-1] for s in neighbour)),
            "neighbour_b100": sum(distance(*pixels(s), before) <= 100 for s in neighbour),
            "neighbour_b": len(anchored),
            "neighbour_b_observed": len(anchored & actual),
            "neighbour_b_c": len(both),
            "neighbour_b_c_observed": len(both & actual),
            "neighbour_b_y": sorted({pixels(s)[1] for s in anchored}),
        }
    require(len(pairs) == 8 and all(set(pair) == {1, 2} for pair in pairs.values()), "unpaired left probes")
    return [{"scene": scene, "kind": kind, "port1": first, "short": pair[2], "long": pair[1]}
            for (scene, kind, first, _), pair in pairs.items()]


def audit(binary):
    dataset = runner.load(ARCHIVE)
    ref = runner.load(RESULTS / "cohort_audit.json")
    require(fingerprint(ARCHIVE) == ref["archive"], "different physical source")
    families = study.prepare(dataset)
    training = study.training_cases(dataset, families["source"])
    probes = [study.spec(row, dataset) for row in families["heldout"]]
    record = study.run_native(binary.resolve(), "cohort", "intact", training, probes)
    digest = runner.digest(record)
    require(digest == ref["assays"]["cohort"]["native_sha256"], "different primary native trace")
    return {"native_sha256": digest, "training": len(training), "probes": len(probes), "prior_dx": STEPS,
            "reconstruction": reconstruct(record, training, probes),
            "heldout": local_rows(families["heldout"], record, dataset)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--write", action="store_true", help="create first archive, never overwrite")
    args = parser.parse_args()
    summary = audit(args.binary)
    output = RESULTS / "site_audit.json"
    if args.write:
        require(not output.exists(), "preserve site audit")
        runner.save(output, summary)
    require(runner.encode(summary) == runner.encode(runner.load(output)), "site replay differs")
    print("verified", summary["training"], "training and", summary["probes"], "held-out traces")
