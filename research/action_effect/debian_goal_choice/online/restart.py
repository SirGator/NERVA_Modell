"""Restart native tissue halfway through replay of both recorded live Debian sessions."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from ndm_desktop import model
from neural_scaling import runner

from . import live

HERE = Path(__file__).resolve().parent
HOST = HERE.parents[2] / "target/release/nerva-debian-timing-goal-checkpoint"
SOURCE = HERE / "results/observations.json.gz"
OUT = HERE / "results/restart.json"
SEED = live.PANEL.seeds[0]
STOP = 48
PERIOD_US = 64_000


def matching(entry):
    return entry["seed"] == SEED and entry["arm"] == "paired"


def probes(host, record, cues, block, next_sequence):
    goals = [entry for entry in record["snapshots"][str(block)] if matching(entry)]
    require(
        tuple(entry["goal"] for entry in goals) == live.GOALS,
        "incomplete archived goal panel",
    )
    for row in goals:
        value = live.stream(
            host,
            "probe",
            goal={"pulses": cues[row["goal"]], "feedback_us": live.FEEDBACK_AT},
        )
        require(
            value["next_sequence"] == next_sequence
            and runner.digest(value["decision"]) == row["trace"],
            "recorded online goal changed on restart replay",
        )
    return len(goals)


def experience(host, training, record, cues, groups, start, end):
    checks = 0
    for index in range(start, end):
        item = training[index]
        action = item["action"]
        accepted = live.stream(
            host,
            "experience",
            sequence=index + 1,
            episode={
                "motor_ports": groups.get(action, []),
                "pulses": item["pulses"],
                "feedback_us": live.FEEDBACK_AT,
            },
        )
        expected = next(row for row in item["receipts"] if matching(row))
        require(
            accepted["next_sequence"] == index + 2
            and runner.digest(accepted["trace"]) == expected["trace"],
            "recorded live learning trace differs",
        )
        if (index + 1) % len(live.GOALS) == 0 and item["block"] in live.AT:
            checks += probes(host, record, cues, item["block"], index + 2)
    return checks


def check(record, cues):
    groups = live.ports(SEED)
    with TemporaryDirectory(prefix="nerva-durable-live-replay-") as temp:
        folder = Path(temp)
        path = folder / "tissue.ndm"
        expected = next(row["init"] for row in record["initial"] if matching(row))
        with model.connected(folder, []) as host:
            initialized = live.stream(
                host, "init", seed=SEED, learning=True, motor_groups=groups
            )
            require(
                initialized.pop("next_sequence") == 1 and initialized == expected,
                "different initial graph",
            )
            compared = probes(host, record, cues, 0, 1)
            compared += experience(
                host, record["training"], record, cues, groups, 0, STOP
            )
            saved = live.stream(host, "save", path=str(path), expected_next=STOP + 1)
        require(
            saved["completed"] == STOP
            and saved["time_us"] == STOP * PERIOD_US
            and saved["bytes"] == path.stat().st_size,
            "checkpoint captured different progression",
        )
        require(saved["motor_groups"] == groups, "motor identity changed on save")
        sha256 = fingerprint(path)
        with model.connected(folder, []) as resumed:
            checked = live.stream(
                resumed,
                "verify",
                path=str(path),
                expected_hash=saved["checkpoint_hash"],
            )
            require(
                checked == {**saved, "op": "verify"},
                "read-only validation changed checkpoint metadata",
            )
            attached = live.stream(
                resumed,
                "resume",
                path=str(path),
                motor_groups=groups,
                expected_hash=saved["checkpoint_hash"],
            )
            require(
                attached == {**saved, "op": "resume"},
                "restored checkpoint metadata does not match",
            )
            compared += probes(resumed, record, cues, STOP // len(live.GOALS), STOP + 1)
            compared += experience(
                resumed,
                record["training"],
                record,
                cues,
                groups,
                STOP,
                len(record["training"]),
            )
        return {
            "scene": record["scene"],
            "seed": SEED,
            "before_restart": STOP,
            "after_restart": len(record["training"]) - STOP,
            "compared_goals": compared,
            "bytes": saved["bytes"],
            "checkpoint_sha256": sha256,
            "checkpoint_hash": saved["checkpoint_hash"],
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--record",
        action="store_true",
        help="write a new checkpoint validation archive",
    )
    args = parser.parse_args()
    model.BIN = HOST.resolve(strict=True)
    binary = fingerprint(HOST)
    run = runner.load(SOURCE)
    cues, _ = live.goal.load_views(live.PANEL)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(lambda row: check(row, cues[row["scene"]]), run["observations"])
        )
    require(fingerprint(HOST) == binary, "durable host changed during verification")
    output = {"source": fingerprint(SOURCE), "host": binary, "records": results}
    if args.record:
        require(not OUT.exists(), "checkpoint study has already been recorded")
        runner.save(OUT, output)
    else:
        require(output == runner.load(OUT), "checkpoint verification archive differed")
    print(
        sum(r["after_restart"] for r in results),
        "exact native continuations of real live feedback after process restart",
    )


if __name__ == "__main__":
    main()
