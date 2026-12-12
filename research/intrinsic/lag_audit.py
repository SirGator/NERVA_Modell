"""H159. Check all physical events, images, measurements, endpoints and the H158 forecast."""
import argparse
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import lag_study as lab, lag_replay, order_audit, order_video, terminal_audit as k
from .long_audit import checked_lines
from .trace_audit import score_trial


def compare(src,forecast,rows):
    meta = k.read(src/"tests/meta.json")
    require(journal.fingerprint(src/"tests/meta.json")==forecast["tests"] and
            meta["lessons"]==forecast["training"],"forecast source")
    old = checked_lines(src/"tests/journal.jsonl",meta["hashes"]["journal.jsonl"])
    groups = [g for g in forecast["results"] if g["mode"]=="delay"]
    require(forecast["protocol"]=="H158" and [g["arm"] for g in groups]==list(lab.lab.ARMS)
            and all(len(g["trials"])==20 for g in groups),"forecast branches")
    projected = [(g["arm"],t) for g in groups for t in g["trials"]]
    require(len(projected)==60 and len(old)==len(rows),"prediction coverage")
    paired = []
    for i,(arm,expected) in enumerate(projected):
        batch,base = (r[i*6:i*6+6] for r in (rows,old))
        require(all(all(r[k]==s[k] for k in ("image","sensor","task","cue","executed","external"))
                    and r["net"]["local"]==s["net"]["local"]
                    and r["net"]["visual_trace"]==s["net"]["visual_trace"]
                    and all(t["motor_arrivals"]==u["motor_arrivals"]
                            for t,u in zip(r["net"]["bins"],s["net"]["bins"],strict=True))
                    for r,s in zip(batch[:3],base[:3],strict=True)),"prefix differs from H156")
        actual,original = score_trial(batch),score_trial(base)
        require(arm==actual["arm"]==original["arm"] and
                (expected["trial"],expected["cue"],expected["task"])==(i,actual["cue"],actual["task"]),
                "forecast trial")
        p = k.PORTS.index(actual["cue"])
        keys = [next(iter(r["net"]["keys"]),None) for r in batch[:3]]
        signals = [r["net"]["dendritic"]["current"][p] for r in batch[:3]]
        paired.append(dict(trial=i,arm=actual["arm"],first=keys[2]==expected["keys"][2],
                           all_keys=keys==expected["keys"],current=signals==expected["cue_current"],
                           changed=actual["slots"]!=original["slots"],original=original["slots"],
                           output=actual["slots"]))
    return paired


def audit(root,setup):
    folder,src = root/"tests",root.parent/"H156"
    study = lab.verify(root)
    meta = k.read(folder/"meta.json")
    training = k.read(src/"train/audit.json")
    forecast = root.parent/"setup-H158/summary.json"
    iso,bands,_,_ = order_video.setup(src)
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"])==("H159","tests",iso)
            and meta["lessons"]==training["manifest_sha256"]==study["training"]
            and meta["forecast"]==journal.fingerprint(forecast)
            and meta["study"]==journal.fingerprint(root/"study.json")
            and meta["setup"]==journal.fingerprint(src/"setup/meta.json")
            and sorted(meta["devices"])==k.DEVICES,"provenance")
    require(meta["sources"]=={p:journal.fingerprint(Path(__file__).parent/p) for p in lab.SOURCES}
            and meta["hashes"]=={p:journal.fingerprint(folder/p) for p in
                    ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")},"sources")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    events = k.Events(folder,meta["clock"])
    last,peak,first = meta["clock"],0,0
    endpoints = {}
    for run,c in zip(meta["runs"],lab.lab.schedule("tests"),strict=True):
        batch = rows[first:first+run["count"]]
        parent = training["endpoints"][run["old"]]
        require(run["first"]==first, "range")
        last,peak,end = order_audit.verify_run(folder,run,batch,c,study,parent,events,last,peak)
        first += len(batch)
        endpoints[run["save"]] = end
    events.finish()
    require(first==len(rows)==360 and len(endpoints)==60
            and set(endpoints)=={str(p.relative_to(root)) for p in (folder/"states").iterdir()},"extent")
    screens = k.images(folder,rows,bands)
    require(screens["matching_task_band"]==len(rows),"task visibility")
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    pairs = order_audit.scores(folder,rows)
    arms = {a:k.totals([r for r in rows if r["arm"]==a]) for a in lab.lab.ARMS}
    checks = {m:lag_replay.receipts(setup/"tests"/m,meta["runs"],rows,m) for m in ("replay","independent")}
    comparison = compare(src,k.read(forecast),rows)
    out = dict(protocol="H159",role="tests",manifest_sha256=journal.fingerprint(folder/"meta.json"),
               arms=arms,peak_acquisition=peak,camera=camera,screens=screens,windows=len(rows),
               endpoints=endpoints,trials=60,pairs=pairs,replayed=True,independent=checks["independent"],
               peak=max(r["peak"] for r in checks["replay"]),comparison=comparison)
    journal.store(folder/"audit.json",out)
    print(camera,peak)
    print({k:sum(r[k] for r in comparison) for k in ("first","all_keys","current","changed")})
    for a in lab.lab.ARMS:
        print(a,arms[a]["taps"],[(p["first"],p["cue"],p["a"]["slots"],p["b"]["slots"])
                                for p in pairs if p["arm"]==a])
    print("passed",flush=True)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("receipts",type=Path)
    args = cli.parse_args()
    audit(args.archive.resolve(),args.receipts.resolve())
