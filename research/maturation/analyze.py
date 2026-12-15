"""Measure direction preferences from independently forked responses."""
import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np
from aesm_paths.analyze import require, table
from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed, indices
from .study import design

N, K, FRAME = 128, 16, 32000
SILENCE = 32
TRIALS = ("AXY", "AYX", "BXY", "BYX", "blank")


def bins(trial):
    first = {}
    for k, t in trial["fired"]:
        require(0 < t <= FRAME, "spike outside trial")
        first.setdefault(k, min(t // 1000, SILENCE-1))
    return first


def preference(probes, old):
    x, y = [bins(p) for p in probes]
    return {i: 1 if x.get(i, SILENCE) < y.get(i, SILENCE) else -1
            for i in old if x.get(i) != y.get(i)}


def anatomy(out):
    start, end = out["start"], out["end"]
    require(start["sites"] == end["sites"][:N] and len(start["sites"]) == N, "moving founder")
    require(len(start["contacts"]) == 8*N, "incorrect start graph")
    original = out["created"] or start
    require(original["sites"] == end["sites"], "changing cohort")
    def pattern(graph):
        return [(k, src, dst, delay, d) for k, src, dst, _, delay, d in graph["contacts"]]
    require(pattern(original) == pattern(end), "changing contacts")
    require(pattern(start) == pattern(end)[:8*N], "original contacts")
    require(set(out["outputs"]) == {e[0] for e in end["contacts"] if e[1] >= N}, "wrong outputs")
    if out["created"]:
        new_edges = original["contacts"][8*N:]
        require(len(new_edges) == K*7 and len(out["outputs"]) == K*3, "new contacts")
        for i in range(N, N+K):
            sources = {e[1] for e in new_edges if e[2] == i}
            targets = {e[2] for e in new_edges if e[1] == i}
            require(len(sources) == 4 and len(targets) == 3 and not sources & targets, "local anatomy")
        require(all(abs(e[3]-0.4) < 1e-6 and e[4] == 1000 for e in new_edges), "new contact weights")
    return lab.digest([end["sites"], pattern(end)])


def session(name, job, out, data):
    series, seed, family, learn, phase, arm = name.split("-")
    old = set(range(N))-set(job["ports"])
    birth = job["birth"]
    require(len(old)==64 and len(out["train"])==44 and bool(out["created"]) == (birth is not None), "schedule")
    row = dict(series=series, seed=int(seed), family=int(family), learning=int(learn), phase=phase, arm=arm,
               inserted=K if birth is not None else 0)
    children = set(range(N,N+row["inserted"]))
    active, tested = set(), set()
    for i, win in enumerate(out["train"]):
        kids = {k for k,_ in win["fired"] if k>=N}
        require(kids <= children, "unregistered child")
        if birth is None or i < birth:
            require(win["threshold"] is None and not kids, "premature birth")
        else:
            expected = job["threshold"] if i-birth<job["duration"] else 1.
            require(abs(win["threshold"]-expected)<1e-6, "maturation clock")
        if 20<=i<28:
            active |= kids
        data["windows"].append(dict(name=name, window=i, threshold=win["threshold"],
            spikes=len(win["fired"]), child_spikes=sum(k>=N for k,_ in win["fired"]),
            arrivals=win["arrivals"], changes=win["changes"]))
    row["changes_a"] = sum(w["changes"] for w in out["train"][:12])
    row["changes_after"] = sum(w["changes"] for w in out["train"][12:])
    require(job["learning"] or not row["changes_after"], "learning in frozen arm")
    row["active_b8"] = len(active)
    row["rest_spikes"] = sum(len(w["fired"]) for w in out["train"][12:20])
    row["silent"] = row["saturated"] = row["changed"] = row["xor"] = row["flying"] = 0
    before, end, cut = (out[k] for k in ("before","intact","cut"))
    for i, (trial, base, full, blocked) in enumerate(zip(TRIALS,before,end,cut,strict=True)):
        a,b = bins(full), bins(blocked)
        changed = sum(a.get(k)!=b.get(k) for k in old)
        xor = len((a.keys() ^ b.keys()) & old)
        recruited = len(a.keys() & old)
        if i<4:
            tested.update(a.keys() & children)
            row["silent"] += recruited==0
            row["saturated"] += recruited>=0.9*len(old)
            row["changed"] += changed
            row["xor"] += xor
            row["flying"] += blocked["flying"]
        else:
            row["blank_active"] = recruited
            row["blank_changed"] = changed
        data["trials"].append(dict(name=name, trial=trial, recruited=recruited,
            changed=changed, xor=xor, flying=blocked["flying"],
            before=lab.encode(base["fired"]).decode(), intact=lab.encode(full["fired"]).decode(),
            cut=lab.encode(blocked["fired"]).decode()))
    require(row["inserted"] or end==cut, "nonzero sham effect")
    row["active_test"] = len(tested)
    row["any_change"] = int(row["changed"]>0)
    for i, label in ((0,"a"), (2,"b")):
        ref, now, muted = [preference(v[i:i+2],old) for v in (before,end,cut)]
        row[label+"_pre"] = len(ref)
        row[label+"_post"] = len(now)
        row[label+"_kept"] = len(ref.items() & now.items())
        row[label+"_new"] = len(now.keys() - ref.keys())
        row[label+"_cut_kept"] = len(ref.items() & muted.items())
        row[label+"_cut_new"] = len(muted.keys() - ref.keys())
        # Descriptive identity check after the main contrasts. Count loss
        # or reversal of this exact preference under the output cut.
        row[label+"_kept_lost"] = len((ref.items() & now.items()) - muted.items())
        row[label+"_new_lost"] = sum(now[k]!=muted.get(k) for k in now.keys() - ref.keys())
    return row


def effects(rows):
    for series in ("one","two"):
        for metric in ("active_b8","changed","a_kept","b_new"):
            def m(arm, learn):
                group = [r for r in rows if r["series"] == series and r["arm"] == arm
                         and r["learning"] == learn and r["phase"] == "new"]
                return crossed(group, lambda r:r[metric])
            primary = m("low8",1) - m("adult",1)
            frozen = m("low8",0) - m("adult",0)
            for tag, delta in (("primary",primary), ("frozen",frozen), ("interaction",primary-frozen),
                               ("low8_learning",m("low8",1)-m("low8",0))):
                a, b = indices(delta.shape,4000,79129)
                boots = delta[a[:,:,None], b[:,None,:]].mean(axis=(1,2))
                low,high = np.quantile(boots,[0.025,0.975])
                yield dict(series=series, metric=metric, contrast=tag, mean=delta.mean(), low=low, high=high)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    args.dest.mkdir()
    manifest = lab.load(args.folder / "manifest.json.gz")
    require(manifest["jobs"] == dict(design()) and lab.load(args.folder / "failures.json")=={}, "design")
    data, groups = defaultdict(list), defaultdict(list)
    maps, prefixes = {}, {}
    for name,job in design():
        r = lab.load(args.folder/(name+".json.gz"))
        out = r["result"]
        require(job==r["job"] and lab.digest(out)==r["output_sha"], "hash mismatch")
        anatomy_hash = anatomy(out)
        key = job["seed"], job["birth"] is not None
        require(maps.setdefault(key,anatomy_hash)==anatomy_hash, "unpaired anatomy")
        prefix = lab.digest([out["start"],out["train"][:12],out["before"]])
        require(prefixes.setdefault((job["seed"],tuple(job["ports"])),prefix)==prefix, "unpaired prefix")
        row = session(name,job,out,data)
        data["runs"].append(dict(**row, anatomy_sha=anatomy_hash, prefix_sha=prefix,
            end_graph_sha=lab.digest(out["end"]), probes_sha=lab.digest([out["intact"],out["cut"]]),
            output_sha=r["output_sha"]))
        data["resources"].append(dict(name=name,**r["cost"]))
        groups[(row["series"],row["learning"],row["phase"],row["arm"])].append(row)
    keys = ("series","learning","phase","arm")
    for group,rows in groups.items():
        require(len(rows)==18, "unbalanced cohort")
        totals = {k:sum(r[k] for r in rows) for k in rows[0] if k not in (*keys,"seed","family")}
        data["summary"].append(dict(**dict(zip(keys,group)),sessions=len(rows),**totals))
    data["effects"] = list(effects(data["runs"]))
    for tag,rows in data.items():
        filename = tag+".csv" + ("" if tag in ("summary","effects") else ".gz")
        table(args.dest/filename,rows)
    lab.save(args.dest/"manifest.json.gz",manifest)


if __name__=="__main__":
    main()
