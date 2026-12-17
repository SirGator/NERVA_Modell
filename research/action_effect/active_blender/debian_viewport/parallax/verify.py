"""Audit the measured depth swap against independent monocular projection geometry."""

import argparse
from math import atan, tan
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import capture as c, export
from ..plane.verify import packets

PANELS = ("cyan", "amber")
FIELDS = {"coarse": 64, "stimuli": 640}


def depth(scene, panel):
    return 4 if (scene == "near_left") == (panel == "cyan") else 8


def bearing(scene, condition, panel, pose):
    ray = -0.18 if panel == "cyan" else 0.18
    if condition == "translation":
        return ray - pose * c.STEP / depth(scene, panel)
    require(condition == "rotation", "unregistered manipulation")
    return tan(atan(ray) - pose * c.YAW)


def validate(data):
    export.receipts(data["sessions"])
    physical = runner.load(c.physical.HERE / "results/observations.json.gz")
    require(all(data.get(k) == v for k, v in c.sources().items()) and
            all(data[k] == physical[k] for k in ("assets", "platform")) and
            data["fine"] == export.optics.prior.SENSOR and data["encoding"] == export.sources(),
            "different hardware or sensor contract")
    require(set(data["scenes"]) == set(c.SCENES) and len(set(data["scenes"].values())) == 2,
            "missing depth intervention")
    pairs = {(r["before"], r["after"]) for s in data["sessions"] for r in s["rows"]}
    images = set().union(*pairs)
    require(set(data["panels"]) == images and all(len(bytes.fromhex(d)) == 32 for d in images),
            "missing image evidence")
    for field, sites in FIELDS.items():
        require(set(data[field]) == images, "incomplete tonic codes")
        for code in data[field].values():
            packets(code, sites)
    effects = {tuple(e["pair"]): e for e in data["phasic"]}
    require(set(effects) == pairs and len(effects) == len(data["phasic"]), "incomplete phasic codes")
    for effect in data["phasic"]:
        for name in ("pulse", "old"):
            packets(effect[name], 64)
    return effects


def registration(central):
    a, b = [central[p] for p in PANELS]
    focal = (b["x"] - a["x"]) / 0.36
    sizes = [abs(a[k] - b[k]) for k in ("width", "height")]
    return {"focal_px": round(focal, 6), "size_ok": int(max(sizes) <= 2),
            "texture_ok": int(all(p["size"] >= 8000 and len(p["levels"]) == 2 and
                                  p["levels"][0][0] != p["levels"][1][0] and
                                  min(count for _, count in p["levels"]) >= 1000 for p in (a, b)))}


def movement(data, session, row, obs, effects, focal):
    scene, condition = session["scene"], session["condition"]
    before, after = row["before"], row["after"]
    a, b = row["before_pose"], row["after_pose"]
    ref = session["camera_positions"][str(b)]
    edge = effects[before, after]
    require(row["step"] == obs["step"] and obs["changed_pixels"] == edge["pixels"] and
            (before == after) == (edge["pixels"] == 0) == (obs["max_channel_step"] == 0) and
            (ref == after) == (obs["different_pixels_from_first_view"] == 0) == (obs["max_channel_from_first_view"] == 0),
            "mismatched pixel evidence")
    result = {"scene": scene, "condition": condition, "step": row["step"], "key": row["key"],
              "a": a, "b": b, "kind": "wait" if row["key"] == "wait" else "move" if a != b else "bound",
              "display_us": row["display_us"], "changed_pixels": edge["pixels"],
              "repeat_pixels": obs["different_pixels_from_first_view"],
              "tonic8": len(data["coarse"][before]), "tonic32": len(data["stimuli"][before]),
              "old": len(edge["old"]), "pulse": len(edge["pulse"]), "phasic_ok": int(bool(edge["pulse"]) == (a != b))}
    shifts, errors, optical = {}, [], True
    for idx, panel in enumerate(PANELS):
        src, dst = data["panels"][before][panel], data["panels"][after][panel]
        dx, dy = (dst[k] - src[k] for k in ("x", "y"))
        expected = focal * (bearing(scene, condition, panel, b) - bearing(scene, condition, panel, a))
        error = abs(dx - expected)
        require(abs(obs["marker_dx_px"][idx] - dx) <= 0.000006, "different marker evidence")
        shifts[depth(scene, panel)] = abs(dx)
        errors.append(error)
        optical &= (abs(dy) < 2 and error <= 1.5) if a != b else max(abs(dx), abs(dy)) < 1
        for field, value in (("dx", dx), ("dy", dy), ("expected_dx", expected)):
            result[panel + "_" + field] = round(value, 6)
    ratio = shifts[4] / shifts[8] if shifts[8] > 0 else None
    diff = abs(shifts[4] - shifts[8])
    if a != b:
        optical &= (ratio is not None and 1.8 <= ratio <= 2.2) if condition == "translation" else diff <= 4
    return result | {"near_px": round(shifts[4], 6), "far_px": round(shifts[8], 6),
                     "ratio": None if a == b or ratio is None else round(ratio, 6),
                     "gap_px": round(diff, 6), "max_error_px": round(max(errors), 6), "optical": int(optical)}


