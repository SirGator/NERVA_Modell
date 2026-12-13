"""E8 sensory ablation. Separate additional cells from earlier firing of shared cells.

The two mixed inputs are formal spike interventions, not necessarily
realizable terminal images or top-80 receptor selections.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from echo import lesson_audit as lesson
from echo.audit import require
from observatory import journal, rate_audit
from . import terminal


# Every comparison proceeds from the first presentation to the second.
COMPARISONS = {"blank": ("blank", "original"), "erase": ("erase", "original"),
               "mirror": ("mirror", "original"), "cursor": ("blank", "erase")}


def spikes(start, early, cue, demo):
    """Only the earliest of 0, 300, 600 us survives for any one sensor."""
    require(all(type(s) is int and 0 <= s < lesson.COPY for s in early | cue | demo),
            "invalid sensory channel")
    return ([(start, s) for s in sorted(early)]
            + [(start+300, s) for s in sorted(cue-early)]
            + [(start+600, s) for s in sorted(demo-cue-early)])


def mix(base, target, later):
    """Change either the extra early cells or the ones that preempt a later spike."""
    return ((target-later) | (base & later), (base-later) | (target & later))


def category(base, target, extra, earlier):
    if base == target:
        return "stable" if extra == earlier == base else "cancelled"
    if extra == earlier == target:
        return "either"
    if extra == target:
        return "extra_only"
    if earlier == target:
        return "earlier_only"
    return "joint"


def compare(row, history, table, masks, record):
    """Calculate all responses before checking against the stored binary replay."""
    for k, value in terminal.marker(row).items():
        require(record[k] == value, f"misaligned reply {k}")
    net = row["net"]
    early, cue, demo = map(set, net["views"])
    require(masks["original"] == early and not masks["blank"], "wrong original or blank channels")
    graph = lesson.reconstruct(history)
    start = net["start"]
    require(spikes(start, early, cue, demo) ==
            sorted((t, s) for t, s in net["spikes"] if t <= start+600),
            "early spikes differ from recording")
    later = cue | demo
    cache = {}

    def readout(mask):
        key = frozenset(mask)
        if key not in cache:
            packet = dict(start=start, spikes=spikes(start, mask, cue, demo))
            drive = lesson.independent_drive(dict(phase="lesson", net=packet), history, graph)
            port = lesson.select(drive, free=False)
            cache[key] = dict(values=drive, key=table[port] if port is not None else None,
                              extra=len(mask-later), cue_advanced=len(mask & cue),
                              demo_advanced=len((mask & demo)-cue))
        return cache[key]

    endpoints = {k: readout(v) for k, v in masks.items()}
    for mode, value in endpoints.items():
        if mode == "original":
            require(record["original_key"] == row["sent"] and record["original_drive"] == net["drive"],
                    "recorded original differs")
            expected = row["sent"], net["drive"]
        else:
            expected = record[mode]["key"], record[mode]["values"]
        require((value["key"], value["values"]) == expected, f"unmatched binary replay for {mode}")
    tests = {}
    for kind, (a, b) in COMPARISONS.items():
        extra, earlier = (readout(v) for v in mix(masks[a], masks[b], later))
        x, y = endpoints[a], endpoints[b]
        changed = masks[a] ^ masks[b]
        tests[kind] = dict(extra=extra, earlier=earlier, extra_changed=len(changed-later),
                           earlier_changed=len(changed & later),
                           extra_drive=extra["values"] != x["values"],
                           earlier_drive=earlier["values"] != x["values"],
                           outcome=category(x["key"], y["key"], extra["key"], earlier["key"]))
    return dict(**terminal.marker(row), endpoints=endpoints, tests=tests)


def summaries(events):
    result = {}
    for kind in COMPARISONS:
        cases = [e["tests"][kind] for e in events]
        counts = Counter(t["outcome"] for t in cases)
        # A mixed early volley may exceed the display encoder's top-80 limit.
        oversized = [t for t in cases for m in ("extra", "earlier")
                     if sum(t[m][key] for key in ("extra", "cue_advanced", "demo_advanced")) > 80]
        result[kind] = dict(total=len(cases), changed=len(cases)-counts["stable"]-counts["cancelled"],
                            outcomes=counts, extra_drive=sum(t["extra_drive"] for t in cases),
                            earlier_drive=sum(t["earlier_drive"] for t in cases),
                            extra_cells=sum(t["extra_changed"] for t in cases),
                            earlier_cells=sum(t["earlier_changed"] for t in cases),
                            over_limit=len(oversized),
                            over_limit_nonstable=sum(t["outcome"] != "stable" for t in oversized))
    return result


def masks_for(folder, images, visual, rows, blank_key, work):
    """Recover the three controls independently from the recorded images."""
    blank = np.asarray(rate_audit.frame(folder, blank_key))
    template = np.asarray(rate_audit.frame(folder, visual["displays"]["a"]))
    y, x = np.where(np.any(template != blank, axis=2))
    origin = int(x.min()), int(y.min())
    result = {}
    for row in rows:
        if not row["feedback"]:
            continue
        key = row["after"]
        require(row["before"] == blank_key, "unexpected terminal baseline")
        if key in result:
            continue
        masks = dict(blank=set(), original=set(row["net"]["views"][0]))
        rgb = np.asarray(rate_audit.frame(folder, key))
        controls = terminal.controls(blank, rgb, len(row["feedback"]["text"]), origin, visual["grid"])
        path = work/"control.ppm"
        for mode, pixels in controls.items():
            path.write_bytes(b"P6\n1280 800\n255\n"+pixels.tobytes())
            masks[mode] = set(lesson.visual_change(images[blank_key], path)["sensors"])
        result[key] = masks
    return result


def analyze(folder, binary_hash, reports):
    meta, rows = lesson.archive(folder, binary_hash)
    lesson.check_units(meta, rows)
    lesson.verify_schedule(meta, rows)
    table = "ad" if meta["layout"] == "normal" else "da"
    for row in rows:
        lesson.verify_motor(row, table)
    info = dict(name=folder.name, mislead=meta.get("mislead", 4), layout=meta["layout"], seed=meta["seed"],
                binary=binary_hash, journal=meta["hashes"]["journal.jsonl"])
    report = reports.get(info["journal"])
    require(report is not None and all(report[k] == v for k, v in info.items()), "incompatible reply report")
    records = {e["journal_index"]: e for e in report["events"]}
    with TemporaryDirectory() as temp:
        work = Path(temp)
        extra = [dict(i=r["i"], before=r["stimulus"], after=r["demonstration"], answer=r["answer"])
                 for r in rows]
        images = lesson.restore(folder, rows+extra, work/"frames")
        visual = lesson.pixels(meta, rows, images)
        inputs = masks_for(folder, images, visual, rows, meta["blank"], work)

    events, chains = [], {None: []}
    for block in meta["units"]:
        if block["phase"] == "blind":
            continue
        history = chains[block["parent"]].copy()
        start = block["start"]
        for row in rows[start:start+block["count"]]:
            if row["feedback"]:
                require(row["i"] in records, "missing reply")
                events.append(compare(row, history, table, inputs[row["after"]], records.pop(row["i"])))
            history.append(row["net"])
        chains[block["child"]] = history
    require(not records and len(events) == len(report["events"]) == visual["changed"]["teacher"],
            "unpaired or duplicate replies")
    return dict(**info, events=events, summary=summaries(events))


def audit(folders, binary, report):
    raw = json.loads(report.read_text())
    reports = {r["journal"]: r for r in raw}
    require(len(folders) == len(raw) == len(reports) > 0, "expected one report per recording")
    binary_hash = journal.fingerprint(binary)
    runs = [analyze(path, binary_hash, reports) for path in folders]
    require({r["journal"] for r in runs} == set(reports), "missing or duplicate recording")
    return dict(reference=journal.fingerprint(report), runs=runs,
                summary=summaries([e for r in runs for e in r["events"]]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    print(json.dumps(audit(**vars(parser.parse_args())), indent=2, allow_nan=False))
