"""Offline H100 controls. Run from research with an audited archive and its binary.

python3 -m intrinsic.hundred_controls H100 BINARY OUTPUT [--cpu-archive I01]
The default ceiling is 100000 cells. For the full series, use
--max-cells 100000000 inside an 8 GiB, swap-free cgroup. Only trusted local
sources and executables should be used. No guest or live actions are involved.
"""
import argparse
import difflib
import json
import os
from pathlib import Path
import resource
import shutil
from statistics import median
import struct
import subprocess
from tempfile import TemporaryDirectory
import time

from observatory import journal
from .audit import exposure, require
from .hundred import GIB, SEED, SIZES, STEPS, budget, plan, process, sizes
from .hundred_audit import check_board, exact, lines, read_camera, restore, summary

ROOT = Path(__file__).resolve().parents[1]
EPISODES = 8


def change(text, pattern, replacement):
    require(text.count(pattern) == 1, "unexpected Rust source at " + pattern[:48])
    return text.replace(pattern, replacement)


def variants(source):
    """Apply each intervention independently to the original source."""
    begin = source.index("            let regions = thread::scope(|scope| {")
    end = source.index("            std::mem::swap(&mut self.previous", begin)
    serial = """            let regions = self
                .cells
                .chunks_mut(width)
                .zip(self.next.chunks_mut(width))
                .enumerate()
                .map(|(r, (cells, out))| integrate_region(r * width, cells, out, &batch))
                .collect::<Vec<_>>();
"""
    frozen = """let weights = cell.plastic.weights;
        cell.plastic.step(pre, spike);
        cell.plastic.weights = weights;
        let (up, down, change) = (0u32, 0u32, 0f64);"""
    original = """for v in VisionEncoder::new(16, 16, 120., Encoding::Brightness)?.encode(&frame)? {
            self.h.poisson.push(ReceptorSignal {
                channel: ChannelId(v.channel),
                at: SimTime(start),
                value: v.rate_hz,"""
    coarse = """let coarse = VisionEncoder::new(8, 8, 120., Encoding::Brightness)?.encode(&frame)?;
        for index in 0..V {
            let tile = (index / 32) * 8 + (index % 16) / 2;
            self.h.poisson.push(ReceptorSignal {
                channel: ChannelId(index as u64),
                at: SimTime(start),
                value: coarse[tile].rate_hz,"""
    two = change(source, 'sources(i, n).into_iter().enumerate()', 'sources(i, n).into_iter().take(2).enumerate()')
    return dict(base=source, serial=change(source, source[begin:end], serial),
                frozen=change(source, 'let (up, down, change) = cell.plastic.step(pre, spike);', frozen),
                short=change(source, 'let long = n / AREAS + 17;', 'let long = 17;'),
                near=change(two, '"synapses":n*5+2*(COPY+OUT)', '"synapses":n*3+2*(COPY+OUT)'),
                coarse=change(source, original, coarse))


def build(tmp, out, sources):
    """One offline Cargo job. The original tree and Cargo target stay untouched."""
    examples = tmp / "examples"
    examples.mkdir()
    shutil.copytree(ROOT / "examples/hundred", examples / "hundred")
    shutil.copyfile(ROOT / "Cargo.lock", tmp / "Cargo.lock")
    manifest = (ROOT / "Cargo.toml").read_text()
    for path in ("../../NERVA", "../Modell", "../nerva-qemu"):
        absolute = str((ROOT / path).resolve())
        manifest = change(manifest, json.dumps(path), json.dumps(absolute, ensure_ascii=False))
    (tmp / "Cargo.toml").write_text(manifest)
    args = ["cargo", "build", "--release", "--offline", "--locked", "-j1"]
    for name, text in sources.items():
        (examples / f"{name}.rs").write_text(text)
        if name != "base":
            diff = difflib.unified_diff(sources["base"].splitlines(True), text.splitlines(True),
                                        fromfile="hundred.rs", tofile=f"{name}.rs")
            (out / f"{name}.diff").write_text("".join(diff))
        args.extend(["--example", name])
    target = tmp / "target"
    subprocess.run(args, cwd=tmp, env={**os.environ, "CARGO_TARGET_DIR": str(target)}, check=True)
    return {name: target / "release/examples" / name for name in sources}


