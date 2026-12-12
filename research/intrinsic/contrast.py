"""H110. Paired replay up to the first free decision that would have changed.

Pass a trusted archive, the matching H109 sensor audit and an unused output
path. This offline experiment never opens a guest or delivers an action.
"""
import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from observatory import journal
from .audit import require
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .terminal_audit import COMMANDS, N, pixels, read
from .visibility import masks, prepare, STUDIES

CONTRASTS = ("command", "answer", "prompt")
FIELDS = ("visual", "signature", "core", "motor_arrivals", "motor", "traffic", "movement")


def episode(base, folder, parent, run, rows, sensory, blank, work, peak):
    binary = parent/run["binary"]
    start = parent/run["old"]
    require(journal.fingerprint(start) == run["before"] and
            journal.fingerprint(binary) == read(binary.parent/"study.json")["artifacts"][binary.name],
            "changed checkpoint or binary")
    dims = sizes(binary)
    task, number = rows[0]["task"], rows[0]["episode"]
    require(number in (0, 6, 12, 18) and
            (sensory["i"], sensory["arm"], sensory["episode"], sensory["task"]) ==
            (run["first"], run["arm"], number, task), "wrong H109 episode")
    glyphs = {}
    frames = []
    for slot, row in enumerate(rows):
        require((row["arm"], row["episode"], row["task"], row["i"], row["slot"], row["executed"]) ==
                (run["arm"], number, task, run["first"]+slot, slot,
                 rows[slot-1]["sent"] if slot else run["previous"]), "unequal history")
        require(slot < 6 or (row["role"] == "own" and row["sent"] == row["net"]["keys"]
                             and not row["external"]), "unexpected control")
        rgb = Image.frombytes("RGB", (1280, 800), pixels(folder, row["sensor"]))
        paths = {None: work/f"{slot}.ppm"}
        rgb.save(paths[None])
        for kind, alt in masks(row, rgb, blank, glyphs):
            if kind in CONTRASTS:
                paths[kind] = work/f"{slot}-{kind}.ppm"
                alt.save(paths[kind])
        frames.append(paths)
    result = dict(arm=run["arm"], episode=number, task=task, checkpoint=run["before"],
                  target=COMMANDS[task][:1], original=rows[6]["sent"], contrasts={})
    for name in CONTRASTS:
        stimuli = {v["slot"]: v for v in sensory["contrasts"][name]}
        first = {}
        probes = []
        changed = None
        guard = budget(base, N, dims, peak)
        with process(binary, N, start, expected_tick=run["tick"]) as (info, query):
            for slot, row in enumerate(rows):
                screen = frames[slot].get(name, frames[slot][None])
                ref = row["net"]
                net = query(screen, row["executed"])
                signal = stimuli.get(slot, {}).get("first_signal")
                if signal is not None:
                    first.setdefault("signal", 32*slot+signal)
                if "signal" not in first:
                    require(exact(net, ref), "effect before first changed channel impulse")
                for t, (a, b) in enumerate(zip(ref["bins"], net["bins"], strict=True)):
                    require(a["copy"] == b["copy"], "own feedback altered")
                    for field in FIELDS:
                        if a[field] != b[field]:
                            first.setdefault(field, 32*slot+t)
                            require(first["signal"] <= first[field], "acausal divergence")
                probes.append([ref["keys"], net["keys"]])
                if ref["keys"] != net["keys"]:
                    if slot < 6:
                        first.setdefault("suppressed_slot", slot)
                    else:
                        changed = slot
                        break
        require(info["peak"] < guard["reserve"], "unexpected memory usage")
        peak = max(peak, info["peak"])
        result["contrasts"][name] = dict(timing=first, changed=changed, choices=probes,
                                          different_input_bins_at_6=stimuli[6]["different_bins"])
    return result, peak


def run_study(base, section, sensor, output):
    folder = base.joinpath(*STUDIES[section])
    parent = folder.parent if section == "prior" else base
    runs = prepare(folder, section)
    data = read(sensor)
    require((data["section"], data["source"], data["runs"]) ==
            (section, journal.fingerprint(folder/"meta.json"), len(runs)), "H109 source")
    source = base/"H105/setup"
    entry = read(source/"meta.json")["entries"][0]
    bg = Image.frombytes("RGB", (1280, 800), pixels(source, entry["before"]))
    blank = bg.crop((0, 80, 1280, 135)).point([i//5 for i in range(256)]*3)
    peak, results = 0, []
    with TemporaryDirectory() as work, (folder/"journal.jsonl").open() as stream:
        for i in range(runs[0]["first"]):
            next(stream)
        for r, trace in zip(runs, data["episodes"][::6], strict=True):
            rows = [json.loads(next(stream)) for _ in range(16)]
            result, peak = episode(base, folder, parent, r, rows, trace, blank, Path(work), peak)
            print(section, result["arm"], result["episode"],
                  [v["changed"] for v in result["contrasts"].values()], flush=True)
            results.append(result)
            for _ in range(r["count"]-16):
                next(stream)
        require(not stream.readline(), "unaccounted data")
    journal.store(output, dict(archive=data["source"], sensor=journal.fingerprint(sensor),
                               section=section, peak=peak, episodes=results))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("base", type=Path)
    cli.add_argument("section", choices=tuple(STUDIES))
    cli.add_argument("sensor", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    require(not args.output.exists(), "preserve previous comparisons")
    run_study(args.base.resolve(), args.section, args.sensor, args.output)
