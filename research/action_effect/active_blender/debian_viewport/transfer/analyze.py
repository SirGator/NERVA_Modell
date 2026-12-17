"""Observer-only checks of device continuity, movement and signed sensory support."""

import argparse
from itertools import chain
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import capture, export

motion = export.optics.motion
MODES = export.optics.MODES


def check_pulses(sequence, fields):
    pairs = [tuple(p) for p in sequence]
    require(pairs == sorted(set(pairs)) and all(
        1 <= time <= 3000 and 0 <= address < fields * 6 for time, address in pairs), "invalid pulse stream")


def step_rows(bundle):
    sessions = bundle["sessions"]
    export.receipts(sessions)
    require(bundle["motion"] == motion.HOST and bundle["fine"] == export.optics.prior.SENSOR,
            "different neural or receptor build")
    fine, coarse, trials = bundle["stimuli"], bundle["coarse"], bundle["trials"]
    rows = [r for s in sessions for r in s["rows"]]
    require(set(trials) == set(MODES) and all(len(ts) == len(rows) for ts in trials.values()),
            "incomplete neural trials")
    pairs = {(r["before"], r["after"]) for r in rows}
    effects = {tuple(e["pair"]): e for e in bundle["phasic"]}
    require(len(effects) == len(bundle["phasic"]) and set(effects) == pairs, "missing or duplicated effect")
    require(set(chain.from_iterable(pairs)) == set(fine) == set(coarse), "missing or extra tonic input")
    for digest in fine:
        require(len(bytes.fromhex(digest)) == 32, "invalid image hash")
        check_pulses(fine[digest], 640)
        check_pulses(coarse[digest], 64)
    for effect in effects.values():
        for key in ("pulse", "old"):
            check_pulses(effect[key], 64)

    steps = []
    for session, pixels in zip(sessions, bundle["pixels"], strict=True):
        known = {0}
        for row, pixel in zip(session["rows"], pixels, strict=True):
            prev, post = row["before"], row["after"]
            initial, target = row["before_pose"], row["after_pose"]
            sign = initial - target
            effect = effects[prev, post]
            require(pixel["step"] == row["step"] and pixel["changed_pixels"] == effect["pixels"] and
                    (pixel["max_channel_step"] == 0) == (prev == post) == (effect["pixels"] == 0),
                    "full-frame transition mismatch")
            reference = session["camera_positions"][str(target)]
            require((pixel["different_pixels_from_first_view"] == 0) == (post == reference) ==
                    (pixel["max_channel_from_first_view"] == 0), "revisit mismatch")
            a, b = pixel["marker_dx_px"]
            match = min(a * sign, b * sign) >= 10 if sign else max(abs(a), abs(b)) < 1
            r = {"scene": session["scene"], "first": session["first"], "step": row["step"],
                 "key": row["key"], "before_pose": initial, "after_pose": target, "retinal_sign": sign,
                 "kind": "move" if sign else "wait" if row["key"] == "wait" else "bound",
                 "display_us": row["display_us"], "changed_pixels": effect["pixels"],
                 "max_channel": pixel["max_channel_step"], "cyan_dx_px": a, "amber_dx_px": b,
                 "optical_match": int(match), "revisit": int(target in known),
                 "repeat_pixels": pixel["different_pixels_from_first_view"],
                 "repeat_channel": pixel["max_channel_from_first_view"],
                 "tonic32": len(fine[prev]), "tonic8": len(coarse[prev]), "old": len(effect["old"]),
                 "calibrated": len(effect["pulse"])}
            for mode in MODES:
                events = motion.events(trials[mode][len(steps)], fine[prev], fine[post])
                r[mode] = motion.direction(events)
                r[mode + "_spikes"] = len(events)
            known.add(target)
            steps.append(r)
    return steps


def codes(mapping, views):
    packets = [mapping[digest] for digest in views]
    return {"timed": len({tuple(map(tuple, values)) for values in packets}),
            "support": len({tuple(sorted({i for _, i in values})) for values in packets})}


