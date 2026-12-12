"""H143. Replace the three last images by black pixels, without any guest I/O.

Run python -B -m intrinsic.trace_dark H141 PRIVATE [--follow]. Only completed
H141 cases are used. Each case is a fresh launch of the recorded H139 binary.
Trials are joined to the sealed H141 recording before publishing the summary.
"""
import argparse
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time

import numpy as np

from observatory import journal
from . import terminal_audit as k, trace_core as core, trace_replay, trace_study as lab
from .audit import require
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .letter_optics import sensor
from .local_check import history
from .local_pattern import patterns

BLACK = b"P6\n1280 800\n255\n"+bytes(1280*800*3)
PLAN = Path(__file__).with_name("H143.md")


def measure(net, slot):
    bins, local = net["bins"], net["local"]
    tick = core.START+slot*32
    require((net["start"], net["end"]) == (tick*10000+1, (tick+32)*10000) and
            len(bins) == len(net["visual_trace"]) == 32, "dark window clock")
    for sub, b in enumerate(bins):
        require(not any(b["copy"]) and b["relay"] == [
            int(1 <= sub <= 8 and p in local["fired"]) for p in range(len(k.PORTS))],
            "feedback or relay mismatch")
        require(len(b["core"]) == 8 and len(b["motor_arrivals"]) == len(k.PORTS)
                and sum(b["planes"]) == b["visual"] and sum(b["fan"]) == b["visual_arrivals"],
                "regional or sensory totals")
    # Also check every sparse event against the three sensory plane totals.
    traces = core.signals(dict(net=net, image=None, sensor=None, sent=[], executed=[]))
    totals = [sum(b["planes"][p] for b in bins) for p in range(3)]
    visual = sum(b["visual_arrivals"] for b in bins)
    silent = not (sum(totals) or visual or local["active"] or local["fired"])
    return dict(planes=totals, visual_arrivals=visual, sensory_silent=silent,
                active=local["active"], fired=local["fired"], internal=net["keys"],
                events=traces["receptor"], core=[b["core"] for b in bins],
                arrivals=[b["motor_arrivals"] for b in bins], motor=[b["motor"] for b in bins])


def replay(root, tmp, rows, dims, peak, masks):
    folder = root/"tests"
    first, cue, erased = rows[:3]
    require(first["after"] == cue["image"] and cue["after"] == erased["image"] == first["image"]
            and first["sensor"] == erased["sensor"] and
            (first["sensor"] != cue["sensor"]) == bool(cue["cue"]), "cue or erasure")
    guard = budget(tmp, k.N, dims, peak)
    ppm, black, end = tmp/"frame.ppm", tmp/"black.ppm", tmp/"end.nvm"
    black.write_bytes(BLACK)
    dark = []
    with process(root/lab.BINARY, k.N, root/"start.nvm", end, expected_tick=core.START) as (info, query):
        for r in rows[:3]:
            frame = sensor(folder, r)
            ppm.write_bytes(b"P6\n1280 800\n255\n"+frame.tobytes())
            require(exact(query(ppm, r["executed"]), r["net"]), f"recorded prefix {r['i']}")
        # From here all proposed choices are internal. No copy can follow.
        previous = frame.sum(axis=2, dtype=np.int16)
        zero = np.zeros_like(previous)
        for _ in range(3):
            net = query(black, [])
            active = patterns(previous, zero)
            drive = [len(active)-16*len(mask.symmetric_difference(active)) for mask in masks]
            require(net["local"] == dict(active=active, drive=drive, fired=[p for p, d in enumerate(drive) if d >= 8],
                    coupled=True, contacts=sum(map(len, masks)), up=0, down=0, formed=0, removed=0),
                    "dark local input")
            dark.append(net)
            previous = zero
    require(info["peak"] < guard["reserve"] and black.read_bytes() == BLACK, "memory or image")
    digest = journal.fingerprint(end)
    bits = core.endpoint(end, digest, dark[-1])
    end.unlink()
    return dark, np.packbits(bits, bitorder="little").tobytes(), digest, info["peak"]


def wait_for(folder, count, follow, seal=False):
    while True:
        meta = k.read(folder/"meta.json")
        require((meta["protocol"], meta["role"]) == ("H141", "tests")
                and meta["study"] == journal.fingerprint(folder.parent/"study.json"), "recording changed")
        if len(meta["runs"]) >= count and (not seal or meta.get("completed")):
            return meta
        require(follow and not meta.get("completed"), "missing completed trial")
        time.sleep(2)


