"""Re-export both raw sensors and audit the physical shape/depth controls."""

import argparse
from collections import Counter
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import capture as c
from .scene_spec import CASE, DEPTHS, SCENES, bearing
from .. import export as optics
from ..step_transfer import verify as reference

GRIDS = ("coarse", "stimuli")


def check_receipts(case, session):
    family, mode, placement = case
    require([session[k] for k in ("family", "mode", "placement")] == list(case)
            and "error" not in session and session["readonly"] == [True, True], "invalid physical session")
    expected = []
    for key in SCENES[family]["order"]:
        expected.extend(("down", "up", key))
        if key != "wait":
            expected.append(c.OPPOSITE[key])
    position, previous = 0, session["camera_positions"]["0"]
    for index, (key, row) in enumerate(zip(expected, session["rows"], strict=True), 1):
        target = c.live.step.endpoint(position, key)
        event = None if key == "wait" else {"event": key.upper() + "_ARROW", "pose": target}
        require(row["key"] == key and row["step"] == index and row["event"] == event
                and row["reports"] == ([] if key == "wait" else [[key], []]) and row["before"] == previous
                and (row["before_pose"], row["after_pose"]) == (position, target)
                and (row["hid_ns"] is None if key == "wait" else
                     row["operation_ns"] <= row["hid_ns"] < row["capture_ns"]), "wrong real keyboard receipt")
        position, previous = target, row["after"]
    require(position == 0, "capture did not return to center")
    for trial, key in zip(session["trials"], SCENES[family]["order"], strict=True):
        a, b, d = (session["rows"][i - 1] for i in trial["steps"])
        require(b["step"] == a["step"] + 1 and d["step"] == b["step"] + 1
                and a["key"] == "down" and b["key"] == "up" and d["key"] == key
                and trial["key"] == key and trial["port"] == c.PORTS[key]
                and [trial[k] for k in "abc"] == [a["after"], b["after"], d["after"]],
                "triplet is disconnected from the actual physical response")


def streams(data, a, b):
    row = {"rgb": a == b}
    for grid in GRIDS:
        x, y = data[grid][a], data[grid][b]
        row[grid] = x == y
        row[grid + "_support"] = reference.prior.support(x) == reference.prior.support(y)
        left, right = Counter(map(tuple, x)), Counter(map(tuple, y))
        row[grid + "_different_timed_packets"] = sum((left - right).values()) + sum((right - left).values())
    return row


def physical(data, effects, trial):
    family, mode, placement, key = (trial[k] for k in ("family", "mode", "placement", "key"))
    b, d = (data["panels"][trial[k]] for k in "bc")
    definitions = SCENES[family]["panels"]
    left, right = (spec[0] for spec in definitions)
    focal = (b[right]["x"] - b[left]["x"]) / (bearing(definitions[1]) - bearing(definitions[0]))
    require(focal > 0, "changed camera convention or overlapping objects")
    near, far = (left, right) if placement == "near_left" else (right, left)
    movement = c.live.step.DELTA[key] * c.live.step.UNIT
    delta = {name: [round(d[name][axis] - b[name][axis], 6) for axis in ("x", "y")] for name in (left, right)}
    if mode == "translation":
        predicted = {name: -movement * focal / depth for name, depth in zip((left, right), DEPTHS[placement], strict=True)}
        error = max(abs(delta[name][0] - predicted[name]) for name in (left, right))
    else:
        error = None
    if key == "wait":
        optical_ok = all(max(map(abs, values)) < 1 for values in delta.values())
    else:
        optical_ok = all(delta[name][0] * movement < 0 and abs(delta[name][1]) < 2 for name in (left, right))
        if error is not None:
            optical_ok &= error <= 1.5 and abs(delta[near][0]) > abs(delta[far][0])
    induced = effects[trial["b"], trial["c"]]["pulse"]
    visible = all(b[name]["size"] >= 8000 and min(count for _, count in b[name]["levels"]) >= 1000
                  for name in (left, right))
    return {"near": near, "far": far, "focal_px": round(focal, 6), "delta_px": delta,
            "absolute_near_px": abs(delta[near][0]), "absolute_far_px": abs(delta[far][0]),
            "maximum_optic_error_px": None if error is None else round(error, 6),
            "optical": bool(optical_ok), "full_two_tone_view": visible, "phasic_events": len(induced),
            "phasic_expected": bool(induced) == (key != "wait")}


