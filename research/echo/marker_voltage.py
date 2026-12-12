"""E9c. Attribute a recorded analog voltage to arrival times without changing a spike."""
import argparse
from copy import deepcopy
import math
from pathlib import Path

from observatory import journal
from . import field_audit, marker_audit
from .audit import require
from .mixed_score import NAMES
from .transfer_audit import archive

EVENTS = {0:"marker",300:"cue",600:"example"}


def contributions(row,edges,table):
    """Report the physical d-minus-a margin. Read the actual weights at emission."""
    require(table in ("ad","da") and row["phase"]=="lesson","need E9c training window")
    net = row["net"]
    # Reconstruct the binary32 result in the original order before grouping
    # the terms in real arithmetic. No earlier window contributes to this readout.
    field_audit.motor(row,edges,[])
    terms = {label:{"a":[],"d":[]} for label in EVENTS.values()}
    for t,cell in net["spikes"]:
        dt = t-net["start"]
        if dt+10>620:
            continue
        onset = dt-(10 if cell>=field_audit.EXTRA else 0)
        require(onset in EVENTS and not field_audit.COPY<=cell<field_audit.EXTRA,
                "unexpected signal before readout")
        decay = math.exp((dt+10-620)/300)
        for port,key in enumerate(table):
            terms[EVENTS[onset]][key].append(edges.get((cell,port),0.)*decay)
    totals = {e:{k:math.fsum(values) for k,values in keys.items()} for e,keys in terms.items()}
    difference = {e:d["d"]-d["a"] for e,d in totals.items()}
    actual = dict(zip(table,net["drive"],strict=True))
    error = max(abs(actual[k]-math.fsum(v[k] for v in totals.values())) for k in table)
    require(error<0.0002,"voltage grouping discrepancy")
    return dict(i=row["i"],arm=row["arm"],cue=row["cue"],shown=row["feedback"]["text"]
                if row["feedback"] else None,example=row["example"],sent=row["sent"],
                by_event=totals,contrast=difference,margin=actual["d"]-actual["a"],error=error)


def measure(root,name):
    build = journal.fingerprint(root/"echo-field")
    meta,rows = archive(root/"marker"/name,build)
    table = marker_audit.schedule(meta,rows)
    old,previous = archive(root/"field"/name,build)
    require(old["hashes"]["journal.jsonl"]==meta["parent_journal"]
            and old["checkpoints"]["x0"]==meta["checkpoints"]["x0"]
            and old["layout"]==meta["layout"],"unexpected ancestry")
    initial = field_audit.Plasticity()
    for r in previous[:68]:
        initial.advance(r["net"])
    results = []
    for arm in marker_audit.ARMS:
        history = deepcopy(initial)
        for row in rows:
            if row["arm"]==arm and row["phase"]=="lesson":
                results.append(contributions(row,history.edges,table))
                history.advance(row["net"])
    return dict(journal=meta["hashes"]["journal.jsonl"],rows=results)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    args = parser.parse_args()
    print(journal.compact({name:measure(args.root,name) for name in NAMES}))
