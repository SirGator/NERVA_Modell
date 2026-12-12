"""H106 offline audit. --quick neither opens checkpoint payloads nor runs NERVA.

For replay use a dedicated 8 GiB cgroup with swap disabled. Only run trusted
local artifacts. No guest, monitor socket or keyboard connection is opened.
"""
import argparse
from fractions import Fraction
from hashlib import sha256
import json
from math import prod
import os
from pathlib import Path
import re
import resource
from tempfile import TemporaryDirectory

from observatory import journal
from . import hundred as model, hundred_audit as h, hundred_controls as ctrl
from . import terminal_audit as keys, terminal_build, terminal_scale
from .audit import require


SIZES = (100_000, 1_000_000, 5_000_000, 10_000_000, 25_000_000, 50_000_000, 100_000_000)
SLOTS, TICKS = 4, 32


def digests(files):
    return {k: sha256(v.encode()).hexdigest() for k, v in files.items()}


def build(root):
    archive, prior = root.parent/"H103", root.parent/"H105"
    affine = keys.read(archive/"study.json")
    base = keys.read(prior/"study.json")
    study = keys.read(root/"study.json")
    require(affine["study"] == "H103" and affine["magic"] == "NV103A01" and
            base["study"] == "H105" and base["magic"] == "NV105K01" and
            study["study"] == "H106" and study["magic"] == "NV106K01" and
            study["binary"] == journal.fingerprint(root/"ports") and
            study["dims"] == base["dims"] == affine["dims"] and
            study["setup"] == journal.fingerprint(prior/"setup/meta.json") and
            study["h103"] == journal.fingerprint(archive/"H100/audit.json"), "build or provenance")
    files = terminal_build.generate(affine)
    require(digests(files) == base["sources"], "H105 sources")
    files["hundred/checkpoint.rs"] = files["hundred/checkpoint.rs"].replace("NV105K01", "NV106K01")
    del files["fixed.rs"]
    files["ports.rs"] = terminal_scale.scale(files.pop("keys.rs"))
    require(digests(files) == study["sources"], "H106 sources")
    return study


def references(root, study):
    prior = root.parent/"H105"
    setup, bands, camera = keys.setup(prior)
    folder = prior/"train"
    trained = keys.read(folder/"meta.json")
    first = trained["runs"][0]
    reference = study["reference"]
    require(trained["protocol"] == "H105" and trained["role"] == "train" and trained["completed"]
            and trained["study"] == journal.fingerprint(prior/"study.json")
            and trained["setup"] == study["setup"] and trained["iso"] == setup["iso"]
            and trained["hashes"]["journal.jsonl"] == journal.fingerprint(folder/"journal.jsonl")
            and first["arm"] == "free" and first["part"] == 0 and first["binary"] == "keys"
            and first["count"] == reference["windows"] == 96 and first["after"] == reference["endpoint"],
            "H105 comparison")
    # Keep only the external Enter events. These two sets of image hashes
    # are used exclusively for post-hoc scoring, never fed to the model.
    with (folder/"journal.jsonl").open() as stream:
        demos = [r for r in map(json.loads, stream) if r["external"] == ["ret"]]
    require(len(demos) == 24 and all(r["arm"] in ("watch", "fixed") and r["role"] == "observe"
            and r["task"] in (0, 1) and r["slot"] == 2+r["task"] and r["sent"] == [] for r in demos),
            "demonstration references")
    return setup, bands, camera, keys.demos(folder, demos)


