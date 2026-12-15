"""Recompute native decisions, motor deliveries, frame equality and paired trial endpoints."""
import argparse
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import course, debian, effects, replicate
from .native import BINARY, process


def check(ok, message):
    if not ok:
        raise ValueError(message)


def commands(keys):
    completed = []
    line = ""
    for key in keys:
        if key == "ret":
            completed.append(line)
            line = ""
        else:
            line = course.edited(line, key)
    return completed, line


def schedule(kind):
    if kind == "course":
        return [(stage, view, cwd, *trial) for stage, view, cwd, cases in course.cases() for trial in cases]
    if kind in ("replication", "holdout"):
        return list(replicate.design(kind == "holdout"))
    return [("effects", *trial) for trial in effects.design(kind in ("competition", "early"), kind == "early")]


def trials(kind, row):
    arm = row["arm"]
    if kind in ("effects", "competition", "early"):
        return ("held.json" if arm == "held" else "active.json"), effects.options(arm)
    block = "A" if row["stage"] == "before" else "B"
    name = arm if arm in course.ARMS else "learn"
    return f"{block}-{name}.json", course.options(arm)


def deliveries(row):
    """The fault occurs once, after the second proposal, outside the observer."""
    decisions = row["decisions"]
    check(len(decisions) == len(row["frames"]) + 1, "missing feedback window")
    disrupted = False
    last = row["start"]
    events = []
    for i, (decision, (before, after)) in enumerate(zip(decisions[:-1], row["frames"], strict=True)):
        check(before == last and decision["key"] is not None, "invalid action prefix")
        last = after
        if i == 1 and row["fault"] != "none":
            disrupted = True
            if row["fault"] != "omit":
                events.append(("perturbation", row["fault"]))
        else:
            events.append(("neuronal", decision["key"]))
    check(disrupted == row["disrupted"] and last == row["final"], "wrong intervention or end image")
    check([key for _, key in events] == row["sent"], "wrong physical output")
    if row["blocked"]:
        check(decisions[-1]["key"] == "ret" and commands(row["sent"])[1] not in course.COMMANDS.values(),
              "invalid interlock")
    elif len(row["frames"]) < 12:
        check(decisions[-1]["key"] is None, "incomplete neural run")
    return events


def criterion(row):
    expected = [course.COMMANDS[letter] for letter in row["cue"].split()]
    correct = commands(row["sent"]) == (expected, "")
    if row["fault"] not in ("none", "omit"):
        correct &= "backspace" in row["sent"]
    if row["fault"] != "none":
        correct &= row["disrupted"]
    quiet = not row["blocked"] and row["decisions"][-1]["key"] is None
    start, end = row["reference"]
    return dict(correct_commands=int(correct), matched_start=int(row["start"] == start),
                exact_screen=int(row["final"] == end), blocked=int(row["blocked"]),
                passed=int(correct and quiet and row["start"] == start and row["final"] == end))


def replay_training(kind, rows, folder, tmp, meta):
    if kind in ("replication", "holdout"):
        check(not rows, "unexpected demonstrations")
        return
    if kind == "course":
        arms, blocks = course.ARMS, ("A", "B")
        check([r["cue"] for r in rows] == [None, None, "q", "q", "m", "m"], "wrong course")
    else:
        arms, blocks = ("active", "held"), ("effects",)
        check(journal.fingerprint(folder / "start.json") == meta["start"], "different prior state")
    for arm in arms:
        for block in blocks:
            args = []
            dest = f"{block}-{arm}.json"
            if block == "B":
                args = ["--load", folder / f"A-{arm}.json"]
            if block == "effects":
                args = ["--load", folder / "start.json", "--early" if kind == "early" else "--compete" if kind == "competition" else "--modes"]
                dest = f"{arm}.json"
            with process(BINARY, folder, tmp, *args) as send:
                for r in rows:
                    if r["block"] != block:
                        continue
                    plastic = arm in ("learn", "active") or (arm == "freeze_b" and block == "A")
                    onset = send("demonstrate", cue=r.get("pair"), plastic=plastic and kind == "course")
                    if kind == "course":
                        check(onset == r["initial"][arm] and r["plastic"][arm] == plastic, "changed onset")
                    for event in r["events"]:
                        reply = send("observe", frames=event["frames"], key=event["key"], plastic=plastic)
                        check(reply == event["replies"][arm], "changed exposure")
                info = send("save", path=str(tmp / dest))
            check(info == meta["states"][dest]["info"] and
                  journal.fingerprint(tmp / dest) == meta["states"][dest]["sha"], "modified weights or time")


def audit(kind, folder, output):
    meta = debian.verify(folder)
    check(journal.fingerprint(folder / "observer") == meta["binary"], "observer changed")
    for name, state in meta["states"].items():
        check(journal.fingerprint(folder / name) == state["sha"], "changed checkpoint")
    logs = list(map(json.loads, (folder / "journal.jsonl").read_text().splitlines()))
    tests = [r for r in logs if "stage" in r]
    fields = ("stage", "view", "cwd", "arm", "cue", "fault")
    check([tuple(r[k] for k in fields) for r in tests] == schedule(kind), "different test order")
    actions = list(map(json.loads, (folder / "actions.jsonl").read_text().splitlines()))
    observed = [(a["origin"], a["values"][0]) for a in actions if a["type"] == "keys" and a["values"]
                and a["origin"] in ("neuronal", "perturbation", "demonstrator")]
    expected = []
    for r in logs:
        if "block" in r:
            expected.extend(("demonstrator", e["key"]) for e in r["events"])
        else:
            expected.extend(deliveries(r))
    check(expected == observed, "motor log differs from physical trace")
    results = []
    with TemporaryDirectory() as work:
        tmp = Path(work)
        replay_training(kind, [r for r in logs if "block" in r], folder, tmp, meta)
        for i, r in enumerate(tests):
            checkpoint, flags = trials(kind, r)
            with process(BINARY, folder, tmp, "--load", folder / checkpoint, *flags) as send:
                actual = [send("start", cue=r["pair"])]
                actual.extend(send("feedback", frames=f) for f in r["frames"])
            check(actual == r["decisions"], f"changed neural decision at {i}")
            for key in (r["start"], r["final"], *r["reference"]):
                journal.restore_frame(folder, key, tmp / "audit.ppm")
            results.append(dict(trial=i, **{k: r[k] for k in fields}, sent=" ".join(r["sent"]),
                                events=" ".join(d["event"] for d in actual[1:]),
                                agreements=" ".join(f'{d["agreement"]:.6f}' for d in actual[1:]),
                                **criterion(r)))
    with output.open("x") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    print(kind, len(results), "replayed trials,", sum(r["matched_start"] for r in results),
          "matched starts,", sum(r["passed"] for r in results), "exact passes including controls")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("course", "replication", "holdout", "effects", "competition", "early"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    audit(**vars(parser.parse_args()))
