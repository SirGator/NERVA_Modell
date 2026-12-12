"""H135. Compare paired decisions at fixed upstream activity, separating actual and shadow outputs."""
import argparse
from collections import Counter
import os
from pathlib import Path
from observatory import journal
from .audit import require
from .binding_score import describe
from .local_audit import TEST, TRAIN
from .terminal_audit import PORTS, read


def analyze(folder, motors):
    phase = folder.name
    test = phase=="tests"
    motor = read(motors/(phase+".json"))
    sensors = read(folder/"sensors.json")
    full, quick = [read(folder/k) for k in ("audit.json","audit-quick.json")]
    manifest = journal.fingerprint(folder/"meta.json")
    require(full == dict(quick,peak=full["peak"],replayed=True) and full["replayed"] and
            full["manifest_sha256"] == motor["meta_sha256"] == sensors["manifest"] == manifest and
            motor["journal_sha256"] == journal.fingerprint(folder/"journal.jsonl"), "receipts")
    arms = TEST if test else TRAIN
    require(set(full["arms"]) == set(arms) and len(motor["archives"]) == len(sensors["runs"]), "runs")
    for run, rec, sec in zip(read(folder/"meta.json")["runs"],motor["archives"],sensors["runs"],strict=True):
        require(run["after"] == rec["after"] == sec["after"] == full["endpoints"][run["save"]]["sha256"]
                and rec["sha256"] == journal.fingerprint(motors/rec["name"]), "endpoint")
    counts = {arm: Counter() for arm in arms}
    seen = {arm: set() for arm in arms}
    samples = []
    for row,t in zip(journal.entries(folder),motor["windows"],strict=True):
        arm, net = row["arm"],row["net"]
        a, b = t["keys"]["coupled"], t["keys"]["muted"]
        z = net["local"]
        c = counts[arm]
        require(t["i"]==row["i"] and t["arm"]==arm and t["fired"]==[PORTS[i]for i in z["fired"]]
                and t["keys"][t["observed"]] == (net["keys"] or [None])[0] and
                t["observed"] == ("coupled" if arm.startswith("coupled") else "muted"), "motor decision")
        for k in ("up","down","formed","removed"):
            c[k] += z[k]
        c["contacts"] = z["contacts"]
        c["relay"] += sum(sum(g["relay"])for g in net["bins"])
        if t["target"]:
            key = t["target"]
            c["known"] += key in seen[arm]
            c["query"] += 1
            c["unique"] += t["fired"] == [key]
            c["outside"] += key not in seen[arm] and key in t["fired"]
            c["gained"] += a == key and b != key
            c["lost"] += b == key and a != key
            samples.append(dict(i=t["i"],arm=arm,known=key in seen[arm],target=key,fired=t["fired"],on=a,off=b))
        if row["role"] == "own":
            c["own"] += 1
            c["own_firing"] += bool(t["fired"])
            c["changed"] += a != b
            if row["executed"]:
                prev, = row["executed"]
                c["opportunities"] += 1
                c["repeat_on"] += a == prev
                c["repeat_off"] += b == prev
                c["matching"] += t["fired"] == [prev]
                c["toward_previous"] += a != b and a == prev
        seen[arm].update(row["executed"])
    trials = {arm:describe(full["arms"][arm]["trials"]) for arm in arms}
    return dict(counts=counts,trials=trials,samples=samples,manifest=manifest)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("motors",type=Path)
    opt=cli.parse_args()
    scores={name:analyze(opt.archive/name,opt.motors) for name in ("train","tests")}
    for d in scores.values():
        for arm,c in d["counts"].items():
            print(arm,dict(c))
    journal.store(opt.archive/"score.json",scores)
