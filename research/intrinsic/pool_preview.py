"""H115. One window of zero ON/OFF rates, using a private offline build.

No modification of a recorded checkpoint, no guest connection. Only the
first free window after a gated preview is affected. Stop at a changed key.
"""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import numpy as np

from observatory import journal, sensory_audit
from .audit import require
from .hundred import process, sizes, budget
from .hundred_audit import exact
from .hundred_controls import change, memory_limit
from .long_audit import checked_lines
from .pool_build import GAINS, N, compile_models, generate, hashes
from .terminal_audit import read, pixels, COMMANDS


def build(root, dest):
    study = read(root/"study.json")
    deploy = {}
    memory_limit(100_000_000)
    require(not dest.exists(), "preserve previous build")
    with TemporaryDirectory(dir=dest.parent) as work:
        for mode in GAINS:
            d = Path(work)/mode
            files = generate(root, mode)
            require(hashes(files) == study["records"][mode]["sources"], "different training engine")
            # A test always starts at 48 (before practice) or 4144 (after).
            # Both positions are outside the other branch's 9-window span.
            key = "hundred/pool.rs"
            files[key] = change(files[key], "            h.poisson.push(ReceptorSignal {", """
            let value = if p > 0 && matches!(h.tick, 80 | 4176) { 0.0 } else { value };
            h.poisson.push(ReceptorSignal {""")
            compile_models(d, files)
            require(sizes(d/"hold") == study["dims"], "changed model layout")
            deploy[mode] = dict(sources=hashes(files), program=journal.fingerprint(d/"hold"))
        dest.mkdir()
        for mode in GAINS:
            shutil.copy2(Path(work)/mode/"hold", dest/mode)
    journal.store(dest/"study.json", dict(engines=deploy, study=journal.fingerprint(root/"study.json"),
                  plan=journal.fingerprint(Path(__file__).with_name("H115.md"))))


def optical(folder, rows):
    rgb = [np.frombuffer(pixels(folder, r["sensor"]), np.uint8).reshape(800, 1280, 3) for r in rows[:2]]
    changed = (rgb[0] != rgb[1]).any(axis=2)
    raster = [sensory_audit.features(v, 64)["gray"] for v in rgb]
    diff = np.flatnonzero(raster[0] != raster[1])
    y, x = np.where(changed)
    box = [int(x.min()), int(y.min()), int(x.max()), int(y.max())] if x.size else None
    return dict(pixels=int(changed.sum()), outside=int(changed.sum()-changed[80:135].sum()),
                box=box, tiles=diff.tolist())


def compare(root, folder, run, rows, checker, reserve, tmp):
    t = run["tick"]
    profile = run["binary"].split("/")[0]
    require(t in (48, 4144) and run["count"] == len(rows) == 9 and rows[0]["role"] == "preview"
            and rows[0]["sent"] == [] and rows[1]["executed"] == [] and
            journal.fingerprint(root/run["old"]) == run["before"], "wrong preview")
    appearance = optical(folder, rows)
    neutral = profile != "mixed" or not appearance["tiles"]
    result = dict(arm=run["arm"], episode=run["part"], task=rows[1]["task"],
                  target=COMMANDS[rows[1]["task"]%2][0], first=run["first"], neutral=neutral,
                  appearance=appearance, choices=[], change=None, first_signal=None, first_core=None,
                  first_motor=None, original_on_off=[0, 0])
    path = tmp/"frame.ppm"
    end = tmp/"after.nvm"
    with process(checker, N, root/run["old"], end, expected_tick=t) as (info, query):
        for slot, r in enumerate(rows):
            require(r["slot"] == slot and r["i"] == run["first"]+slot, "wrong window")
            journal.restore_frame(folder, r["sensor"], path)
            ref, alt = r["net"], query(path, r["executed"])
            if not slot or neutral:
                require(exact(ref, alt), "changed preview or zero-rate control")
            if not slot:
                continue
            for j, (a, b) in enumerate(zip(ref["visual_trace"], alt["visual_trace"], strict=True)):
                require([v for v in a if v[0] < 4096] == [v for v in b if v[0] < 4096],
                        "brightness changed")
                if slot == 1:
                    require(all(c < 4096 for c, _ in b), "nonzero transient after removal")
                    for c, count in a:
                        if c >= 4096:
                            require(c%4096 in appearance["tiles"], "event outside changed tiles")
                            result["original_on_off"][c//4096-1] += count
                stamp = (slot-1)*32+j
                aa, bb = ref["bins"][j], alt["bins"][j]
                for field, differs in (("signal", a != b), ("core", aa["core"] != bb["core"]),
                                       ("motor", aa["motor_arrivals"] != bb["motor_arrivals"])):
                    if differs and result["first_"+field] is None:
                        result["first_"+field] = stamp
            if result["first_signal"] is None:
                require(exact(ref, alt), "different responses before sensory divergence")
            result["choices"].append([ref["keys"], alt["keys"]])
            if ref["keys"] != alt["keys"]:
                require(result["first_motor"] is not None, "changed choice with identical motor arrivals")
                result["change"] = slot-1
                break
    require(info["peak"] < reserve, "unexpected memory")
    if neutral:
        require(journal.fingerprint(end) == run["after"], "control state mismatch")
    end.unlink()
    return result, info["peak"]


def measure(root, programs, dest):
    config = read(programs/"study.json")
    folder = root/"tests"
    meta, proof = read(folder/"meta.json"), read(folder/"audit-quick.json")
    require(proof["manifest_sha256"] == journal.fingerprint(folder/"meta.json")
            and config["study"] == meta["study"] == journal.fingerprint(root/"study.json") and
            config["plan"] == journal.fingerprint(Path(__file__).with_name("H115.md")), "provenance")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    results, peak = [], 0
    with TemporaryDirectory() as work:
        for run in meta["runs"]:
            if run["part"] < 2:
                continue
            mode = run["binary"].split("/")[0]
            exe = programs/mode
            require(journal.fingerprint(exe) == config["engines"][mode]["program"], "changed program")
            guard = budget(folder, N, sizes(exe), peak)
            i = run["first"]
            result, rss = compare(root, folder, run, rows[i:i+9], exe, guard["reserve"], Path(work))
            results.append(result)
            peak = max(peak, rss)
            print(run["arm"], run["part"], result["appearance"]["outside"],
                  result["original_on_off"], result["change"], flush=True)
    require(len(results) == 28 and not dest.exists(), "wrong count or target")
    journal.store(dest, dict(manifest=proof["manifest_sha256"], peak=peak, runs=results,
                  compilation=journal.fingerprint(programs/"study.json")))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("programs", type=Path)
    cli.add_argument("output", nargs="?", type=Path)
    args = cli.parse_args()
    if args.output is None:
        build(args.archive.resolve(), args.programs.resolve())
    else:
        measure(args.archive.resolve(), args.programs.resolve(), args.output.resolve())
