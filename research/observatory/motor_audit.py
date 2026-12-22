"""Read-only motor audit. Run: python3 -m observatory.motor_audit RUN [RUN ...]

Rebuild ordinary-key decisions from emitted spikes (+1 us motor fibre),
not from membrane samples. The two recordings have different stimuli,
profiles and seeds. Arrival amplitude != integrated postsynaptic effect.
Only the aggregate weight sums are exhaustive, not the edge samples.
The conservative 2,000 us gate is based on the two feedforward 1,000 us
delays. Early timing alone does not determine the final 50 ms winner.
The late-only readout is retrospective. No neural or desktop replay occurs.
"""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean, median

import argparse
from .live import DESKTOP_POINTER, MODIFIERS


def require(ok, label):
    if not ok:
        raise ValueError(label)


def audit(folder: Path):
    meta = json.loads((folder/"meta.json").read_text())
    raw = (folder/"journal.jsonl").read_bytes()
    checksum = sha256(raw).hexdigest()
    if meta.get("completed") or "journal_sha256" in meta:
        require(checksum == meta["journal_sha256"], "journal")
    rows = [json.loads(r) for r in raw.splitlines()]
    require(len(rows) == meta.get("observations", meta["steps"]) == meta["steps"], "duration")
    require(meta["config"]["keyboard"] in ("ad", "full") and meta["parent"] is None,
            "audit requires a fresh A/D or full keyboard run")
    digest = sha256()

    def load(file):
        data = (folder/file).read_bytes()
        digest.update(data)
        return json.loads(gzip.decompress(data))

    h = load("header.json.gz")
    keys, groups, width = h["keys"], h["groups"], h["window_us"]
    sensory, core = groups[0], sum(groups[1:9])
    base = sensory + core
    mi = [j for j, c in enumerate(h["cells"]) if c[1] == 9]
    require([h["cells"][j][0] for j in mi] == list(range(base, base+len(keys))), "motor order")
    ordinary = [key for key in keys if key not in MODIFIERS]
    keyboard = [key for key in ordinary if key not in DESKTOP_POINTER]
    pointer = [key for key in ordinary if key in DESKTOP_POINTER]
    split = meta["config"].get("split_desktop_motor", False)
    structure, sampled, windows = {}, {}, []
    source_spikes = Counter()

    def decision(pulses, cutoff=0, pool=ordinary):
        valid = {key: [t for t in pulses[key] if t >= cutoff] for key in pool}
        peak = max(map(len, valid.values()), default=0)
        ranked = sorted((min(v), k) for k, v in valid.items() if len(v) == peak and peak > 0)
        gap = ranked[1][0] - ranked[0][0] if len(ranked) > 1 else None
        return dict(gap=gap, winner=ranked[0][1] if ranked and gap != 0 else "-",
                    leaders=len(ranked), peak=peak, latency=ranked[0][0] if ranked else None)

    def snap(n, graph):
        routes = [graph["routes"][11*g+9] for g in range(1,9)]
        structure[n] = dict(count=sum(r[0] for r in routes), weight=sum(r[2] for r in routes))
        sampled[n] = {(edge, pre, keys[post-base]): w for edge, pre, post, w, _ in graph["edges"]
                      if sensory <= pre < base <= post < base+len(keys)}

    snap(0, h["initial"])
    pending = []
    for i, row in enumerate(rows):
        start, end = row["start"], row["end"]
        require(row["i"] == i and start == i*width+1 and end == start+width-1, "clock")
        w = load(f"windows/{i}.json.gz")
        require(row["identical"] is True, "observer check")
        if w["structure"]:
            snap(i+1, w["structure"])
        spikes = [(t, j) for t, j in w["events"] if sensory <= j < base]
        require(len(spikes) == sum(r[0] for r in row["regions"][1:9]), "core truncation")
        source_spikes.update(j for t, j in spikes)
        emitted = [(t+1, keys[j-base]) for t,j in w["events"] if base <= j < base+len(keys)]
        require(len(emitted) == row["regions"][9][0], "motor truncation")
        pulses = {key: [] for key in keys}
        for t, k in pending + emitted:
            if t <= end:
                pulses[k].append(t-start)
        pending = [(t, k) for t, k in emitted if t > end]
        counts = [len(pulses[k]) for k in keys]
        require(counts == row["motor"], "pulse counts")
        actual = decision(pulses)
        key_pick = decision(pulses, pool=keyboard)
        pointer_pick = decision(pulses, pool=pointer)
        picks = (key_pick, pointer_pick) if split else (actual,)
        sent = [k for k in row["sent"] if k not in MODIFIERS]
        require(sent == [pick["winner"] for pick in picks if pick["winner"] != "-"], "decoder")
        require(row["executed"] == (rows[i-1]["sent"] if i else []), "feedback")
        flows = {}
        for tag, src, dst in (("vision", [0], range(1,9)), ("feedback",[9],range(1,9)),
                              ("copies",[10],range(1,9)), ("drive",range(1,9),[9])):
            block = [e for e in w["traffic"] if e[0]//11 in src and e[0]%11 in dst]
            flows[tag] = sum(e[1] for e in block), sum(e[2] for e in block)
            if tag in row:
                require(row[tag] == flows[tag][0], tag)
        windows.append(dict(**actual, late=decision(pulses, 2000)["winner"], flows=flows,
                            pointer_pick=pointer_pick["winner"], keyboard_pick=key_pick["winner"],
                            pointer_active=pointer_pick["peak"] > 0,
                            floor=sum(w["state"][j][2] == -10 for j in mi), core=len(spikes)))

    def summarize(start, end):
        sample = windows[start:end]
        ties = [x for x in sample if x["gap"] is not None]
        first = [x["latency"] for x in sample if x["latency"] is not None]
        secs = (end-start)*width/1e6
        flows = {k: dict(count=sum(x["flows"][k][0] for x in sample),
                         positive=sum(x["flows"][k][1] for x in sample))
                 for k in sample[0]["flows"]}
        hist = Counter(v for r in rows[start:end] for v in r["motor"])
        return dict(start=start, end_exclusive=end, seconds=secs,
                    core_hz=sum(x["core"] for x in sample)/core/secs,
                    motor_hz=sum(k*v for k,v in hist.items())/len(keys)/secs,
                    pulses_per_channel=hist, at_floor=sum(x["floor"] for x in sample),
                    floor_denominator=len(sample)*len(keys), winners=Counter(x["winner"] for x in sample),
                    ties=len(ties), ties_at_5=sum(x["peak"] == 5 for x in ties),
                    tied_winners=Counter(x["winner"] for x in ties),
                    gap_us_median=median(x["gap"] for x in ties) if ties else None,
                    latency_us_median=median(first) if first else None,
                    winner_before_2ms=sum(x["winner"] != "-" and x["latency"] < 2000 for x in sample),
                    tie_winner_before_2ms=sum(x["gap"] > 0 and x["latency"] < 2000 for x in ties),
                    late_readout_changed=sum(x["winner"] != x["late"] for x in sample),
                    late_winners=Counter(x["late"] for x in sample),
                    unique_count=Counter(x["winner"] for x in sample if x["leaders"] == 1),
                    desktop_pointer_candidates=Counter(x["pointer_pick"] for x in sample),
                    desktop_keyboard_candidates=Counter(x["keyboard_pick"] for x in sample),
                    desktop_pointer_active=sum(x["pointer_active"] for x in sample),
                    mean_leaders=mean(x["leaders"] for x in sample), flows=flows)

    # Sampling stride may change after structural development. Match edge IDs,
    # endpoints and keys across all recorded post-development 20-window snapshots.
    common = set.intersection(*(set(v) for n,v in sampled.items() if n))
    pools = {}
    for key in keys:
        subset = sorted(k for k in common if k[2] == key)
        if subset:
            pools[key] = dict(n=len(subset), source_ids=[k[1] for k in subset],
                              mean_hz=mean(source_spikes[k[1]] for k in subset)*1e6/width/len(rows),
                              means={n:mean(v[k] for k in subset) for n,v in sampled.items() if n})
    require(len(structure) == len(rows)//20+1, "structure snapshots")
    return dict(journal=checksum, metadata_completed=bool(meta.get("completed")),
                journal_hash_in_metadata="journal_sha256" in meta, header_windows_sha256=digest.hexdigest(),
                keys=len(keys), ordinary=len(ordinary), config=meta["config"], structure=structure,
                sampled_pools=pools, first_all_floor=next((i+1 for i,w in enumerate(windows)
                                                           if w["floor"] == len(keys)), None),
                all=summarize(0,len(rows)), blocks=[summarize(i,min(i+60,len(rows)))
                                                    for i in range(0,len(rows),60)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    print(json.dumps({str(p): audit(p) for p in parser.parse_args().folders}, indent=2))