def parents(root, iso):
    archive = root.parent/"H103"
    folder = archive/"H100"
    meta = keys.read(folder/"meta.json")
    states = keys.read(folder/"audit.json")["states"]
    require(meta["protocol"] == "H100" and meta["seed"] == 71 and meta["steps"] == 12 and
            meta["binary"] == keys.read(archive/"study.json")["binary"] and meta["iso"] == iso and
            meta["hashes"]["journal.jsonl"] == journal.fingerprint(folder/"journal.jsonl"), "H103 records")
    rows = h.lines(folder/"journal.jsonl")
    require(len(rows) == 14*12, "H103 length")
    sources = {}
    for trial, n in enumerate(SIZES):
        source = 2*trial
        require(meta["plan"][source] == [n, "a"], "H103 orientation")
        prev, ever, sent = [0]*8, 0, []
        for slot in range(12):
            i = source*12 + slot
            r = rows[i]
            require((r["i"], r["trial"], r["slot"], r["cells"], r["seed"], r["cycle"], r["executed"]) ==
                    (i, source, slot, n, 71, "a", sent), "H103 history")
            prev, ever = h.check_net(r, 4*slot, prev, ever)
            sent = r["sent"]
        name = f"{source}-1.nvm"
        require(re.fullmatch("[a-f0-9]{64}", states[name]), "missing H103 state hash")
        sources[n] = dict(old=f"H103/H100/states/{name}", before=states[name],
                          previous=sent, core=prev, ever=ever)
    return sources


def recorded_budget(guard, n, peak, actual):
    reserve = max(46*n+model.GIB, peak+256*2**20)
    require(guard["previous_peak"] == peak and guard["raw_bytes"] == 46*n and
            guard["reserve"] == reserve and 0 < actual < reserve <= 7*model.GIB and
            guard["available"] >= reserve+6*model.GIB and guard["disk"] >= 88*n+4*model.GIB,
            "recorded budget")


