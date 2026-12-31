"""Read-only growth audits and short, paired interventions on pilot checkpoints."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from itertools import islice
import json
import os
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory

from sensory_model.build import INTRINSIC_REVISION as REVISION, RESEARCH

from . import journal
from .intrinsic_line import HOUR, START, STEPS, sealed_input
from .line_history import read

TARGET = RESEARCH / "target/intrinsic-growth"
BINARY = TARGET / "release/examples/intrinsic_growth"
RESULT = Path(__file__).with_name("intrinsic-growth.json.gz")
ARMS = ("intact", "G", "H")
WINDOWS = 100


def build():
    TARGET.mkdir(parents=True, exist_ok=True)
    raw = subprocess.check_output(
        ["git", "-C", RESEARCH.parents[1] / "NERVA", "archive", REVISION, "Cargo.toml", "src"]
    )
    with TemporaryDirectory(dir=TARGET, prefix="framework-") as src:
        with tarfile.open(fileobj=BytesIO(raw)) as archive:
            archive.extractall(src, filter="data")
        for action in ("build", "test"):
            subprocess.run(
                ["cargo", "--config", "paths=" + json.dumps([src]), action,
                 "--locked", "--release", "--offline", "--example", "intrinsic_growth",
                 "--features", "intrinsic-research", "--target-dir", TARGET, "--jobs", "2"],
                cwd=RESEARCH,
                env=os.environ | {"NERVA_OBSERVER_FRAMEWORK": REVISION},
                check=True,
            )


def checked(ok, label):
    if not ok:
        raise ValueError(label)


def inventory(root, pilot, last):
    """Match both native and branch state to the published, chained pilot summaries."""
    parent = root / "guarded/segment-0001"
    before = journal.validated(parent)
    journal.native_input(parent, before, observer=root / "bin/observe")
    previous = None
    checkpoints = []
    for number in range(2, 8):
        folder, meta = sealed_input(root, number, parent, before, last)
        offset = meta["native"]["offset"]
        summary = pilot / str(offset) / "summary.json"
        m = read(summary)
        checked(
            offset == START + STEPS * (number - 1) == m["offset"]
            and m["framework"] == REVISION and m["seed"] is None
            and m["recorded_framework"] == meta["framework_revision"]
            and m["from"] == before["native"]["offset"]
            and m["source"] == before["native"]["sha256"]
            and m["journal"] == meta["journal_sha256"]
            and m["expected"] == m["hashes"]["intact"] == meta["native"]["sha256"]
            and m["parent_summary"] == previous, "pilot lineage",
        )
        for arm in ARMS:
            path = summary.parent / arm
            checked(
                m["hashes"][arm] == journal.fingerprint(path / "model.nvm")
                and m["branches"][arm] == journal.fingerprint(path / "branch.bin"),
                "pilot state changed",
            )
        previous = journal.fingerprint(summary)
        checkpoints.append((folder, meta, previous, m))
        parent, before = folder, meta
    return checkpoints


def frames(folder, directory, length):
    inputs = []
    for r in islice(journal.entries(folder), length):
        frame = directory / f"{r['image']}.ppm"
        if not frame.is_file():
            journal.restore_frame(folder, r["image"], frame)
        inputs.append(journal.observation(frame, r["executed"], r.get("blocked_feedback")))
    checked(len(inputs) == length, "short input sequence")
    return inputs


def totals(rows):
    out = {k: sum(row[k] for row in rows) for k in rows[0] if k != "min_below_us"}
    out["min_below_us"] = min((row["min_below_us"] for row in rows if row["min_below_us"] is not None), default=None)
    out["max_deleted_utility"] = max(row["max_deleted_utility"] for row in rows)
    out["max_drive"] = max(row["max_drive"] for row in rows)
    for k in ("mean_input", "mean_firing"):
        out[k] = round(out[k] / len(rows), 6)
    return out


def verify_row(row, n):
    checked(row["qualified"] + row["no_neighbor"] + row["no_score"] == n, "target count")
    checked(row["qualified"] <= row["candidates"], "candidate count")
    checked(row["above_gate"] == row["formed"] + row["requested_without_neighbor"]
          + row["requested_without_score"], "unexplained demand")
    checked(row["formed"] <= row["qualified"], "unqualified birth")
    checked(row["drive_rose"] + row["drive_fell"] <= row["updated"] <= n, "maintenance")
    checked(0 <= row["at_zero"] + row["above_gate"] <= n
          and (row["max_drive"] > 0.5) == bool(row["above_gate"]), "demand threshold")


def verify_arm(arm):
    for k in ("first", "low", "high"):
        verify_row(arm[k], 256)
    verify_row(arm["totals"], WINDOWS // 2 * 256)
    for intervention in (arm["low"], arm["high"]):
        checked(all(arm["first"][k] == intervention[k] for k in (
            "qualified", "candidates", "no_neighbor", "no_score", "under_input",
            "mean_firing", "mean_input", "removed"
        )), "changed preconditions")
    checked(arm["low"]["above_gate"] == 0 and arm["high"]["above_gate"] == 256,
            "drive control did not separate the gates")


def dark_control(inputs, work):
    from PIL import Image

    black = work / "black.ppm"
    with Image.open(inputs[0]["frame"]) as first:
        Image.new("RGB", first.size).save(black, "PPM")
    return [request | {"frame": str(black)} if i < 2 * WINDOWS else request
            for i, request in enumerate(inputs)]


def phases(sample):
    rows = sample["rows"]
    checked(len(rows) == 3 * WINDOWS // 2, "short challenge")
    split = 2 * WINDOWS
    activity = [[sum(col) for col in zip(*phase, strict=True)] for phase in
                (sample["activity"][:split], sample["activity"][split:])]
    return dict(inventory=sample["inventory"], activity=activity,
                pre=totals(rows[:WINDOWS]), post=totals(rows[WINDOWS:]), first_back=rows[WINDOWS],
                first_search=next((2*i for i, r in enumerate(rows) if r["above_gate"]), None),
                first_formation=next((2*i for i, r in enumerate(rows) if r["formed"]), None))


def probe(request):
    raw = json.loads(subprocess.check_output([BINARY], input=journal.compact(request).encode()))
    sample = raw.pop("natural")
    rows = sample["rows"]
    checked(len(rows)*2 == len(request["inputs"]) and raw.pop("framework") == REVISION, "wrong growth audit")
    for row in rows:
        verify_row(row, 256)
    rules = raw.pop("rules")
    checked(rules["growth_threshold"] == 0.5 and rules["radius"] == 0.25, "wrong growth rules")
    arm = dict(raw, first=rows[0], totals=totals(rows[:WINDOWS // 2]))
    verify_arm(arm)
    return arm, rules, sample


def measure(root, pilot, last, snapshots=False):
    root, pilot, last = root.resolve(), pilot.resolve(), last.resolve()
    checked(not snapshots or not (TARGET / "probes").exists(), "probe directory already exists")
    checkpoints = inventory(root, pilot, last)
    binary = journal.fingerprint(BINARY)
    results = []
    rules = None
    for i in reversed(range(len(checkpoints))):
        _, _, fingerprint, manifest = checkpoints[i]
        offset = manifest["offset"]
        # Use the actual subsequent recorded stimuli when available. At 60
        # minutes repeat the same prefix as at 50 minutes as a diagnostic only.
        folder, meta, _, _ = checkpoints[min(i + 1, len(checkpoints) - 1)]
        with TemporaryDirectory(dir=TARGET, prefix="frames-") as work:
            inputs = frames(folder, Path(work), WINDOWS * (3 if offset == HOUR else 1))
            if offset == HOUR:
                dark = dark_control(inputs, Path(work))
            output = {}
            jobs = {}
            with ThreadPoolExecutor(max_workers=2) as pool:
                for name in ARMS:
                    def schedule(condition, payload):
                        if snapshots and offset == HOUR:
                            payload["snapshots"] = str(TARGET / "probes" / name / condition)
                        jobs[name, condition] = pool.submit(probe, payload)
                    request = dict(
                        path=str(pilot / str(offset) / name), arm=name, offset=offset, inputs=inputs,
                        inhibition=meta["config"].get("blocked_motion_inhibition"),
                    )
                    schedule("unaltered", request.copy())
                    if offset == HOUR:
                        interrupted = request | {"inputs": dark, "dark": True}
                        schedule("interrupted", interrupted.copy())
                        schedule("unpruned", interrupted | {"unpruned": True})
            for name in ARMS:
                arm, params, rows = jobs[name, "unaltered"].result()
                if offset == HOUR:
                    _, control_params, blank = jobs[name, "interrupted"].result()
                    _, preserved_params, preserved = jobs[name, "unpruned"].result()
                    checked(params == control_params == preserved_params, "different control")
                    arm["visual_test"] = dict(unaltered=phases(rows), interrupted=phases(blank),
                                              unpruned=phases(preserved))
                    journal.store(TARGET / (name + "-visual.json"), arm["visual_test"])
                if rules is None:
                    rules = params
                checked(rules == params, "different formation rules")
                arm["historical"] = {
                    k: sum(b["arms"][name][k] for b in manifest["blocks"])
                    for k in ("formed", "removed")
                }
                output[name] = arm
                t = arm["totals"]
                print(offset, name, t["above_gate"], t["qualified"], t["formed"],
                      arm["high"]["formed"], flush=True)
            results.append(dict(offset=offset, model_summary=fingerprint,
                                input_offset=meta["native"]["offset"] - STEPS,
                                input_journal=meta["journal_sha256"], arms=output))
    checked(binary == journal.fingerprint(BINARY)
            and checkpoints == inventory(root, pilot, last), "pilot or executable changed")
    return dict(framework=REVISION, windows=WINDOWS, rules=rules, samples=results[::-1])


def verify(data):
    checked(data["framework"] == REVISION and data["windows"] == WINDOWS, "version")
    offsets = range(START + STEPS, HOUR + 1, STEPS)
    for expected, sample in zip(offsets, data["samples"], strict=True):
        checked(sample["offset"] == expected and sample["input_offset"] == min(expected, HOUR - STEPS),
                "input clock")
        for arm in ARMS:
            record = sample["arms"][arm]
            verify_arm(record)
            if expected == HOUR:
                test = record["visual_test"]
                checked(test["interrupted"]["activity"][0][0] == test["unpruned"]["activity"][0][0] == 0,
                        "unexpected visual pulses during darkness")
                for name in ("unaltered", "interrupted", "unpruned"):
                    challenge = test[name]
                    verify_row(challenge["pre"], WINDOWS * 256)
                    verify_row(challenge["post"], WINDOWS // 2 * 256)
                    verify_row(challenge["first_back"], 256)
                    for i, stage in enumerate(("pre", "post")):
                        stats = challenge[stage]
                        checked(sum(challenge["inventory"][i+1]) == sum(challenge["inventory"][i])
                                + stats["formed"] - stats["removed"], "contact balance")
                        if name == "unpruned":
                            checked(stats["removed"] == 0, "pruning during intervention")
                checked(test["interrupted"]["activity"][1][0] == test["unpruned"]["activity"][1][0],
                        "different visual input after dark exposure")
                dark = test["interrupted"]["pre"]
                checked(dark["audited_deletions"] == dark["removed"]
                        and dark["min_below_us"] is not None
                        and dark["min_below_us"] >= data["rules"]["min_below_duration_us"]
                        and dark["max_deleted_utility"] < data["rules"]["pruning_threshold"],
                        "unsupported pruning")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--collect", nargs=3, type=Path, metavar=("ROOT", "PILOT", "LAST"))
    parser.add_argument("--snapshots", action="store_true")
    args = parser.parse_args()
    if args.build:
        build()
    if args.collect:
        result = measure(*args.collect, snapshots=args.snapshots)
        verify(result)
        journal.store(RESULT, result)
    else:
        verify(read(RESULT))
        print("Verified", RESULT.name)
