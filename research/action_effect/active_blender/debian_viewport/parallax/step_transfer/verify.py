"""External controls for step magnitude, signed rays and signal reuse."""

import argparse
from collections import defaultdict
from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import capture as c, export
from .. import verify as parent
from ..family_transfer import verify as prior

FIELDS = parent.FIELDS
CENTERS = {"source": ("cyan", "amber", 0.324), "heldout": ("amber", "cyan", 0.354)}


def validate(data):
    original = c.prior.reference()
    require(fingerprint(c.prior.ARCHIVE) == c.PREVIOUS and all(data[k] == v for k, v in c.sources().items()) and
            data["export"] == fingerprint(Path(export.__file__)) and data["encoding"] == export.optics.sources(),
            "transfer protocol changed")
    old = runner.load(c.prior.ARCHIVE)
    require(all(data[n] == original[n] == old[n] for n in ("fine", "assets", "platform", "encoding")) and
            set(data["scenes"]) == {f"{f}/{s}" for f, s in c.CASES} and
            len(set(data["scenes"].values())) == 4 and
            all(set(data["scenes"].values()).isdisjoint(x["scenes"].values()) for x in (old, original)),
            "changed physical platform or reused scene")
    require(export.receipts(data["sessions"]) == data["triples"], "triples disconnected from measured history")
    pairs = {(r["before"], r["after"]) for session in data["sessions"] for r in session["rows"]}
    images = set().union(*pairs)
    require(set(data["panels"]) == images and all(len(bytes.fromhex(d)) == 32 for d in images),
            "missing image evidence")
    for field, sites in FIELDS.items():
        require(set(data[field]) == images, "incomplete tonic codes")
        for code in data[field].values():
            parent.packets(code, sites)
    effects = {tuple(e["pair"]): e for e in data["phasic"]}
    require(set(effects) == pairs and len(effects) == len(data["phasic"]), "incomplete phasic codes")
    for effect in data["phasic"]:
        for name in ("pulse", "old"):
            parent.packets(effect[name], 64)
    return original, old, effects


def family(data, group):
    images = {r[k] for s in data["sessions"] if s["family"] == group for r in s["rows"] for k in ("before", "after")}
    return {f: {d: data[f][d] for d in images} for f in ("panels", *FIELDS)}


def gaps(data, original, old):
    src, test = (family(data, name) for name in c.FAMILIES)
    return {"source_vs_heldout": prior.overlap(src, test),
            **{name + "_vs_" + label: prior.overlap(part, ref)
               for name, part in zip(c.FAMILIES, (src, test), strict=True)
               for label, ref in (("original", original), ("previous", old))}}


def motion(data, session, row, obs, effects, focal):
    family, scene = session["family"], session["scene"]
    on_left = CENTERS[family][0]
    a, b = row["before_pose"], row["after_pose"]
    i, j = row["before"], row["after"]
    effect = effects[i, j]
    ref = session["camera_positions"][str(b)]
    require(row["step"] == obs["step"] and obs["changed_pixels"] == effect["pixels"] and
            (i == j) == (effect["pixels"] == 0) == (obs["max_channel_step"] == 0) and
            (ref == j) == (obs["different_pixels_from_first_view"] == 0) == (obs["max_channel_from_first_view"] == 0),
            "changed pixel evidence")
    key = row["key"]
    result = {"family": family, "scene": scene, "step": row["step"], "key": key,
              "port": None if key == "wait" else c.PORTS.index(key), "a": a, "b": b,
              "kind": "wait" if key == "wait" else "move" if a != b else "bound",
              "requested": abs(c.DELTA[key]), "actual": abs(b-a),
              "display_us": row["display_us"], "elapsed_us": row["elapsed_us"],
              "changed_pixels": effect["pixels"], "repeat_pixels": obs["different_pixels_from_first_view"],
              "repeat_channel": obs["max_channel_from_first_view"], "old": len(effect["old"]),
              "pulse": len(effect["pulse"]), "phasic_ok": int(bool(effect["pulse"]) == (a != b))}
    shifts, errors, optical = {}, [], True
    for index, name in enumerate(parent.PANELS):
        source, target = data["panels"][i][name], data["panels"][j][name]
        z = 4 if (name == on_left) == (scene == "near_left") else 8
        dx, dy = (target[k] - source[k] for k in ("x", "y"))
        expected = -(b-a) * c.UNIT * focal / z
        require(abs(obs["marker_dx_px"][index] - dx) <= 0.000006, "changed external observer")
        errors.append(abs(dx - expected))
        optical &= (abs(dy) < 2 and errors[-1] <= 1.5) if a != b else max(abs(dx), abs(dy)) < 1
        shifts[z] = abs(dx)
        for k, v in (("dx", dx), ("dy", dy), ("expected_dx", expected)):
            result[name + "_" + k] = round(v, 6)
    ratio = shifts[4] / shifts[8] if shifts[8] > 0 else None
    if a != b:
        optical &= ratio is not None and 1.8 <= ratio <= 2.2
    return result | {"near_px": round(shifts[4], 6), "far_px": round(shifts[8], 6),
                     "ratio": None if a == b or ratio is None else round(ratio, 6),
                     "max_error_px": round(max(errors), 6), "optical": int(optical)}


def compare(data, effects, a, b):
    result = {}
    for role in "abc":
        x, y = a[role], b[role]
        result[role + "_rgb"] = int(x == y)
        for field in FIELDS:
            u, v = data[field][x], data[field][y]
            result[role + "_" + field] = int(u == v)
            result[role + "_" + field + "_support"] = int(prior.support(u) == prior.support(v))
    for which in ("ab", "bc"):
        p, q = (effects[t[which[0]], t[which[1]]] for t in (a, b))
        for mode in ("pulse", "old"):
            result[which + "_" + mode] = int(p[mode] == q[mode])
    return result


