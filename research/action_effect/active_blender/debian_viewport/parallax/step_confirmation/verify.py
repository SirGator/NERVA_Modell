"""Validate optics and input independence without running any neural model."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from unittest.mock import patch

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import capture as c, export, prepare
from ..step_transfer import verify as reference


def evidence(data, original):
    require(all(data[name] == value for name, value in c.protocol().items()), "changed capture protocol")
    require(data["export"] == fingerprint(Path(export.original.__file__))
            and data["encoding"] == export.original.optics.sources(), "changed sensor protocol")
    require(all(data[name] == original[name] for name in ("fine", "assets", "platform", "encoding")),
            "changed physical platform")
    require(set(data["scenes"]) == {f"{family}/{scene}" for family, scene in c.CASES}
            and len(set(data["scenes"].values())) == 2
            and set(data["scenes"].values()).isdisjoint(original["scenes"].values()), "invalid scene set")
    with patch.object(c.step, "CASES", c.CASES):
        require(export.original.receipts(data["sessions"]) == data["triples"], "inconsistent physical receipts")
    require(len(data["triples"]) == 32, "different trial denominator")
    pairs = {(row["before"], row["after"]) for session in data["sessions"] for row in session["rows"]}
    images = set().union(*pairs)
    require(set(data["panels"]) == images and all(len(bytes.fromhex(digest)) == 32 for digest in images),
            "missing image evidence")
    for field, sites in reference.FIELDS.items():
        require(set(data[field]) == images, "incomplete tonic codes")
        for code in data[field].values():
            reference.parent.packets(code, sites)
    effects = {tuple(effect["pair"]): effect for effect in data["phasic"]}
    require(set(effects) == pairs and len(effects) == len(data["phasic"]), "incomplete phasic codes")
    for effect in effects.values():
        reference.parent.packets(effect["pulse"], 64)
        reference.parent.packets(effect["old"], 64)
    return effects


def overlap(data, old):
    output = reference.prior.overlap(data, old)
    for field in reference.FIELDS:
        a, b = [{reference.prior.support(code) for code in archive[field].values()} for archive in (data, old)]
        largest = max(Fraction(len(x & y), len(x | y)) if x | y else Fraction(1) for x in a for y in b)
        output[field + "_max_jaccard"] = [largest.numerator, largest.denominator]
    return output


def contrasts(data, effects, steps):
    movement = {(step["scene"], step["step"]): step for step in steps}
    pairs, depth_swaps = defaultdict(list), defaultdict(list)
    for triple in data["triples"]:
        key = (triple["direction"], triple["kind"], triple["port1"])
        pairs[(triple["scene"], *key)].append(triple)
        depth_swaps[(*key, triple["port2"])].append(triple)
    require(len(pairs) == len(depth_swaps) == 16, "unbalanced physical design")
    matched, swaps = [], []
    for key, group in sorted(pairs.items()):
        short, long = sorted(group, key=lambda row: abs(c.step.DELTA[row["key2"]]))
        require([abs(c.step.DELTA[row["key2"]]) for row in (short, long)] == [2, 3], "missing paired dose")
        checks = reference.compare(data, effects, short, long)
        a, b = (movement[row["scene"], row["steps"][1]] for row in (short, long))
        scene, direction, kind, port1 = key
        matched.append({"scene": scene, "direction": direction, "kind": kind, "port1": port1,
                        "short_port2": short["port2"], "long_port2": long["port2"],
                        "short_step": a["step"], "long_step": b["step"], **checks,
                        "ab_tonic": int(all(checks[f"{role}_{field}"] for role in "ab" for field in reference.FIELDS)),
                        "c_changed": int(all(not checks[f"c_{field}"] for field in reference.FIELDS)),
                        "larger": int(a["near_px"] < b["near_px"] and a["far_px"] < b["far_px"])})
    for key, group in sorted(depth_swaps.items()):
        a, b = group
        require((a["scene"], b["scene"]) == c.step.base.SCENES, "missing depth swap")
        direction, kind, port1, port2 = key
        shared = "b" if kind == "inner" else "a"
        checks = reference.compare(data, effects, a, b)
        swaps.append({"direction": direction, "kind": kind, "port1": port1, "port2": port2, "shared": shared,
                      **checks, "role_match": int(all(checks[f"{role}_{field}"] == (role == shared)
                                                       for role in "abc" for field in reference.FIELDS))})
    return matched, swaps


def physical(data, effects):
    first, second = prepare.APPEARANCE
    span = second[0] - first[0]
    steps, series = [], []
    for session, metric in zip(data["sessions"], data["pixels"], strict=True):
        central = session["camera_positions"]["0"]
        panels = data["panels"][central]
        check = reference.parent.registration(panels)
        focal = (panels["amber"]["x"] - panels["cyan"]["x"]) / span
        require(focal > 0, "incorrect visual orientation")
        with patch.dict(reference.CENTERS, {c.FAMILY: ("cyan", "amber", span)}):
            rows = [reference.motion(data, session, row, obs, effects, focal)
                    for row, obs in zip(session["rows"], metric, strict=True)]
        require(Counter(row["kind"] for row in rows) == {"move": 48, "bound": 4, "wait": 8},
                "different physical count")
        series.append({"scene": session["scene"], "initial": central, "size_ok": check["size_ok"],
                       "texture_ok": check["texture_ok"], "focal_px": round(focal, 6),
                       "optical": sum(row["optical"] for row in rows),
                       "phasic": sum(row["phasic_ok"] for row in rows)})
        steps.extend(rows)
    return steps, series


def observe(data):
    original = c.reference()
    effects = evidence(data, original)
    steps, series = physical(data, effects)
    matched, swaps = contrasts(data, effects, steps)
    overlaps = {family: overlap(data, reference.family(original, family)) for family in c.step.FAMILIES}
    counts = {field: sum(row[field] for row in matched)
              for field in ("ab_tonic", "ab_pulse", "c_changed", "bc_pulse", "larger")}
    counts["ab_rgb"] = sum(row["a_rgb"] and row["b_rgb"] for row in matched)
    disjoint = all(not v[name] for v in overlaps.values() for name in v if not name.endswith("_max_jaccard"))
    center = len({row["initial"] for row in series}) == 1 and all(row["size_ok"] and row["texture_ok"] for row in series)
    gates = {"no_exact_archive_overlap": disjoint, "central_matched": center,
             "optics": all(row["optical"] for row in steps), "phasic": all(row["phasic_ok"] for row in steps),
             "matched_prefix": counts["ab_tonic"] == counts["ab_pulse"] == 16,
             "paired_output": counts["c_changed"] == counts["larger"] == 16 and counts["bc_pulse"] == 0,
             "depth_control": all(swap["role_match"] for swap in swaps)}
    distances = {}
    for size in (2, 3):
        group = [row for row in steps if row["actual"] == size]
        distances[str(size)] = {"n": len(group),
                                **{name: round(mean(row[name] for row in group), 5) for name in ("near_px", "far_px")}}
    output = {"sessions": series, "images": len(data["panels"]), "pairs": len(effects), "matches": counts,
              "gates": gates, "overlap": overlaps, "step_distance_px": distances,
              "maximum_optic_error_px": max(row["max_error_px"] for row in steps),
              "physical_repeats": dict(Counter(row["kind"] for row in steps))}
    return {"steps.csv": steps, "matched.csv": matched, "swaps.csv": swaps}, output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "verify"))
    args = parser.parse_args()
    outputs, stats = observe(runner.load(c.ARCHIVE))
    result = c.ARCHIVE.parent / "summary.json"
    if args.command == "record":
        require(not result.exists(), "preserve prior results")
        runner.save(result, stats)
        for name, rows in outputs.items():
            write(result.parent / name, rows)
    require(runner.load(result) == stats, "changed measurements")
    with TemporaryDirectory() as work:
        for name, rows in outputs.items():
            path = Path(work) / name
            write(path, rows)
            require(path.read_bytes() == (result.parent / name).read_bytes(), "changed table")
    print(stats)
