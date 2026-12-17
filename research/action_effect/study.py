"""Audit causal motor→lamp acquisition across paired native histories."""

import argparse
import csv
import subprocess
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
from pathlib import Path
from random import Random

from native_context.study import LAB, assert_that
from ndm0.host import execute
from neural_scaling import runner
from neural_scaling.fit_models import crossed, interval
from selectivity.tables import write
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
BINARY = LAB / "target/release/examples/action_effect"
SERIES = (
    (range(90411, 90417), range(90461, 90465)),
    (range(90421, 90427), range(90471, 90475)),
)
ARMS = ("normal", "frozen", "late", "swapped")
MODES = (False, True)
PUBLISHED_H = "51fcd2322e51617867649de828f0bd796f3ae59e"


def reference_source(path, digest):
    if checksum(LAB / path) == digest:
        return True
    # Resolve archived content at its published commit. The native replay
    # separately checks that the current default gives identical histories.
    blob = subprocess.run(
        ["git", "-C", LAB.parent, "show", f"{PUBLISHED_H}:research/{path}"],
        capture_output=True,
        check=False,
    )
    return blob.returncode == 0 and sha256(blob.stdout).hexdigest() == digest


def design():
    for series, (seeds, families) in enumerate(SERIES, start=1):
        for seed, family, contextual, arm in product(seeds, families, MODES, ARMS):
            yield series, seed, family, contextual, arm


def request(seed, family, contextual, arm):
    rng = Random(family)
    context = rng.sample(range(16), 16)
    motor = rng.sample(range(16, 32), 16)
    sensor = rng.sample(range(176, 208), 32)
    flip = bool(rng.getrandbits(1))
    candidates = list(product(range(2 if contextual else 1), range(2)))
    frames = [p for _ in range(16) for p in rng.sample(candidates, len(candidates))]
    return {
        "seed": seed,
        "contextual": contextual,
        "flip": flip,
        "arm": arm,
        "contexts": [context[:8], context[8:]],
        "motors": [motor[:8], motor[8:]],
        "senses": [sensor[:16], sensor[16:]],
        "exposure": frames,
    }


def choice(counts):
    return next(
        (i for i in range(2) if counts[i] >= 4 and counts[i] - counts[1 - i] >= 2), -1
    )


def measure(spec):
    series, seed, family, contextual, arm = spec
    job = request(seed, family, contextual, arm)
    native, cost = execute(job, 120, BINARY)
    assert_that(native is not None, f"Native history failed {spec} {cost}")
    contacts = native["edges"]
    assert_that([native["cells"], len(contacts)] == [208, 5648], "Graph changed")
    assert_that(len(native["exposure"]) == len(job["exposure"]), "Exposure changed")
    flip = job["flip"] ^ (arm == "swapped")
    exposure = []
    lamps = [False, False]
    for (context, action), r in zip(job["exposure"], native["exposure"], strict=True):
        expected = action ^ (context if contextual else 0) ^ flip
        lamps[expected] = not lamps[expected]
        assert_that(
            r["executed"] == action and r["motor_spikes"] == 8 and r["feedback"],
            "Missing real actuation",
        )
        assert_that(
            r["effect"] == [expected, lamps[expected]], "Wrong physical lamp state"
        )
        assert_that(len(r["copies"]) == 8, "Missing motor copy")
        copy_time = 20400 if arm == "late" else 10400
        assert_that(all(t == copy_time for t, _ in r["copies"]), "Copy timing changed")
        exposure.append([context, action, r["effect"], r["changes"], len(r["relays"])])

    probes = []
    for phase in ("before", "after"):
        for q in native[phase]:
            mode, context, motor = q["mode"], q["context"], q["motor"]
            r = q["result"]
            assert_that(
                not r["feedback"] and not r["changes"], "Probe got feedback or learned"
            )
            assert_that(
                r["executed"] == motor
                and r["motor_spikes"] == (8 if motor is not None else 0),
                "Probe action failed",
            )
            expected = (
                r["effect"][0] if motor is not None and context is not None else -1
            )
            if motor is not None:
                wants = (
                    motor
                    ^ (context if contextual and context is not None else 0)
                    ^ flip
                )
                assert_that(r["effect"][0] == wants, "Probe world route changed")
                copy_time = 20400 if mode == "late_probe" else 10400
                assert_that(
                    len(r["copies"]) == 8
                    and all(t == copy_time for t, _ in r["copies"]),
                    "Probe copy timing changed",
                )
            else:
                assert_that(
                    r["effect"] is None and not r["copies"],
                    "Inactive motor altered world",
                )
            probes.append(
                {
                    "phase": phase,
                    "mode": mode,
                    "context": context,
                    "motor": motor,
                    "effect": r["effect"],
                    "expected": expected,
                    "choice": choice(r["predicted_counts"]),
                    "counts": r["predicted_counts"],
                    "relay_spikes": len(r["relays"]),
                    "sensor_spikes": len(r["senses"]),
                }
            )
    assert_that(
        arm != "frozen" or not any(r[3] for r in exposure), "Frozen weights changed"
    )
    return {
        "series": series,
        "seed": seed,
        "family": family,
        "contextual": contextual,
        "arm": arm,
        "graph": runner.digest(contacts),
        "ports": runner.digest([job["contexts"], job["motors"], job["senses"]]),
        "native_hash": runner.digest(native),
        "request_hash": runner.digest(job),
        "exposure": exposure,
        "probes": probes,
    }


