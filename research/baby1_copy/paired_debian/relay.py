"""Measure transfer of matched physical effects through a frozen native Baby-1."""

import argparse
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from baby1_action_copy import study
from baby1_native.study import STAGES
from context_desktop_loop import study as desktop
from neural_scaling import runner
from selectivity.tables import write

from .capture import ACTIONS, POINTERS, TILES, name

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "relay_results"
SEEDS = (92041, 92042, 92043)
REGIONS = (*STAGES, "effect")


def design():
    return list(product(SEEDS, TILES, POINTERS))


def probe(binary, source):
    archive = runner.load(source / "manifest.json")
    indexed = {(r["tile"], r["pointer"], r["action"]): r for r in archive["records"]}
    records = []
    with TemporaryDirectory(prefix="nerva-paired-relay-") as temp:
        root = Path(temp)
        for seed, tile, pointer in design():
            folder = root / f"{seed}-{tile}-{pointer}"
            folder.mkdir(mode=0o700)
            checkpoint = folder / "before.ndm"
            previous = indexed[tile, pointer, "wait"]["before"]
            before = desktop.read_rgb(
                source / name(tile, pointer, "wait") / "frames", previous
            )
            with study.organism(folder / "start", seed, "frozen") as host:
                started = host.step(before)
                state = host.save(checkpoint)
            responses = {}
            for action in ACTIONS:
                setting = indexed[tile, pointer, action]
                require(
                    setting["before"] == previous,
                    "inputs from different initial conditions",
                )
                image = desktop.read_rgb(
                    source / name(tile, pointer, action) / "frames", setting["after"]
                )
                with study.organism(
                    folder / action, seed, "frozen", checkpoint
                ) as host:
                    result = host.step(image)
                require(
                    result["step"] == 2
                    and result["changes"] == 0
                    and result["copy"]["ack_step"] is None
                    and not result["copy"]["spikes"],
                    "fork changed weights or received an actuator cue",
                )
                require(
                    all(
                        result[key] == started[key]
                        for key in ("cells", "edges", "topology")
                    ),
                    "fork differs in graph inventory",
                )
                responses[action] = {"image": setting["after"], "result": result}
            records.append(
                {
                    "seed": seed,
                    "tile": tile,
                    "pointer": pointer,
                    "prior_rgb": previous,
                    "state": state,
                    "started": started,
                    "responses": responses,
                }
            )
    return {
        "sha256": fingerprint(binary),
        "capture": fingerprint(source / "manifest.json"),
        "records": records,
    }


def code(response, stage, timed):
    if stage == "effect":
        return response["copy"]["effect_hash" if timed else "effect_spikes"]
    return response["hashes" if timed else "spikes"][STAGES.index(stage)]


def summaries(bundle):
    records = bundle["records"]
    require(
        [(r["seed"], r["tile"], r["pointer"]) for r in records] == design(),
        "incomplete panel",
    )
    rows = []
    for stage in (*REGIONS, "quorum", "action"):
        for kind in ("exact_spikes", "count") if stage in REGIONS else ("decision",):
            totals = [0, 0, 0, 0]
            for record in records:
                responses = [
                    record["responses"][action]["result"] for action in ACTIONS
                ]
                if stage in REGIONS:
                    wait, a, b = [
                        code(out, stage, kind == "exact_spikes") for out in responses
                    ]
                else:
                    key = "quorum_us" if stage == "quorum" else "action"
                    wait, a, b = [out[key] for out in responses]
                for i, different in enumerate(
                    (a != b, a != wait, b != wait, a != b and a != wait and b != wait)
                ):
                    totals[i] += different
            rows.append(
                dict(
                    zip(
                        (
                            "stage",
                            "code",
                            "pairs",
                            "a_b",
                            "a_wait",
                            "b_wait",
                            "all_distinct",
                        ),
                        (stage, kind, len(records), *totals),
                        strict=True,
                    )
                )
            )
    return rows


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("run", "verify", "replay"))
    cli.add_argument("--private", type=Path)
    args = cli.parse_args()
    raw = RESULTS / "observations.json.gz"
    if args.command == "run":
        require(args.private is not None, "original paired RGB directory required")
        RESULTS.mkdir()
    else:
        original = runner.load(raw)
    if args.command == "verify":
        bundle = original
    else:
        require(args.private is not None, "original paired RGB directory required")
        bundle = probe(study.binary("frozen"), args.private.resolve())
        if args.command == "replay":
            require(bundle == original, "frozen RGB replay differed")
    rows = summaries(bundle)
    if args.command == "run":
        runner.save(raw, bundle)
        write(RESULTS / "summary.csv", rows)
    else:
        with TemporaryDirectory() as work:
            dest = Path(work) / "summary.csv"
            write(dest, rows)
            require(
                dest.read_bytes() == (RESULTS / "summary.csv").read_bytes(),
                "summary differs",
            )
    print(len(bundle["records"]), "matched frozen RGB trials verified")


if __name__ == "__main__":
    main()
