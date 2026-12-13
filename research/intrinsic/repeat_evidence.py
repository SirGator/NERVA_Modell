"""H214. Compare local confirmation by repetition on fixed H211 trajectories.

Teaching labels, recovery probes and the alternative motor responses never
enter either ongoing contact trajectory. Each pixel case starts afresh.
"""
import argparse
from collections import Counter
from copy import deepcopy
import os
from pathlib import Path
from string import ascii_lowercase

import numpy as np
from observatory import journal
from . import boundary_feedback as probe, feedback_contacts as base
from . import gated_contacts as original, single_pixel as pixel, terminal_audit as k
from .audit import require
from .evidence_replay import Guarded, field
from .sequence_origin import archive, raster

RULES = ("h211", "repeat")
CONDITIONS = (*RULES, "repeat_on_h211")


class Repeat(Guarded):
    """A per-port binary trace of the preceding nonempty, copied input."""
    def __init__(self):
        super().__init__()
        self.previous = np.zeros_like(self.on)

    def step(self, active, copied, learn=True):
        if not learn or copied is None or not len(active):
            return None
        x = np.zeros_like(self.on[copied])
        x[active] = True
        permitted = np.array_equal(x, self.previous[copied]) or np.array_equal(x, self.on[copied])
        result = super().step(active, copied) if permitted else None
        self.previous[copied] = x
        return result


def intervention(model, port, target, active, repetitions):
    other = deepcopy(model)
    for _ in range(repetitions):
        other.step(active, port)
    after = pixel.probe(other, port, target)
    false_probe = pixel.probe(other, port, active)
    repairs = []
    if not after["correct"]:
        # A first new input can populate the trace without changing a weight.
        for _ in range(5):
            other.step(target, port)
            repairs.append(pixel.probe(other, port, target))
            if repairs[-1]["correct"]:
                break
    return dict(after=after, pixel=false_probe, repair=repairs)


def challenge(reference, baseline, repeated, target, grid):
    """Also test the new rule on H211 weights with the same preceding trace."""
    port = k.PORTS.index(reference["key"])
    check = pixel.challenge(baseline, port, target, grid)
    require(all(check[key] == reference[key] for key in check), "H213 challenge not reproduced")
    matched = deepcopy(repeated)
    matched.w[:], matched.on[:] = baseline.w, baseline.on
    states = dict(h211=baseline, repeat=repeated, repeat_on_h211=matched)
    before = {name:pixel.probe(state,port,target) for name,state in states.items()}
    trials = []
    for case in reference["cases"]:
        fields = case["active"]
        runs = {str(n):{name:intervention(state, port, target, fields, n)
                            for name,state in states.items()} for n in (1,2)}
        first = runs["1"]["h211"]
        require(first["after"] == case["after"] and first["repair"][:4] == case["repair"],
                "H213 probe or correction changed")
        trials.append(dict(direction=case["direction"], y=case["y"], x=case["x"],
                           count=case["count"], active=fields, runs=runs))
    return dict(i=reference["i"], key=reference["key"], before=before, cases=trials,
                previous=np.flatnonzero(repeated.previous[port]).tolist())


def losses(events, name, n):
    """Count events and classes separately, never treating positions as trials."""
    eligible = [e for e in events if e["before"][name]["correct"]]
    lost, costs = {}, Counter()
    for event in eligible:
        for case in event["cases"]:
            run = case["runs"][str(n)][name]
            if not run["after"]["correct"]:
                i = str(event["i"])
                lost[i] = lost.get(i,0)+1
                repairs = run["repair"]
                costs[str(len(repairs)) if repairs and repairs[-1]["correct"] else "unresolved"] += 1
    return dict(eligible=len(eligible), classes=sum(len(e["cases"]) for e in eligible),
                lost_events=len(lost), lost_classes=sum(lost.values()), by_index=lost, repair=dict(costs))


def summary(events):
    common = [e for e in events if all(e["before"][name]["correct"] for name in RULES)]
    return {group:{str(n):{name:losses(subset,name,n) for name in CONDITIONS} for n in (1,2)}
            for group,subset in (("individual",events), ("common",common))}


def synthetic_sequence(cls, course, x, y):
    """A is a genuine weak effect. B denotes the other signed pixel, of equal size."""
    state = cls()
    result = []
    for token in course:
        allowed = state.step(x if token == "A" else y, 0) is not None
        result.append(dict(input=token, updated=allowed, a=pixel.probe(state,0,x),
                           b=pixel.probe(state,0,y), weights=base.digest(state.w),
                           mask=base.digest(state.on)))
    return result


def synthetic():
    grid = np.full((5,5), 75, np.int16)
    x, y = [pixel.single(grid,2,2,direction) for direction in (1,-1)]
    courses = ("AAAAA","BBBBB","AABBAAA","AAAAABBBBBAAAAA","ABABABABAB","AABABABABA")
    return dict(a=x, b=y, courses={s:{name:synthetic_sequence(cls,s,x,y)
                     for name,cls in (("h211",Guarded), ("repeat",Repeat), ("above_nine",pixel.AboveNine))}
                     for s in courses})


