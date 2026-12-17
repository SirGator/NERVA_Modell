"""Measure crossed physical no-effect contexts with the unchanged Baby-1 receptor host."""

import argparse
from collections import Counter
from itertools import product
from pathlib import Path
from random import Random
from statistics import median
from tempfile import TemporaryDirectory
from time import monotonic_ns

from action_effect.debian_trajectories import capture
from baby0.state import fingerprint
from baby0.vm import guest, require
from baby1_copy.sensory_effect.analysis import representations
from baby1_copy.sensory_effect.capture import BINARY, capture as transduce
from context_desktop_loop import study as desktop
from ndm_desktop import model
from neural_scaling import runner
from selectivity.tables import write

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
SCENES = ("pattern", "light")
CONTEXTS = ("a", "b")
ACTIONS = ("a", "b", "wait", "idle")
BLOCKS = range(1, 5)
CODES = ("exact", "binned", "counts", "carriers")
MODES = ("contrast_1", "contrast_8", "difference_1", "difference_8")


def design():
    for scene, context in product(SCENES, CONTEXTS):
        rng = Random(capture.SCENES[scene][1] ^ ord(context) ^ 0x952CF491)
        for block in BLOCKS:
            for action in rng.sample(ACTIONS, len(ACTIONS)):
                yield scene, context, block, action


def setup(vm, scene, filled):
    tile, _ = capture.SCENES[scene]
    capture.place(vm, tile)
    require(vm.act("click", "saturated-setup")["event"] == {"click": scene, "used": True},
            "Unexpected physical background")
    capture.place(vm, capture.ERASE)
    capture.erase(vm, used=filled)


def pulse_record(frames, hashes):
    observations = transduce(frames, hashes, bands=False)
    require(len(observations) == 3, "Missing before or after sensor samples")
    return {
        label: {mode: r["actual"][mode] for mode in MODES}
        for label, r in zip(("reference", "before", "after"), observations, strict=True)
    }


def acquire(root):
    frames = root / "frames"
    frames.mkdir(mode=0o700)
    groups = list(design())
    rows, setups = [], []
    filled = False
    model.BIN = BINARY
    with guest(root, None, desktop.ORIGIN) as vm:
        for scene in SCENES:
            setup(vm, scene, filled)
            for context in CONTEXTS:
                ports = [capture.key(vm, context) for _ in range(48)]
                reference = capture.Image.save(frames, capture.stable(vm))
                setups.append({"scene": scene, "context": context, "receipts": ports,
                               "before": reference.key})
                filled = True
                for candidate, source, block, action in groups:
                    if (candidate, source) != (scene, context):
                        continue
                    before = capture.Image.save(frames, vm.read())
                    require(reference.key == before.key, "Fixed saturation context changed before action")
                    started = monotonic_ns()
                    event = None if action == "idle" else capture.key(vm, action)
                    effect = desktop.next_picture(vm, started / 1e9)
                    elapsed_us = (monotonic_ns() - started) // 1_000
                    after = capture.Image.save(frames, effect)
                    sample = {"scene": scene, "context": context, "block": block,
                              "action": action, "event": event, "elapsed_us": elapsed_us,
                              "reference": reference.key, "before": before.key, "after": after.key}
                    if action in CONTEXTS and action != context:
                        capture.erase(vm)
                        sample["restore_receipt"] = capture.key(vm, context)
                    else:
                        sample["restore_receipt"] = None
                    restored = capture.Image.save(frames, capture.stable(vm))
                    sample["restored"] = restored.key
                    sample["pulses"] = pulse_record(frames, [reference.key, before.key, after.key])
                    rows.append(sample)
                    runner.save(root / "observations.json", {"setups": setups, "records": rows})
                    require(restored.key == reference.key, "Full visual context could not be restored")
                print(scene, context, "16 measured physical trials", flush=True)
    return {"setups": setups, "records": rows}


