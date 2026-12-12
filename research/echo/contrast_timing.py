"""E11 post hoc. Estimate the unaided responses after each exposure using only the archived graphs."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import struct

from observatory import journal
from . import contrast_audit as audit, contrast_compare, marker_compare, mixed_score
from . import revision_onset, stop_birth, stop_witness
from .audit import require
from .transfer_audit import FROZEN, WINDOW

ARMS = ("A","D","U")


def predict(state,patterns,table,residual):
    return {cue:revision_onset.readout(state,early,j,table,residual)
            for j,(cue,early) in enumerate(patterns.items())}


def verify(rows,patterns,forecast,test,start):
    require([r["cue"] for r in rows]==list(patterns),"different test positions")
    for j,r in enumerate(rows):
        cue,net = r["cue"],r["net"]
        require(net["start"]==start+j*WINDOW and net["end"]==start+(j+1)*WINDOW-1
                and all(net[k]==0 for k in FROZEN) and stop_witness.impulses(r,300)==patterns[cue],
                "not the same isolated probe")
        item = forecast[cue]
        require(r["sent"]==item["sent"]==test["replies"][cue] and item["drive"]==net["drive"] and
                struct.pack("!ff",*item["drive"])==struct.pack("!ff",*net["drive"]),
                "predicted and recorded responses differ")


def count(item):
    result = contrast_compare.assess({cue:r["sent"] for cue,r in item.items()})
    return contrast_compare.counts(result)


def passage(sequence):
    """Report the first drop and the first all-a response without treating either as permanent."""
    require(len(sequence)==57,"incomplete sequence")
    total = sequence[0]["fresh"]
    return dict(first_drop=next((i for i,t in enumerate(sequence) if t["fresh"]<total),None),
                first_all_a=next((i for i,t in enumerate(sequence) if t["fresh_a"]==28),None),
                last_other=max((i for i,t in enumerate(sequence) if t["fresh_a"]<28),default=None))


def measure(task):
    lab,name,pair = task
    p = lab/"11/scale"/name/stop_birth.label(*pair)
    result = p/"results.json"
    stats = json.loads(result.read_text())
    seed = int(name[:4])
    table = "ad" if seed==7811 else "da"
    initial,carry,sha,source,_ = audit.history(lab,name,pair)
    require((stats["seed"],stats["hidden"],stats["wiring"])==(seed,*pair) and
            (sha,source)==(stats["initial"],stats["source"]),"unexpected parent")
    before = marker_compare.load(p/"B.json.gz",stats["trace"])
    patterns = {r["cue"]:stop_witness.impulses(r,300) for r in before}
    require(list(patterns)==audit.probes(seed),"different unassisted test order")
    baseline = predict(initial,patterns,table,carry)
    verify(before,patterns,baseline,stats["baseline"],initial.end+1)
    arms = {}
    for key in ARMS:
        b = stats["branches"][key]
        data = marker_compare.load(p/(key+".json.gz"),b["trace"])
        rows = data["history"]
        require(audit.examples(key,rows)==b["mask"] and journal.fingerprint(p/(key+".nvm"))==b["state"],
                "different examples or checkpoint")
        state = marker_compare.copy_state(initial)
        sequence = [count(baseline)]
        current = carry
        for row in rows:
            current = revision_onset.advance(state,row,table,"lesson",current)
            forecast = predict(state,patterns,table,current)
            sequence.append(count(forecast))
        verify(data["blind"],patterns,forecast,b["tests"]["0"],state.end+1)
        arms[key] = dict(series=sequence,passage=passage(sequence),
                         first_example=next((j for j,r in enumerate(rows,1) if r["example"]),None))
    return dict(seed=seed,hidden=pair[0],wiring=pair[1],source=journal.fingerprint(result),arms=arms)


def summarize(cases,arm):
    items = [c["arms"][arm] for c in cases]
    return dict(steps=[contrast_compare.total(b["series"][i] for b in items) for i in range(57)],
                first_example=Counter(str(b["first_example"]) for b in items),
                passages={k:Counter(str(b["passage"][k]) for b in items) for k in items[0]["passage"]})


def report(lab):
    jobs = [(lab,n,p) for n in mixed_score.NAMES for p in reversed(stop_birth.PAIRS)]
    with ProcessPoolExecutor(max_workers=3) as pool:
        cases = list(pool.map(measure,jobs))
    return dict(post_hoc=True,anchors=[0,56],verified_motor_values=2*72*(1+len(ARMS))*len(cases),
                estimated_choices=55*72*len(ARMS)*len(cases),
                overall={k:summarize(cases,k) for k in ARMS},cases=cases)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    args = parser.parse_args()
    print(journal.compact(report(args.lab.resolve())))
