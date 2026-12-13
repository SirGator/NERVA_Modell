"""H278. Memory of confirmed visual predictions on fixed, previously audited histories."""
import argparse
from collections import Counter
from copy import deepcopy
from dataclasses import dataclass
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .anticipate import features
from .anticipation_study import header
from .audit import require
from .effect_range import response
from .hundred_controls import memory_limit
from .local_pattern import patterns
from .sequence_origin import archive, raster
from .terminal_audit import PORTS

STUDIES = (220, 223, 227, 231, 234, 237, 271, 273)
P, L = PORTS.index("p"), PORTS.index("l")
SHA = journal.fingerprint


@dataclass(frozen=True)
class Input:
    # The only data available to the memory. No real-time or trial identifier.
    raw: tuple  # (index of a firing prediction cell, count not excited)
    optical: tuple


class Memory:
    """One bounded pair per cell and an optical delay line, independent of trials."""
    def __init__(self, lag=1):
        require(lag in (0, 1, 2), "lag")
        self.lag = lag
        self.pending = []
        self.best = [[] for _ in PORTS]

    def allowed(self, i, d):
        pair = self.best[i]
        return len(pair) < 2 or d <= pair[1]

    def step(self, signal, policy="raw"):
        require(policy in ("raw", "admitted", "frozen"), "learning policy")
        confirmations = []
        def confirm(earlier):
            for i, d, admitted in earlier:
                if i not in signal.optical:
                    continue
                old = self.best[i]
                keep = policy == "raw" or (policy == "admitted" and admitted)
                if keep:
                    self.best[i] = sorted([*old, d], reverse=True)[:2]
                confirmations.append(dict(cell=i, d=d, admitted=admitted, recorded=keep,
                                          before=old, after=self.best[i]))
        if self.lag and len(self.pending) == self.lag:
            confirm(self.pending.pop(0))
        votes = [(i, d, self.allowed(i, d)) for i, d in signal.raw]
        if self.lag:
            self.pending.append(votes)
        else:
            # Synchronous control: no permission may depend on its own confirmation.
            confirm(votes)
        return votes, confirmations


def trace(memory, stream, policy="raw"):
    """Read observations first, attach external frame indices only for reporting."""
    changes, votes = [], []
    for j, signal in enumerate(stream):
        proposed, matches = memory.step(signal, policy)
        changes.extend(dict(source=j-memory.lag, result=j, **event) for event in matches)
        votes.extend(dict(frame=j, cell=i, d=d, admitted=allowed) for i,d,allowed in proposed)
    return dict(pairs=deepcopy(memory.best), confirmations=changes, votes=votes)


def signature(pred):
    expected = [i for i,n in enumerate(pred["excite"]) if n and pred["familiar"]-n <= 8]
    require(len(pred["excite"]) == len(PORTS) and expected == pred["fired"]
            and max(pred["excite"]) <= pred["familiar"] <= pred["active"], "raw response")
    return tuple((i, pred["active"]-pred["excite"][i]) for i in expected)


def raw_image(memory, gray):
    seen, groups = memory
    codes = {code for _,code in features(gray, "pooled")}
    known = codes & seen
    return dict(active=len(codes), familiar=len(known), excite=[len(known & g) for g in groups])


