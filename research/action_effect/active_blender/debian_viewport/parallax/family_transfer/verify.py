"""Verify acquisition separation, geometry and the sensor-identical A or B controls."""

import argparse
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import capture as c, export
from .. import verify as parent

FIELDS = parent.FIELDS


def validate(data):
    original = c.reference()
    require(data["sources"] == c.sources() and data["schedule"] == list(c.ACTIONS) and
            data["training"] == c.TRAINING and data["operator"] == original["operators"]["translation"] and
            data["export"] == fingerprint(Path(export.__file__)) and data["encoding"] == export.optics.sources(),
            "transfer protocol changed")
    require(all(data[name] == original[name] for name in ("fine", "assets", "step", "platform", "encoding")) and
            set(data["scenes"]) == set(c.base.SCENES) and len(set(data["scenes"].values())) == 2 and
            set(data["scenes"].values()).isdisjoint(original["scenes"].values()), "reference mismatch")
    require(data["triples"] == export.triples(data["sessions"]), "triples disconnected from measured history")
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
    return original, effects


def code(events):
    return tuple(map(tuple, events))


def support(events):
    return frozenset(i for _, i in events)


def overlap(data, old):
    result = {"rgb": len(data["panels"].keys() & old["panels"].keys())}
    for name in FIELDS:
        for label, func in (("timed", code), ("support", support)):
            a, b = [set(map(func, table[name].values())) for table in (data, old)]
            result[name + "_" + label] = len(a & b)
    return result


def compare(data, effects):
    rows = []
    for a, b in zip(data["triples"][:4], data["triples"][4:], strict=True):
        require((a["kind"], a["key"], a["steps"]) == (b["kind"], b["key"], b["steps"]) and
                a["scene"] == "near_left" and b["scene"] == "near_right", "unmatched crossing")
        wanted = "b" if a["kind"] == "inner" else "a"
        info = {"kind": a["kind"], "direction": a["key"], "first_step": a["steps"][0],
                "second_step": a["steps"][1]}
        for role in "abc":
            i, j = a[role], b[role]
            result = info | {"role": role, "expected_same": int(role == wanted),
                             "near_left": i, "near_right": j, "rgb": int(i == j)}
            for field in FIELDS:
                u, v = data[field][i], data[field][j]
                result[field] = int(u == v)
                result[field + "_support"] = int(support(u) == support(v))
            result["tonic_match"] = int(all(result[k] == result["expected_same"] for k in FIELDS))
            result["same_following_pulse"] = None
            if role in "ab":
                other = "b" if role == "a" else "c"
                result["same_following_pulse"] = int(effects[i, a[other]]["pulse"] == effects[j, b[other]]["pulse"])
            rows.append(result)
    return rows


def motion(session, row, obs, data, effects, focal):
    # The panels have swapped sides. Positive camera displacement moves the image to the left.
    scene = session["scene"]
    a, b = row["before_pose"], row["after_pose"]
    i, j = row["before"], row["after"]
    effect = effects[i, j]
    ref = session["camera_positions"][str(b)]
    require(row["step"] == obs["step"] and obs["changed_pixels"] == effect["pixels"] and
            (i == j) == (effect["pixels"] == 0) == (obs["max_channel_step"] == 0) and
            (ref == j) == (obs["different_pixels_from_first_view"] == 0) == (obs["max_channel_from_first_view"] == 0),
            "mismatched pixel evidence")
    result = {"scene": scene, "step": row["step"], "key": row["key"], "a": a, "b": b,
              "kind": "wait" if row["key"] == "wait" else "move" if a != b else "bound",
              "display_us": row["display_us"], "changed_pixels": effect["pixels"],
              "repeat_pixels": obs["different_pixels_from_first_view"], "repeat_channel": obs["max_channel_from_first_view"],
              "tonic8": len(data["coarse"][i]), "tonic32": len(data["stimuli"][i]),
              "old": len(effect["old"]), "pulse": len(effect["pulse"]),
              "phasic_ok": int(bool(effect["pulse"]) == (a != b))}
    shifts, errors, optical = {}, [], True
    for index, name in enumerate(parent.PANELS):
        source, target = data["panels"][i][name], data["panels"][j][name]
        z = 4 if (name == "amber") == (scene == "near_left") else 8
        dx, dy = (target[k] - source[k] for k in ("x", "y"))
        expected = -(b - a) * c.base.STEP * focal / z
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


def evaluate(data):
    old, effects = validate(data)
    cross = compare(data, effects)
    steps, series = [], []
    for session, metric in zip(data["sessions"], data["pixels"], strict=True):
        first = session["camera_positions"]["0"]
        central = data["panels"][first]
        sizes = parent.registration(central)
        # Reuse only the size and texture checks, recalibrate with this scene's geometry.
        focal = (central["cyan"]["x"] - central["amber"]["x"]) / 0.30
        require(focal > 0 and central["amber"]["y"] < central["cyan"]["y"], "incorrect panel orientation")
        rows = [motion(session, row, obs, data, effects, focal)
                for row, obs in zip(session["rows"], metric, strict=True)]
        moves = [r for r in rows if r["kind"] == "move"]
        require([sum(r["kind"] == k for r in rows) for k in ("move", "bound", "wait")] == [12, 2, 5],
                "different denominator")
        stable = all(data[name][row["after"]] == data[name][session["camera_positions"][str(row["after_pose"])]]
                     for name in FIELDS for row in session["rows"])
        series.append({"scene": session["scene"], "initial": first, "size_ok": sizes["size_ok"],
                       "texture_ok": sizes["texture_ok"], "focal_px": round(focal, 6), "stable": int(stable),
                       "all_steps": len(rows), "moves": len(moves), "optical": sum(r["optical"] for r in rows),
                       "phasic": sum(r["phasic_ok"] for r in rows),
                       "mean_near_px": round(mean(r["near_px"] for r in moves), 5),
                       "mean_far_px": round(mean(r["far_px"] for r in moves), 5),
                       "max_error_px": max(r["max_error_px"] for r in moves)})
        steps.extend(rows)
    common = overlap(data, old)
    stats = {"sessions": series, "images": len(data["panels"]), "pairs": len(effects),
             "overlap": common, "disjoint_gate": not any(common[k] for k in ("rgb", "coarse_timed", "stimuli_timed")),
             "central_gate": len({r["initial"] for r in series}) == 1 and
             all(row["size_ok"] and row["texture_ok"] for row in series),
             "tonic_gate": all(r["tonic_match"] for r in cross) and all(s["stable"] for s in series),
             "optical_gate": all(r["optical"] for r in steps), "phasic_gate": all(r["phasic_ok"] for r in steps),
             "equal_rgb_on_shared_role": sum(r["rgb"] for r in cross if r["expected_same"]),
             "expected_shared_roles": sum(r["expected_same"] for r in cross)}
    return {"steps.csv": steps, "roles.csv": cross, "sessions.csv": series}, stats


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
