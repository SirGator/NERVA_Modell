"""Track the fixed crossed-feedback RGB corpus through pooling and ADC."""

import argparse
from collections import Counter
import json
from itertools import product
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory

from action_effect.debian_goal_choice.saturation import study as corpus
from baby0.vm import require
from context_desktop_loop import study as desktop
from neural_scaling import runner
from selectivity.tables import write
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
RESULTS = HERE / "results"
BINARY = LAB / "target/release/nerva-saturation-sensor-audit"
CORPUS = corpus.RESULTS / "observations.json.gz"
QUANTUM = 8 / (255 * 16_000)


def records():
    session = runner.load(CORPUS)
    corpus.analyze(session["data"])
    return session["data"]["records"]


def changed(row):
    return row["action"] in corpus.CONTEXTS and row["action"] != row["context"]


def batch(private, rows):
    ids = {key for row in rows for key in (row["before"], row["after"])}
    frames = private / "frames"
    with TemporaryDirectory() as work:
        source = {}
        for key in sorted(ids):
            path = Path(work) / (key + ".rgb")
            path.write_bytes(desktop.read_rgb(frames, key))
            source[key] = path

        def read(pair, threshold=None):
            options = [] if threshold is None else [repr(threshold)]
            return json.loads(check_output([BINARY, *(source[h] for h in pair), *options]))

        pairs = sorted({(r["before"], r["after"]) for r in rows})
        raw = {p: read(p) for p in pairs}
        noise = max(
            (8 * abs(v) for row in rows if row["scene"] == "pattern" and not changed(row)
             for _, v in raw[row["before"], row["after"]]["coarse"]["difference"]),
            default=0.,
        )
        threshold = max(16 * QUANTUM, noise + 2 * QUANTUM)
        audits = []
        for pair in pairs:
            calibrated = read(pair, threshold)
            adjusted = calibrated["coarse"].pop("adjusted_8")
            calibrated["coarse"]["adjusted_8"] = None
            require(calibrated == raw[pair], "Threshold intervention changed pre-ADC sensor state")
            audits.append({"pair": list(pair), "audit": raw[pair], "calibrated_8": adjusted})
    return {"threshold": threshold, "calibration_noise": noise, "pairs": audits}