def contrasts(data, effects, steps):
    measured = {(r["family"], r["scene"], r["step"]): r for r in steps}
    pairs, depths = defaultdict(list), defaultdict(list)
    for t in data["triples"]:
        pairs[t["family"], t["scene"], t["direction"], t["kind"], t["port1"]].append(t)
        depths[t["family"], t["direction"], t["kind"], t["port1"], t["port2"]].append(t)
    require(len(pairs) == len(depths) == 32, "unbalanced controls")
    matched, swaps = [], []
    for (f, s, d, k, p), group in sorted(pairs.items()):
        short, long = sorted(group, key=lambda a: abs(c.DELTA[a["key2"]]))
        require([abs(c.DELTA[t["key2"]]) for t in (short, long)] == [2, 3], "missing paired dose")
        x, y = (measured[f, s, t["steps"][1]] for t in (short, long))
        checks = compare(data, effects, short, long)
        matched.append({"family": f, "scene": s, "direction": d, "kind": k, "port1": p,
                        "short_port2": short["port2"], "long_port2": long["port2"],
                        "short_step": x["step"], "long_step": y["step"], **checks,
                        "ab_tonic": int(all(checks[r+"_"+name] for name in FIELDS for r in "ab")),
                        "ab_rgb": int(checks["a_rgb"] and checks["b_rgb"]),
                        "c_changed": int(all(not checks["c_"+name] for name in FIELDS)),
                        "larger": int(x["near_px"] < y["near_px"] and x["far_px"] < y["far_px"])})
    for (f, d, k, p, q), group in sorted(depths.items()):
        a, b = group
        require((a["scene"], b["scene"]) == c.base.SCENES, "missing depth swap")
        same = "b" if k == "inner" else "a"
        checks = compare(data, effects, a, b)
        swaps.append({"family": f, "direction": d, "kind": k, "port1": p, "port2": q, "shared": same, **checks,
                      "role_match": int(all(checks[r+"_"+name] == (r == same) for r in "abc" for name in FIELDS))})
    return matched, swaps


def evaluate(data):
    original, old, effects = validate(data)
    steps, series, timing = [], [], []
    for session, metric in zip(data["sessions"], data["pixels"], strict=True):
        first, name = session["camera_positions"]["0"], session["family"]
        central = data["panels"][first]
        sizes = parent.registration(central)
        left, right, span = CENTERS[name]
        focal = (central[right]["x"] - central[left]["x"]) / span
        require(focal > 0, "incorrect visual orientation")
        rows = [motion(data, session, row, obs, effects, focal)
                for row, obs in zip(session["rows"], metric, strict=True)]
        require([sum(r["kind"] == k for r in rows) for k in ("move", "bound", "wait")] == [48, 4, 8],
                "different denominator")
        series.append({"family": name, "scene": session["scene"], "initial": first, "size_ok": sizes["size_ok"],
                       "texture_ok": sizes["texture_ok"], "focal_px": round(focal, 6),
                       "all_steps": len(rows), "elapsed_us": rows[-1]["elapsed_us"],
                       "optical": sum(r["optical"] for r in rows), "phasic": sum(r["phasic_ok"] for r in rows),
                       "max_error_px": max(r["max_error_px"] for r in rows)})
        for category, size in (("move", 2), ("move", 3), ("bound", 2), ("bound", 3), ("wait", 0)):
            group = [r for r in rows if r["kind"] == category and r["requested"] == size]
            times = [r["display_us"] for r in group]
            timing.append({"family": name, "scene": session["scene"], "kind": category, "requested": size,
                           "n": len(group), "min_us": min(times), "median_us": median(times), "max_us": max(times),
                           "near_px": round(mean(r["near_px"] for r in group), 5),
                           "far_px": round(mean(r["far_px"] for r in group), 5)})
        steps.extend(rows)
    matched, swaps = contrasts(data, effects, steps)
    overlap = gaps(data, original, old)
    stats = {"sessions": series, "images": len(data["panels"]), "pairs": len(effects), "overlap": overlap,
             "disjoint_gate": all(not v[k] for v in overlap.values() for k in ("rgb", "coarse_timed", "stimuli_timed")),
             "central_gate": all(len({r["initial"] for r in series if r["family"] == f}) == 1 for f in c.FAMILIES)
             and all(r["size_ok"] and r["texture_ok"] for r in series),
             "optical_gate": all(r["optical"] for r in steps), "phasic_gate": all(r["phasic_ok"] for r in steps),
             "depth_gate": all(r["role_match"] for r in swaps),
             "prefix_gate": all(r["ab_tonic"] and r["ab_pulse"] for r in matched),
             "output_gate": all(r["larger"] and r["c_changed"] and not r["bc_pulse"] for r in matched),
             "matches": {field: sum(r[field] for r in matched) for field in
                         ("ab_tonic", "ab_rgb", "ab_pulse", "c_changed", "bc_pulse", "larger")}}
    return {"steps.csv": steps, "sessions.csv": series, "timing.csv": timing,
            "matched.csv": matched, "swaps.csv": swaps}, stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    args = parser.parse_args()
    outputs, stats = evaluate(runner.load(c.ARCHIVE))
    result = c.RESULTS / "summary.json"
    if args.command == "write":
        require(not result.exists(), "preserve prior results")
        runner.save(result, stats)
        for name, rows in outputs.items():
            write(c.RESULTS / name, rows)
    require(runner.load(result) == stats, "changed measurements")
    with TemporaryDirectory() as work:
        for name, rows in outputs.items():
            path = Path(work) / name
            write(path, rows)
            require(path.read_bytes() == (c.RESULTS / name).read_bytes(), "changed table")
    print(stats)
