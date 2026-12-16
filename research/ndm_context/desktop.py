"""LR-0087. Audit completed guest pairs, export telemetry only and recheck the paired gate."""

import argparse
import json
import math
import re
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.audit import audit
from baby0.state import fingerprint
from baby0.vm import ACTIONS, FUNCTIONS
from ndm_choice.analysis import check
from ndm_choice.desktop import validate as validate_chain
from ndm_choice.timeline import timeline
from neural_scaling import runner
from selectivity.tables import write

HERE = Path(__file__).resolve().parent
ARMS = ("joint", "frozen", "random")
STARTS = (1, 2, 3, 4)
STEPS = 600
POLES = ("left", "right", "up", "down", "click", "a", "b")
TABLES = ("desktop.csv", "desktop_pairs.csv", "desktop_gates.csv")
HASH = re.compile(r"[0-9a-f]{64}")
FIELDS = {
    "start": "kind us step resume mode target every interval_ms rgb",
    "live": (
        "kind us start_us applied_us captured_us step reads rgb after changed applied "
        "result seen new xy clipped blocked event"
    ),
    "checkpoint": "kind us step slot model guest after",
    "settled": "kind us step rgb after",
}


def sessions():
    for i, arm in product(STARTS, ARMS):
        yield f"{i}-{arm}", 87400 + i, 8740 + i, arm


def keys(obj, names):
    check(set(obj) == set(names.split()), "unexpected telemetry fields")


def validate(record, seed, sensor, arm):
    """Reject extra metadata, operator events, unrelated text, paths or private state."""
    keys(record, "config lines digest")
    cfg = record["config"]
    keys(cfg, "arm dimensions environment functions seed sensor step_us version")
    check(cfg["version"] == 1 and cfg["dimensions"] == [1280, 800], "wrong desktop")
    keys(cfg["environment"], "binary boot guest iso qemu")
    check(
        all(HASH.fullmatch(x) for x in cfg["environment"].values()),
        "bad build identifiers",
    )
    initial = validate_chain(record, seed, sensor, arm, STEPS)
    rows = list(map(json.loads, record["lines"]))
    check(len(rows) in (STEPS + 2, STEPS + 3), "unexpected number of events")
    check(all(r["kind"] == "live" for r in rows[1 : STEPS + 1]), "non-live command")
    if len(rows) == STEPS + 3:
        check(rows[-2]["kind"] == "settled", "extra event")
    check(
        rows[0]["step"] == 0
        and rows[0]["resume"] is False
        and rows[0]["mode"] == "run"
        and rows[0]["target"] == rows[0]["every"] == STEPS,
        "not a fresh 600-step run",
    )
    check(rows[-1]["slot"] == "a", "unexpected checkpoint rotation")
    previous_us = 0
    known = set()
    previous_fields = [0] * len(POLES)
    previous_action = None
    for raw, r in zip(record["lines"], rows, strict=True):
        check(
            raw == json.dumps(r, separators=(",", ":"), allow_nan=False) + "\n",
            "noncanonical event",
        )
        keys(r, FIELDS[r["kind"]])
        check("/" not in raw and "\\" not in raw, "unexpected text in telemetry")
        check(
            type(r["step"]) is int and type(r["us"]) is int and r["us"] >= previous_us,
            "event order",
        )
        for field in ("after", "rgb", "model", "guest"):
            if field in r:
                check(HASH.fullmatch(r[field]), "event digest")
        if r["kind"] == "live":
            check(
                all(type(r[k]) is bool for k in ("changed", "clipped", "blocked")),
                "flags",
            )
            check(
                previous_us
                <= r["start_us"]
                <= r["applied_us"]
                <= r["captured_us"]
                <= r["us"],
                "trial timing",
            )
            check(r["applied"] in ACTIONS and 2 <= r["reads"] <= 9, "physical input")
            result = r["result"]
            keys(
                result,
                "action active changes edges fields growth hash limited mode pixels response spikes stable step",
            )
            fields = result["fields"]
            # Only the pole that produced the previous command can grow a single branch.
            check(
                isinstance(fields, list)
                and len(fields) == len(POLES)
                and all(
                    type(count) is int
                    and last <= count <= min(last + int(previous_action == pole), 16)
                    for pole, last, count in zip(
                        POLES, previous_fields, fields, strict=True
                    )
                ),
                "field counts",
            )
            previous_action = r["applied"]
            check(arm == "joint" or not any(fields), "control fields")
            previous_fields = fields
            check(
                result["mode"] == arm
                and result["step"] == r["step"]
                and result["action"] == r["applied"],
                "model response",
            )
            keys(result["response"], "missing novel current")
            check(
                all(
                    type(x) in (int, float) and math.isfinite(x)
                    for x in result["response"].values()
                ),
                "non-numeric model signal",
            )
            check(
                all(
                    type(x) is int and x >= 0
                    for k, x in result.items()
                    if k not in ("response", "fields", "mode", "action")
                ),
                "model counters",
            )
            event = r["event"]
            check(isinstance(event, dict), "guest event")
            if r["applied"] == "click":
                sent = event["click"] == "post" and event["used"]
                keys(event, "click used post" if sent else "click used")
                if sent:
                    check(re.fullmatch(r"[ab]{1,48}", event["post"]), "operator text")
            function = event.get("click") if event.get("used") else None
            check(r["new"] == (None if function in known else function), "first use")
            if function:
                known.add(function)
            check(
                r["seen"] == sum(1 << FUNCTIONS.index(f) for f in known),
                "function identity",
            )
        previous_us = r["us"]
    return initial, previous_fields


