"""Audit H100 from private recordings. No access to live VM, keyboard or partner."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import exposure, require
from .hundred import SEED, SIZES, STEPS, NEUTRAL, budget, plan, process, sizes


def lines(path):
    return [json.loads(x) for x in path.read_text().splitlines()]


def read_camera(folder, start, rows):
    count = repeat = 0
    last = start-1
    decisions = iter(r["decided"] for r in rows)
    decision = next(decisions)
    for c in lines(folder/"clock.jsonl"):
        require(c["start"] == start and c["fps"] == 10 and c["captured"] > last and
                c["repeated"] >= 0 and c["frame"] == count+c["repeated"], "camera clock")
        if not count:
            require(not c["repeated"] and c["captured"] <= rows[0]["t"], "late camera start")
        last = c["captured"]
        if decision <= last:
            decision = next(decisions, float("inf"))
            require(last < decision, "missed a decision")
        count = c["frame"]+1
        repeat += c["repeated"]
    require(last >= rows[-1]["final_t"] and decision == float("inf"), "early camera stop")
    return dict(frames=count, repeated=repeat)


def restore(folder, rows, tmp):
    images = {}
    for r in rows:
        for key in {r["image"], r.get("final_image", r["image"])}:
            if key not in images:
                path = tmp/f"{key}.ppm"
                journal.restore_frame(folder, key, path)
                images[key] = path
    return images


def check_net(r, tick, prev, ever):
    net = r["net"]
    n = r["cells"]
    bins = net["bins"]
    require(net["neurons"] == n+260 and net["synapses"] == 5*n+384 and len(bins) == 4 and
            net["start"] == tick*10000+1 and net["end"] == (tick+4)*10000, "clock or geometry")
    for j, b in enumerate(bins):
        require(b["copy"] == [j == 0 and r["executed"] == [k] for k in "ad"], "copy pulse")
        traffic = b["traffic"]
        require(len(traffic) == 64 and len(b["core"]) == 8, "partition")
        if prev is not None:
            require([sum(traffic[i:i+8]) for i in range(0, 64, 8)] ==
                    [4*p for p in prev], "lost or extra recurrent events")
        prev = b["core"]
        require(ever <= b["ever"] <= n and sum(prev) <= b["integrated"] <= n, "population")
        ever = b["ever"]
    hits = [[j for j, b in enumerate(bins) if b["motor"][k]] for k in range(2)]
    rank = [(len(h), -h[0] if h else 0) for h in hits]
    keys = [k for k, a, b in zip("ad", rank, reversed(rank)) if a > b]
    require(net["motor"] == r["motor"] == list(map(len, hits)) and
            keys == net["keys"] == r["sent"], "physical decoder")
    return prev, ever


def exact(a, b):
    # Wall-clock timings are not state.
    def strip(net):
        return dict(net, bins=[{k: v for k, v in q.items() if k != "us"} for q in net["bins"]])
    return strip(a) == strip(b)


def replay(binary, folder, batch, images, tmp, finish, *, start=None, tick=0):
    n = batch[0]["cells"]
    budget(folder, n, sizes(binary), 0)
    dest = tmp/"unbroken.nvm" if finish else None
    with process(binary, n, start, dest, expected_tick=tick) as (_, query):
        for r in batch:
            require(exact(query(images[r["image"]], r["executed"]), r["net"]),
                    f"uninterrupted replay differs at {r['i']}")
    if dest:
        sha = journal.fingerprint(finish)
        require(sha == journal.fingerprint(dest), "final checkpoint differs")
        dest.unlink()
        return sha


def check_board(meta, rows, events, mapping):
    events = iter(events)
    last = meta["clock"]
    peak = 0

    def event(tag, values, start, end, origin="extern"):
        nonlocal last
        e = next(events, None)
        require(e is not None and (e["origin"], e["type"], e["values"]) == (origin, tag, values)
                and start <= e["t"] <= end and e["t"] >= last, f"physical event after {last}")
        last = e["t"]

    event("abs", [32500, 32500], last, rows[0]["t"])
    previous = last
    for trial, (n, side) in enumerate(plan()):
        entry = meta["runs"][trial]
        batch = rows[trial*STEPS:(trial+1)*STEPS]
        require((entry["trial"], entry["cells"], entry["cycle"]) == (trial, n, side)
                and batch[0]["image"] == NEUTRAL, "wrong initial display or size")
        parts = entry["parts"]
        mem = entry["budget"]
        require(len(parts) == 2 and mem["raw_bytes"] == 46*n and mem["previous_peak"] == peak
                and max(p["peak"] for p in parts) < mem["reserve"], "memory estimate exceeded")
        for j, p in enumerate(parts):
            require(p["header"] == dict(n=n, seed=SEED, tick=24*j) and
                    p["start"] <= p["ready"] <= batch[j*6]["t"] <= batch[j*6+5]["decided"]
                    <= p["saving"] <= p["finished"], "checkpoint clock")
            peak = max(peak, p["peak"])
        require(parts[0]["finished"] <= parts[1]["start"], "overlapping processes")
        for keys in (["f1" if side == "a" else "f2"], []):
            event("keys", keys, previous, parts[0]["start"])
        event("handover", [trial], parts[0]["ready"], batch[0]["t"])
        rng = random.Random(1903)
        pos, previous_keys, prev, ever = [0, 0], [], [0]*8, 0
        for j, r in enumerate(batch):
            require((r["i"], r["trial"], r["slot"], r["seed"], r["cells"], r["cycle"]) ==
                    (trial*STEPS+j, trial, j, SEED, n, side), "condition or index")
            require(r["executed"] == previous_keys and mapping[r["image"]] == tuple(pos),
                    f"input history or screen at {r['i']}")
            prev, ever = check_net(r, j*4, prev, ever)
            upper = batch[j+1]["t"] if j+1 < STEPS else r["final_t"]
            require(previous <= r["t"] <= r["decided"] <= upper, "decision time")
            if r["sent"]:
                for keys in (r["sent"], []):
                    event("keys", keys, r["decided"], min(upper, parts[j//6]["saving"]), "neuronal")
                key, = r["sent"]
                k = int(key == "d")
                pos[k] = (pos[k]+(1 if key == side else rng.randrange(1, 4))) % 4
            previous_keys = r["sent"]
            previous = upper
        require(mapping[batch[-1]["final_image"]] == tuple(pos), "final display")
    require(next(events, None) is None, "additional control event")


def summary(rows, runs):
    bins = [b for r in rows for b in r["net"]["bins"]]
    parts = [p for run in runs for p in run["parts"]]
    a, d = (rows[i:i+STEPS] for i in (0, STEPS))

    def first(key):
        return next((j for j, (u, v) in enumerate(zip(a, d)) if u[key] != v[key]), STEPS)

    require(first("image") <= first("sent"), "action divergence before sensory difference")

    def counts(half):
        return dict(Counter("pause" if not r["sent"] else
                            "cycle" if r["sent"] == [r["cycle"]] else "random"
                            for r in rows if r["slot"]//6 == half))

    def seq(trial):
        return "".join((r["sent"] or ["-"])[0] for r in trial)

    return dict(cells=a[0]["cells"], sequence=[seq(a), seq(d)], half=[counts(i) for i in range(2)],
                first_image=first("image"), first_choice=first("sent"),
                peak=max(p["peak"] for p in parts), state=max(p["bytes"] for p in parts),
                save_s=sum(p["finished"]-p["saving"] for p in parts)/4e6,
                restore_s=sum(p["ready"]-p["start"] for p in parts[1::2])/2e6,
                compute_s=sum(b["us"] for b in bins)/1e6,
                response_s=sum(r["decided"]-r["t"] for r in rows)/24e6,
                spike=sum(sum(b["core"]) for b in bins),
                ever=[trial[-1]["net"]["bins"][-1]["ever"] for trial in (a, d)],
                traffic=sum(sum(b["traffic"]) for b in bins),
                cross=sum(sum(b["traffic"])-sum(b["traffic"][::9]) for b in bins),
                tied=sum(r["motor"][0] == r["motor"][1] for r in rows),
                **{k: sum(b[k] for b in bins) for k in ("increase", "decrease", "movement", "integrated")})


def audit(folder, binary):
    meta = json.loads((folder/"meta.json").read_text())
    require(meta["protocol"] == "H100" and meta["seed"] == SEED and meta["steps"] == STEPS and
            meta["plan"] == list(map(list, plan())) and len(meta["runs"]) == len(plan()) and
            journal.fingerprint(binary) == meta["binary"] and sizes(binary) == meta["dims"], "manifest")
    for name in ("journal.jsonl", "actions.jsonl", "guest.mp4", "clock.jsonl"):
        require(journal.fingerprint(folder/name) == meta["hashes"][name], name)
    rows = lines(folder/"journal.jsonl")
    require(len(rows) == STEPS*len(plan()), "length")
    out = dict(camera=read_camera(folder, meta["clock"], rows), states={}, groups=[])
    with TemporaryDirectory(dir=folder.parent) as tmp:
        images = restore(folder, rows, Path(tmp))
        mapping, out["exposure"] = exposure(images)
        check_board(meta, rows, lines(folder/"actions.jsonl"), mapping)
        for i in range(len(SIZES)):
            result = summary(rows[24*i:24*i+24], meta["runs"][2*i:2*i+2])
            out["groups"].append(result)
            print(json.dumps(result), flush=True)
        for trial, run in enumerate(meta["runs"]):
            batch = rows[trial*STEPS:(trial+1)*STEPS]
            for j, part in enumerate(run["parts"]):
                path = folder/"states"/f"{trial}-{j}.nvm"
                require(part["bytes"] == path.stat().st_size, "state size")
                if not j:
                    out["states"][path.name] = journal.fingerprint(path)
            out["states"][path.name] = replay(binary, folder, batch, images, Path(tmp), path)
            print("replayed", trial, run["cells"], flush=True)
    journal.store(folder/"audit.json", out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    audit(args.folder.resolve(), args.binary.resolve())
