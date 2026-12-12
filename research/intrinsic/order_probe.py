"""H155 and H156. Compare ordered pairs to position and unordered frequency controls."""
import argparse
from functools import lru_cache
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import context_origin, context_replay, dendrite, layout_study, ordered_fields
from . import pattern_counts, pattern_probe, tail_motor
from .long_audit import checked_lines
from .terminal_audit import read, pixels, ATTENUATE


def features(rgb):
    grid,gray = dendrite.receptors(rgb)
    hist = ordered_fields.counts(gray)
    require(hist.sum()==15776640,"pair coverage")
    return dict(brightness=grid,ordered=ordered_fields.encode(hist),
                root=pattern_probe.encode(pattern_counts.counts(gray),"root"))


def contrasts(frames,indices):
    result = []
    for a,b in indices:
        rgb = [frames[j] for j in (a,b)]
        gray = [x.sum(2,dtype=np.int16) for x in rgb]
        x,y = [features(u) for u in rgb]
        for k,f in (("ordered_raw",ordered_fields.counts),("single_raw",pattern_counts.counts)):
            x[k],y[k] = map(f,gray)
        delta = (rgb[0]!=rgb[1]).any(axis=2)
        result.append(dict(a=a,b=b,pixels=int(delta.sum()),outside=int(delta.sum()-delta[80:135].sum()),
                           changes={key:int(np.count_nonzero(x[key]!=y[key])) for key in x}))
    return result


def setup(folder):
    meta = read(folder/"meta.json")
    require(meta["protocol"]=="H156" and [v["index"] for v in meta["entries"]]==list(range(20,30)),
            "task settings")
    frames = {e["index"]:np.frombuffer(pixels(folder,e["image"]).translate(ATTENUATE),np.uint8)
              .reshape(800,1280,3) for e in meta["entries"]}
    return contrasts(frames,[(i,i+1) for i in range(20,30,2)]+[(20,22),(21,23)])


@lru_cache(maxsize=96)
def sample(folder,image,sensor):
    return features(dendrite.sensor(folder,dict(image=image,sensor=sensor)))


def view(folder,r):
    return sample(folder,r["image"],r["sensor"])


def readers(root,integrated):
    if integrated:
        from . import order_replay
        meta,rows = archive(root,"train")
        memory = order_replay.memory
    else:
        meta,rows = context_origin.archive(root,"train")
        memory = context_replay.memory
    history = {}
    for entry in meta["runs"]:
        require(journal.fingerprint(root/entry["save"])==entry["after"], "learned checkpoint")
        actual = memory(root/entry["save"])
        batch = rows[entry["first"]:entry["first"]+entry["count"]]
        z = np.array([r["net"]["dendritic"]["excitation"] for r in batch],dtype=np.int64)
        require(z.shape==(96,29),"lesson size")
        inputs = [view(root/"train",r) for r in batch]
        for mode in (("ordered","brightness","root") if integrated else ("brightness","ordered")):
            reader = pattern_probe.Reader(np.stack([v[mode] for v in inputs]),z)
            if mode==("ordered" if integrated else "brightness"):
                require(actual.n==reader.d.n and all(np.array_equal(getattr(reader.d,k),getattr(actual,k))
                        for k in ("sx","sz","sxz")), "original counters")
            history[entry["arm"],mode] = reader
    require(len(history)==(9 if integrated else 12), "lesson count")
    return history


def archive(root,phase):
    folder = root/phase
    meta,record = (read(folder/f) for f in ("meta.json","audit.json"))
    require(meta.get("completed") and meta["study"]==journal.fingerprint(root/"study.json")
            and record["replayed"] and record["manifest_sha256"]==journal.fingerprint(folder/"meta.json")
            and meta["protocol"]==("H152" if root.name=="H152" else "H156"), "source archive")
    return meta,checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])


def score(trials):
    scores = []
    for j in range(0,len(trials),4):
        pairs = list(zip(trials[j:j+4:2],trials[j+1:j+4:2],strict=True))
        require(len(pairs)==2 and all(a["cue"]==b["cue"] and a["task"]+1==b["task"]
                for a,b in pairs),"pair")
        joint = sum(a["keys"][2]==a["cue"] and b["keys"][2] is None for a,b in pairs)
        reverse = sum(b["keys"][2]==b["cue"] and a["keys"][2] is None for a,b in pairs)
        scores.append([joint,reverse])
    return scores


def run(root):
    integrated = root.name=="H156"
    if integrated:
        from . import order_build
        study = order_build.verify(root)
    else:
        study = layout_study.verify(root)
    meta,rows = archive(root,"tests")
    folder = root/"tests"
    lessons = root if integrated else root.parent/"H149"
    teaching = journal.fingerprint(lessons/"train/meta.json")
    require((meta["lessons"] if integrated else study["training"])==teaching,"lesson source")
    require(len(rows)==(360 if integrated else 288),"test size")
    branches = readers(lessons,integrated)
    exe = tail_motor.verified(root.parent/"setup-H144")
    results,reference = [],{}
    for (arm,mode),reader in branches.items():
        trials = []
        first = None
        original = mode=="ordered" if integrated else (arm,mode)==("matched-ABBA","brightness")
        for entry in meta["runs"]:
            if integrated and entry["arm"]!=arm:
                continue
            if first is None:
                first = entry
                initial = tail_motor.header(root/entry["old"],entry["before"])
            require(entry["before"]==first["before"] and entry["count"]==6,"test start")
            i = entry["first"]
            batch = rows[i:i+3]
            require(all(not r["executed"] for r in batch) and not any(r["sent"] for r in batch[:2]),
                    "nonempty feedback")
            values = [reader.current(view(folder,r)[mode]) for r in batch]
            keys,_ = pattern_probe.predictions(batch,values,initial,exe,original,reference)
            r = batch[0]
            trials.append(dict(layout=r["arm"],trial=r["trial"],task=r["task"],cue=r["cue"][0],
                               keys=keys,values=values))
        require(len(trials)==(20 if integrated else 48), "coverage")
        if integrated:
            require([t["task"]for t in trials]==[i+j for i in range(20,30,2) for j in (0,1,0,1)],
                    "text pairs")
            flips = [sum(a["keys"][2]!=b["keys"][2] for a,b in zip(trials[:4],trials[4:8],strict=True))]
        else:
            flips = pattern_probe.summarize(trials)["flips"]
        counts = score(trials)
        print(arm,mode,flips,counts,flush=True)
        results.append(dict(arm=arm,mode=mode,changing=int(reader.use.sum()),trials=trials,
                            flips=flips,scores=counts))
    require(len(reference)==len(rows)//6,"baseline missing")
    if integrated:
        changes = setup(root/"setup")
    else:
        shifts = [(j,j+12) for offset in (0,24) for j in range(offset,offset+12)]
        changes = contrasts({j:dendrite.sensor(folder,rows[6*j]) for j in range(48)},shifts)
    return dict(protocol="H156" if integrated else "H155",source=journal.fingerprint(Path(__file__)),
                motor=tail_motor.receipt(exe.parent),fields=journal.fingerprint(Path(ordered_fields.__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H156.md" if integrated else "H155.md")),
                training=teaching,tests=journal.fingerprint(folder/"meta.json"),changes=changes,results=results)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("--setup",action="store_true")
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve archive")
    journal.store(args.output,setup(args.archive.resolve()/"setup") if args.setup else run(args.archive.resolve()))