def summarize(data, effects):
    matching, depths = [], []
    for family, mode, placement in CASE:
        key = (family, mode, placement)
        group = [t for t in data["triples"] if tuple(t[f] for f in ("family", "mode", "placement")) == key]
        first, *later = group
        scores = {role: [streams(data, first[role], another[role]) for another in later] for role in "ab"}
        matching.append({"family": family, "mode": mode, "placement": placement, "matches": scores,
                         "exact_ab_tonic": all(sub[grid] for rows in scores.values() for sub in rows for grid in GRIDS),
                         "exact_ab_rgb": all(sub["rgb"] for rows in scores.values() for sub in rows),
                         "exact_ab_phasic": len({runner.digest(effects[t["a"], t["b"]]["pulse"]) for t in group}) == 1,
                         "distinct_c_both_grids": all(len({runner.digest(data[grid][t["c"]]) for t in group}) == 3
                                                      for grid in GRIDS)})
    for family, mode in sorted({(family, mode) for family, mode, _ in CASE}):
        for key in SCENES[family]["order"]:
            a, b = [t for t in data["triples"] if (t["family"], t["mode"], t["key"]) == (family, mode, key)]
            require((a["placement"], b["placement"]) == tuple(DEPTHS), "missing paired depth contrast")
            paired = {role: streams(data, a[role], b[role]) for role in "abc"}
            depths.append({"family": family, "mode": mode, "key": key, "roles": paired,
                           "a_distinct": all(not paired["a"][grid] for grid in GRIDS),
                           "b_exact": all(paired["b"][grid] for grid in GRIDS),
                           "c_exact": all(paired["c"][grid] for grid in GRIDS),
                           "a_exact": all(paired["a"][grid] for grid in GRIDS),
                           "dominant_side_swapped": key != "wait" and a["optics"]["optical"] and b["optics"]["optical"]
                           and a["optics"]["absolute_near_px"] > a["optics"]["absolute_far_px"]
                           and b["optics"]["absolute_near_px"] > b["optics"]["absolute_far_px"]
                           and a["optics"]["near"] != b["optics"]["near"]})
    require(fingerprint(c.live.step.ARCHIVE) == c.prospective_choice.SOURCE_SHA, "reference archive changed")
    old, new = runner.load(c.live.step.ARCHIVE), c.published_reference()
    overlap = {name: reference.prior.overlap(data, target)
               for name, target in (("source", reference.family(old, "source")),
                                    ("heldout", reference.family(old, "heldout")), ("confirmation", new))}
    translation = [r for r in depths if r["mode"] == "translation"]
    rotation = [r for r in depths if r["mode"] == "rotation"]
    return {"matching": matching, "depths": depths, "archive_overlap": overlap,
            "gates": {"matched_ab": all(r["exact_ab_tonic"] and r["exact_ab_phasic"] for r in matching),
                      "three_separate_outcomes": all(r["distinct_c_both_grids"] for r in matching),
                      "translation_common_b_new_a": all(r["b_exact"] and r["a_distinct"] for r in translation),
                      "translation_depth_flip": all(r["dominant_side_swapped"] for r in translation if r["key"] != "wait"),
                      "yaw_equal_under_depth_swap": all(r["a_exact"] and r["b_exact"] and r["c_exact"] for r in rotation),
                      "optics": all(t["optics"]["optical"] and t["optics"]["full_two_tone_view"] for t in data["triples"]),
                      "phasic": all(t["optics"]["phasic_expected"] for t in data["triples"]),
                      "separate_archives": all(not any(r.values()) for r in overlap.values())}}


def extract(private, assets, binary):
    info = runner.load(private / "sources.json")
    require(info == c.metadata(private, assets) and fingerprint(binary) == c.live.FINE, "changed recording provenance")
    folders = [private / c.name(case) for case in CASE]
    sessions = [runner.load(p / "completed.json.gz") for p in folders]
    for case, session in zip(CASE, sessions, strict=True):
        check_receipts(case, session)
    fine, metrics = optics.optics.export_frames(folders, sessions, binary)
    triples, coarse, effects, regions, totals = [], {}, {}, {}, []
    for folder, lap, metric in zip(folders, sessions, metrics, strict=True):
        keys = {k: lap[k] for k in ("family", "mode", "placement")}
        totals.append(keys | {"windows": len(metric), "acted": sum(r["event"] is not None for r in lap["rows"]),
                              "changed_on_revisit": sum(record["different_pixels_from_first_view"] > 0 for record in metric)})
        triples.extend(keys | model for model in lap["trials"])
        observed = c.live.VIEWPORT.display.prior.sensors(folder / "frames", lap["rows"])
        for digest, code in observed["tonic"].items():
            require(coarse.setdefault(digest, code) == code, "different coarse code for identical raw image")
            raw = c.live.DESKTOP.read_rgb(folder / "frames", digest)
            geometry = optics.panels(raw)
            require(regions.setdefault(digest, geometry) == geometry, "different geometry for identical raw image")
        for record in observed["effects"]:
            pair = tuple(record["pair"])
            require(effects.setdefault(pair, record) == record, "different phasic code for identical raw image pair")
    hashes = {trial[role] for trial in triples for role in "abc"}
    pairs = {(trial[x], trial[y]) for trial in triples for x, y in (("a", "b"), ("b", "c"))}
    dataset = info | {"export_sha256": fingerprint(Path(__file__)), "triples": triples,
                      "sessions": totals, "stimuli": {k: fine[k] for k in hashes},
                      "coarse": {k: coarse[k] for k in hashes}, "panels": {k: regions[k] for k in hashes},
                      "phasic": [effects[pair] for pair in sorted(pairs)]}
    for trial in triples:
        trial["optics"] = physical(dataset, effects, trial)
    require(fingerprint(binary) == c.live.FINE, "sensor changed during replay")
    return dataset | {"summary": summarize(dataset, effects)}


def audit(data):
    require(data["export_sha256"] == fingerprint(Path(__file__)), "different analysis source")
    require(len(data["sessions"]) == len(CASE) and len(data["triples"]) == 3 * len(CASE),
            "incomplete public archive")
    effects = {tuple(packet["pair"]): packet for packet in data["phasic"]}
    require(all(t["optics"] == physical(data, effects, t) for t in data["triples"])
            and data["summary"] == summarize(data, effects), "public optical or pulse audit differs")
    print(len(data["triples"]), "triples", data["summary"]["gates"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify", "audit"))
    for name in ("private", "assets", "sensor"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--archive", type=Path, default=c.ARCHIVE)
    args = parser.parse_args()
    if args.command != "audit":
        require(args.private and args.assets and args.sensor, "provide private capture and pinned sensor media")
        require(args.command == "verify" or not args.archive.exists(), "preserve prior observations")
        data = extract(args.private.resolve(), args.assets.resolve(), args.sensor.resolve())
        if args.command == "write":
            args.archive.parent.mkdir(exist_ok=True, parents=True)
            runner.save(args.archive, data)
        require(runner.load(args.archive) == data, "second physical export diverged")
    audit(runner.load(args.archive))
