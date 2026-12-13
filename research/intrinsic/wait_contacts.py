"""H196. Attribute an earlier inhibitory current without treating silence as confirmation."""
import argparse
from hashlib import sha256
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import order_replay, rate_profiles, terminal_audit as k
from .audit import require
from .hundred_audit import exact
from .learning_lag import coefficient
from .local_check import history
from .repeat_lesson import image
from .sequence_origin import archive, raster

# Motor controls were computed before the contact analysis.
REFS = {
    "H183":("setup-H187/wait183.json","bf7e3814c33f0ac0e443d7b6544d085e8dc271a51b8085934b1d3f78d69d76cf"),
    "H186":("setup-H187/wait186.json","13fe7ec64d410d48ed8c953dbd572ac75fe4fa22411fb6671f79cfb29ae2baf3"),
    "H192":("setup-H194/reach.json","1e338bbddc48feb7570c5573a8a3de006a61452759f2e67a7e921e6ccf6ebac6"),
}


def trace(terms,fired):
    """Mark each negative contribution at an excited site with fast decay.

    The sort and interventions are offline diagnostics, not a local learning rule.
    This function has no access to the decision, trial, key, gate or task.
    """
    total = sum(map(int,terms))
    if not fired or total>=0:
        return None
    ids = np.flatnonzero(terms<0).tolist()
    ranked = sorted(ids,key=lambda i:int(terms[i]))
    residual = total
    for j,i in enumerate(ranked,1):
        previous = residual
        residual -= int(terms[i])
        if residual>=0:
            break
    require(previous<0<=residual,"inhibitory margin")
    return dict(current=total,contacts=ids,minimum=j,removed=ranked[:j],before=previous,after=residual,
                weak=total-sum(int(terms[i]) for i in ranked[-j:]),
                single=sum(total>=int(terms[i]) for i in ids),
                support=int(np.count_nonzero(terms>0)),
                terms=sha256(np.asarray(terms,dtype="<i8").tobytes()).hexdigest())


def marks(terms,fired):
    return [dict(port=p,**m) for p in fired if (m:=trace(terms[p],True)) is not None]


def motor(protocol,ref,events,gate):
    """Zeroing the identified terms switches exactly their previously negative rates."""
    if protocol!="H192":
        r = ref["observed"]
        port = ref["port"]
        require(gate==2 and all((m["slot"],m["port"])==(1,port) for m in events)
                and bool(events)==(r[1]["current"]<0) and
                (not events or events[0]["current"]==r[1]["current"]),"H187 onset")
        return r[gate]["key"],ref["onset"]["first"]
    indices = ref["profiles"].copy()
    ranks = ref["ranks"]
    def key():
        return rate_profiles.decide([opts[h] for opts,h in zip(ranks,indices,strict=True)])
    old = key()
    require(old==ref["observed"],"H194 baseline")
    for e in events:
        p = e["port"]
        bit = 1 << (gate-e["slot"])
        require(indices[p] & bit and p in ref["fired"][e["slot"]],"H194 rate")
        indices[p] -= bit
    return old,key()


def identical_onsets(results,rows,runs):
    """Match every marked H192 single to its longer same-history continuation."""
    paired = []
    for short in results:
        if short["gate"]!=2 or not short["events"]:
            continue
        for long in results:
            if (long["gate"]!=4 or long["arm"]!=short["arm"] or
                    long["cue"][:1]!=short["cue"] or long["task"]!=short["task"]):
                continue
            a,b = short["trial"],long["trial"]
            require(runs[a]["before"]==runs[b]["before"],"different origins")
            for j in (0,1):
                x,y = rows[runs[a]["first"]+j],rows[runs[b]["first"]+j]
                require(all(x[k]==y[k] for k in ("image","sensor","executed")) and
                        exact(x["net"],y["net"]),"different neural onset")
            paired.append(dict(short=a,long=b,same=short["events"]==long["events"],
                               short_changed=short["choice"]!=short["changed"],
                               long_changed=long["choice"]!=long["changed"]))
    return paired


def measure(root):
    name = root.name
    path,digest = REFS[name]
    controls = root.parent/path
    require(journal.fingerprint(controls)==digest,"archived motor interventions")
    ref = k.read(controls)
    runs,audit,rows = archive(root,"tests")
    require(ref["recording"]==audit["manifest_sha256"] and
            ref["audit"]==journal.fingerprint(root/"tests/audit.json") and
            ref["ports"]==list(k.PORTS),"recording")
    results,cache = [],{}
    for i,(run,probe) in enumerate(zip(runs,ref["results"],strict=True)):
        file = root/run["old"]
        if file not in cache:
            require(journal.fingerprint(file)==run["before"],"observer")
            _,last,_ = history(file,run["tick"])
            d = order_replay.memory(file)
            require(d.n==288,"frozen history")
            cache[file] = image(last),d,coefficient(d),run["before"]
        x,d,c,seal = cache[file]
        gate = probe.get("gate",2)
        require(run["binary"]=="signed" and seal==run["before"] and probe["trial"]==i and
                gate<run["count"] and run["first"]==run["count"]*i,"frozen readout")
        batch = rows[run["first"]:run["first"]+gate+1]
        events = []
        for j,r in enumerate(batch):
            require(r["trial"]==i and r["slot"]==j and not r["executed"] and
                    (j==gate or not r["sent"]),"first choice")
            # Delayed image, no label, no output metadata in the trace.
            terms = c*np.sign(d.n*x-d.sx)
            require(terms.sum(1).tolist()==r["net"]["dendritic"]["current"],"local reconstruction")
            events.extend(dict(slot=j,**m) for m in marks(terms,r["net"]["local"]["fired"]))
            if j<gate:
                x = image(raster(root/"tests",r))
        original,changed = motor(name,probe,events,gate)
        require(batch[-1]["sent"]==([] if original is None else [original]),"first executed key")
        r = batch[-1]
        results.append(dict(trial=i,arm=run["arm"],task=r["task"],cue=r["cue"],gate=gate,
                            choice=original,changed=changed,events=events))
    event_list = [e for r in results for e in r["events"]]
    flips = [r for r in results if r["choice"] is None and r["changed"] is not None]
    summary = dict(trials=len(results),silent=sum(r["choice"] is None for r in results),
                   marked=sum(bool(r["events"]) for r in results),events=len(event_list),
                   released=len(flips),wait=sum(r["task"]%2 for r in flips),
                   current=sum(e["slot"]==r["gate"] for r in results for e in r["events"]),
                   single=sum(e["single"]>0 for e in event_list))
    print(name,summary,flush=True)
    paired = identical_onsets(results,rows,runs) if name=="H192" else []
    return dict(summary=summary,results=results,paired=paired,control=digest,source=ref["recording"])


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    root,output = args.archive.resolve(),args.output.resolve()
    require(not output.exists() and not args.output.is_symlink() and
            (not output.is_relative_to(root) or output.parent==root/"setup-H196"),"preserve archives")
    output.parent.mkdir(exist_ok=True,parents=True)
    data = dict(protocol="H196",source=journal.fingerprint(Path(__file__)),
                experiments={name:measure(root/name) for name in REFS})
    with output.open("x") as stream:
        stream.write(journal.compact(data))
    print(journal.fingerprint(output))
