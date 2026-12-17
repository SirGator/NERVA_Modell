"""Independent observation of physical trajectories, width, returns and exact repeats."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import capture as c, replay


def score(session, pixels, trained):
    known = {(0, 0)}
    walked, steps, prior = set(), [], None
    for i, (row, obs) in enumerate(zip(session["rows"], pixels, strict=True), 1):
        a, b = tuple(row["before_pose"]), tuple(row["after_pose"])
        key = row["key"]
        moved, wait = a != b, key == "wait"
        blocked = not moved and not wait
        require(row["step"] == obs["step"] and row["pixels"] == obs["changed_pixels"] and
                (row["before"] == row["after"]) == (row["pixels"] == 0) == (obs["max_channel"] == 0),
                "pixel comparison failed")
        result = {"arm": session["arm"], "free": i, "step": row["step"], "key": key,
                  "x": a[0], "y": a[1], "after_x": b[0], "after_y": b[1],
                  "moved": int(moved), "wait": int(wait), "blocked": int(blocked),
                  "repeat_blocked": int(bool(blocked and prior and prior["blocked"] and prior["key"] == key)),
                  "return": int(bool(moved and prior and (prior["x"], prior["y"]) == b)),
                  "new_view": int(b not in known), "new_edge": int(moved and (a, b) not in trained | walked),
                  "optical": int(c.optics.optics_match(row, obs["marker_xy_px"])),
                  "pixels": row["pixels"], "channel": obs["max_channel"],
                  "repeat_pixels": obs["repeat_pixels"], "repeat_channel": obs["repeat_channel"],
                  "tonic": len(row["tonic"]), "pulses": len(row["pulse"]),
                  "elapsed_us": row["elapsed_us"], "display_us": row["display_us"]}
        if row["proposal"]:
            trace = row["proposal"]["outcome"]
            result.update(brake=int(bool(trace["brake"])), changes=row["receipt"]["changes"],
                          trace_changed=int(trace["weights"] != row["receipt"]["outcome_weights"]))
        known.add(b)
        if moved:
            walked.add((a, b))
        prior = result
        steps.append(result)
    stats = {"arm": session["arm"], "steps": len(steps), "views": len(known), "edges": len(walked),
             "new_edges": len(walked - trained), "unique_x": len({x for x, _ in known}),
             "unique_y": len({y for _, y in known}),
             **{k: sum(r[k] for r in steps) for k in ("moved", "blocked", "repeat_blocked", "wait", "return",
                                                      "optical", "elapsed_us", "display_us")},
             **{k: sum(r["key"] == k for r in steps) for k in c.KEYS},
             "pulses_moving": sum(r["moved"] and r["pulses"] > 0 for r in steps),
             "pulses_static": sum(not r["moved"] and r["pulses"] > 0 for r in steps),
             "static_pixels": sum(not r["moved"] and r["pixels"] > 0 for r in steps)}
    if session["arm"] != "uniform":
        stats.update({k: sum(r[k] for r in steps) for k in ("brake", "changes", "trace_changed")})
    require(sum(s["new_edge"] for s in steps) == stats["new_edges"] and
            stats["moved"] + stats["blocked"] + stats["wait"] == stats["steps"], "wrong denominators")
    return steps, stats


def evaluate(bundle, observations):
    sessions = bundle["sessions"]
    require(bundle["binary"] == c.linear.BINARY and bundle["sources"] == c.sources() and
            tuple(s["arm"] for s in sessions) == c.ARMS, "changed study population")
    trained = replay.validate_exposure(bundle["samples"])
    all_steps, scores = [], []
    for session, pixels in zip(sessions, observations, strict=True):
        first = replay.check(session, bundle["samples"])
        require(all((obs["repeat_pixels"] == 0) == (first[tuple(row["after_pose"])] == row["after"])
                    for row, obs in zip(session["rows"], pixels, strict=True)), "incorrect repeated image")
        records, stats = score(session, pixels, trained)
        scores.append(stats)
        all_steps.extend(records)
    active, cut, frozen, uniform = scores
    summary = {"seed": c.SEED, "first_images": len({s["rows"][0]["before"] for s in sessions}),
               "steps": len(all_steps), "keys": sum(s["key"] != "wait" for s in all_steps),
               "native": sum(s["arm"] != "uniform" for s in all_steps), "practice": sum(
                   len(s["practice"]) for s in sessions),
               "optical_matches": sum(r["optical"] for r in all_steps),
               "moves": sum(r["moved"] for r in all_steps),
               "repeat_drift": sum(r["repeat_pixels"] > 0 for r in all_steps),
               "revisits": sum(1 - r["new_view"] for r in all_steps),
               "max_repeat_channel": max(r["repeat_channel"] for r in all_steps),
               "adaptation": active["repeat_blocked"] < cut["repeat_blocked"] and active["moved"] >= cut["moved"],
               "exploration": all(active["views"] > other["views"] and active["new_edges"] > other["new_edges"]
                                  and active["moved"] >= other["moved"] for other in (uniform, frozen))}
    return {"steps.csv": all_steps, "sessions.csv": scores}, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    for name in ("pilot", "assets", "private", "binary"):
        parser.add_argument("--" + name, type=Path)
    args = parser.parse_args()
    require(bool(args.pilot) == bool(args.assets) == bool(args.private) and (not args.private or args.binary),
            "complete private paths required")
    data = runner.load(c.ARCHIVE)
    results, optical = c.RESULTS / "summary.json", c.RESULTS / "pixels.json.gz"
    sessions = data["sessions"]
    if args.command == "write":
        require(not results.exists() and not optical.exists() and args.private, "fresh full verification required")
    if args.private:
        expected = {k: v for k, v in data.items() if k not in ("sessions", "samples")}
        require(runner.load(args.private / "sources.json") == expected == c.metadata(args.assets, args.binary)
                and c.exposure(args.pilot) == data["samples"], "different laboratory inputs")
    with ThreadPoolExecutor(max_workers=2) as pool:
        if args.binary:
            jobs = [pool.submit(replay.native, s, data["samples"], args.binary.resolve()) for s in sessions]
        if args.private:
            pixels = [replay.private(args.private / s["arm"], s, replay.check(s, data["samples"])) for s in sessions]
            print("physical journals and native transduction verified", flush=True)
        else:
            pixels = runner.load(optical)
        if args.binary:
            for job in jobs:
                job.result()
            print("all native responses exactly reproduced", flush=True)
    tables, summary = evaluate(data, pixels)
    if args.command == "write":
        runner.save(optical, pixels)
        runner.save(results, summary)
        for filename, rows in tables.items():
            write(c.RESULTS / filename, rows)
    require(runner.load(optical) == pixels and runner.load(results) == summary, "changed measurements or scores")
    with TemporaryDirectory() as work:
        for filename, rows in tables.items():
            output = Path(work) / filename
            write(output, rows)
            require(output.read_bytes() == (c.RESULTS / filename).read_bytes(), "changed table")
    print(summary)


if __name__ == "__main__":
    main()