def read_study(folder, h, first):
    """Validate archived responses. Rebuild all sensory predictions in the initial course."""
    root = folder / f"H{h}"
    runs, audit, rows = archive(root, "tests")
    expected = 216 if h == 220 else 136 if h in (227,231) else 272
    require(len(rows) == audit["windows"] == expected and len(runs) == audit["trials"], "length")
    saved = header(root/"course.nvm")
    for name in ("seen", "coactive"):
        require(first["prediction"][name] == saved["prediction"][name], "changed prediction contacts")
    require(first["reentry"]["on"] == saved["reentry"]["on"], "changed optical contacts")
    on = np.asarray(saved["reentry"]["on"], bool)
    def twice(counts):
        return {int(code) for code,n in counts.items() if n == 2}
    layer = saved["prediction"]
    weights = twice(layer["seen"]), [twice(g) for g in layer["coactive"]]
    all_frames, origins, seams, cache = [], [], [], {}
    previous = None
    begin = end = None
    for j, row in enumerate(rows):
        pred = row["net"]["prediction"]
        require(j == row["i"] and (row["trial"],row["slot"]) == divmod(j, expected//len(runs)),
                "frame order")
        raw = signature(pred)
        optical = tuple(pred["optical"])
        require(list(optical) == response(on, row["net"]["local"]["active"], "dual"),
                "optical response")
        if h == 220 or row["slot"] == 0 or j+1 == len(rows) or rows[j+1]["slot"] == 0:
            end = raster(root/"tests", row)
            if j == 0:
                begin = end
        if h == 220:
            if row["sensor"] not in cache:
                cache[row["sensor"]] = raw_image(weights, end)
            require(all(pred[k] == v for k,v in cache[row["sensor"]].items()), "H220 image prediction")
        if h == 220 or row["slot"] == 0:
            # Consecutive images, no action copies and no trial reset.
            effect = tuple(response(on, patterns(previous, end), "dual"))
            if row["slot"] == 0:
                seams.append(dict(frame=j, archived=optical, continuous=effect))
                optical = effect
            else:
                require(effect == optical, "H220 visual effect")
        previous = end
        all_frames.append(Input(raw, optical))
        origins.append(dict(trial=row["trial"], slot=row["slot"], task=row["task"], arm=row["arm"],
                            sent=row["sent"], sensor=row["sensor"], image=row["image"], raw=raw, optical=optical))
    return dict(signals=all_frames, begin=begin, end=end, seams=seams, frames=origins,
                audit=SHA(root/"tests/audit.json"), journal=SHA(root/"tests/journal.jsonl"),
                course=SHA(root/"course.nvm"))


def join(studies, order, on, archived=False):
    """Boundary transitions from the immediately preceding raster, without a clock reset."""
    stream, origins = [], []
    previous = None
    for h in order:
        records = studies[h]
        start = len(stream)
        stream.extend(records["signals"])
        if archived:
            for seam in records["seams"]:
                i = start+seam["frame"]
                stream[i] = Input(stream[i].raw, seam["archived"])
        elif previous is not None:
            head = stream[start]
            stream[start] = Input(head.raw, tuple(response(on, patterns(previous,records["begin"]), "dual")))
        origins.append(dict(study=h, start=start, optical=stream[start].optical))
        previous = records["end"]
    return stream, origins


def probes(studies):
    """External evaluation set. Requests and delivered actions never reach the memory."""
    samples = []
    def add(h, task, arm, slot, port, wanted):
        candidates = [i for i,r in enumerate(studies[h]["frames"])
                      if r["task"] == task and r["arm"] == arm and r["slot"] == slot]
        require(len(candidates) == (2 if h in (271,273) else 1), "probe cases")
        for i in candidates:
            entry = studies[h]["frames"][i]
            if wanted:
                expected = ["p","w","d","ret"] if port == P else ["l","s","ret"]
                for j, key in enumerate(expected+[""]*(8-len(expected))):
                    require(studies[h]["frames"][i+j]["sent"] == ([key] if key else []), "positive sequence")
            raw = dict(studies[h]["signals"][i].raw)
            require(port in raw, "missing tested raw response")
            samples.append(dict(study=h, task=task, trial=entry["trial"], slot=slot, frame=i,
                                cell=port, d=raw[port], wanted=wanted, sent=entry["sent"],
                                confirmed=port in studies[h]["signals"][i+1].optical))
    for task in (8,9,12,13,14,15,16,17):
        add(220, task, "local", 1, P if task%2 else L, True)
    for h,arm in ((223,"reset"),(231,"keep")):
        for task in (18,19,21):
            add(h, task, arm, 9, P if task%2 else L, True)
    for arm in ("contents","location"):
        for task in (26,27,29,30,32,33):
            add(234, task, arm, 9, P if task%2 else L, True)
    for h in (271,273):
        for task in (49,50):
            add(h, task, "joined", 9, P, False)
    return samples


def verify_calibration(parent, sources, stream, memory, evidence):
    """External comparison after the independent calculation."""
    import json
    path = parent/"H275/limits.json"
    baseline = json.loads(path.read_text())
    require(baseline["protocol"] == "H275" and baseline["history"] == sources[220]["audit"]
            and baseline["start"] == sources[273]["course"], "H275 history")
    counts = Counter(e["cell"] for e in evidence["confirmations"])
    require(memory.best == baseline["state"]["largest"] and
            [counts[i] for i in range(len(PORTS))] == baseline["state"]["seen"], "H275 endpoint")
    repeated = Memory()
    for signal, frame, other in zip(stream, sources[220]["frames"], baseline["trace"], strict=True):
        _,matches = repeated.step(signal)
        require(frame["sensor"] == other["sensor"] and list(signal.optical) == other["optical"]
                and [m["cell"] for m in matches] == other["confirmations"]
                and [list(v[:2]) for v in other["pending"]] == [list(v) for v in signal.raw]
                and [a[1] if len(a)==2 else None for a in repeated.best] == other["limits"][0],
                "H275 transition")
    return SHA(path)


def verification(memory, samples):
    allowed = [memory.allowed(t["cell"], t["d"]) for t in samples]
    return dict(allowed=allowed, useful=sum(v and t["wanted"] for t,v in zip(samples,allowed)),
                false_p=sum(v and not t["wanted"] for t,v in zip(samples,allowed)))


def histories(studies, samples, first, on):
    out = {}
    schedules = {f"H{h}": (h,) for h in STUDIES}
    schedules.update(all=STUDIES[1:], forward=(271,273), reverse=(273,271), repeat=(273,)*8)
    for name, order in schedules.items():
        stream, starts = join(studies, (220,*order), on)
        # No sample at or after the first cut is used in the starting memory.
        stream = stream[216:]
        group = dict(boundaries=starts[1:], conditions={})
        for lag,policy in ((1,"raw"),(0,"raw"),(2,"raw"),(1,"admitted"),(1,"frozen")):
            memory = deepcopy(first)
            if lag != 1:
                # The initial limits are identical. Only the subsequent delay changes.
                previous = studies[220]["signals"][-lag:] if lag else ()
                memory.pending = [[(i,d,memory.allowed(i,d)) for i,d in s.raw] for s in previous]
                memory.lag = lag
            blocks = []
            offset = 0
            for h in order:
                size = len(studies[h]["signals"])
                result = trace(memory, stream[offset:offset+size], policy)
                result.update(verification(memory,samples))
                blocks.append(result)
                offset += size
            require(offset == len(stream), "unread frames")
            group["conditions"][f"{policy}{lag}"] = blocks
        out[name] = group
    return out


def measure(parent):
    first = header(parent/"H220/course.nvm")
    studies = {h:read_study(parent,h,first) for h in STUDIES}
    on = np.asarray(first["reentry"]["on"],bool)
    stream = studies[220]["signals"]
    initial = Memory()
    base = trace(initial,stream)
    baseline = verify_calibration(parent,studies,stream,initial,base)
    samples = probes(studies)
    base.update(verification(initial,samples))
    shifted = {}
    for lag in (0,2):
        test = Memory(lag)
        result = trace(test,stream)
        result.update(verification(test,samples))
        shifted[str(lag)] = result
    paths = histories(studies,samples,initial,on)
    controls = {}
    for key,archived in (("continuous",False),("journal",True)):
        stream, origins = join(studies,STUDIES,on,archived)
        controls[key] = dict(origins=origins, **trace(Memory(),stream))
    # A two-image fragment replayed twice, counting the reset transition as well.
    start = 8*17+9
    pair = studies[273]["signals"][start:start+2]
    frame = studies[273]["frames"][start:start+2]
    a,b = (raster(parent/"H273/tests",f) for f in frame)
    require(P in dict(pair[0].raw) and P in pair[1].optical and
            pair[1].optical == tuple(response(on,patterns(a,b),"dual")), "failure fragment")
    back = tuple(response(on,patterns(b,a),"dual"))
    single = {}
    for policy in ("raw","admitted"):
        state = deepcopy(initial)
        one = trace(state,[Input(pair[0].raw,()),pair[1]],policy)
        two = trace(state,[Input(pair[0].raw,back),pair[1]],policy)
        single[policy] = [one,two]
    return dict(protocol="H278", ports=PORTS, calibration=base, comparison=baseline, shifted=shifted,
                sources={str(h):{k:v for k,v in item.items() if k not in ("signals","begin","end")}
                         for h,item in studies.items()}, samples=samples, histories=paths,
                controls=controls, single=single, reverse_effect=back,
                plan=SHA(Path(__file__).with_name("H278.md")), code=SHA(Path(__file__)))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    memory_limit(100_000_000)
    require(not args.output.exists(), "preserve existing results")
    results = measure(args.archive)
    args.output.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    journal.store(args.output,results)
    for key,path in results["histories"].items():
        block = path["conditions"]["raw1"][-1]
        print(key, block["pairs"][P],block["pairs"][L],block["useful"],block["false_p"])