def responses(r, phase, probe):
    if probe == "isolated":
        return [
            p
            for p in r["probes"]
            if p["phase"] == phase and (p["mode"] == "no_context" or p["motor"] is None)
        ]
    return [
        p
        for p in r["probes"]
        if p["phase"] == phase and p["mode"] == probe and p["motor"] is not None
    ]


def successes(r, phase, probe):
    selected = responses(r, phase, probe)
    expected = (
        (5 if r["contextual"] else 4)
        if probe == "isolated"
        else (4 if r["contextual"] else 2)
    )
    assert_that(len(selected) == expected, "Probe missing")
    return int(all(q["choice"] == q["expected"] for q in selected))


def strict(r, phase="after", probe="normal"):
    return successes(r, phase, probe) * successes(r, phase, "isolated")


def analyze(records):
    graphs, waves, arms = {}, {}, {}
    for r in records:
        seed, family, contextual = (r["seed"], r["family"], r["contextual"])
        p = r["graph"], r["ports"]
        assert_that(graphs.setdefault((seed, family), p) == p, "Graph or ports changed")
        physical = [x[:2] for x in r["exposure"]]
        assert_that(
            waves.setdefault((seed, family, contextual), physical) == physical,
            "Actions differ across arms",
        )
        arms.setdefault((r["series"], contextual, r["arm"]), []).append(r)
    summaries, contrasts = [], []
    for (series, contextual, arm), cohort in arms.items():
        events = [p for r in cohort for p in responses(r, "after", "normal")]
        summary = {
            "series": series,
            "contextual": contextual,
            "arm": arm,
            "pairs": len(cohort),
            "before_strict": sum(strict(r, "before") for r in cohort),
            "after_complete": sum(successes(r, "after", "normal") for r in cohort),
            "after_strict": sum(strict(r) for r in cohort),
            "after_delayed_probe": sum(strict(r, probe="late_probe") for r in cohort),
            "correct_probes": sum(p["choice"] == p["expected"] for p in events),
            "wrong_probes": sum(
                p["choice"] >= 0 and p["choice"] != p["expected"] for p in events
            ),
            "silent_probes": sum(not any(p["counts"]) for p in events),
            "isolated_spikes": sum(
                p["sensor_spikes"]
                for r in cohort
                for p in responses(r, "after", "isolated")
            ),
            "physical_actions": sum(len(r["exposure"]) for r in cohort),
        }
        summaries.append(summary)
        if arm != "normal":
            continue
        main = crossed(cohort, strict)
        for tag in ("frozen", "late", "late_probe"):
            base = (
                crossed(cohort, lambda r: strict(r, probe="late_probe"))
                if tag == "late_probe"
                else crossed(arms[series, contextual, tag], strict)
            )
            delta, low, high = interval(main - base)
            contrasts.append(
                {
                    "series": series,
                    "contextual": contextual,
                    "control": tag,
                    "gain": delta,
                    "lower95": low,
                    "upper95": high,
                    "passes": bool(main.mean() >= 0.5 and delta >= 0.25 and low > 0),
                }
            )
        swapped = crossed(arms[series, contextual, "swapped"], strict)
        contrasts.append(
            {
                "series": series,
                "contextual": contextual,
                "control": "opposite_physical_route",
                "gain": float((main * swapped).mean()),
                "lower95": "",
                "upper95": "",
                "passes": bool((main * swapped).mean() >= 0.5),
            }
        )
    return {"summary.csv": summaries, "effects.csv": contrasts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "verify", "replay"))
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    saved = RESULTS / "observations.json.gz"
    if args.command == "run":
        assert_that(not saved.exists(), "Use a fresh result target")
    else:
        original = runner.load(saved)
        for path, digest in original["sources"].items():
            assert_that(
                reference_source(path, digest), f"Source differs from reference {path}"
            )
    if args.command == "verify":
        records = original["records"]
    else:
        native = checksum(BINARY)
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            records = list(pool.map(measure, design()))
        assert_that(checksum(BINARY) == native, "Native host changed")
        if args.command == "replay":
            assert_that(records == original["records"], "Native replay differs")
    keys = ("series", "seed", "family", "contextual", "arm")
    assert_that(
        [tuple(r[k] for k in keys) for r in records] == list(design()), "Cohort differs"
    )
    tables = analyze(records)
    if args.command == "run":
        paths = (HERE / "PLAN.md", Path(__file__), LAB / "examples/action_effect.rs")
        runner.save(
            saved,
            {
                "D_binary": native,
                "sources": {str(p.relative_to(LAB)): checksum(p) for p in paths},
                "records": records,
            },
        )
        for name, rows in tables.items():
            write(RESULTS / name, rows)
    else:
        for name, rows in tables.items():
            with (RESULTS / name).open(newline="", encoding="utf-8") as file:
                table = csv.DictReader(file)
                actual = list(table)
                assert_that(
                    actual == [{k: str(v) for k, v in r.items()} for r in rows],
                    f"Table changed {name}",
                )
    print(f"{args.command}: verified {len(records)} native action histories")


if __name__ == "__main__":
    main()
