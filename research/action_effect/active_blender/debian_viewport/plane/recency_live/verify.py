"""Verify the paired physical pilot and independently replay all native messages."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import capture as c
from ..live_choice import replay as old_replay, verify as old_verify


KEYS = c.prior.KEYS
EARLY_US = 30_000


def verify_credit(session):
    """Audit the local update, without using it for motor selection."""
    arm = session["arm"]
    if arm == "uniform":
        return None

    def credit(response):
        state = response["recency"]
        require(len(state["weight"]) == len(state["changes"]) == len(KEYS)
                and all(0 <= weight <= 1536 * 0.0054 + 0.00005 for weight in state["weight"])
                and all(isinstance(n, int) and n >= 0 for n in state["changes"]), "invalid recency credit")
        return state

    for warmup in session["practice"]:
        info = credit(warmup)
        require(not any(info["weight"]) and not any(info["changes"]), "warmup credited a recency port")
    first = None
    for row in session["rows"]:
        response = row["receipt"]
        info = credit(response)
        readout = row["proposal"]["recency"]
        require(len(readout["inhibition"]) == len(KEYS)
                and all(i >= 0 for i in readout["inhibition"])
                and isinstance(readout["features"], int) and readout["features"] >= 0,
                "invalid recency observation")
        if arm in ("cut", "frozen"):
            require(not any(info["weight"]) and not any(info["changes"]) and not any(readout["inhibition"]),
                    "unexpected recency in a control")
        if first is None and row["before_pose"] != row["after_pose"]:
            first = {"step": row["step"], "key": row["key"],
                     "positive_ports": [KEYS[i] for i, weight in enumerate(info["weight"]) if weight > 0],
                     "updated_ports": [KEYS[i] for i, n in enumerate(info["changes"]) if n > 0]}
            if arm == "intact":
                require(response["copy"] and response["sensory"] and
                        first["positive_ports"] == first["updated_ports"] == [row["key"]],
                        "ineligible credit on first confirmed movement")
        if first is None and arm == "intact":
            require(not any(info["weight"]) and not any(info["changes"]),
                    "recency gained before movement")
    if arm == "intact":
        require(first is not None, "no verified movement under intact recency")
    return first


def details(session, steps):
    counts = {key: {"early": 0, "late": 0, "absent": 0, "inhibited": 0, "recency_changes": 0} for key in KEYS}
    for row, step in zip(session["rows"], steps, strict=True):
        if row["proposal"] is None:
            continue
        proposal = row["proposal"]
        for i, (key, at) in enumerate(zip(KEYS, proposal["quorum_us"], strict=True)):
            strength = proposal["recency"]["inhibition"][i]
            changes = row["receipt"]["recency"]["changes"][i]
            phase = "absent" if at is None else "early" if at < EARLY_US else "late"
            counts[key][phase] += 1
            counts[key]["inhibited"] += strength > 0
            counts[key]["recency_changes"] += changes
            step[f"{key}_quorum_us"] = "" if at is None else at
            step[f"{key}_recency_inhibition"] = strength
            step[f"{key}_recency_changes"] = changes
    return counts if session["arm"] != "uniform" else {}


def evaluate(bundle, observations):
    expected_host = {"revision": c.HOST_REVISION, "sha256": c.HOST_SHA256}
    sessions = bundle["sessions"]
    require(bundle["host"] == expected_host and bundle["sources"] == c.sources()
            and tuple(w["arm"] for w in sessions) == c.ARMS, "changed study population")
    trained = old_replay.validate_exposure(bundle["samples"])
    all_steps, scores = [], []
    stats, credit, votes = {}, {}, {}
    with c.protocol():
        for session, pixels in zip(sessions, observations, strict=True):
            first = old_replay.check(session, bundle["samples"])
            require(all((obs["repeat_pixels"] == 0) == (first[tuple(row["after_pose"])] == row["after"])
                        for row, obs in zip(session["rows"], pixels, strict=True)), "incorrect repeated image")
            arm = session["arm"]
            steps, score = old_verify.score(session, pixels, trained)
            horizontal = sum(r["new_edge"] for r in steps if r["x"] != r["after_x"])
            score["horizontal_new_edges"] = horizontal
            votes[arm] = details(session, steps)
            credit[arm] = verify_credit(session)
            stats[arm] = score
            scores.append(score)
            all_steps.extend(steps)
    active = stats["intact"]
    exploration = (all(active["views"] > stats[a]["views"] and active["new_edges"] > stats[a]["new_edges"]
                       for a in c.ARMS[1:]) and active["moved"] >= stats["uniform"]["moved"])
    start_images = len({session["rows"][0]["before"] for session in sessions})
    optical = sum(s["optical"] for s in scores)
    moves = sum(s["moved"] for s in scores)
    moving_pulses = sum(s["pulses_moving"] for s in scores)
    static_pulses = sum(s["pulses_static"] for s in scores)
    summary = {"seed": c.SEED, "first_images": start_images, "steps": len(all_steps),
               "keys": sum(s["key"] != "wait" for s in all_steps), "practice": sum(
                   len(s["practice"]) for s in sessions), "native": sum(s["arm"] != "uniform" for s in all_steps),
               "optical_matches": optical, "moves": moves, "moving_phasic": moving_pulses,
               "stationary_phasic": static_pulses, "exploration": exploration,
               "technical": start_images == 1 and optical == len(all_steps)
               and moves == moving_pulses and static_pulses == 0,
               "first_movement_credit": credit, "votes_by_port": votes, "arms": stats}
    return {"steps.csv": all_steps, "sessions.csv": scores}, summary


def check_native(session, samples, binary):
    context = nullcontext() if session["arm"] == "uniform" else c.prior.live.engine.host(binary)
    with context as request:
        return old_replay.check(session, samples, request)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    for name in ("pilot", "assets", "private", "binary"):
        parser.add_argument("--" + name, type=Path)
    args = parser.parse_args()
    require(bool(args.pilot) == bool(args.assets) == bool(args.private) and (not args.private or args.binary),
            "complete private paths required")
    data = runner.load(c.ARCHIVE)
    optical, report = c.RESULTS / "pixels.json.gz", c.RESULTS / "summary.json"
    if args.command == "write":
        require(args.private and not report.exists() and not optical.exists(), "preserve existing results")
    if args.binary:
        binary = args.binary.resolve(strict=True)
        require(fingerprint(binary) == c.HOST_SHA256, "changed native executable")
    if args.private:
        expected = {key: value for key, value in data.items() if key not in ("sessions", "samples")}
        require(runner.load(args.private / "sources.json") == expected ==
                c.metadata(args.assets, binary, c.HOST_REVISION, c.HOST_SHA256)
                and c.exposure(args.pilot) == data["samples"], "different laboratory inputs")
    with c.protocol(), ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(check_native, s, data["samples"], binary) for s in data["sessions"]] if args.binary else []
        if args.private:
            pixels = [old_replay.private(args.private / session["arm"], session,
                                       old_replay.check(session, data["samples"])) for session in data["sessions"]]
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


if __name__ == "__main__":
    main()
