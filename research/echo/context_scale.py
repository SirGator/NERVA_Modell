"""E6. Compare nested processing populations on the same recorded inputs."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
import tempfile
import time

from observatory import journal
from .audit import require, verify_actions as audit_parent
from .run import BINARY, KEYS, circuit

WIDTHS = (0, 256, 1024, 4096, 16384)
WIRING = (91, 92, 93)
PHASES = ("shift", "zoom")
PRACTICE = 320
WINDOW = 50_000


def schedule(seed):
    rng = random.Random(seed)
    letters = rng.sample(KEYS, len(KEYS))
    fragments, targets = [], []
    for i in range(0, 24, 6):
        a, b, x, c, d, e = letters[i:i+6]
        fragments.extend([a+x+c, b+x+d, c+e, d+e])
        targets.extend([a+x+c+e, b+x+d+e])
    for epoch in range(8):
        for j, text in enumerate(rng.sample(fragments, len(fragments))):
            for slot, letter in enumerate(text):
                end = slot+1 == len(text)
                yield "practice", epoch*16+j, slot, letter, WINDOW-600*slot if end else 600, end
    for phase in PHASES:
        for j, text in enumerate(rng.sample(targets, len(targets))):
            for slot, span in enumerate([WINDOW, 600, 600, 600, 600, WINDOW-2400]):
                yield phase, j, slot, text[slot] if slot < len(text) else None, span, slot == 5


def calibration(parent):
    meta = json.loads((parent/"meta.json").read_text())
    require(meta.get("completed") and meta["seed"] in (7201,7207) and meta["depression"] == 0.0004,
            "need original E2a calibration")
    for name in ("journal.jsonl", "clock.jsonl", "guest.mp4", "actions.jsonl"):
        require(journal.fingerprint(parent/name) == meta["hashes"][name], name)
    rows = list(journal.entries(parent))
    audit_parent(parent, rows, meta)
    return rows[:208]


def screens(folder, rows, dest):
    images = {}
    dest.mkdir()
    for r in rows:
        for field in ("before","after","answer","base"):
            if field in r and r[field] not in images:
                path = dest / f"{len(images)}.ppm"
                journal.restore_frame(folder, r[field], path)
                images[r[field]] = path
    return images


def initialize(binary, initial, width, wiring, tau, rows, images, *, asymmetric=False):
    require(not initial.exists(), "initial state already present")
    with circuit(binary, depression=0.0004, save=initial, save_at=208,
                 width=(width,wiring,tau), asymmetric=asymmetric) as (query, pid):
        for r in rows:
            net = query(images[r["before"]], images[r["after"]], r["port"])
            normalized = dict(net, neurons=net["neurons"]-width, synapses=net["synapses"]-3*width)
            require(normalized == r["net"], f"E2a changed at {r['i']}")
    return journal.fingerprint(initial)


def prepare(parent, initial, binary, tau):
    with tempfile.TemporaryDirectory() as work:
        rows = calibration(parent)
        images = screens(parent, rows, Path(work)/"calibration")
        digest = initialize(binary, initial, 16384, 91, tau, rows, images)
    return dict(context=True, hidden=16384, wiring=91, motor_tau=tau, initial=digest, restart_at=PRACTICE)


def peak_kib(pid):
    with open(f"/proc/{pid}/status") as stream:
        return next(int(line.split()[1]) for line in stream if line.startswith("VmHWM:"))


def summarize(targets, outputs):
    """Count complete trajectories and both sides of each shared middle key."""
    require(len(targets) == len(outputs) == 8*6, "incomplete block")
    paths = {}
    forks = {}
    for start in range(0, len(outputs), 6):
        goal = "".join(k or "-" for k in targets[start:start+6])
        actual = "".join(k or "-" for k in outputs[start:start+6])
        require(goal[0] not in paths and goal[4:] == "--", "unexpected test chain")
        paths[goal[0]] = dict(target=goal, response=actual)
        forks.setdefault(goal[1], []).append(actual[:3] == goal[:3])
    require(len(forks) == 4 and all(len(xs) == 2 for xs in forks.values()), "unpaired starts")
    counts = Counter()
    for path in paths.values():
        a, b = path["response"], path["target"]
        for n in (1, 2, 3, 4, 6):
            counts[f"prefix{n}"] += a[:n] == b[:n]
        counts["third"] += a[2] == b[2]
        counts["quiet"] += a[4:] == "--"
    return dict(counts, forks=sum(all(xs) for xs in forks.values()), paths=paths)


def replay(binary, source, table, rows, images, *, block=None, live=False):
    from .sequence import pulses
    from .sequence_audit import select
    with pulses(binary, source, freeze=True, context=True, block=block) as (query, pid):
        codes, expected, data = [], [], []
        previous = None
        for row in rows:
            slot = row["slot"]
            copy = previous if slot else None
            before = images[row["before"]]
            after = before if slot and copy is None else images[row["after"]]
            net = query(before, after, copy, row["net"]["end"]-row["net"]["start"]+1)
            require(not (net["formed"] or net["removed"] or net["movement"]), "plastic probe")
            if live:
                require(net == row["net"], f"test divergence at {row['i']}")
            previous = select(net["drive"])
            require(previous == net["choice"], "incorrect maximum")
            codes.append(None if previous is None else table[previous])
            expected.append(row["expected"])
            data.append(net)
        ram = peak_kib(pid)
    scores = {phase: summarize(expected[i:i+48], codes[i:i+48]) for phase, i in zip(PHASES, (0, 48))}
    return scores, data, ram


def retained(binary, source, table, previous, screens, *, block=None):
    from .sequence import pulses
    with pulses(binary, source, freeze=True, context=True, block=block) as (query, _):
        result = Counter()
        for row in previous:
            net = query(screens[row["before"]], screens[row["after"]], None, WINDOW)
            choice = net["choice"]
            sent = None if choice is None else table[choice]
            result["trials"] += 1
            result["correct"] += sent == row["expected"]
            result["changed"] += sent != row["sent"]
    return result


def recording(parent, folder, binary):
    from .sequence import verify_actions
    from .sequence_audit import pixels, select
    from .transfer_audit import archive, camera
    meta, rows = archive(folder, journal.fingerprint(binary))
    earlier = json.loads((parent/"meta.json").read_text())
    require(meta.get("context") and meta["layout"] == earlier["layout"]
            and meta["parent_journal"] == earlier["hashes"]["journal.jsonl"]
            and meta["initial"] == journal.fingerprint(folder/"initial.nvm")
            and meta["checkpoint"] == journal.fingerprint(folder/"learned.nvm"), "recording mismatch")
    table = KEYS if meta["layout"] == "normal" else KEYS[::-1]
    require([i for i in range(1,len(rows)) if rows[i]["pid"] != rows[i-1]["pid"]] == [PRACTICE],
            "process boundary")
    start = 208*WINDOW+1
    for i, (row, step) in enumerate(zip(rows, schedule(meta["seed"]), strict=True)):
        phase, trial, slot, letter, span, final = step
        learning = phase == "practice"
        net = row["net"]
        require((row["phase"],row["trial"],row["slot"],row["expected"]) ==
                (phase,trial,slot,None if learning else letter), "trial mismatch")
        require(net["start"] == start and net["end"] == start+span-1, "wrong clock")
        start += span
        peak = select(net["drive"])
        port = table.index(letter) if learning else peak
        copy = port if learning else rows[i-1]["port"] if slot else None
        require(net["choice"] == peak and row["port"] == port and row["copy"] == copy and
                row["sent"] == (None if port is None else table[port]), "wrong device connection")
    observable = pixels(rows)
    require(all(v["key_effect_disagreement"] == 0 for v in observable.values()), "key effect mismatch")
    return meta, table, rows, dict(camera=camera(folder, meta, rows), pixels=observable,
                                  events=verify_actions(folder, rows, meta))


def sweep(parent, folder, dest, binary=BINARY, jobs=3):
    from concurrent.futures import ThreadPoolExecutor
    from .sequence import pulses
    import os
    os.umask(0o077)
    dest.mkdir(parents=True)
    meta, table, rows, checks = recording(parent, folder, binary)
    training = calibration(parent)
    old = list(journal.entries(parent))[208:]
    with tempfile.TemporaryDirectory() as temp:
        here = Path(temp)
        previous = screens(parent, training+old, here/"earlier")
        inputs = screens(folder, rows, here/"current")

        def experiment(params):
            width, seed, tau = params
            tag = f"n{width}-s{seed}-t{tau}"
            live = (width,seed,tau) == (meta["hidden"],meta["wiring"],meta["motor_tau"])
            start = time.monotonic()
            initial, learned = [here/(tag+"-"+s+".nvm") for s in ("initial","learned")]
            before = initialize(binary, initial, width, seed, tau, training, previous)
            if live:
                require(before == meta["initial"], "initial state differs")
            calibrated = time.monotonic()
            observations = []
            with pulses(binary, initial, save=learned, context=True) as (query, pid):
                for r in rows[:PRACTICE]:
                    frame = query(inputs[r["before"]],inputs[r["after"]],r["copy"],
                                  r["net"]["end"]-r["net"]["start"]+1)
                    if live:
                        require(frame == r["net"], f"training divergence at {r['i']}")
                    observations.append(frame)
                rss = peak_kib(pid)
            trained = time.monotonic()
            digest = journal.fingerprint(learned)
            if live:
                require(digest == meta["checkpoint"], "learned state differs")
            treatment = "normalize" if meta.get("normalize") else None
            answer, tests, memory = replay(binary, learned, table, rows[PRACTICE:], inputs,
                                           live=live, block=treatment)
            tested = time.monotonic()
            blocked, control, _ = replay(binary, learned, table, rows[PRACTICE:], inputs, block="context")
            if width == 0:
                require(tests == control, "sham changed the output")
            prior = retained(binary, learned, table, old, previous, block=treatment)
            last = observations[-1]
            record = dict(width=width, neurons=last["neurons"], seed=seed, tau=tau, live=live,
                          sha_initial=before, sha_learned=digest, edges=last["synapses"],
                          context_edges=last["context_edges"], routes=last["routes"],
                          retained=prior, peak_kib=max(rss, memory), calibration_s=calibrated-start,
                          practice_s=trained-calibrated, test_s=tested-trained, scores=answer, blocked=blocked)
            raw = dest/(tag+".json.gz")
            audit = dict(measurements=record, training=observations, tests=tests, blocked=control)
            if treatment:
                plain, unscaled, _ = replay(binary, learned, table, rows[PRACTICE:], inputs)
                if width <= 256:
                    require(tests == unscaled, "reference width changed")
                record.update(unscaled=plain, gain=256/max(256, width))
                audit["unscaled"] = unscaled
            journal.store(raw, audit)
            record["raw"] = journal.fingerprint(raw)
            print(folder.name, tag, [tuple(s[k] for k in ("forks","prefix4","prefix6"))
                                      for s in answer.values()], flush=True)
            return record

        plan = [(w,s,t) for t in (300,50) for s in WIRING for w in reversed(WIDTHS)
                if w or s == WIRING[0]]
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            measurements = list(pool.map(experiment, plan))
    journal.store(dest/"results.json", dict(checks=checks, seed=meta["seed"], measurements=measurements,
                  journal=meta["hashes"]["journal.jsonl"], binary=journal.fingerprint(binary)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--binary", type=Path, default=BINARY)
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    sweep(args.parent, args.folder, args.dest, args.binary.resolve(), args.jobs)
