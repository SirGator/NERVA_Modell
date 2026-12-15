"""Reconstruct feature identities from spikes after the native process has exited."""

import argparse
import shutil
from collections import Counter
from functools import reduce
from operator import or_
from pathlib import Path

from neural_scaling import runner as lab
from selectivity.tables import write

from .study import SERIES, design, request


def check(ok, details):
    if not ok:
        raise ValueError(details)


def codes(spikes, ports):
    a = b = 0
    for t, j in spikes:
        check(0 < t <= 32000 and 0 <= j < 256, "event out of range")
        if j not in ports:
            a |= 1 << j
            b |= 1 << (min(15, t // 2000) * 256 + j)
    return a, b


def only(values, i):
    return values[i] & ~reduce(or_, values[:i] + values[i + 1 :], 0)


def track(spec, code, hits):
    """Keep the original IDs even after a later loss and reappearance."""
    retained = [0] * 4
    strict = [0] * 4
    history = 0
    masks = []
    steps = []
    previous = [0] * 4
    for step, (clean, omit) in enumerate(hits):
        pairs = [a | b for a, b in zip(clean, omit, strict=True)]
        exclusive = [only(clean, i) & only(omit, i) for i in range(4)]
        learned = min(step, 4)
        counts = {}
        for i, current in enumerate(exclusive):
            gained = current & ~previous[i] if step == i + 1 else 0
            if step == i + 1:
                retained[i] = gained
                strict[i] = gained & ~history
            else:
                retained[i] &= current
                strict[i] &= current
            masks.append(
                {
                    "id": spec["id"],
                    "code": code,
                    "step": step,
                    "item": i,
                    "clean": hex(clean[i]),
                    "omit": hex(omit[i]),
                    "gained": hex(gained),
                    "retained": hex(retained[i]),
                }
            )
            counts.update(
                {
                    f"g{i}": gained.bit_count(),
                    f"r{i}": retained[i].bit_count(),
                    f"s{i}": strict[i].bit_count(),
                    f"x{i}": current.bit_count(),
                }
            )
        steps.append(
            dict(
                **spec,
                code=code,
                step=step,
                joint=int(bool(step) and all(retained[:learned])),
                strict=int(bool(step) and all(strict[:learned])),
                untrained_allowed=int(bool(step) and all(exclusive[:learned])),
                kept_ab=int(step >= 2 and all(retained[:2])),
                kept_abc=int(step >= 3 and all(retained[:3])),
                recruited=sum(x.bit_count() for x in clean + omit),
                silent=sum(not x for x in clean + omit),
                **counts,
            )
        )
        previous = pairs
        history |= reduce(or_, pairs)
    return masks, steps


def parse(spec, record):
    job, tags = request(spec)
    out = record["result"]
    check(
        record["spec"] == spec
        and not record["cost"].get("reason")
        and lab.digest(out) == record["output_sha"]
        and lab.digest(job) == record["request_sha"],
        "record hash",
    )
    check(
        out["start"]["sites"] == out["end"]["sites"]
        and len(out["start"]["contacts"]) == len(out["end"]["contacts"]) == 2048,
        "graph",
    )
    if spec["arm"] == "frozen":
        check(out["start"] == out["end"], "changed frozen graph")
    ports = set(job["setup"]["ports"])
    slots = {}
    windows = []
    totals = Counter()
    prefix = []
    clock = 0
    balance = 256 * 64
    for e, f, (step, item, omit) in zip(out["events"], job["frames"], tags, strict=True):
        st = e["stats"]
        check(
            e["at"] == clock
            and e["contacts"] == 2048
            and st["before"] == balance
            and len(e["spikes"]) == st["spikes"],
            "time, shape or balance",
        )
        check(
            st["demand"] == st["shortage"] + st["spent"]
            and balance + st["supplied"] == st["after"] + st["spent"] + st["discarded"],
            "cost",
        )
        check(
            not any(st[k] for k in ("born", "removed", "formed", "pruned", "delay_changes", "moved")),
            "topology",
        )
        if f["probe"] or spec["arm"] == "frozen":
            check(st["weight_changes"] == 0, "probe/frozen plasticity")
        if f["probe"]:
            slots[step, item, omit] = codes(e["spikes"], ports)
            if item == 3 and omit:
                stop = len(windows) + len(slots)
                prefix.append(lab.digest([job["frames"][:stop], out["events"][:stop]]))
        else:
            windows.append(dict(id=spec["id"], step=step, at=clock, **st))
            balance = st["after"]
            clock += 32000
            totals.update(st)
    check(clock == out["sim_us"] == 80 * 32000 and len(slots) == 48, "duration")
    masks = []
    steps = []
    for idx, code in enumerate(("cell", "time")):
        hits = [[[slots[k, i, o][idx] for i in range(4)] for o in (False, True)] for k in range(6)]
        a, b = track(spec, code, hits)
        masks.extend(a)
        steps.extend(b)
    run = dict(
        **spec,
        initial=lab.digest(out["start"]),
        end=lab.digest(out["end"]),
        ports=hex(sum(1 << j for j in ports)),
        request=record["request_sha"],
        output=record["output_sha"],
        sim_us=clock,
        **{k: totals[k] for k in ("spikes", "weight_changes", "spent", "shortage", "protected")},
        **{f"prefix{k}": v for k, v in enumerate(prefix)},
    )
    return {
        "runs": [run],
        "steps": steps,
        "masks": masks,
        "windows": windows,
        "resources": [dict(id=spec["id"], **record["cost"])],
    }


def analyze(raw, folder, group):
    here = raw / group
    folder.mkdir(parents=True)
    jobs = list(design(group))
    check(
        not lab.load(here / "failures.json") and jobs == lab.load(here / "manifest.json.gz")["jobs"],
        "design",
    )
    tables = {}
    anchors = {}
    for s in jobs:
        parsed = parse(s, lab.load(here / (s["id"] + ".json.gz")))
        row = parsed["runs"][0]
        anchor = anchors.setdefault((s["seed"], s["family"]), {})
        for k in ("initial", "ports", "prefix0"):
            check(anchor.setdefault(k, row[k]) == row[k], "unpaired start")
        rule, _, swap = s["arm"].partition("_")
        if swap:
            k = "prefix" + str("abcd".index(swap))
            check(row[k] == anchor[rule][k], "unequal prehistory")
        else:
            anchor[rule] = row
        for key, data in parsed.items():
            tables.setdefault(key, []).extend(data)
    for k, data in tables.items():
        write(folder / (k + ".csv.gz"), data)
    shutil.copyfile(here / "manifest.json.gz", folder / "manifest.json.gz")
    print(group, len(tables["runs"]), "sessions", len(tables["masks"]), "mask rows", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("results", type=Path)
    p.add_argument("groups", nargs="+", choices=SERIES)
    args = p.parse_args()
    for group in args.groups:
        analyze(args.raw, args.results / group, group)
