"""Recalculate physical results and independently replay all native responses."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from ..live_choice import replay, verify as live
from ..recency_live import verify as repeat
from . import capture as c


def near_wait(row):
    quorums = sorted(time for time in row["proposal"]["quorum_us"] if time is not None)
    return int(row["key"] == "wait" and len(quorums) >= 2 and quorums[1] - quorums[0] < 50)


def evaluate(bundle, observations):
    sessions = bundle["sessions"]
    require(bundle["host"] == {"revision": c.HOST_REVISION, "sha256": c.HOST_SHA256}
            and bundle["sources"] == c.sources() and tuple(s["arm"] for s in sessions) == c.ARMS,
            "changed release pilot")
    old = runner.load(c.repeat.ARCHIVE)
    require(bundle["guest"] == old["guest"] and bundle["samples"] == old["samples"], "changed reference")
    trained = replay.validate_exposure(bundle["samples"])
    all_steps, scores, credits, votes = [], {}, {}, {}
    with c.protocol():
        for session, pixels in zip(sessions, observations, strict=True):
            arm = session["arm"]
            first = replay.check(session, bundle["samples"])
            require(all((obs["repeat_pixels"] == 0) == (first[tuple(row["after_pose"])] == row["after"])
                        for row, obs in zip(session["rows"], pixels, strict=True)), "incorrect repeated image")
            steps, score = live.score(session, pixels, trained)
            for step, row in zip(steps, session["rows"], strict=True):
                step["near_wait"] = near_wait(row)
            score["near_wait"] = sum(s["near_wait"] for s in steps)
            score["horizontal_new_edges"] = sum(r["new_edge"] for r in steps if r["x"] != r["after_x"])
            scores[arm] = score
            votes[arm] = repeat.details(session, steps)
            credits[arm] = repeat.verify_credit(session)
            all_steps.extend(steps)
    intact, cut = (scores[arm] for arm in c.ARMS)
    close = next(((a, b) for a, b in zip(*(s["rows"] for s in sessions), strict=True) if a["key"] != b["key"]), None)
    first_choice_difference = None
    if close:
        a, b = close
        first_choice_difference = {"step": a["step"], "same_input": a["tonic"] == b["tonic"],
                                   "same_before_picture": a["before"] == b["before"],
                                   "keys": [a["key"], b["key"]],
                                   "quorums": [r["proposal"]["quorum_us"] for r in (a, b)]}
    first_images = len({session["rows"][0]["before"] for session in sessions})
    optical = sum(s["optical"] for s in scores.values())
    moves = sum(s["moved"] for s in scores.values())
    moving_pulses = sum(s["pulses_moving"] for s in scores.values())
    static_pulses = sum(s["pulses_static"] for s in scores.values())
    summary = {"seed": c.repeat.SEED, "first_images": first_images, "steps": len(all_steps),
               "practice": sum(len(s["practice"]) for s in sessions), "optical_matches": optical,
               "moves": moves, "moving_phasic": moving_pulses, "stationary_phasic": static_pulses,
               "technical": first_images == 1 and optical == len(all_steps) == 64
               and moves == moving_pulses and static_pulses == 0,
               "exploration": intact["views"] > cut["views"] and intact["new_edges"] > cut["new_edges"]
               and intact["moved"] >= cut["moved"], "first_movement_credit": credits,
               "first_choice_difference": first_choice_difference, "votes_by_port": votes, "arms": scores}
    return {"steps.csv": all_steps, "sessions.csv": list(scores.values())}, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    for name in ("private", "pilot", "assets", "binary"):
        parser.add_argument("--" + name, type=Path)
    args = parser.parse_args()
    require(bool(args.pilot) == bool(args.assets) == bool(args.private) and (not args.private or args.binary),
            "complete private paths required")
    data = runner.load(c.ARCHIVE)
    optical, report = c.RESULTS / "pixels.json.gz", c.RESULTS / "summary.json"
    if args.command == "write":
        require(args.private and not report.exists() and not optical.exists(), "preserve previous measurements")
    if args.binary:
        binary = args.binary.resolve(strict=True)
        require(fingerprint(binary) == c.HOST_SHA256, "different release executable")
    if args.private:
        expected = {key: value for key, value in data.items() if key not in ("sessions", "samples")}
        require(runner.load(args.private / "sources.json") == expected == c.metadata(args.assets, binary, c.HOST_REVISION)
                and c.repeat.exposure(args.pilot) == data["samples"], "changed laboratory inputs")
    with c.protocol(), ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(repeat.check_native, s, data["samples"], binary)
                for s in data["sessions"]] if args.binary else []
        if args.private:
            pixels = [replay.private(args.private / session["arm"], session, replay.check(session, data["samples"]))
                      for session in data["sessions"]]
            print("physical journals and native transduction verified", flush=True)
        else:
            pixels = runner.load(optical)
        for job in jobs:
            job.result()
        if jobs:
            print("all native responses exactly reproduced", flush=True)
    tables, summary = evaluate(data, pixels)
    if args.command == "write":
        runner.save(optical, pixels)
        runner.save(report, summary)
        for filename, rows in tables.items():
            write(c.RESULTS / filename, rows)
    require(runner.encode(pixels) == runner.encode(runner.load(optical))
            and report.read_bytes() == runner.encode(summary), "changed measurements or scores")
    with TemporaryDirectory() as work:
        for filename, rows in tables.items():
            output = Path(work) / filename
            write(output, rows)
            require(output.read_bytes() == (c.RESULTS / filename).read_bytes(), "changed table")
    print(summary)
    require(summary["technical"], "technical criterion failed")


if __name__ == "__main__":
    main()