def describe(bundle, steps, scene):
    rows = [r for r in steps if r["scene"] == scene]
    moving = [r for r in rows if r["kind"] == "move"]
    static = [r for r in rows if r["kind"] != "move"]
    require(len(moving) == 16 and len(static) == 24, "wrong denominators")
    laps = [s for s in bundle["sessions"] if s["scene"] == scene]
    primary = [s["camera_positions"] for s in laps]
    views = {d for s in laps for r in s["rows"] for d in (r["before"], r["after"])}
    result = {"steps": len(rows), "keys": sum(r["key"] != "wait" for r in rows),
              "moves": len(moving), "optical_matches": sum(r["optical_match"] for r in rows),
              "mean_abs_dx_px": {k: round(mean(abs(r[k + "_dx_px"]) for r in moving), 4)
                                 for k in ("cyan", "amber")},
              "revisits": sum(r["revisit"] for r in rows),
              "revisit_drift": sum(r["repeat_pixels"] > 0 for r in rows),
              "max_repeat_pixels": max(r["repeat_pixels"] for r in rows),
              "max_repeat_channel": max(r["repeat_channel"] for r in rows),
              "distinct_rgb": len(views), "first_views_exact_between_guests": sum(
                  primary[0][p] == primary[1][p] for p in primary[0])}
    effects = {tuple(e["pair"]): e for e in bundle["phasic"]}
    matched = {}
    for session in laps:
        for row in session["rows"]:
            pair = row["before"], row["after"]
            effect = effects[pair]
            code = [[bundle[name][digest] for name in ("coarse", "stimuli") for digest in pair],
                    effect["old"], effect["pulse"]]
            matched.setdefault((row["before_pose"], row["key"]), set()).add(runner.digest(code))
    result["physical_cells"] = len(matched)
    result["identical_receptor_repeats"] = sum(len(codeset) == 1 for codeset in matched.values())
    for size, name in ((32, "stimuli"), (8, "coarse")):
        field = bundle[name]
        counts = [len(field[digest]) for digest in views]
        result[f"tonic{size}"] = {
            "all": codes(field, views), "initial": [codes(field, p.values()) for p in primary],
            "pulses": [min(counts), max(counts)],
            "first_views_exact_between_guests": sum(
                field[primary[0][p]] == field[primary[1][p]] for p in primary[0])}
    for kind in ("move", "wait", "bound"):
        subset = [r for r in rows if r["kind"] == kind]
        result[kind] = {"n": len(subset), "rgb_changed": sum(r["changed_pixels"] > 0 for r in subset),
                        "max_channel": max(r["max_channel"] for r in subset),
                        "max_pixels": max(r["changed_pixels"] for r in subset),
                        "old_present": sum(r["old"] > 0 for r in subset),
                        "calibrated_present": sum(r["calibrated"] > 0 for r in subset),
                        "calibrated_range": [min(r["calibrated"] for r in subset),
                                             max(r["calibrated"] for r in subset)]}
    for mode in MODES:
        result[mode] = {"correct": sum(r["retinal_sign"] == r[mode] for r in moving),
                        "static_silent": sum(r[mode + "_spikes"] == 0 for r in static)}
    result["gates"] = {"physical": all(len(set(p.values())) == 5 for p in primary) and
                       result["optical_matches"] == len(rows),
                       "phasic": all(bool(r["calibrated"]) == bool(r["retinal_sign"]) for r in rows),
                       "motion": result["intact"]["correct"] >= 14 and result["intact"]["static_silent"] == 24}
    return result


def evaluate(bundle):
    steps = step_rows(bundle)
    return steps, {s: describe(bundle, steps, s) for s in capture.SCENES}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "verify"))
    args = parser.parse_args()
    steps, summary = evaluate(runner.load(export.ARCHIVE))
    report = export.RESULTS / "summary.json"
    table = export.RESULTS / "steps.csv"
    if args.command == "record":
        require(not report.exists() and not table.exists(), "preserve existing results")
        runner.save(report, summary)
        write(table, steps)
    with TemporaryDirectory() as work:
        path = Path(work) / "steps.csv"
        write(path, steps)
        require(summary == runner.load(report) and path.read_bytes() == table.read_bytes(), "changed evaluation")
    for case, values in summary.items():
        print(case, values["gates"], values["intact"])


if __name__ == "__main__":
    main()
