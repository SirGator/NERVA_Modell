"""H104. Passive motor sampling under fixed H103 inputs. No guest or device access.

Run from research with an audited H103 directory and a fresh output directory.
Use LimitAS=8G MemoryMax=8G MemorySwapMax=0 Nice=15. Indices start at one.
"""
import argparse
import difflib
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from observatory import journal
from . import affine, class_audit as school, class_pixels, class_scale as c
from . import hundred as h, hundred_audit as audit, hundred_controls as ctrl
from .audit import require

WIDTHS = (64, 256, 1024, 4096)


def instrument(src):
    """Keep the original 64-input decoder. Extra pairs read the same spike buffer."""
    for old, new in (
        ("struct Network {", '#[path="hundred/motor_width.rs"] mod motor_width;\n'
         'struct Network {\n    passive: [motor_width::Pair; 4],'),
        ("            h,\n", "            passive: motor_width::Pair::from_checkpoint(&h.motor),\n            h,\n"),
        ('            bins.push(json!({"core":', '''            let passive = self.passive.iter_mut()
                .map(|pair| pair.sample(&self.previous, at)).collect::<Result<Vec<_>>>()?;
            bins.push(json!({"passive":passive, "vision":vision.as_slice(),"core":'''),
        ('            json!({"start":start,', '''            json!({"passive": self.passive.iter_mut()
                .map(|pair| pair.finish(start, end)).collect::<Result<Vec<_>>>()?, "start":start,'''),
        ('    let seed = args[1].parse()?;', '''    if !matches!(n, 100_000 | 100_000_000) || args[3] != "-" {
        return Err("unsupported width trial or attempted save".into());
    }
    let seed = args[1].parse()?;'''),
    ):
        src = ctrl.change(src, old, new)
    return src


def build(archive, out):
    os.umask(0o077)
    ctrl.memory_limit(max(c.TRIALS.values()))
    study = c.read(archive/"study.json")
    require(study["study"] == "H103" and study["magic"] == "NV103A01" and
            journal.fingerprint(archive/"affine") == study["binary"], "expected H103")
    root = ctrl.ROOT
    files = {f: (root/"examples"/f).read_text() for f in (*affine.BASE, "hundred/affine.rs")}
    affine.intervention(files)
    require({k: sha256(v.encode()).hexdigest() for k, v in files.items()} == study["sources"],
            "reconstructed affine sources changed")
    require(not out.is_relative_to(archive), "write outside archive")
    out.mkdir(parents=True)
    h.budget(out, max(c.TRIALS.values()), study["dims"], 0)
    before = files["hundred.rs"]
    after = files["hundred.rs"] = instrument(before)
    files["hundred/motor_width.rs"] = (root/"examples/hundred/motor_width.rs").read_text()
    (out/"changes.diff").write_text("".join(difflib.unified_diff(
        before.splitlines(True), after.splitlines(True), fromfile="H103/hundred.rs", tofile="H104/hundred.rs")))
    with TemporaryDirectory(dir=out) as work:
        tmp = Path(work)
        (tmp/"examples/hundred").mkdir(parents=True)
        for path, text in files.items():
            (tmp/"examples"/path).write_text(text)
        shutil.copyfile(root/"Cargo.lock", tmp/"Cargo.lock")
        manifest = (root/"Cargo.toml").read_text()
        for path in ("../../NERVA", "../Modell", "../nerva-qemu"):
            manifest = ctrl.change(manifest, json.dumps(path), json.dumps(str((root/path).resolve()), ensure_ascii=False))
        (tmp/"Cargo.toml").write_text(manifest)
        for job in ("test", "build"):
            cmd = ["cargo", job, "--offline", "--release", "--locked", "-j1", "--example", "hundred"]
            subprocess.run(cmd + (["motor_width::"] if job == "test" else []), check=True, cwd=tmp,
                           env={**os.environ, "CARGO_TARGET_DIR": str(tmp/"target")})
        shutil.copy2(tmp/"target/release/examples/hundred", out/"width")
    journal.store(out/"build.json", dict(archive=journal.fingerprint(archive/"study.json"),
                  source={k: sha256(v.encode()).hexdigest() for k, v in files.items()},
                  binary=journal.fingerprint(out/"width")))