def analyze(rows, audit):
    measured = {tuple(r["pair"]): r for r in audit["pairs"]}
    require(len(measured) == len(audit["pairs"]), "Duplicate measured pair")
    time_gate = Counter()
    table = []
    observed_noise = []
    for row in rows:
        rec = measured[row["before"], row["after"]]
        coarse, fine, pixels = (rec["audit"][k] for k in ("coarse", "fine", "pixels"))
        require(
            all(coarse[f"standard_{gain}"] == row["pulses"]["after"][f"difference_{gain}"]
                for gain in (1, 8))
            and coarse["stationary_nonzero"] == fine["stationary_nonzero"] == 0,
            "Historical receptor output or temporal baseline changed",
        )
        effect = changed(row)
        require(bool(pixels["changed"]) == bool(pixels["absolute"]) == effect,
                "Physical RGB and crossed-effect classes differ")
        peak = max((abs(v) for _, v in coarse["difference"]), default=0.)
        if row["scene"] == "pattern" and not effect:
            observed_noise.append(8 * peak)
        signed = tuple(coarse["difference"])
        time_gate["raw_visible"] += int(bool(signed) and effect)
        if row["scene"] == "light":
            for variant, pulses in (("calibrated", rec["calibrated_8"]), ("square", fine["standard_8"])):
                count = bool(pulses)
                if effect:
                    time_gate[f"{variant}_positive"] += int(count)
                    time_gate[f"{variant}_wanted"] += 1
                else:
                    time_gate[f"{variant}_false"] += int(count)
                    time_gate[f"{variant}_null"] += 1
        table.append({
            **{name: row[name] for name in ("scene", "context", "block", "action")},
            "physical_effect": int(effect), "changed_pixels": pixels["changed"],
            "positive_rgb": pixels["positive"], "negative_rgb": pixels["negative"],
            "l1_rgb": pixels["absolute"],
            "raw_8x8_nonzero": len(signed), "raw_8x8_peak": peak,
            "gain8_peak_before_adc": 8 * peak,
            "historical_1_impulses": len(coarse["standard_1"]),
            "historical_8_impulses": len(coarse["standard_8"]),
            "lowered_8_impulses": len(rec["calibrated_8"]),
            "square_8_impulses": len(fine["standard_8"]),
        })
    noise = max(observed_noise, default=0.)
    require(audit["calibration_noise"] == noise and audit["threshold"] == max(16 * QUANTUM, noise + 2 * QUANTUM),
            "Calibration no longer matches only the declared controls")
    summary = []
    for scene, context, action in product(corpus.SCENES, corpus.CONTEXTS, corpus.ACTIONS):
        group = [r for r in table if (r["scene"], r["context"], r["action"]) == (scene, context, action)]
        summary.append({
            "scene": scene, "context": context, "action": action, "n": len(group),
            **{key: sum(r[key] > 0 for r in group) for key in (
                "physical_effect", "raw_8x8_nonzero", "historical_1_impulses", "historical_8_impulses",
                "lowered_8_impulses", "square_8_impulses",
            )},
            "max_gain8_peak_before_adc": max(r["gain8_peak_before_adc"] for r in group),
        })
    gate = {
        "threshold": audit["threshold"],
        "physical_effects_visible_before_adc": time_gate["raw_visible"],
    }
    for variant in ("calibrated", "square"):
        positive, wanted, false, null = (time_gate[f"{variant}_{k}"] for k in ("positive", "wanted", "false", "null"))
        gate[variant] = {
            "detected": positive, "positive_cases": wanted,
            "false_effects": false, "null_cases": null,
            "passed": positive == wanted == 8 and false == 0 and null == 24,
        }
    return {"trials.csv": table, "summary.csv": summary}, gate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "verify", "replay"))
    parser.add_argument("--private", type=Path)
    opt = parser.parse_args()
    saved_path = RESULTS / "observations.json.gz"
    rows = records()
    if opt.command == "run":
        require(not saved_path.exists(), "Use a fresh result archive")
    else:
        saved = runner.load(saved_path)
        for path, digest in saved["sources"].items():
            require(checksum(LAB / path) == digest, f"Source changed {path}")
    if opt.command == "verify":
        audit = saved["audit"]
    else:
        require(opt.private is not None, "Private measured RGB frames are required")
        binary = checksum(BINARY)
        audit = batch(opt.private, rows)
        require(checksum(BINARY) == binary, "Standalone sensor audit changed during replay")
        if opt.command == "replay":
            require(audit == saved["audit"], "Signed receptor audit differed")
    tables, gate = analyze(rows, audit)
    if opt.command == "run":
        RESULTS.mkdir(exist_ok=True)
        sources = (CORPUS, HERE / "PLAN.md", HERE / "Cargo.toml", HERE / "Cargo.lock",
                   HERE / "src/main.rs", HERE / "study.py", LAB / "sensor_adaptation/receptors.rs")
        runner.save(saved_path, {
            "binary": binary,
            "sources": {str(p.relative_to(LAB)): checksum(p) for p in sources},
            "audit": audit,
        })
        runner.save(RESULTS / "decision.json", gate)
        for name, table in tables.items():
            write(RESULTS / name, table)
    else:
        require(gate == runner.load(RESULTS / "decision.json"), "Held-out sensory gate changed")
        with TemporaryDirectory() as work:
            for name, table in tables.items():
                target = Path(work) / name
                write(target, table)
                require(target.read_bytes() == (RESULTS / name).read_bytes(), f"Table changed {name}")
    print("Signed saturation audit:", gate)


if __name__ == "__main__":
    main()
