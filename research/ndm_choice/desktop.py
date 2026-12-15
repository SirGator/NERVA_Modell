"""Extract and recheck committed, anonymous Baby-0 prefixes, without live VM inputs."""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.audit import audit
from baby0.vm import FUNCTIONS, motion
from neural_scaling import runner
from selectivity.tables import write

from .analysis import check
from .study import HERE
from .timeline import timeline


def sessions():
    for index, arm in itertools.product(range(4), ("joint", "frozen", "random")):
        yield (
            f"replication/{index}-{arm}" if index else arm,
            (86400 + index if index else 86010),
            (8640 + index if index else 8610),
            arm,
            600 if index else 6000,
        )


def archive(root):
    bundle = {}
    for name, _, _, _, limit in sessions():
        source = root / name
        verified = audit(source)
        check(verified["steps"] == limit, "archive before rotation of first snapshot")
        lines = []
        with (source / "journal.jsonl").open("rb") as f:
            for line in f:
                item = json.loads(line)
                check(
                    item["kind"] in {"start", "live", "settled", "checkpoint"},
                    "manual intervention",
                )
                lines.append(line.decode("ascii"))
                if item["kind"] == "checkpoint":
                    break
        check(checksum(lines) == verified["journal"], "journal digest")
        bundle[name] = {
            "config": json.loads((source / "manifest.json").read_bytes()),
            "lines": lines,
            "digest": verified["journal"],
        }
    return bundle


def checksum(lines):
    return hashlib.sha256("".join(lines).encode("ascii")).hexdigest()


def validate(record, seed, sensor, arm, limit):
    m = record["config"]
    check((m["seed"], m["sensor"], m["arm"]) == (seed, sensor, arm), "unpaired arms")
    check(tuple(m["functions"]) == FUNCTIONS and m["step_us"] == 100000, "environment")
    check(checksum(record["lines"]) == record["digest"], "archive integrity")
    rows = list(map(json.loads, record["lines"]))
    check(
        rows[0]["kind"] == "start" and rows[-1]["kind"] == "checkpoint",
        "checkpoint pair",
    )
    check(rows[0]["interval_ms"] == 100 and not rows[0]["resume"], "initial state")
    xy = (640, 400)
    image = rows[0]["rgb"]
    steps = 0
    for t in rows[1:]:
        if t["kind"] == "checkpoint":
            check(t["after"] == image and t["step"] == steps == limit, "wrong end")
        elif t["kind"] == "settled":
            check(t["rgb"] == image and t["step"] == steps, "late image")
            image = t["after"]
        else:
            steps += 1
            check(
                t["kind"] == "live" and t["rgb"] == image and t["step"] == steps,
                "unbroken feedback",
            )
            xy, clipped, blocked = motion(xy, t["applied"])
            check(
                tuple(t["xy"]) == xy
                and (clipped, blocked) == (t["clipped"], t["blocked"]),
                "limits",
            )
            event = t["event"]
            if t["applied"] == "click":
                check(
                    event["click"] in FUNCTIONS and type(event["used"]) is bool, "click"
                )
                check(set(event.get("post", "")) <= set("ab"), "unexpected text")
            elif t["applied"] in ("a", "b"):
                check(event == {"key": t["applied"]}, "key")
            else:
                check(not event, "unexpected guest event")
            image = t["after"]
    check(steps == limit, "incomplete session")
    return rows[0]["rgb"]


def summarize(bundle):
    tables = []
    env = None
    initial = None
    check(set(bundle) == {j[0] for j in sessions()}, "published sessions")
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        for name, seed, sensor, arm, limit in sessions():
            rec = bundle[name]
            first = validate(rec, seed, sensor, arm, limit)
            check(initial in (None, first), "different initial scene")
            initial = first
            check(
                env in (None, rec["config"]["environment"]), "changed binary or guest"
            )
            env = rec["config"]["environment"]
            (path / "manifest.json").write_bytes(runner.encode(rec["config"]))
            (path / "journal.jsonl").write_text("".join(rec["lines"]))
            for row in timeline(path, limit):
                moves = row["movements"]
                check(moves > 0, "undefined movement denominator")
                tables.append(
                    dict(
                        seed=seed,
                        sensor=sensor,
                        **row,
                        block_per_move=row["blocked"] / moves,
                        block_per_tick=row["blocked"] / row["step"],
                        right_minus_left=row["right"] - row["left"],
                        down_minus_up=row["down"] - row["up"],
                        largest_direction=max(
                            row[k] for k in ("left", "right", "up", "down")
                        )
                        / moves,
                    )
                )
    return tables


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--capture", type=Path)
    p.add_argument("--output", type=Path, default=HERE / "results")
    args = p.parse_args()
    file = args.output / "desktop.json.gz"
    if args.capture:
        bundle = archive(args.capture)
        rows = summarize(bundle)
        check(not file.exists(), "archive exists")
        runner.save(file, bundle)
        write(args.output / "desktop.csv", rows)
    rows = summarize(runner.load(file))
    with TemporaryDirectory() as d:
        path = Path(d) / "desktop.csv"
        write(path, rows)
        check(
            path.read_bytes() == (args.output / path.name).read_bytes(),
            "desktop summary",
        )
    print(len(rows), "paired desktop measurements including initial short prefixes")