def geometry(n):
    pools = {}
    for w in WIDTHS:
        step = n//(2*w)
        pair = [{(2*j+1)*step//5*5+1+k for j in range(w)} for k in (0, 1)]
        require(len(pair[0] | pair[1]) == 2*w and max(pair[1]) < n, "invalid passive sources")
        pools[w] = pair
    return pools


def readout(net, pools):
    """Validate all pool members and decode every passive pair independently."""
    keys = net.pop("passive")
    bands = [b.pop("passive") for b in net["bins"]]
    vision = [b.pop("vision") for b in net["bins"]]
    require(len(keys) == len(WIDTHS) and all(len(b) == len(WIDTHS) for b in bands), "missing pool")
    require(all(sum(v) == b["visual"] and len(v) == 256 for v, b in zip(vision, net["bins"])),
            "receptor totals")
    result = {}
    for j, w in enumerate(WIDTHS):
        hits = [[], []]
        bins = []
        for i, band in enumerate(bands):
            item = band[j]
            active = item["active"]
            require(item["width"] == w and len(active) == len(item["motor"]) == 2, "wrong pool")
            for k, ids in enumerate(active):
                require(sorted(set(ids)) == ids and pools[w][k].issuperset(ids), "wrong active sources")
                require(item["motor"][k] in (0, 1), "motor spike")
                if item["motor"][k]:
                    hits[k].append(i)
            arrivals = list(map(len, active))
            if w == 64:
                orig = net["bins"][i]
                require(arrivals == orig["motor_arrivals"] and item["motor"] == orig["motor"],
                        "64-source positive control failed")
            bins.append(dict(active=active, arrivals=arrivals, motor=item["motor"]))
        rank = [(len(h), -h[0] if h else 0) for h in hits]
        choice = [k for k, a, b in zip("ad", rank, reversed(rank)) if a > b]
        require(keys[j] == choice and (w != 64 or choice == net["keys"]), "decoder mismatch")
        result[w] = dict(keys=choice, bins=bins)
    return dict(net=net, vision=vision, pools=result)


def replay(binary, out, dims, peak, fork, old, prior, paths, rows, mode):
    n = fork.cells
    pools = geometry(n)
    still = mode == "still"
    frames = [rows[0]]*6 if still else rows
    echoes = [rows[0]["executed"]] + [[]]*5 if still else [r["executed"] for r in rows]
    values = []
    prev, ever = prior["core"], prior["ever"]
    guard = h.budget(out, n, dims, peak)
    with h.process(binary, n, old, expected_tick=fork.tick) as (info, query):
        for i, (row, echo) in enumerate(zip(frames, echoes, strict=True)):
            net = query(paths[row["image"]], echo)
            values.append(readout(net, pools))
            sample = dict(cells=n, net=net, motor=net["motor"], sent=net["keys"], executed=echo)
            prev, ever = audit.check_net(sample, fork.tick+4*i, prev, ever)
            if not still or i == 0:
                require(audit.exact(net, row["net"]), f"original replay differs in {fork.name}/{i+1}")
    require(info["peak"] < guard["reserve"], "unexpected peak")
    journal.store(out/f"{fork.name}-{mode}.json.gz", dict(guard=guard, process=info,
                  sensors=[r["sensor"] for r in frames], echoes=echoes, windows=values))
    print(fork.name, mode, "ok", flush=True)
    return values, max(peak, info["peak"])


def contrast(equal, same):
    """Compare within one parent, one input protocol and one readout width."""
    def changes(a, b):
        return [i for i, (x, y) in enumerate(zip(a, b, strict=True), 1) if x != y]

    sides = (equal, same)
    core = [[b["core"] for r in seq for b in r["net"]["bins"]] for seq in sides]
    vision = [[v for r in seq for v in r["vision"]] for seq in sides]
    result = dict(vision=changes(*vision), core=changes(*core), widths={})
    for w in WIDTHS:
        a, b = ([r["pools"][w] for r in seq] for seq in sides)
        left, right = ctrl.bins(a), ctrl.bins(b)
        diff = {k: changes([t[k] for t in left], [t[k] for t in right]) for k in ("active", "arrivals", "motor")}
        diff["choice"] = changes([r["keys"] for r in a], [r["keys"] for r in b])
        different_ids = [sorted(set().union(*(set(x["active"][k]) ^ set(y["active"][k])
                                             for x, y in zip(left, right)))) for k in (0, 1)]
        first = {k: next(iter(v), None) for k, v in diff.items()}
        result["widths"][w] = dict(first=first, changed=diff, different_ids=different_ids,
                                   equal=ctrl.sequence(a), same=ctrl.sequence(b))
    return result


def channel(i):
    """Low byte of the H103 core cell's input hash at seed 71."""
    mask = (1 << 64)-1
    x = (i+h.SEED*0x9e3779b97f4a7c15) & mask
    x = ((x ^ (x >> 30))*0xbf58476d1ce4e5b9) & mask
    x = ((x ^ (x >> 27))*0x94d049bb133111eb) & mask
    return (x ^ (x >> 31)) & 255


def direct(out):
    """Identify sampled cells responding before recurrent differences can arrive."""
    report = {}
    for parent in c.CLASSES:
        def read(task):
            name = parent._replace(task=task).name
            with gzip.open(out/f"{name}-still.json.gz") as f:
                data = json.load(f)
            require(len(set(data["sensors"])) == 1 and data["echoes"][1:] == [[]]*5,
                    "expected static probe")
            return data

        a, b = read("equal"), read("same")
        require(a["echoes"] == b["echoes"], "different feedback")
        sides = (a["windows"], b["windows"])
        left, right = ([v for r in side for v in r["vision"]] for side in sides)
        i = next(i for i, (x, y) in enumerate(zip(left, right, strict=True)) if x != y)
        for x, y in list(zip(*(ctrl.bins([r["net"] for r in side]) for side in sides)))[:i]:
            require(dict(x, us=0) == dict(y, us=0), "earlier core difference")
        channels = {j for j in range(256) if left[i][j] != right[i][j]}
        widths = {}
        for w, pools in geometry(parent.cells).items():
            wired = [{j for j in p if channel(j) in channels} for p in pools]
            x, y = (side[i//4]["pools"][str(w)]["bins"][i%4]["active"] for side in sides)
            fired = [set(u) ^ set(v) for u, v in zip(x, y, strict=True)]
            require(all(f <= p for f, p in zip(fired, wired)), "unexpected early pathway")
            widths[w] = dict(wired=list(map(sorted, wired)), changed=list(map(sorted, fired)))
        report[parent.name] = dict(tick=i+1, inputs={j: [left[i][j], right[i][j]] for j in channels},
                                   widths=widths)
    journal.store(out/"receptors.json", report)


def run(archive, out, *, built=False):
    os.umask(0o077)
    ctrl.memory_limit(max(c.TRIALS.values()))
    require(os.nice(0) == 15 and not out.is_relative_to(archive), "expected Nice=15 and separate output")
    root = archive/"H102"
    index = c.read(root/"meta.json")
    report = c.read(root/"audit.json")
    require(index["completed"] and index["seed"] == 71 and index["protocol"] == "H102" and index["attenuate"]
            and report["manifest_sha256"] == journal.fingerprint(root/"meta.json")
            and index["binary"] == journal.fingerprint(archive/"affine"), "unaudited archive")
    if not built:
        build(archive, out)
    model = out/"width"
    manifest = c.read(out/"build.json")
    require(manifest["archive"] == journal.fingerprint(archive/"study.json")
            and manifest["binary"] == journal.fingerprint(model) and not (out/"summary.json").exists(),
            "unexpected build or existing results")
    dims = h.sizes(model)
    require(dims == index["dims"], "changed cell layout")
    summary = dict(offline=True, seed=71, manifest=report["manifest_sha256"], binary=manifest["binary"],
                   first_sensors={}, pairs={})
    peak = 0
    for parent in c.CLASSES:
        pair = dict(recorded={}, still={})
        identity = None
        sources = {}
        for task in ("equal", "same"):
            fork = parent._replace(task=task)
            folder = root/fork.name
            meta, rows = class_pixels.branch(folder, fork, index["protocol"])
            require(all(journal.fingerprint(root/name/"meta.json") == index["run_hashes"][name]
                        for name in (fork.parent, fork.name)) and report["runs"][fork.name]["starts_at_setup"]
                    and journal.fingerprint(folder/"actions.jsonl") == meta["hashes"]["actions.jsonl"],
                    "unverified source")
            old, echo, prior = school.parent_state(root, index, fork, meta)
            school.controls(fork, meta, rows, audit.lines(folder/"actions.jsonl"), echo, prior)
            start = dict(state=meta["recorded_state"], pending=echo)
            require(identity is None or identity == start, "unpaired initial condition")
            identity = start
            sensor = rows[0]["sensor"]
            require(summary["first_sensors"].setdefault(task, sensor) == sensor, "different task start")
            sources[task] = meta["hashes"]["journal.jsonl"]
            with TemporaryDirectory(dir=out) as tmp:
                paths = school.sensor_images(folder, rows, Path(tmp), True)
                for mode in pair:
                    pair[mode][task], peak = replay(model, out, dims, peak, fork, old, prior, paths, rows, mode)
            for w in WIDTHS:
                require(pair["recorded"][task][0]["pools"][w] == pair["still"][task][0]["pools"][w],
                        "unstable first sample")
        require(len(set(summary["first_sensors"].values())) == 2, "identical tasks")
        result = {mode: contrast(**runs) for mode, runs in pair.items()}
        summary["pairs"][parent.name] = dict(start=identity, journals=sources, **result)
        summary["peak"] = peak
        journal.store(out/"summary.json", summary)
        print(parent.name, {w: v["first"] for w, v in result["still"]["widths"].items()}, flush=True)
    direct(out)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--built", action="store_true", help="use a previously prepared H104 binary in output")
    args = cli.parse_args()
    run(args.archive.resolve(), args.output.resolve(), built=args.built)
