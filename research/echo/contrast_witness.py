"""E11. Explain the recorded A decisions on the four pair tasks.

No executable or speculative continuation. Each presynaptic current uses the
weight at emission, before the next pending update. The two waves are labels
for arrival times within one actual decision, not isolated interventions.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
from statistics import fmean

from observatory import journal
from . import contrast_audit as audit
from . import field_audit as field
from . import lesson_audit as lesson
from . import marker_audit, marker_compare, mixed_score, stop_birth
from .audit import require
from .command_audit import f32
from .delay_voltage import canonical

PAIRS = audit.TRAIN[1::2]
SAMPLE = 620
# Time of delivery to the motor cells, including the final 10 us of propagation.
ARRIVALS = {310:"cue_sensor", 320:"cue_field", 610:"example_sensor", 620:"example_field"}
GROUPS = {"cue":(310,320), "example":(610,620), "sensor":(310,610), "field":(320,620)}
KEYS = "ad"


def split(row,edges,table):
    """Use only the emitted spikes before readout. No motor copy can arrive that early."""
    net = row["net"]
    require(table in ("ad","da") and row["phase"]=="lesson" and row["cue"] in PAIRS
            and row["example"] in (None,"d"),"unexpected decision")
    lesson.verify_motor(row,table)
    marker,cue,example = net["views"]
    require(not marker and net["active"]==cue and len(set(cue))==len(cue)>0
            and len(set(example))==len(example) and bool(example)==bool(row["example"]),
            "unexpected retinal input")
    current = {at:{k:[] for k in KEYS} for at in ARRIVALS}
    ids = {at:set() for at in ARRIVALS}
    seen = set()
    for t,source in net["spikes"]:
        at = t-net["start"]+10
        if at>SAMPLE:
            continue
        direct = 0<=source<field.COPY
        require(at in ARRIVALS and (direct if at in (310,610) else field.EXTRA<=source<net["neurons"])
                and source not in seen and (at<610 or example),"invalid or repeated early spike")
        ids[at].add(source)
        seen.add(source)
        for port,k in enumerate(table):
            weight = edges.get((source,port))
            if weight is not None:
                current[at][k].append(weight)
    # Both pre-choice views share the 1 ms refractory period. An already fired
    # channel can still be active on the image without emitting a second spike.
    require(ids[310]==set(cue) and ids[610]==set(example)-set(cue),"retinal refractory mismatch")
    actual = dict(zip(table,net["drive"],strict=True))
    channels,totals = {},{}
    for at,path in ARRIVALS.items():
        decay = math.exp((at-SAMPLE)/300)
        weights = current[at]
        channels[path] = dict(spikes=len(ids[at]),connected={k:len(weights[k]) for k in KEYS},
                              at=at,**{k:math.fsum(weights[k])*decay for k in KEYS})
    for wave,times in GROUPS.items():
        totals[wave] = {k:math.fsum(channels[ARRIVALS[t]][k] for t in times) for k in KEYS}
    # Recompute the native binary32 operation order and compare exactly before
    # evaluating the separate binary64 attribution with its rounding residual.
    residual = {}
    for k in KEYS:
        voltage,last = 0.,0
        for at,weights in current.items():
            if weights[k]:  # connected zeros integrate too
                voltage = f32(f32(voltage*f32(math.exp(f32((last-at)/300))))+canonical(weights[k]))
                last = at
        voltage = f32(voltage*f32(math.exp(f32((last-SAMPLE)/300))))
        require(voltage==actual[k],f"binary motor value at {row['i']} for {k}")
        residual[k] = voltage-math.fsum(path[k] for path in channels.values())
        require(abs(residual[k])<=1.e-6*max(1.,voltage),"unexpected attribution error")
    contrasts = {label:v["d"]-v["a"] for label,v in (channels|totals).items()}
    return dict(j=row["i"],slot=row["i"]%7+1,start=net["start"],cue=row["cue"],
                example=row["example"],sent=row["sent"],drive=actual,margin=actual["d"]-actual["a"],
                overlap=len(set(cue)&set(example)),paths=channels,totals=totals,contrast=contrasts,
                residual=residual)


def guest(lab,name):
    """Match the same immutable prefix as the published trace metadata, through D training."""
    folder = lab/"11"/name
    with (folder/"journal.jsonl").open("rb") as stream:
        lines = [stream.readline() for _ in range(256)]
    require(all(line.endswith(b"\n") for line in lines),"short guest prefix")
    rows = [json.loads(line) for line in lines]
    views,effects = {},{None:[]}
    for i,r in enumerate(rows):
        require(r["i"]==i,"guest order")
        n = r["net"]
        key = r["cue"],r["example"]
        require(views.setdefault(key,n["views"])==n["views"] and
                effects.setdefault(r["sent"],n["consequence"])==n["consequence"],
                "inconsistent selections in the actual guest")
    for arm,lo in (("A",72),("D",200)):
        part = rows[lo:lo+56]
        require(all(r["arm"]==arm and r["phase"]=="lesson" for r in part),"wrong guest lesson")
        audit.examples(arm,part)
    return dict(prefix=hashlib.sha256(b"".join(lines)).hexdigest(),
                stable=journal.fingerprint(folder/"stable.jsonl"),
                state=journal.fingerprint(folder/"A.nvm"),rows=rows[72:128],
                views=views,effects=effects)


def measure(lab,name,pair,record):
    state,carry,initial,source,_ = audit.history(lab,name,pair)
    folder = lab/"11/scale"/name/stop_birth.label(*pair)
    path = folder/"results.json"
    stats = json.loads(path.read_text())
    seed = int(name[:4])
    table = "ad" if seed==7811 else "da"
    branch = stats["branches"]["A"]
    physical = pair==audit.GUEST
    require((stats["seed"],stats["hidden"],stats["wiring"])==(seed,*pair)
            and stats["binary"]==journal.fingerprint(lab/"09/echo-stop")
            and stats["initial"]==initial and stats["source"]==source
            and stats["prefix"]==record["prefix"] and stats["stable"]==record["stable"]
            and branch["state"]==journal.fingerprint(folder/"A.nvm")
            and (not physical or branch["state"]==record["state"]),"mismatched E11 trace or checkpoint")
    rows = marker_compare.load(folder/"A.json.gz",branch["trace"])["history"]
    mask = audit.examples("A",rows)
    require(mask==branch["mask"] and branch["examples"]==sum(mask)*5,"different adaptive lesson")
    outgoing = field.projection(*pair)
    pairs = {cue:[] for cue in PAIRS}
    for i,r in enumerate(rows):
        if physical:
            live = record["rows"][i]
            require(r=={key:live[key] for key in ("cue","example","sent","net")},
                    "actual guest and recorded A trajectory differ")
        net = r["net"]
        task = r["cue"],r["example"]
        require(net["neurons"]==pair[0]+field.EXTRA and task in record["views"]
                and r["sent"] in record["effects"],"unknown population or image")
        row = dict(r,i=i,phase="lesson",port=net["choice"])
        lesson.verify_motor(row,table)
        marker_audit.check_impulses(row,record["views"][task],record["effects"][r["sent"]],outgoing)
        # Only the very first single task can see current from the last V64 free step.
        if r["cue"] in pairs:
            require(not carry,"residual current at a pair task")
            pairs[r["cue"]].append(split(row,state.edges,table))
        carry = field.motor(row,state.edges,carry)
        state.advance(net)
    require(all(len(group)==7 for group in pairs.values()),"missing pair window")
    return dict(seed=seed,hidden=pair[0],wiring=pair[1],physical=physical,table=table,
                metadata=journal.fingerprint(path),prefix=record["prefix"],initial=initial,
                state=branch["state"],trace=branch["trace"],mask=mask,pairs=pairs)


def span(values):
    return dict(min=min(values),mean=fmean(values),max=max(values))


def signs(values):
    return dict(a=sum(x<0 for x in values),d=sum(x>0 for x in values),
                tie=sum(x==0 for x in values),**span(values))


def tally(rows):
    if not rows:
        return dict(n=0)
    return dict(n=len(rows),sent=Counter(r["sent"] or "quiet" for r in rows),
                drive={k:span([r["drive"][k] for r in rows]) for k in KEYS},
                margin=signs([r["margin"] for r in rows]),
                contrast={k:signs([r["contrast"][k] for r in rows]) for k in rows[0]["contrast"]},
                spikes={k:span([r["paths"][k]["spikes"] for r in rows]) for k in ARRIVALS.values()},
                overlap=span([r["overlap"] for r in rows]),
                d_example_but_a=sum(r["contrast"]["example"]>0 and r["sent"]=="a" for r in rows),
                d_cue_but_a=sum(r["contrast"]["cue"]>0 and r["sent"]=="a" for r in rows))


def summary(groups):
    """Keep earlier successes apart. Never label an unassisted repetition an example."""
    aided = [g for g in groups if g[1]["example"]=="d"]
    require(all(len(g)==7 and [r["example"] for r in g]==
                [None]+(["d"] if g[0]["sent"]!="d" else [None])*5+[None] for g in groups),
            "aid unrelated to first choice")
    result = dict(groups=len(groups),aided=len(aided),
                  first=tally([g[0] for g in groups]),last=tally([g[6] for g in groups]),
                  first_aided_group=tally([g[0] for g in aided]),
                  first_example=tally([g[1] for g in aided]),
                  last_example=tally([g[5] for g in aided]),
                  examples=tally([r for g in aided for r in g[1:6]]),
                  last_aided_group=tally([g[6] for g in aided]),
                  regained=sum(g[6]["sent"]=="d" for g in aided),
                  lost=sum(g[0]["sent"]=="d" and g[6]["sent"]!="d" for g in groups))
    if aided:
        result["unaided_change"] = signs([g[6]["margin"]-g[0]["margin"] for g in aided])
        result["aided_change"] = signs([g[5]["margin"]-g[1]["margin"] for g in aided])
        result["change_by_path"] = {
            label:{path:signs([g[j]["contrast"][path]-g[i]["contrast"][path] for g in aided])
                   for path in aided[0][0]["contrast"]}
            for label,i,j in (("unaided",0,6),("aided",1,5))}
    return result


def report(cases):
    groups = [g for case in cases for g in case["pairs"].values()]
    errors = [abs(e) for g in groups for r in g for e in r["residual"].values()]
    return dict(arm="A",units="microseconds from window start",sample=SAMPLE,
                contrast="d minus a in physical key order",pair_motor_values=len(errors),
                all_motor_values=2*56*len(cases),exact_binary32=True,max_grouping_error=max(errors),
                by_cue={cue:summary([c["pairs"][cue] for c in cases]) for cue in PAIRS},
                by_width={str(n):summary([g for c in cases if c["hidden"]==n for g in c["pairs"].values()])
                          for n in sorted({c["hidden"] for c in cases})},
                guests=summary([g for c in cases if c["physical"] for g in c["pairs"].values()]),
                overall=summary(groups),cases=cases)


def run(lab):
    cases = []
    for name in mixed_score.NAMES:
        record = guest(lab,name)
        for pair in stop_birth.PAIRS:
            cases.append(measure(lab,name,pair,record))
    return report(cases)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    args = parser.parse_args()
    print(journal.compact(run(args.lab.resolve())))