def snapshot(path, initial, current, history, examples, counts):
    result = original.ref.snapshot(path, examples, counts)
    require(result["letters"] == current["letters"], "missed copy probe")
    result["from_start"] = probe.compare(initial, result)
    result["missing"] = sorted(set(ascii_lowercase)-set(result["correct"]))
    result["never_acquired"] = sorted(set(ascii_lowercase)-set(initial["correct"])-
                                      {key for e in history for key in e["gained"]})
    result["switches"] = {key:sum(e[key] for e in history)
                          for key in ("formed","removed","up","down","updated","mask_changed")}
    if isinstance(path.model, Repeat):
        result["trace"] = base.digest(path.model.previous)
        result["trace_contacts"] = int(path.model.previous.sum())
    return result


def branch(root, rows, record, examples, cases):
    baseline = field(root/"start.nvm", original.ref.START)
    repeated = deepcopy(baseline)
    repeated.model = Repeat()
    repeated.model.w[:], repeated.model.on[:] = baseline.model.w, baseline.model.on
    states = dict(h211=baseline, repeat=repeated)
    counts = baseline.spikes.copy()
    initial = original.ref.snapshot(baseline, examples, counts)
    require(initial == record["initial"], "wrong initial state")
    current = dict.fromkeys(RULES, initial)
    histories = {name:[] for name in RULES}
    endpoints, events = {}, []
    for j,(row,control) in enumerate(zip(rows,record["timeline"],strict=True), 1):
        i, copy = row["i"], row["executed"]
        grid = raster(root/"train", row)
        if i in cases:
            case = cases[i]
            require(copy == [case["key"]] and not row["net"]["local"]["active"], "unexpected cancellation")
            events.append(challenge(case,baseline.model,repeated.model,examples[case["key"]],grid))
        observed = {name:path.sample(grid,copy) for name,path in states.items()}
        base.verify_response(row["net"], observed["h211"], copy)
        require(observed["repeat"]["active"] == observed["h211"]["active"] and control["copy"] == copy
                and all(baseline.events[-1][key] == control[key] for key in baseline.events[-1]),
                "different original trajectory")
        if copy:
            key, = copy
            for name,path in states.items():
                obs = observed[name]
                after = probe.test_contacts(path.model.on, examples, 1)
                diff = probe.compare(current[name], after)
                histories[name].append(dict(i=i, key=key, active=len(obs["active"]),
                    updated=obs["confirmed"] is not None, formed=obs["formed"], removed=obs["removed"],
                    up=obs["up"], down=obs["down"], mask_changed=bool(obs["formed"] or obs["removed"]),
                    gained=diff["gained"], lost=diff["lost"]))
                current[name] = after
        if j in (68,136):
            epoch = str(j//17)
            require(original.ref.snapshot(baseline,examples,counts) ==
                    record["endpoints"][epoch]["original"], "H211 endpoint changed")
            measured = {name:snapshot(path,initial,current[name],histories[name],examples,counts)
                        for name,path in states.items()}
            endpoints[epoch] = dict(**measured, comparison=base.compare(measured["h211"],measured["repeat"]))
    require(len(rows) == 136 and baseline.model.copies == repeated.model.copies == record["copies"],
            "incomplete training history")
    return dict(initial=initial, history=histories, endpoints=endpoints), events


def measure(root):
    reference = root.parent/"setup-H211/contacts.json"
    prior = root.parent/"setup-H213/results.json"
    control, old = k.read(reference), k.read(prior)
    _, audit, rows = archive(root, "train")
    require(root.name == "H211" and control["protocol"] == "H211" and old["protocol"] == "H213"
            and control["source"] == journal.fingerprint(Path(original.__file__))
            and old["source"] == journal.fingerprint(Path(pixel.__file__))
            and control["audit"] == journal.fingerprint(root/"train/audit.json")
            and control["training"] == audit["manifest_sha256"] and old["reference"] == journal.fingerprint(reference)
            and control["parent"] == journal.fingerprint(root/"start.nvm"), "reference identity")
    examples, digest = probe.probes(root.parent/"H136")
    require(digest == control["reference"], "H136 archive changed")
    cases = {e["i"]:e for e in old["events"]}
    arms, events = {}, []
    for name in original.ref.ARMS:
        stream = [r for r in rows if r["arm"] == name]
        arms[name], trials = branch(root,stream,control["arms"][name],examples,cases)
        events.extend(trials)
        for n, result in arms[name]["endpoints"].items():
            print(name,n,[(rule,result[rule]["hits"]) for rule in RULES],flush=True)
    require(len(cases) == len(events) == 22 and [e["i"] for e in events] == list(cases), "H213 coverage")
    return dict(protocol="H214", source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H214.md")), H136=digest,
                H211=journal.fingerprint(reference), H213=journal.fingerprint(prior),
                arms=arms, events=events, summary=summary(events), synthetic=synthetic())


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root, output = args.archive.resolve(), args.output.resolve()
    require(not args.output.is_symlink() and not output.exists()
            and not output.is_relative_to(root), "preserve archive and results")
    result = measure(root)
    content = journal.compact(result)
    output.parent.mkdir(exist_ok=True, parents=True)
    with output.open("x") as stream:
        stream.write(content)
    print(result["summary"])
    print(journal.fingerprint(output))
