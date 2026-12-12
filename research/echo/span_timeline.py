"""Generate a private, offline index to the recorded E14 exercises and their frozen probes."""
import argparse
from bisect import bisect_left
import json
import os
from pathlib import Path

from observatory import journal
from . import marker_compare, mixed_audit, mixed_score, span_audit as audit, span_onset
from .audit import require
from .transfer_audit import archive


def frame_index(frames,times,row):
    i = row["i"]
    key = bisect_left(times,row["seen"])
    require(key<len(frames) and frames[key]["seen"]==i and frames[key]["decided"]<i
            and frames[key]["captured"]<row["decided"],"no film exposure before choice")
    return key


def guest(root,name,onset):
    source = root/name
    film = source/"cinema"
    meta,rows = archive(source,journal.fingerprint(root/"echo-span"))
    audit.schedule(meta,rows)
    seed = meta["seed"]
    report = json.loads((root/f"audit-{seed}.json").read_text())
    proof = json.loads((film/"Provenance.json").read_text())
    frames = json.loads((film/"Frames.json").read_text())
    times = [r["captured"] for r in frames]
    require(report["journal"]==meta["hashes"]["journal.jsonl"] and proof["journal"]==meta["hashes"]
            and proof["checkpoints"]==meta["checkpoints"] and times==sorted(set(times))
            and int(proof["files"]["Full"]["nb_read_frames"])==len(times)==report["camera"]["frames"]
            and proof["files"]["Full"]["avg_frame_rate"]=="10/1","different timeline or recording")
    for item in ("Full.mp4","Frames.json"):
        require(journal.fingerprint(film/item)==proof["sha256"][item],"changed film or timestamps")
    inputs = root/"scale"/name/"n65536-s101"/"results.json"
    digest = journal.fingerprint(inputs)
    arms = {}
    view = span_onset.exercises(seed)
    for arm in span_onset.ARMS:
        case, = [c for c in onset["cases"] if (c["seed"],c["arm"])==(seed,arm)]
        history = [r for r in rows if r["arm"]==arm and r["phase"]=="lesson"]
        steps = case["steps"]
        replies = case["replies"]
        require(case["source"]==digest and case["probes"][-1]["state"]==meta["checkpoints"][arm]
                and case["replies"][0]=={c:report["tests"]["B"][c] for c in view}
                and steps==span_onset.path_metrics(replies,history)["steps"],"unmatched trajectory")
        items = []
        for j,(r,step,probe) in enumerate(zip(history,steps,case["probes"],strict=True),1):
            trace = marker_compare.load(root/"onset"/name/arm/f"{j:02}.json.gz",probe["trace"])
            require(probe["step"]==j and span_onset.score(trace,view)==replies[j],"different blind responses")
            items.append(dict(**step,i=r["i"],frame=frame_index(frames,times,r),
                              ms=round((r["decided"]-r["seen"])/1000,1),
                              spikes=len(r["net"]["spikes"]),formed=r["net"]["formed"]))
        arms[arm] = dict(items=items,replies=replies,end=bisect_left(times,history[-1]["sampled"]))
    return dict(name=name,arms=arms)


def render(root):
    onset = json.loads((root/"onset/results.json").read_text())
    data = dict(guests=[guest(root,name,onset) for name in mixed_score.NAMES],
                cues=audit.TRAIN,answers={c:mixed_audit.expected(c) for c in audit.TRAIN})
    template = Path(__file__).with_suffix(".html").read_text()
    require(template.count("@@DATA@@")==1,"missing timeline data field")
    return template.replace("@@DATA@@",journal.compact(data).replace("<","\\u003c"))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    result = render(args.root)
    with (args.root/"verlauf.html").open("x") as stream:
        stream.write(result)