def evaluate(data):
    effects = validate(data)
    steps, series, paired = [], [], []
    for session, metric in zip(data["sessions"], data["pixels"], strict=True):
        first = session["camera_positions"]["0"]
        check = registration(data["panels"][first])
        rows = [movement(data, session, row, obs, effects, check["focal_px"])
                for row, obs in zip(session["rows"], metric, strict=True)]
        moves = [r for r in rows if r["kind"] == "move"]
        require([sum(r["kind"] == k for r in rows) for k in ("move", "bound", "wait")] == [8, 2, 10],
                "different denominator")
        series.append({"scene": session["scene"], "condition": session["condition"], **check,
                       "all_steps": len(rows), "moves": len(moves), "optical": sum(r["optical"] for r in rows),
                       "phasic": sum(r["phasic_ok"] for r in rows),
                       "mean_near_px": round(mean(r["near_px"] for r in moves), 5),
                       "mean_far_px": round(mean(r["far_px"] for r in moves), 5),
                       "max_error_px": max(r["max_error_px"] for r in moves),
                       "max_gap_px": max(r["gap_px"] for r in moves)})
        steps.extend(rows)
    for condition in c.CONDITIONS:
        left, right = [s for s in data["sessions"] if s["condition"] == condition]
        for a, b in zip(left["rows"], right["rows"], strict=True):
            i, j = a["after"], b["after"]
            row = {"condition": condition, "step": a["step"], "key": a["key"], "pose": a["after_pose"],
                   "rgb": int(i == j)}
            for name in FIELDS:
                u, v = data[name][i], data[name][j]
                row[name] = int(u == v)
                row[name + "_support"] = int({addr for _, addr in u} == {addr for _, addr in v})
            row["pulse"] = int(effects[a["before"], i]["pulse"] == effects[b["before"], j]["pulse"])
            paired.append(row)
    starts = {s["rows"][0]["before"] for s in data["sessions"]}
    summary = {"sessions": series, "initial_rgb": sorted(starts), "images": len(data["panels"]),
               "pairs": len(effects), "central_gate": len(starts) == 1 and
               all(row["size_ok"] and row["texture_ok"] for row in series),
               "optical_gate": all(r["optical"] for r in steps), "phasic_gate": all(r["phasic_ok"] for r in steps),
               "rotation_gate": all(r[field] for r in paired if r["condition"] == "rotation" for field in FIELDS)}
    return {"steps.csv": steps, "paired.csv": paired, "sessions.csv": series}, summary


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
    require(runner.load(result) == stats, "changed aggregate counts")
    with TemporaryDirectory() as work:
        for name, rows in outputs.items():
            path = Path(work) / name
            write(path, rows)
            require(path.read_bytes() == (c.RESULTS / name).read_bytes(), "changed table")
    print(stats)
