"""H279. Replay H234 optical histories with the three frozen H275 observers."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from . import context_control as replay, tolerance_build as build, sensory_tolerance
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .sequence_origin import archive
from .shift_control import START, routed
from .terminal_audit import PORTS, TICKS, read

SHA = journal.fingerprint
MODES = build.MODES
L = PORTS.index("l")


def identification(parent):
    runs, audit, rows = archive(parent/"H234","tests")
    meta = build.verify(parent/"H275")
    limits = read(parent/"H275/limits.json")
    require((len(runs),audit["trials"],len(rows),audit["windows"])==(16,16,272,272)
            and meta["parent"]["tick"] == START and meta["parent"]["last_action"] == []
            and limits["history"] == SHA(parent/"H220/tests/audit.json"), "recording identity")
    batches = []
    for trial in range(16):
        group, part = divmod(trial,8)
        arm = ("contents","location")[group]
        first,second = 8+group,26+part
        label = audit["arms"][arm]["trials"][part]
        batch = rows[trial*17:trial*17+17]
        require((label["trial"],label["episode"],label["task"]) == (trial,part,second)
                and label["verified_start"] and label["previous"]["primary"], "invalid trial")
        for slot,row in enumerate(batch):
            require((row["arm"],row["trial"],row["episode"],row["slot"],row["task"],
                     row["i"],row["role"],row["executed"],row["sent"]) ==
                    (arm,trial,part,slot,first if slot<9 else second,trial*17+slot,
                     "preview" if not slot else "own",batch[slot-1]["sent"] if slot else [],
                     row["net"]["keys"] if slot else []), "action history")
        batches.append((batch,label))
    return meta, limits["limits"], batches


def decoded(values):
    return [PORTS[i] for i in values]


def transmission(net, previous, mode, limits, slot):
    """Check that the only per-observer difference is the local release rule."""
    tick = START + slot*TICKS
    pred, rec = net["prediction"],net["tolerance"]
    raw = [i for i,n in enumerate(pred["excite"]) if n and pred["familiar"]-n<=8]
    passed, expected = sensory_tolerance.restrict(dict(pred,fired=raw),limits,MODES.index(mode))
    require((net["start"],net["end"]) == (tick*10000+1,(tick+TICKS)*10000)
            and rec == expected and passed == pred["fired"] and pred["changes"] == [0]*4
            and net["displacement"]["regional"]["cut"] == 0, "prediction rule or split")
    route, channels = routed(net,previous)
    return dict(slot=slot, pending=previous, active=pred["active"],familiar=pred["familiar"],
                raw=decoded(raw), d={PORTS[i]:pred["active"]-pred["excite"][i] for i in raw},
                known={PORTS[i]:pred["familiar"]-pred["excite"][i] for i in raw},
                passed=decoded(passed),blocked=decoded(rec["blocked"]), optical=decoded(pred["optical"]),
                local=decoded(net["local"]["fired"]), successor=decoded(net["successor"]["fired"]),
                source=decoded(net["source"]["prediction"]["fired"]),binding=decoded(net["binding"]["fired"]),
                relay=route["relay"], inhibit=route["inhibition"], decoder=net["keys"],
                sent=net["keys"] if slot else [], spikes=route["spikes"], channels=channels)


def outcome(batch, windows, previously_solved):
    """Assign the earlier visual result only when no physical choice differed."""
    require(0 < len(windows) <= len(batch) == 17, "prefix length")
    changed = [j for j,w in enumerate(windows) if w["sent"] != batch[j]["sent"]]
    require(changed == [len(windows)-1] if changed else len(windows)==17, "read past first deviation")
    require(not changed or changed[0] != 0, "preview sent")
    first = changed[0] if changed else None
    return dict(deviation=first, comparable=first is None,
                first_intact=first is None or first>=9,
                second_started=len(windows)>=10,
                previous_hit_retained=first is None and previously_solved,
                copied_l=(windows[9]["sent"]==["l"]) if len(windows)>9 else None,
                observed_l=("l" in windows[10]["optical"]) if len(windows)>10 else None)


def normal(net, motor=False):
    """Remove only profile readouts, and at the first new drive its direct consequences."""
    out = {k:v for k,v in net.items() if k != "tolerance"}
    out["prediction"] = {k:v for k,v in net["prediction"].items() if k!="fired" and not (k=="relay" and motor)}
    if motor:
        del out["motor"],out["keys"]
        out["bins"] = [{k:v for k,v in b.items() if k not in ("motor","relay")} for b in net["bins"]]
    return out


def compare(left,right):
    limit = min(len(left),len(right))
    first = dict.fromkeys(("passed","relay","motor","decoder","sent"))
    first_tick = None
    for j in range(limit):
        a,b = left[j],right[j]
        changes = {key:a[key]!=b[key] for key in ("passed","relay","decoder","sent")}
        ticks = sorted({t for k in PORTS for t in
                        set(a["channels"][k]["spikes"]) ^ set(b["channels"][k]["spikes"])})
        changes["motor"] = bool(ticks)
        if changes["sent"]:
            require(j+1 == limit, "comparison passed a different choice")
        if first["relay"] is None:
            require(not changes["relay"] or changes["passed"], "unexpected drive")
            require(not ticks or (changes["relay"] and ticks[0]>=1), "premature motor change")
        if ticks and first_tick is None:
            first_tick = ticks[0]
        for k in first:
            if changes[k] and first[k] is None:
                first[k] = j
    return dict(common=limit, first=first, motor_tick=first_tick)


def simulate(root,observer,meta,folder,batch,tmp):
    model = (root/observer,meta,root/"course.nvm")
    return replay.execute(observer,model,batch,tmp,folder,False,0)


def finish(batch,label,bundle,limits,out):
    paths,raw,ends = {},{},{}
    number = label["trial"]
    for mode,(nets,end,peak) in bundle.items():
        raw[mode],ends[mode] = nets,end
        events = [transmission(net,r["executed"],mode,limits,j)
                  for j,(r,net) in enumerate(zip(batch,nets))]
        for r,w in zip(batch,events):
            w["i"] = r["i"]
            w["sensor"] = r["sensor"]
            w["archived"] = r["sent"]
        paths[mode] = dict(**outcome(batch,events,label["both"]),end=end,peak=peak,events=events)
    comparisons = {}
    for a,b in combinations(MODES,2):
        result = compare(paths[a]["events"],paths[b]["events"])
        first = result["first"]["relay"]
        for j in range(first+1 if first is not None else result["common"]):
            require(exact(normal(raw[a][j],j==first),normal(raw[b][j],j==first)),
                    f"unexplained change in trial {number}, slot {j}")
        if first is None:
            require(ends[a] == ends[b], "different states without a changed drive")
        result["same_end"] = ends[a]==ends[b]
        comparisons[a+"_"+b] = result
    record = out/f"{number:02d}.json.gz"
    journal.store(record,dict(paths=paths,comparisons=comparisons,raw=raw))
    summary = {k:dict(**{a:y for a,y in path.items() if a!="events"},
                      count=len(path["events"]),sent=[e["sent"] for e in path["events"]],
                      blocked=[(e["slot"],e["blocked"]) for e in path["events"] if e["blocked"]])
               for k,path in paths.items()}
    return dict(trial=number, task=label["task"], first=batch[0]["task"],original=label["both"],
                actions=[e["sent"] for e in batch],comparisons=comparisons,paths=summary,
                evidence=SHA(record))


def measure(parent, out):
    meta,limits,batches = identification(parent)
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    results = []
    order = [4,12] + [n for n in range(16) if n not in (4,12)]
    with ThreadPoolExecutor(max_workers=6) as pool:
        for i in range(0,len(order),2):
            with TemporaryDirectory(dir=out) as tmp:
                jobs = {}
                for n in order[i:i+2]:
                    directory = Path(tmp)/str(n)
                    directory.mkdir()
                    jobs[n] = {m:pool.submit(simulate,parent/"H275",m,meta,parent/"H234/tests",
                                            batches[n][0],directory) for m in MODES}
                for n,bundle in jobs.items():
                    summary = finish(*batches[n],{m:f.result() for m,f in bundle.items()},limits,out)
                    results.append(summary)
                    print(n,[path["deviation"] for path in summary["paths"].values()],flush=True)
    results.sort(key=lambda t:t["trial"])
    totals = {}
    for mode in MODES:
        paths = [t["paths"][mode] for t in results]
        totals[mode] = dict(windows=sum(p["count"] for p in paths),
                             same=sum(p["comparable"] for p in paths),
                             first=sum(p["first_intact"] for p in paths),
                             hits=sum(p["previous_hit_retained"] for p in paths),
                             maximum=max(p["peak"] for p in paths))
    source = Path(__file__)
    return dict(protocol="H279", code=SHA(source), plan=SHA(source.with_name("H279.md")),
                study=SHA(parent/"H275/study.json"),artifacts=meta["artifacts"],
                history=SHA(parent/"H234/tests/audit.json"), journal=SHA(parent/"H234/tests/journal.jsonl"),
                limits=limits,trials=results, totals=totals)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    memory_limit(100_000_000)
    summary = measure(args.archive,args.output)
    journal.store(args.output/"results.json",summary)
    print(summary["totals"])