def analyze(data):
    records, setups = data["records"], data["setups"]
    require(
        [(r["scene"], r["context"], r["block"], r["action"]) for r in records] == list(design()),
        "Missing or reordered physical samples",
    )
    require(
        [(r["scene"], r["context"]) for r in setups] == list(product(SCENES, CONTEXTS))
        and all(r["receipts"] == [{"key": r["context"]}] * 48 for r in setups),
        "Context setup lacks the required physical receipts",
    )
    baselines = {(r["scene"], r["context"]): r["before"] for r in setups}
    modes = {}
    groups = {}
    for row in records:
        key = (row["scene"], row["context"])
        action = row["action"]
        event = {"key": action} if action in CONTEXTS else ({} if action == "wait" else None)
        require(row["event"] == event, "Control and actual HID were mixed")
        require(row["reference"] == row["before"] == row["restored"] == baselines[key],
                "Before images or restored context diverged")
        require(row["elapsed_us"] > 0, "Invalid physical timing measurement")
        expected = action in CONTEXTS and action != row["context"]
        require(
            row["restore_receipt"] == ({"key": row["context"]} if expected else None),
            "Wrong restorative HID",
        )
        for mode in MODES:
            before = row["pulses"]["before"][mode]
            representations(before)
            representations(row["pulses"]["after"][mode])
            if mode.startswith("contrast"):
                require(row["pulses"]["reference"][mode] == before, "Tonic response drifted on identical input")
            modes.setdefault((*key, mode), []).append(before)
        groups.setdefault((*key, action), []).append(row)
    summary = []
    for (scene, context, action), cohort in sorted(groups.items()):
        durations = [r["elapsed_us"] for r in cohort]
        summary.append({
            "scene": scene, "context": context, "action": action, "n": len(cohort),
            "hid_confirmed": sum(r["event"] == {"key": action} for r in cohort),
            "visible_changes": sum(r["before"] != r["after"] for r in cohort),
            "before_difference_1": sum(bool(r["pulses"]["before"]["difference_1"]) for r in cohort),
            "before_difference_8": sum(bool(r["pulses"]["before"]["difference_8"]) for r in cohort),
            "after_difference_1": sum(bool(r["pulses"]["after"]["difference_1"]) for r in cohort),
            "after_difference_8": sum(bool(r["pulses"]["after"]["difference_8"]) for r in cohort),
            "after_pulses_8": sum(len(r["pulses"]["after"]["difference_8"]) for r in cohort),
            "median_elapsed_us": median(durations),
            "min_elapsed_us": min(durations), "max_elapsed_us": max(durations),
        })
    tonics = []
    for scene, mode in product(SCENES, ("contrast_1", "contrast_8")):
        a, b = [modes[scene, c, mode] for c in CONTEXTS]
        stable = all(all(v == g[0] for v in g) for g in (a, b))
        x, y = representations(a[0]), representations(b[0])
        tonics.append({
            "scene": scene, "mode": mode, "stable_within_context": int(stable),
            "pulses_a": len(a[0]), "pulses_b": len(b[0]),
            **{name: int(x[name] != y[name]) for name in CODES},
        })
    classes = Counter()
    for row in records:
        action = row["action"]
        kind = "different" if action in CONTEXTS and action != row["context"] else (
            "same" if action in CONTEXTS else action
        )
        classes[kind] += 1
        classes[f"{kind}_visible"] += row["before"] != row["after"]
        classes[f"{kind}_phasically_active"] += bool(row["pulses"]["after"]["difference_8"])
        classes["before_phasically_active"] += bool(row["pulses"]["before"]["difference_8"])
    tonic = sum(row["stable_within_context"] and row["exact"] for row in tonics if row["mode"] == "contrast_1")
    gate = {
        "trials": len(records), "scenes_with_distinct_tonic": tonic,
        **{k: classes[k] for k in ("before_phasically_active", *(
            f"{kind}{suffix}"
            for kind, suffix in product(("different", "same", "wait", "idle"), ("", "_visible", "_phasically_active"))
        ))},
        "passed": (
            tonic == len(SCENES) and not classes["before_phasically_active"]
            and classes["different_visible"] == classes["different_phasically_active"] == classes["different"]
            and all(not classes[f"{c}{suffix}"]
                    for c, suffix in product(("same", "wait", "idle"), ("_visible", "_phasically_active")))
        ),
    }
    return {"physical.csv": summary, "tonic.csv": tonics}, gate


def replay(root, data):
    frames = root / "frames"
    model.BIN = BINARY
    inputs = {}
    for row in data["records"]:
        key = (row["reference"], row["before"], row["after"])
        if key not in inputs:
            inputs[key] = pulse_record(frames, key)
            desktop.read_rgb(frames, row["restored"])
        require(inputs[key] == row["pulses"], "Unchanged native sensor replay differs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "verify", "replay"))
    parser.add_argument("--private", type=Path)
    opt = parser.parse_args()
    root = opt.private.resolve() if opt.private else None
    archive = RESULTS / "observations.json.gz"
    if opt.command == "run":
        require(root is not None and not archive.exists(), "Use a fresh private destination and result archive")
        root.mkdir(mode=0o700)
        sensor = fingerprint(BINARY)
        data = acquire(root)
        require(fingerprint(BINARY) == sensor, "Sensor binary changed during acquisition")
        RESULTS.mkdir(exist_ok=True)
        runner.save(archive, {
            "data": data, "sensor": sensor,
            "sources": {name: fingerprint(HERE / name) for name in ("PLAN.md", "study.py")},
        })
    else:
        saved = runner.load(archive)
        data = saved["data"]
        for file, digest in saved["sources"].items():
            require(fingerprint(HERE / file) == digest, f"Source changed {file}")
        if opt.command == "replay":
            require(root is not None, "Original private RGB directory required")
            replay(root, data)
    tables, gate = analyze(data)
    if opt.command == "run":
        for name, rows in tables.items():
            write(RESULTS / name, rows)
        runner.save(RESULTS / "decision.json", gate)
    else:
        require(gate == runner.load(RESULTS / "decision.json"), "Physical feasibility gate differed")
        with TemporaryDirectory() as work:
            for name, rows in tables.items():
                target = Path(work) / name
                write(target, rows)
                require(target.read_bytes() == (RESULTS / name).read_bytes(), f"Table changed {name}")
    print("Saturation sensory feasibility:", gate)


if __name__ == "__main__":
    main()
