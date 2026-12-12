"""Replay a common desktop history at different recurrent layer sizes on Linux."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory, TemporaryFile
from time import monotonic

from observatory import delayed, delay_pixels, journal

SIZES = (256, 1024, 4096, 16384)
SEEDS = (61, 62, 63)
ARMS = ("corrected", "original")
POINTS = (0, 60, 240, 720)
BUILD = Path(__file__).resolve().parents[1] / "target/release/examples"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def contacts(cells):
    # Distributed readout caps the pool at 256 excitatory sources and
    # discards the remainder before dividing it equally between two keys.
    return min(256, cells-cells//5)//2


def topology(header, cells):
    counts = header["groups"]
    require(len(counts) == 11 and counts[0] == 4096 and sum(counts[1:9]) == cells
            and counts[9:] == [2, 2] and header["keys"] == ["a", "d"] and header["window_us"] == 50000,
            "unexpected model geometry")
    graph = header["initial"]
    routes = graph["routes"]
    motor = [routes[i*11+9] for i in range(1,9)]
    incoming = sum(r[0] for r in motor)
    require(incoming == 2*contacts(cells) and not any(r[1] for r in motor), "motor projection changed")
    visual = sum(routes[i][0] for i in range(1,9))
    require(visual == max(4*counts[0], cells), "unexpected sensor projection")
    return dict(neurons=sum(counts), synapses=graph["synapses"], inputs_per_motor=incoming//2,
                motor_weight_sum=sum(r[2] for r in motor), visual_edges=visual)


def execute(binary, request):
    """Capture each child separately, including peak RSS in KiB on Linux."""
    with TemporaryFile() as inp, TemporaryFile() as out:
        inp.write((journal.compact(request)+"\n").encode())
        inp.seek(0)
        start = monotonic()
        with subprocess.Popen([binary], stdin=inp, stdout=out) as child:
            _, status, usage = os.wait4(child.pid, 0)
            child.returncode = os.waitstatus_to_exitcode(status)
            if child.returncode:
                raise subprocess.CalledProcessError(child.returncode, [binary])
        resources = dict(wall_s=monotonic()-start, cpu_s=usage.ru_utime+usage.ru_stime,
                         peak_rss_kib=usage.ru_maxrss)
        out.seek(0)
        return [json.loads(line) for line in out], resources


def assess(measurements, points, rows, header, reference):
    require([item["n"] for item in measurements] == list(points), "checkpoint order")
    result = {}
    previous = 0
    for data in measurements:
        n = data["n"]
        pending = rows[n-1]["sent"] if n else []
        require(data["pending"] == pending and len(data["prefix"]) == n-previous, "wrong history")
        if reference:
            for measured, source in zip(data["prefix"], rows[previous:n], strict=True):
                require(all(measured[k] == source[k] for k in ("motor", "keys")), "reference diverged")
        keys = Counter(k for row in data["prefix"] for k in row["keys"])
        entry = dict(pending=pending, synapses=data["panel"]["synapses"],
                     windows=n-previous, a=keys["a"], d=keys["d"],
                     silent=sum(not r["keys"] for r in data["prefix"]))
        require(entry["a"]+entry["d"]+entry["silent"] == n-previous, "unexpected physical action")
        if not n:
            require(entry["synapses"] == header["synapses"], "observer and intervention differ")
        if not pending:
            require(data["panel"] == data["with_copy"], "empty copy changed a measurement")
        for field in ("panel", "with_copy"):
            p = data[field]
            require(p["initial_time"] == 1+n*50000 and p["synapses"] == entry["synapses"],
                    "misaligned fork")
            active = delayed.panel(p)  # checks the sham and the full sensory cut
            active["blind"] = delayed.readings(p["no_vision"]["responses"])["at"]["8"]
            entry[field] = active
        result[n] = entry
        previous = n
    return result


def primary(outputs):
    """Score only the registered eighth window, with the recorded copy."""
    result = {}
    for cells in SIZES:
        seeds = []
        for seed in SEEDS:
            data = outputs[cells, seed]
            start = data[0]["with_copy"]["at"]["8"]
            trained = data[60]["with_copy"]
            final = trained["at"]["8"]
            base = outputs[SIZES[0], seed][60]["with_copy"]["at"]["8"]
            positive = final["hits"] == 4 > max(start["hits"], base["hits"], trained["blind"]["hits"])
            seeds.append(dict(seed=seed, initial=start, trained=final, positive=positive))
        result[cells] = dict(seeds=seeds, hits=sum(r["trained"]["hits"] for r in seeds),
                             positive=all(r["positive"] for r in seeds))
    return result


def check_repeats(seen, measurements, cells, seed, corrected):
    """Compare every window and intervention, including unscored motor counts."""
    for row in measurements:
        # Both learning rules must start from the same untrained probes.
        key = (cells, seed, row["n"], corrected if row["n"] else None)
        digest = sha256(journal.compact(row).encode()).digest()
        require(seen.setdefault(key, digest) == digest, "repeated probe diverged")


def compare(archive, dest, tags):
    """Check all saved trials before combining stages with a common history."""
    source = archive/"practice61"
    meta = journal.validated(source)
    rows = list(journal.entries(source))
    binaries = {name:journal.fingerprint(dest/"bin"/name) for name in ("observe","intervene")}
    stimuli = [next(journal.entries(archive/(name+"61")))["image"]
               for name in ("shorta","shortd","longa","longd")]
    outputs, stages, seen = {}, {}, {}
    for tag in tags:
        require(tag.isidentifier() and tag not in stages, "expected unique stage names")
        stage = dest/tag
        report = json.loads((stage/"report.json").read_text())
        stop = report["points"][-1]
        require(stop in POINTS[1:] and report["points"] == [n for n in POINTS if n <= stop], "wrong checkpoints")
        history = [dict(image=r["image"], feedback=r["executed"]) for r in rows[:stop]]
        require(report["complete"] and report["binary"] == binaries and report["stimuli"] == stimuli and
                report["source"] == meta["journal_sha256"] and report["history"] == history, "source mismatch")
        stages[tag] = journal.fingerprint(stage/"report.json")
        for name, run_data in report["runs"].items():
            cfg = run_data["settings"]
            cells, seed = cfg["cells"], cfg["seed"]
            corrected = cfg["rate_correction"]
            arm = "corrected" if corrected else "original"
            require(name == f"{cells}-{seed}-{arm}" and isinstance(corrected, bool), "wrong run name")
            expected = dict(meta["config"], seed=seed, cells=cells, verify=False,
                            motor_scale=8/contacts(cells), rate_correction=corrected)
            require(cfg == expected and cells in SIZES and seed in SEEDS, "wrong scaling condition")
            raw = stage/(name+".json.gz")
            require(journal.fingerprint(raw) == run_data["sha256"], "raw record changed")
            with gzip.open(stage/(name+"-header.json.gz")) as f:
                graph = topology(json.load(f), cells)
            require(graph == run_data["graph"], "initial topology changed")
            with gzip.open(raw) as f:
                measurements = json.load(f)
            for record in measurements:
                for field in ("panel", "with_copy"):
                    blocked = record[field]["no_vision"]["ids"]
                    require(len(set(blocked)) == len(blocked) == graph["visual_edges"], "incomplete cut")
            reference = cells == 256 and seed == 61 and not corrected
            metrics = assess(measurements, report["points"], rows, graph, reference)
            require({str(n):v for n,v in metrics.items()} == run_data["checkpoints"], "summary mismatch")
            check_repeats(seen, measurements, cells, seed, corrected)
            if corrected:
                outputs.setdefault((cells,seed), metrics)
    require(len(outputs) == len(SIZES)*len(SEEDS), "incomplete primary comparison")
    return dict(stages=stages, primary=primary(outputs))


def run(archive, dest, tag, *, sizes, seeds, arms, stop, jobs, binaries):
    os.umask(0o077)
    require(1 <= jobs <= 4 and tag.isidentifier(), "use one to four workers and a fresh stage name")
    stage = dest/tag
    stage.mkdir(parents=True)
    bin_dir = dest/"bin"
    bin_dir.mkdir(exist_ok=True)
    hashes = {}
    for name in ("observe", "intervene"):
        path = bin_dir/name
        if not path.exists():
            shutil.copy2(binaries/name, path)
        hashes[name] = journal.fingerprint(path)
    folders = [archive/(name+"61") for name in ("shorta", "shortd", "longa", "longd")]
    pixels = delay_pixels.audit(folders)
    require(all(p["all_glyph_only"] for p in pixels["pairs"]), "confounded test images")
    source = archive/"practice61"
    require(source.resolve() == Path(journal.validated(folders[0])["parent"]).resolve(), "wrong history")
    meta = journal.validated(source)
    rows = list(journal.entries(source))[:stop]
    points = [n for n in POINTS if n <= stop]
    require(len(rows) == stop and points[-1] == stop, "incomplete history")
    report = dict(complete=False, binary=hashes, source=meta["journal_sha256"], pixels=pixels,
                  points=points, jobs=jobs, runs={})
    journal.store(stage/"report.json", report)
    with TemporaryDirectory() as work:
        root = Path(work)
        stimuli = delayed.stimuli(folders, root)
        history = []
        frames = {}
        for row in rows:
            key = row["image"]
            if key not in frames:
                path = root/f"practice{len(frames)}.ppm"
                journal.restore_frame(source, key, path)
                frames[key] = str(path)
            history.append(dict(frame=frames[key], feedback=row["executed"]))
        report["stimuli"] = [next(journal.entries(folder))["image"] for folder in folders]
        report["history"] = [dict(image=row["image"], feedback=row["executed"]) for row in rows]
        pending = [rows[n-1]["sent"] if n else [] for n in points]

        def experiment(cells, seed, arm):
            name = f"{cells}-{seed}-{arm}"
            settings = dict(meta["config"], seed=seed, cells=cells, verify=False,
                            motor_scale=8/contacts(cells), rate_correction=arm == "corrected")
            (header,), startup = execute(bin_dir/"observe", settings)
            graph = topology(header, cells)
            journal.store(stage/(name+"-header.json.gz"), header)
            plan = dict(settings=settings, history=history, checkpoints=points, pending=pending,
                        stimuli=stimuli, horizon=8, regions=False)
            records, resources = execute(bin_dir/"intervene", plan)
            raw = stage/(name+".json.gz")
            journal.store(raw, records)
            reference = cells == 256 and seed == 61 and arm == "original"
            checks = assess(records, points, rows, graph, reference)
            return name, dict(settings=settings, startup=startup, resources=resources, graph=graph,
                              checkpoints=checks, reference=reference, sha256=journal.fingerprint(raw))

        with ThreadPoolExecutor(max_workers=jobs) as pool:
            futures = [pool.submit(experiment, c, seed, arm)
                       for seed in seeds for arm in arms for c in sorted(sizes, reverse=True)]
            for f in as_completed(futures):
                name, result = f.result()
                report["runs"][name] = result
                journal.store(stage/"report.json", report)
                print(name, result["resources"],
                      [r["with_copy"]["at"]["8"]["order"] for r in result["checkpoints"].values()], flush=True)
    require(all(journal.fingerprint(bin_dir/n) == h for n,h in hashes.items()), "changed binary")
    report["complete"] = True
    journal.store(stage/"report.json", report)
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("tag")
    p.add_argument("--sizes", nargs="+", type=int, choices=SIZES, default=SIZES)
    p.add_argument("--seeds", nargs="+", type=int, choices=SEEDS, default=SEEDS)
    p.add_argument("--arms", nargs="+", choices=ARMS, default=ARMS)
    p.add_argument("--stop", type=int, choices=POINTS[1:], default=60)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--binaries", type=Path, default=BUILD)
    p.add_argument("--compare", nargs="+", help="verify completed stages and write TAG.json")
    args = vars(p.parse_args())
    stages = args.pop("compare")
    if stages:
        os.umask(0o077)
        target = args["dest"]/(args["tag"]+".json")
        require(args["tag"].isidentifier() and not target.exists(), "use a fresh comparison name")
        summary = compare(args["archive"], args["dest"], stages)
        journal.store(target, summary)
        print(journal.compact(summary))
    else:
        run(**args)