def inputs(folder, binary, tmp, ceiling, cpu_archive):
    meta = json.loads((folder / "meta.json").read_text())
    require(meta["protocol"] == "H100" and meta.get("completed") and meta["seed"] == SEED and
            meta["steps"] == STEPS and meta["plan"] == list(map(list, plan())) and
            meta["binary"] == journal.fingerprint(binary), "wrong H100 archive or binary")
    for path in ("hundred.rs", "hundred/plastic.rs", "hundred/checkpoint.rs"):
        require(journal.fingerprint(ROOT / "examples" / path) == meta["sources"]["../examples/" + path],
                "source mismatch: " + path)
    for name in ("journal.jsonl", "clock.jsonl", "actions.jsonl", "guest.mp4"):
        require(journal.fingerprint(folder / name) == meta["hashes"][name], name)
    rows = lines(folder / "journal.jsonl")
    require(len(rows) == STEPS * len(plan()), "incomplete H100 journal")
    images = restore(folder, rows, tmp)
    camera = read_camera(folder, meta["clock"], rows)
    mapping, _ = exposure(images)
    check_board(meta, rows, lines(folder / "actions.jsonl"), mapping)
    if ceiling >= 25_000_000:
        audit = json.loads((folder / "audit.json").read_text())
        groups = [summary(rows[24*i:24*i+24], meta["runs"][2*i:2*i+2]) for i in range(len(SIZES))]
        require(audit["camera"] == camera and audit["groups"] == groups and
                len(audit["states"]) == 2*len(plan()), "complete hundred_audit first")
    cpu = rows[:STEPS]
    if cpu_archive:
        other = json.loads((cpu_archive / "meta.json").read_text())
        require(other["protocol"] == "I01" and other.get("completed") and
                journal.fingerprint(cpu_archive / "journal.jsonl") == other["hashes"]["journal.jsonl"],
                "invalid I01 journal")
        cpu = lines(cpu_archive / "journal.jsonl")[576:588]
        require(len(cpu) == STEPS, "missing I01 trial 9")
        for i, row in enumerate(cpu):
            require((row["trial"], row["slot"], row["seed"]) == (9, i, SEED) and
                    row["executed"] == (cpu[i-1]["sent"] if i else []), "wrong I01 input chain")
        images.update(restore(cpu_archive, cpu, tmp))
    return meta, rows, images, cpu


def memory_limit(ceiling):
    cap = 8 * GIB
    soft, hard = resource.getrlimit(resource.RLIMIT_AS)
    limits = tuple(cap if x == resource.RLIM_INFINITY else min(x, cap) for x in (soft, hard))
    resource.setrlimit(resource.RLIMIT_AS, limits)
    os.nice(max(0, 15 - os.nice(0)))
    if ceiling >= 25_000_000:
        paths = Path("/proc/self/cgroup").read_text().splitlines()
        group = Path("/sys/fs/cgroup") / next(p[4:] for p in paths if p.startswith("0::/"))
        maximum = (group / "memory.max").read_text().strip()
        require(maximum.isdigit() and int(maximum) <= cap and int((group / "memory.swap.max").read_text()) == 0,
                "large series requires MemoryMax=8G and MemorySwapMax=0")


class Replay:
    """Sequential processes with a fresh resource check before each start."""

    def __init__(self, out, images, dims):
        self.out, self.images, self.dims = out, images, dims
        self.peak = 0

    def run(self, label, binary, n, rows, save=None):
        require(sizes(binary) == self.dims, "unexpected layout")
        mem = budget(self.out, n, self.dims, self.peak)
        require(mem["reserve"] <= resource.getrlimit(resource.RLIMIT_AS)[0], "address space reserve")
        nets, times = [], []
        with process(binary, n, save=save) as (info, query):
            for row in rows:
                start = time.perf_counter_ns()
                nets.append(query(self.images[row["image"]], row["executed"]))
                times.append(time.perf_counter_ns() - start)
        self.peak = max(self.peak, info["peak"])
        journal.store(self.out / f"{label}.json.gz", dict(nets=nets, ns=times, budget=mem, process=info))
        return nets, sum(times) / 1e6


def bins(nets):
    return [b for net in nets for b in net["bins"]]


def sequence(nets):
    return "".join((net["keys"] or ["-"])[0] for net in nets)


def differences(a, b):
    return [i for i, (x, y) in enumerate(zip(a, b, strict=True), 1) if x != y]