def archive(root):
    bundle = {}
    binary = fingerprint(root / "ndm2")
    for name, seed, sensor, arm in sessions():
        source = root / "replication" / name
        check(
            runner.load(source / "status.json") == {"ok": True, "step": STEPS},
            "failed guest",
        )
        verified = audit(source)
        check(
            verified["steps"] == STEPS and verified["uncommitted_bytes"] == 0,
            "unfinished run",
        )
        with (source / "journal.jsonl").open(encoding="ascii") as f:
            lines = list(f)
        rec = {
            "config": runner.load(source / "manifest.json"),
            "lines": lines,
            "digest": verified["journal"],
        }
        check(rec["config"]["environment"]["binary"] == binary, "binary mismatch")
        bundle[name] = rec
    return bundle


def contrasts(rows):
    by_key = {(r["start"], r["arm"]): r["functions"] for r in rows}
    check(
        len(rows) == len(by_key) == 12 and set(by_key) == set(product(STARTS, ARMS)),
        "pairing",
    )
    pairs, gates = [], []
    for reference in ("frozen", "random"):
        diffs = []
        for i in STARTS:
            joint, control = by_key[i, "joint"], by_key[i, reference]
            diff = joint - control
            diffs.append(diff)
            pairs.append(
                {
                    "start": i,
                    "seed": 87400 + i,
                    "sensor": 8740 + i,
                    "control": reference,
                    "joint": joint,
                    "reference": control,
                    "delta": diff,
                    "win": int(diff > 0),
                }
            )
        wins = sum(d > 0 for d in diffs)
        gates.append(
            {
                "control": reference,
                "pairs": len(diffs),
                "wins": wins,
                "mean_delta": sum(diffs) / len(diffs),
                "minimum_mean": 1,
                "minimum_wins": 3,
                "passed": int(sum(diffs) >= len(diffs) and wins >= 3),
            }
        )
    passed = int(all(g["passed"] for g in gates))
    for gate in gates:
        gate["overall"] = passed
    return pairs, gates


def summarize(bundle):
    check(set(bundle) == {s[0] for s in sessions()}, "incomplete design")
    env, scene, trials = None, None, []
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for name, seed, sensor, arm in sessions():
            rec = bundle[name]
            first, final_fields = validate(rec, seed, sensor, arm)
            check(scene in (None, first), "different initial screen")
            scene = first
            cfg = rec["config"]
            check(env in (None, cfg["environment"]), "different executable or guest")
            env = cfg["environment"]
            (folder / "manifest.json").write_bytes(runner.encode(cfg))
            (folder / "journal.jsonl").write_text(
                "".join(rec["lines"]), encoding="ascii"
            )
            (endpoint,) = timeline(folder, STEPS)
            n = endpoint["movements"]
            trials.append(
                dict(
                    start=seed - 87400,
                    seed=seed,
                    sensor=sensor,
                    **endpoint,
                    fields_sum=sum(final_fields),
                    fields_max=max(final_fields),
                    **{f"fields_{i}": z for i, z in enumerate(final_fields)},
                    block_per_move=endpoint["blocked"] / n if n else None,
                    block_per_tick=endpoint["blocked"] / STEPS,
                    repeat_per_tick=endpoint["repeated"] / STEPS,
                )
            )
    return (trials, *contrasts(trials))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path)
    parser.add_argument("--output", type=Path, default=HERE / "results")
    args = parser.parse_args()
    file = args.output / "desktop.json.gz"
    if args.capture:
        check(
            not args.output.resolve().is_relative_to(args.capture.resolve()),
            "private source directory",
        )
        check(
            not file.exists() and not any((args.output / x).exists() for x in TABLES),
            "desktop archive already exists",
        )
        bundle = archive(args.capture)
        tables = summarize(bundle)
        args.output.mkdir(parents=True, exist_ok=True)
        runner.save(file, bundle)
        for name, table in zip(TABLES, tables, strict=True):
            write(args.output / name, table)
    tables = summarize(runner.load(file))
    with TemporaryDirectory() as tmp:
        for name, table in zip(TABLES, tables, strict=True):
            target = Path(tmp) / name
            write(target, table)
            check(
                target.read_bytes() == (args.output / name).read_bytes(),
                "changed " + name,
            )
    print("12 verified Baby-0 guests", json.dumps(tables[-1], sort_keys=True))


if __name__ == "__main__":
    main()
