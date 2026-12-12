"""H118. Split the H115 transient interruption into two disjoint masks.

Run in a private, memory-limited service. No guest or modified recordings.
python3 -B -m intrinsic.pool_stripe H114 PRIVATE_DIRECTORY build
python3 -B -m intrinsic.pool_stripe H114 PRIVATE_DIRECTORY measure
"""
import argparse
import gzip
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import numpy as np

from observatory import journal
from .audit import require
from .hundred import process, sizes, budget
from .hundred_audit import exact
from .hundred_controls import change, memory_limit
from .letter_optics import sensor
from .long_audit import checked_lines
from .pool_build import N, compile_models, generate, hashes
from .pool_preview import optical
from .terminal_audit import read

ARMS = ("mixed0", "mixed", "frozen")
MASKS = {"no_strip": "(133..=143).contains(&i)", "no_line": "(6..=10).contains(&(i / SIDE))"}


def build(root, out):
    study = read(root/"study.json")
    require(not (out/"engines.json").exists(), "preserve previous build")
    programs = {}
    with TemporaryDirectory(dir=out) as work:
        for mode, condition in MASKS.items():
            tmp = Path(work)/mode
            files = generate(root, "mixed")
            require(hashes(files) == study["records"]["mixed"]["sources"], "unreviewed H114 code")
            site = "            h.poisson.push(ReceptorSignal {"
            files["hundred/pool.rs"] = change(files["hundred/pool.rs"], site, f"""
            let value = if p > 0 && matches!(h.tick, 80 | 4176) && {condition} {{
                0.0
            }} else {{ value }};
""" + site)
            budget(out, N, study["dims"], 0)
            compile_models(tmp, files)
            require(sizes(tmp/"hold") == study["dims"], "altered layout")
            programs[mode] = dict(program=journal.fingerprint(tmp/"hold"), sources=hashes(files))
        for mode in MASKS:
            require(not (out/mode).exists(), "existing program")
            shutil.copy2(Path(work)/mode/"hold", out/mode)
    journal.store(out/"engines.json", dict(study=journal.fingerprint(root/"study.json"), programs=programs))


def area(ch):
    if ch < 4096:
        return "brightness"
    v = ch % 4096
    if 133 <= v <= 143:
        return "strip"
    return "line" if 6 <= v//64 <= 10 else "other"