def collect(root, dest, study, identity, follow):
    folder = root/"tests"
    model, _, _ = history(root/"start.nvm", core.START)
    masks = [set(np.flatnonzero(w)) for w in model.w]
    dims, peak = sizes(root/lab.BINARY), 0
    require(dims == study["dims"], "layout")
    records, runs, digest = [], [], sha256()
    with TemporaryDirectory(dir=dest) as tmp, (folder/"journal.jsonl").open("rb") as stream:
        for condition in lab.schedule():
            arm, ep, trial, task, cue = condition
            meta = wait_for(folder, trial+1, follow)
            run = meta["runs"][trial]
            raw = b"".join(stream.readline() for _ in range(6))
            rows = list(map(json.loads, raw.splitlines()))
            trace_replay.validate(study, run, rows, condition)
            digest.update(raw)
            runs.append(run)
            header = dict(trial=trial, arm=arm, episode=ep, task=task, cue=cue, **identity,
                          history=sha256(raw).hexdigest(), state=run["after"], at_gate=rows[2]["net"]["keys"])
            record, packed = dest/f"{trial}.json.gz", dest/f"{trial}.bits"
            if record.exists():
                with gzip.open(record) as source:
                    data = json.load(source)
                require(data["header"] == header and journal.fingerprint(packed) == data["bits"], "stale output")
            else:
                dark, binary, end, used = replay(root, Path(tmp), rows, dims, peak, masks)
                packed.write_bytes(binary)
                data = dict(header=header, bits=sha256(binary).hexdigest(), checkpoint=end, peak=used, dark=dark)
                journal.store(record, data)
            peak = max(peak, data["peak"])
            summaries = [measure(net, slot) for slot, net in enumerate(data["dark"], 3)]
            require(len(summaries) == 3 and packed.stat().st_size == k.N//8, "trial length")
            records.append(dict(header=header, bits=data["bits"], report=journal.fingerprint(record),
                                windows=summaries))
            print(trial, arm, cue, [q["planes"] for q in summaries],
                  [sum(map(sum, q["core"])) for q in summaries], flush=True)
    meta = wait_for(folder, 54, follow, seal=True)
    require(meta["runs"] == runs and len(runs) == 54 and meta["hashes"]["journal.jsonl"] == digest.hexdigest()
            and meta["hashes"] == {p: journal.fingerprint(folder/p) for p in
                    ("journal.jsonl", "clock.jsonl", "actions.jsonl", "guest.mp4")}
            and meta["setup"] == journal.fingerprint(root.parent/"H136/setup/meta.json")
            and meta["sources"] == {p: journal.fingerprint(Path(lab.__file__).parent/p) for p in lab.SOURCES}
            and all(journal.fingerprint(root/run["save"]) == run["after"] for run in runs)
            and study == lab.verify(root), "archive not sealed or history changed")
    return records, peak, journal.fingerprint(folder/"meta.json")


def summarize(dest, records):
    result = {}
    for arm in lab.ARMS:
        group = [r for r in records if r["header"]["arm"] == arm]
        require([r["header"]["cue"] for r in group] == [[c] for c in core.LETTERS] + [[]], "order")
        windows = []
        for batch in zip(*(r["windows"] for r in group), strict=True):
            letters, empty = batch[:-1], batch[-1]
            def distinct(field):
                values = {journal.compact(w[field]) for w in letters}
                return dict(letters=len(values), empty_separate=journal.compact(empty[field]) not in values)
            def totals(w):
                return dict(planes=w["planes"], visual_arrivals=w["visual_arrivals"], active=len(w["active"]),
                            fired=len(w["fired"]), spikes=sum(map(sum, w["core"])),
                            arrivals=sum(map(sum, w["arrivals"])), motor=sum(map(sum, w["motor"])),
                            internal=w["internal"], sensory_silent=w["sensory_silent"])
            windows.append(dict(distinct={f: distinct(f) for f in
                                ("events", "active", "fired", "core", "arrivals", "motor", "internal")},
                                letters=list(map(totals, letters)), empty=totals(empty)))
        vectors = []
        for r in group:
            data = (dest/f"{r['header']['trial']}.bits").read_bytes()
            require(sha256(data).hexdigest() == r["bits"], "end vector changed")
            vectors.append(np.unpackbits(np.frombuffer(data, np.uint8), bitorder="little"))
        result[arm] = dict(windows=windows, final=core.vector_summary(vectors))
    return result


def main(root, dest, follow):
    memory_limit(100_000_000)
    require(not dest.is_relative_to(root) and not (dest/"dark.json").exists(), "private output")
    dest.mkdir(mode=0o700, parents=True, exist_ok=True)
    study = lab.verify(root)
    def identity():
        return dict(source=journal.fingerprint(Path(__file__)), plan=journal.fingerprint(PLAN),
                    study=journal.fingerprint(root/"study.json"), black=sha256(BLACK).hexdigest())
    start = identity()
    records, peak, manifest = collect(root, dest, study, start, follow)
    results = summarize(dest, records)
    require(start == identity(), "analysis changed")
    journal.store(dest/"dark.json", dict(protocol="H143", **start, origin=study["parent"]["sha256"],
                  binary=study["artifacts"][lab.BINARY], peak=peak, manifest=manifest,
                  summary=results, trials=records))
    for arm, group in results.items():
        print(arm, [w["distinct"] for w in group["windows"]], group["final"]["distinct"], flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("target", type=Path)
    cli.add_argument("--follow", action="store_true")
    args = cli.parse_args()
    main(args.archive.resolve(), args.target.resolve(), args.follow)
