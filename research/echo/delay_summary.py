"""E9d. Count actual opportunities to revise a choice and locate p/q sensitivity by history."""
import argparse
from collections import Counter
import json
from pathlib import Path

from observatory import journal
from . import delay_audit, marker_audit, marker_compare
from .audit import require
from .mixed_score import NAMES,INTERVALS


def response(outcome,table):
    net = outcome["net"]
    physical = dict(zip(table,net["drive"],strict=True))
    return dict(margin=physical["d"]-physical["a"],sent=outcome["sent"])


def evidence(trial,table):
    outcomes = trial["outcomes"]
    return dict(source=trial["source"],target=trial["expected"],previous=trial["previous"],
                images={k:response(outcomes[k],table) for k in ("blank","p","q")})


def summarize(root,name,lead,controls):
    folder = root/"delay/results"/name/str(lead)
    path = folder/"results.json"
    require(controls["results"]==journal.fingerprint(path),"unverified delay results")
    results = json.loads(path.read_text())
    table = "ad" if name.endswith("-normal") else "da"
    reference = json.loads((root/"scale"/name/"n16384-s91/results.json").read_text())
    require(reference["checkpoints"]["x0"]==results["initial"],"different pre-training reference")
    before = reference["branches"]["x0"]["tests"]["0"]
    arms,first,changed = {},None,{}
    totals = Counter()
    for arm in marker_audit.ARMS:
        b = results["branches"][arm]
        branch = controls["arms"][arm]
        trace = marker_compare.load(folder/(arm+".json.gz"),b["trace"])
        require(branch["trace"]==b["trace"],"changed trace")
        initial = evidence(trace["trials"][0],table)
        require(first is None or initial==first,"first indication had a different history")
        first = initial
        indices = []
        for trial in trace["trials"]:
            p,q = (trial["outcomes"][k] for k in "pq")
            totals["trials"] += 1
            totals["drives"] += p["net"]["drive"]!=q["net"]["drive"]
            if p["sent"]!=q["sent"]:
                totals["switches"] += 1
                indices.append(trial["i"])
                key = trial["source"]
                pair = evidence(trial,table)
                require(changed.setdefault(key,pair)==pair,"ambiguous history")
        steps = branch["steps"]
        third = steps[2]
        same = {str(end):b["tests"][str(end)]["replies"]==before["replies"] for end in (0,*INTERVALS)}
        totals.update(probes=len(same),unchanged=sum(same.values()))
        arms[arm] = dict(examples=branch["examples"],followed=branch["demonstrated"],
                         previous=third["prior"],successful=third["successful"],
                         changed_indices=indices,identical_to_x0=same,
                         hits=[b["tests"][str(end)]["new"] for end in (0,*INTERVALS)])
    totals.update(distinct_switch_states=len(changed))
    return dict(arms=arms,first=first,changed=changed,totals=totals)


def evaluate(root):
    controls = json.loads((root/"delay/comparison.json").read_text())
    guests,counts = {},Counter()
    for name in NAMES:
        reports = {}
        for lead in delay_audit.LEADS:
            result = summarize(root,name,lead,controls["guests"][name][str(lead)])
            reports[str(lead)] = result
            counts.update(result["totals"])
        guests[name] = reports
    return dict(guests=guests,totals=counts)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    args = parser.parse_args()
    print(journal.compact(evaluate(args.root.resolve())))