def verify_split(traces):
    """Every unaffected channel must retain its actual trajectory through the end.

    After the intervention an affected channel may retain a changed residual
    hazard. Check it against the other condition with the same interruption.
    """
    removed = dict(original=set(), no_strip={"strip"}, no_line={"line"}, none={"strip", "line"})
    counts = dict(strip=[0, 0], line=[0, 0])
    for window in range(1, 9):
        for t in range(32):
            logs = {k: v[window]["visual_trace"][t] for k, v in traces.items()}
            if window == 1:
                for ch, n in logs["original"]:
                    if ch >= 4096:
                        counts[area(ch)][ch//4096-1] += n
            for mode in MASKS:
                kept = [pair for pair in logs["original"] if area(pair[0]) not in removed[mode]]
                replaced = [pair for pair in logs["none"] if area(pair[0]) in removed[mode]]
                require(sorted(kept+replaced) == logs[mode], "unintended sensory difference")
            for key in ("original", "none"):
                require([e for e in logs[key] if area(e[0]) in ("brightness", "other")] ==
                        [e for e in logs["original"] if area(e[0]) in ("brightness", "other")],
                        "change outside optical mask")
            if window == 1:
                require(all(ch < 4096 for ch, n in logs["none"]), "failed H115 inhibition")
    return counts


def compare(a, b):
    first = dict(signal=None, core=None, motor=None, fired=None, choice=None)
    for j, (left, right) in enumerate(zip(a[1:], b[1:], strict=True)):
        if first["choice"] is None and left["keys"] != right["keys"]:
            first["choice"] = j
        for t, (x, y) in enumerate(zip(left["bins"], right["bins"], strict=True)):
            same_trace = left["visual_trace"][t] == right["visual_trace"][t]
            for name, same in (("signal", same_trace), ("core", x["core"] == y["core"]),
                               ("motor", x["motor_arrivals"] == y["motor_arrivals"]),
                               ("fired", x["motor"] == y["motor"])):
                if not same and first[name] is None:
                    first[name] = 32*j+t
            if first["signal"] is None:
                require(dict(x, us=0) == dict(y, us=0), "different responses before sensory split")
    return first


def replay(root, tmp, rowset, run, programs, stream, peak):
    folder = root/"tests"
    require(len(rowset) == run["count"] == 9 and run["binary"] == "mixed/hold"
            and run["tick"] in (48, 4144) and rowset[0]["role"] == "preview"
            and not rowset[0]["sent"] and journal.fingerprint(root/run["old"]) == run["before"]
            and journal.fingerprint(root/run["save"]) == run["after"], "test origin")
    previous, paths = run["previous"], []
    for j, row in enumerate(rowset):
        require((row["arm"], row["episode"], row["slot"], row["executed"]) ==
                (run["arm"], run["part"], j, previous) and (not j or row["net"]["keys"] == row["sent"]),
                "changed input history")
        previous = row["sent"]
        paths.append(tmp/f"{j}.ppm")
        journal.restore_frame(folder, row["sensor"], paths[-1])
    a, b = [sensor(folder, r) for r in rowset[:2]]
    diff = np.any(a != b, axis=2)
    diff[80:135] = False
    y, x = np.where(diff)
    require(np.all(y == 26) and np.array_equal(x, np.arange(105, 303)), "unexpected non-line pixels")
    geometry = optical(folder, rowset)
    require(geometry["tiles"][:11] == list(range(133, 144)) and
            all(area(4096+v) == "line" for v in geometry["tiles"][11:]), "unexpected raster extent")
    traces, states = {}, {}
    for mode, exe in programs.items():
        guard = budget(tmp, N, sizes(exe), peak)
        path = tmp/"final.nvm"
        with process(exe, N, root/run["old"], path, expected_tick=run["tick"]) as (info, query):
            outputs = []
            for slot, r in enumerate(rowset):
                net = query(paths[slot], r["executed"])
                if mode == "original" or slot == 0:
                    require(exact(net, r["net"]), "reference or preview mismatch")
                outputs.append(net)
                stream.write(journal.compact(dict(i=r["i"], mode=mode, net=net))+"\n")
        peak = max(peak, info["peak"])
        require(peak < guard["reserve"], "unexpected memory")
        states[mode] = journal.fingerprint(path)
        path.unlink()
        traces[mode] = outputs
    require(states["original"] == run["after"], "changed reference endpoint")
    counts = verify_split(traces)
    against = {k: compare(traces["original"], traces[k]) for k in ("no_strip", "no_line", "none")}
    against_none = {k: compare(traces["none"], traces[k]) for k in MASKS}
    choices = {k: [r["keys"] for r in values[1:]] for k, values in traces.items()}
    motor = {k: dict(spikes=v[1]["motor"], arrivals=np.sum(
        [t["motor_arrivals"] for t in v[1]["bins"]], axis=0).tolist()) for k, v in traces.items()}
    return dict(arm=run["arm"], episode=run["part"], first=run["first"], task=rowset[1]["task"],
                geometry=geometry, counts=counts, choices=choices, first_motor=motor,
                against=against, against_none=against_none, endpoints=states), peak


def measure(root, out):
    folder, old = root/"tests", root.parent/"setup-H115"
    config = read(out/"engines.json")
    meta = read(folder/"meta.json")
    proof = read(folder/"audit.json")
    baseline = read(old/"preview.json")
    earlier = read(old/"programs/study.json")
    require(proof["replayed"] and meta["completed"] and
            proof["manifest_sha256"] == baseline["manifest"] == journal.fingerprint(folder/"meta.json") and
            config["study"] == earlier["study"] == meta["study"] == journal.fingerprint(root/"study.json") and
            baseline["compilation"] == journal.fingerprint(old/"programs/study.json"), "provenance")
    study = read(root/"study.json")
    programs = dict(original=root/"mixed/hold", none=old/"programs/mixed", **{k: out/k for k in MASKS})
    for mode, exe in programs.items():
        expected = (study["artifacts"]["mixed/hold"] if mode == "original" else
                    earlier["engines"]["mixed"]["program"] if mode == "none" else
                    config["programs"][mode]["program"])
        require(journal.fingerprint(exe) == expected and sizes(exe) == study["dims"], "changed engine")
    trials = [r for r in meta["runs"] if r["arm"] in ARMS and r["part"] in (4, 5)]
    require([(r["arm"], r["part"]) for r in trials] == [(a, j) for a in ARMS for j in (4, 5)],
            "expected six H114 trials")
    selected = {r["first"]+i for r in trials for i in range(9)}
    data = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"], selected.__contains__)
    results, peak = [], 0
    trace = out/"traces.jsonl.gz"
    require(not (out/"stripe.json").exists(), "preserve previous result")
    with TemporaryDirectory(dir=out) as work, gzip.open(trace, "xt", compresslevel=1) as stream:
        for idx, run in enumerate(trials):
            result, peak = replay(root, Path(work), data[9*idx:9*idx+9], run, programs, stream, peak)
            ref, = (r for r in baseline["runs"] if r["first"] == run["first"])
            full = result["against"]["none"]
            pairs = list(map(list, zip(result["choices"]["original"], result["choices"]["none"], strict=True)))
            require(result["geometry"] == ref["appearance"] and full["choice"] == ref["change"]
                    and all(full[k] == ref["first_"+k] for k in ("signal", "core", "motor"))
                    and pairs[:len(ref["choices"])] == ref["choices"] and np.array_equal(
                        np.sum(list(result["counts"].values()), axis=0), ref["original_on_off"]),
                    "H115 divergence")
            results.append(result)
            print(run["arm"], run["part"], result["counts"], result["against"],
                  {k: v[0] for k, v in result["choices"].items()}, flush=True)
    journal.store(out/"stripe.json", dict(manifest=baseline["manifest"], peak=peak, runs=results,
                  compilation=journal.fingerprint(out/"engines.json"), baseline=journal.fingerprint(old/"preview.json"),
                  traces=journal.fingerprint(trace)))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("directory", type=Path)
    cli.add_argument("operation", choices=("build", "measure"))
    args = cli.parse_args()
    root, out = args.archive.resolve(), args.directory.resolve()
    require(not out.is_relative_to(root), "keep archive intact")
    memory_limit(100_000_000)
    out.mkdir(exist_ok=True)
    if args.operation == "build":
        build(root, out)
    else:
        measure(root, out)