def metrics(nets):
    events = bins(nets)
    return dict(sequence=sequence(nets), spikes=sum(sum(b["core"]) for b in events),
                visual=sum(b["visual"] for b in events), ever=events[-1]["ever"],
                motor=[sum(r["motor"][k] for r in nets) for k in range(2)],
                **{k: sum(b[k] for b in events) for k in ("increase", "decrease", "movement", "integrated", "us")})


def compare(base, other):
    """One-based action windows and exact first differing 10 ms ticks."""
    a, b = bins(base), bins(other)
    changes = {}
    for key in ("visual", "visual_arrivals", "core", "signature", "traffic", "motor_arrivals", "motor", "movement"):
        indices = differences([v[key] for v in a], [v[key] for v in b])
        changes[key] = dict(count=len(indices), first_tick=indices[0] if indices else None,
                            first_window=(indices[0]-1)//4+1 if indices else None)
    return dict(changed_choices=differences(sequence(base), sequence(other)),
                changed_motor_totals=differences([r["motor"] for r in base], [r["motor"] for r in other]),
                differences=changes)


def validate(nets, rows, n, degree=4):
    previous, ever = [0]*8, 0
    for i, (r, net) in enumerate(zip(rows, nets, strict=True)):
        require((net["start"], net["end"], net["neurons"], net["synapses"]) ==
                (40000*i+1, 40000*(i+1), n+260, n*(degree+1)+384), "clock or geometry")
        require(len(net["bins"]) == 4, "incomplete window")
        for j, b in enumerate(net["bins"]):
            require(b["copy"] == [j == 0 and r["executed"] == [k] for k in "ad"], "copy pulse")
            require(len(b["traffic"]) == 64 and len(b["core"]) == 8 and
                    [sum(b["traffic"][k:k+8]) for k in range(0, 64, 8)] ==
                    [degree*p for p in previous], "recurrent arrivals")
            require(ever <= b["ever"] <= n and sum(b["core"]) <= b["integrated"] <= n, "population")
            previous, ever = b["core"], b["ever"]
        hits = [[j for j, b in enumerate(net["bins"]) if b["motor"][k]] for k in range(2)]
        rank = [(len(h), -h[0] if h else 0) for h in hits]
        require(net["motor"] == list(map(len, hits)) and
                net["keys"] == [k for k, x, y in zip("ad", rank, reversed(rank)) if x > y], "motor decoder")


def require_exact(left, right):
    require(all(exact(x, y) for x, y in zip(left, right, strict=True)), "reference replay mismatch")


def initial_masses(replay, binary, tmp):
    """Measure the degree confound directly in fresh, untrained 100k weights."""
    state = tmp / "initial.state"
    replay.run("initial", binary, SIZES[0], [], state)
    with state.open("rb") as f:
        magic, length = struct.unpack("<8sI", f.read(12))
        require(magic == b"NV100M01" and state.stat().st_size == 20 + length + 44*SIZES[0],
                "unsupported checkpoint for initial weights")
        require(json.loads(f.read(length))["tick"] == 0, "expected fresh weights")
        retained = removed = 0.
        for _ in range(SIZES[0]):
            a, b, c, d = struct.unpack("<24x4f4x", f.read(44))
            retained += a + b
            removed += c + d
    state.unlink()
    return dict(near=retained, base=retained + removed, fraction=retained/(retained + removed))


def cpu(replay, models, rows, n, repeats, tmp):
    """Alternate dispatcher order. Checkpoint I/O is outside the timing."""
    measurements = {"base": [], "serial": []}
    state = tmp / "cpu.state"
    reference = checksum = None
    for i in range(repeats):
        for name in (("base", "serial") if i % 2 else ("serial", "base")):
            nets, ms = replay.run(f"cpu-{n}-{i}-{name}", models[name], n, rows, state)
            digest = journal.fingerprint(state)
            state.unlink()
            if reference is None:
                reference, checksum = nets, digest
            require_exact(reference, nets)
            require(digest == checksum, "CPU end state mismatch")
            measurements[name].append((metrics(nets)["us"]/1000, ms))
    visits = n * len(bins(reference))
    # Three signature fields, two spike flags and four extra fields at integration.
    # This logical footprint does not estimate physical DRAM traffic.
    minimum = 14*visits + 16*metrics(reference)["integrated"]
    result = {}
    for name, pairs in measurements.items():
        internal, response = map(median, zip(*pairs))
        result[name] = dict(median_ms=internal, median_request_ms=response, samples_ms=pairs,
                            min_logical_GB_s=minimum/internal/1e6)
    return dict(cells=n, checkpoint_sha256=checksum, workers=result,
                speedup=result["serial"]["median_ms"]/result["base"]["median_ms"])


def run(folder, binary, out, ceiling, cpu_archive, repeats, check_only):
    os.umask(0o077)
    if not check_only:
        memory_limit(ceiling)
        require(not out.is_relative_to(folder) and not (cpu_archive and out.is_relative_to(cpu_archive)),
                "choose an output folder outside the archives")
        out.mkdir()
    with TemporaryDirectory(dir=None if check_only else out) as temp:
        tmp = Path(temp)
        meta, rows, images, workload = inputs(folder, binary, tmp, ceiling, cpu_archive)
        sources = variants((ROOT / "examples/hundred.rs").read_text())
        if check_only:
            print("Archive, input chain and source transformations verified. No executable launched.")
            return
        models = build(tmp, out, sources)
        replay = Replay(out, images, meta["dims"])
        path = rows[:STEPS]
        report = dict(offline=True, seed=SEED, hashes=meta["hashes"], binary=meta["binary"],
                      builds={k: journal.fingerprint(p) for k, p in models.items()},
                      initial_mass=initial_masses(replay, binary, tmp),
                      input=[(r["image"], r["executed"]) for r in path],
                      cpu_input=[(r["image"], r["executed"]) for r in workload],
                      sizes=[], controls={}, cpu=[])
        original, ms = replay.run("original", binary, SIZES[0], path*EPISODES)
        require_exact(original[:STEPS], [r["net"] for r in path])
        validate(original, path*EPISODES, SIZES[0])
        for name in ("base", "frozen", "short", "near", "coarse"):
            nets, _ = replay.run(name, models[name], SIZES[0], path*EPISODES)
            validate(nets, path*EPISODES, SIZES[0], 2 if name == "near" else 4)
            if name == "base":
                require_exact(original, nets)
            stats = metrics(nets)
            diff = compare(original, nets)
            if name != "coarse":
                require(all(not diff["differences"][k]["count"] for k in ("visual", "visual_arrivals")),
                        "unexpected sensory change")
            if name == "frozen":
                require(stats["increase"] == stats["decrease"] == stats["movement"] == 0, "weight change")
            report["controls"][name] = dict(**diff, total=stats, first_episode=metrics(nets[:STEPS]))
        for i, n in enumerate(SIZES):
            if n > ceiling:
                break
            print(f"Fixed inputs, {n} core cells", flush=True)
            count = EPISODES if i < 2 else 1
            if i:
                nets, ms = replay.run(str(n), binary, n, path*count)
            else:
                nets = original
            validate(nets, path*count, n)
            require([b["visual"] for b in bins(nets)] == [b["visual"] for b in bins(original[:len(nets)])],
                    "unexpected sensory spike counts")
            live = rows[2*i*STEPS:(2*i+1)*STEPS]
            prefix = next((j for j, (a, b) in enumerate(zip(path, live)) if
                           (a["image"], a["executed"]) != (b["image"], b["executed"])), STEPS)
            require_exact(nets[:prefix], [r["net"] for r in live[:prefix]])
            report["sizes"].append(dict(cells=n, matching_live_prefix=prefix, total_request_ms=ms,
                changed_live_choices=differences(sequence(nets[:STEPS]), sequence(r["net"] for r in live)),
                episodes=[metrics(nets[k:k+STEPS]) for k in range(0, len(nets), STEPS)]))
            if i < 2:
                report["cpu"].append(cpu(replay, models, workload, n, repeats, tmp))
        journal.store(out / "summary.json", report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("binary", type=Path)
    parser.add_argument("output", nargs="?", type=Path, help="new directory outside input archives")
    parser.add_argument("--max-cells", type=int, choices=SIZES, default=SIZES[0])
    parser.add_argument("--cpu-archive", type=Path, help="I01 trial 9 for CPU timings, default H100 trial 0")
    parser.add_argument("--repeats", type=int, default=6, help="CPU trials per dispatcher (minimum 3)")
    parser.add_argument("--check-only", action="store_true", help="check inputs without building or running")
    args = parser.parse_args()
    if args.repeats < 3 or not (args.output or args.check_only):
        parser.error("need at least three repeats and a new output directory unless checking only")
    run(args.archive.resolve(), args.binary.resolve(), args.output and args.output.resolve(),
        args.max_cells, args.cpu_archive and args.cpu_archive.resolve(), args.repeats, args.check_only)


if __name__ == "__main__":
    main()