def check_run(root, trial, run, rows, parent, events, last, peak):
    n, part = SIZES[trial//2], trial%2
    task = 2+part
    wanted = dict(trial=trial, cells=n, arm=str(n), part=part, first=trial*SLOTS, count=SLOTS, tick=48,
                  binary="ports", save=f"live/states/{trial}.nvm", old=parent["old"],
                  before=parent["before"], previous=parent["previous"])
    require(all(run[k] == v for k, v in wanted.items()) and re.fullmatch("[a-f0-9]{64}", run["after"]),
            f"fork {trial}")
    info = run["info"]
    recorded_budget(run["budget"], n, peak, info["peak"])
    require(info["header"] == dict(n=n, seed=71, tick=48) and
            last <= info["start"] <= info["ready"] <= rows[0]["t"] and
            rows[-1]["captured"] <= info["saving"] <= info["finished"] and
            (root/run["save"]).stat().st_size == info["bytes"] and
            20+44*n < info["bytes"] <= 20+44*n+16*2**20, f"process {trial}")
    previous, prev, ever = parent["previous"], parent["core"], parent["ever"]
    t = info["ready"]
    events.event("restore", [trial, 0, task], t, rows[0]["t"])
    events.event("handover", [trial, 0, "own"], events.last+550_000, rows[0]["t"])
    for slot, row in enumerate(rows):
        i = trial*SLOTS+slot
        require((row["i"], row["cells"], row["trial"], row["arm"], row["episode"], row["slot"],
                 row["task"], row["role"]) == (i, n, trial, str(n), part, slot, task, "own"),
                f"condition at {i}")
        require(t <= row["t"] <= row["decided"] <= row["released"] <= row["captured"] and
                row["captured"]-row["released"] >= (480000 if row["sent"] == ["ret"] else 200000),
                f"timing at {i}")
        require(row["executed"] == previous and row["sent"] == row["net"]["keys"] and
                row["external"] == [], f"feedback or demo at {i}")
        prev, ever = keys.neural(row, 48+slot*TICKS, prev, ever, frozen=False, n=n)
        if row["sent"]:
            events.tap(row["sent"], row["decided"], row["released"], "neuronal")
        previous, t = row["sent"], row["captured"]
    require(run["pending"] == previous, f"last motor copy {trial}")
    return info["finished"], max(peak, info["peak"])


def pair(folder, rows):
    a, b = rows[:SLOTS], rows[SLOTS:]

    def first(field):
        return next((i for i, (x, y) in enumerate(zip(a, b, strict=True)) if x[field] != y[field]), None)

    def first_tick(field):
        for slot, (x, y) in enumerate(zip(a[:limit], b[:limit], strict=True)):
            for tick, (u, v) in enumerate(zip(x["net"]["bins"], y["net"]["bins"], strict=True)):
                if u[field] != v[field]:
                    return slot*TICKS+tick
        return None

    # The next window can already contain different self-generated feedback.
    choice = first("sent")
    limit = SLOTS if choice is None else choice+1
    sensor = first("sensor")
    require(choice is None or sensor is not None and sensor <= choice, "action changed before exposure")
    outside = []
    for slot, (x, y) in enumerate(zip(a[:limit], b[:limit], strict=True)):
        require(x["executed"] == y["executed"], "unequal pending copies before divergence")
        u, v = (keys.pixels(folder, r["sensor"]) for r in (x, y))
        if u[:keys.BAND.start] != v[:keys.BAND.start] or u[keys.BAND.stop:] != v[keys.BAND.stop:]:
            outside.append(slot)
    return dict(cells=a[0]["cells"], first_image=first("image"), first_sensor=sensor, first_choice=choice,
                shared_history_windows=limit, sensor_change_outside_task_slots=outside,
                different_slots=sum(x["sent"] != y["sent"] for x, y in zip(a, b, strict=True)),
                same_taps=[k for r in a for k in r["sent"]] == [k for r in b for k in r["sent"]],
                first_tick={k: first_tick(k) for k in ("visual", "signature", "core", "motor_arrivals", "motor")})


def report(folder, rows, refs):
    trials = []
    for i in range(0, len(rows), SLOTS):
        batch = rows[i:i+SLOTS]
        n = batch[0]["cells"]
        totals = keys.totals(batch)
        trials.append(dict(keys.score(batch, folder, refs), cells=n, totals=totals,
                           spikes_per_cell_tick=totals["core_spikes"]/(n*SLOTS*TICKS),
                           ever_fraction=totals["ever_last_branch"]/n,
                           response_s=sum(r["decided"]-r["t"] for r in batch)/1e6))
    pairs = [pair(folder, rows[i:i+2*SLOTS]) for i in range(0, len(rows), 2*SLOTS)]
    probs = [Fraction(t["permutation_exact"]) for t in trials]
    summary = {k: sum(t[k] for t in trials) for k in
               ("primary", "exact", "wrong_command", "first", "pauses", "enters", "backspaces")}
    summary.update(windows=len(rows), trials=trials, pairs=pairs, all_windows=keys.totals(rows),
                   unique_keys=len({k for t in trials for k in t["taps"]}),
                   permutation_expected_exact=str(sum(probs)),
                   permutation_any_exact_independent=str(1-prod(1-p for p in probs)))
    return summary


def verify(root):
    folder = root/"live"
    study = build(root)
    setup, bands, setup_camera, refs = references(root, study)
    history = parents(root, setup["iso"])
    meta = keys.read(folder/"meta.json")
    files = ("actions.jsonl", "journal.jsonl", "clock.jsonl", "guest.mp4")
    require(meta["protocol"] == "H106" and meta["role"] == "live" and meta["created"] <= meta["completed"]
            and meta["iso"] == setup["iso"] and sorted(meta["devices"]) == keys.DEVICES and
            meta["setup"] == study["setup"] and meta["study"] == journal.fingerprint(root/"study.json")
            and meta["controller"] == journal.fingerprint(Path(terminal_scale.__file__))
            and meta["plan"] == journal.fingerprint(Path(__file__).with_name("H106.md"))
            and meta["hashes"] == {k: journal.fingerprint(folder/k) for k in files}, "live manifest")
    rows = h.lines(folder/"journal.jsonl")
    count = 2*len(SIZES)
    require(len(meta["runs"]) == count and len(rows) == count*SLOTS and
            {p.name for p in (folder/"states").iterdir()} == {f"{i}.nvm" for i in range(count)},
            "incomplete study")
    events = keys.Events(folder, meta["clock"])
    last, peak = meta["clock"], 0
    for i, run in enumerate(meta["runs"]):
        batch = rows[i*SLOTS:(i+1)*SLOTS]
        last, peak = check_run(root, i, run, batch, history[SIZES[i//2]], events, last, peak)
    events.finish()
    screens = keys.images(folder, rows, bands)
    camera = keys.camera(folder, meta["clock"], rows[0]["t"], rows[-1]["captured"],
                         (r["decided"] for r in rows))
    out = report(folder, rows, refs)
    out.update(protocol="H106", role="live", study_sha256=meta["study"], setup_sha256=meta["setup"],
               manifest_sha256=journal.fingerprint(folder/"meta.json"), camera=camera, screens=screens,
               setup_camera=setup_camera, demo_line_hashes=[sorted(v) for v in refs],
               peak_acquisition=peak, replayed=False, state_hashes_checked=False)
    return study, meta, rows, out


def reserve(root, n, dims, peak):
    """Also check the dedicated cgroup. File cache can be reclaimed."""
    guard = model.budget(root, n, dims, peak)
    cg = next(p[4:] for p in Path("/proc/self/cgroup").read_text().splitlines() if p.startswith("0::/"))
    group = Path("/sys/fs/cgroup")/cg
    limit = int((group/"memory.max").read_text())
    stat = dict(line.split() for line in (group/"memory.stat").read_text().splitlines())
    used = sum(int(stat[k]) for k in ("anon", "shmem", "kernel_stack", "pagetables"))
    require(guard["reserve"] <= resource.getrlimit(resource.RLIMIT_AS)[0] and
            used+guard["reserve"] <= limit <= 8*model.GIB and
            int((group/"memory.swap.max").read_text()) == 0, "group or address space reserve")
    return guard["reserve"]


def replay(root, study, meta, rows):
    # Reuse the SHA for the two siblings, load each initial state in a
    # fresh native process, keep only one temporary endpoint on large runs.
    ctrl.memory_limit(max(SIZES))
    binary = root/"ports"
    require(journal.fingerprint(binary) == study["binary"] and
            model.sizes(binary) == study["dims"], "replay engine")
    peak, inputs, endpoints, reloaded = 0, {}, {}, []
    with TemporaryDirectory(dir=root) as work:
        tmp = Path(work)
        path, dest, again = tmp/"sensor.ppm", tmp/"replayed.nvm", tmp/"roundtrip.nvm"
        for run in meta["runs"]:
            trial, n, i = run["trial"], run["cells"], run["first"]
            old = root.parent/run["old"]
            if run["old"] not in inputs:
                inputs[run["old"]] = journal.fingerprint(old)
            require(inputs[run["old"]] == run["before"], f"parent hash {trial}")
            budget = reserve(root, n, study["dims"], peak)
            print("replaying", trial, n, flush=True)
            with model.process(binary, n, old, dest, expected_tick=48) as (info, query):
                for row in rows[i:i+SLOTS]:
                    journal.restore_frame(root/"live", row["sensor"], path)
                    net = query(path, row["executed"])
                    require(h.exact(net, row["net"]), f"replay differs at {row['i']}")
            peak = max(peak, info["peak"])
            require(info["peak"] < budget and info["bytes"] == run["info"]["bytes"] and
                    journal.fingerprint(dest) == run["after"] == journal.fingerprint(root/run["save"]),
                    f"endpoint or memory {trial}")
            endpoints[run["save"]] = run["after"]
            if n == SIZES[0]:
                # Exercise the native H106 reader in addition to the H103
                # migration, without rereading any large archived checkpoint.
                budget = reserve(root, n, study["dims"], peak)
                with model.process(binary, n, dest, again, expected_tick=48+SLOTS*TICKS) as (reload, _):
                    pass
                peak = max(peak, reload["peak"])
                require(reload["peak"] < budget and journal.fingerprint(again) == run["after"],
                        f"load/save mismatch {trial}")
                again.unlink()
                reloaded.append(trial)
            dest.unlink()
            print("replayed", trial, run["after"], flush=True)
    return dict(peak=peak, parents=inputs, endpoints=endpoints, reload_trials=reloaded,
                state_hashes_checked=True, replayed=True)


def audit(root, quick=False):
    os.umask(0o077)
    study, meta, rows, out = verify(root)
    print("verified", out["windows"], "windows,", out["primary"], "hits", flush=True)
    if not quick:
        out.update(replay(root, study, meta, rows))
    target = root/"live"/("audit-quick.json" if quick else "audit.json")
    journal.store(target, out)
    print(target, flush=True)
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--quick", action="store_true", help="skip checkpoint hashing and native replay")
    args = cli.parse_args()
    audit(args.root.resolve(), args.quick)
