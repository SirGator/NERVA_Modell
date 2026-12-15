"""Cross the two independent axes. Only observable probe spikes enter the scores."""

import argparse
from collections import defaultdict
from itertools import product
from pathlib import Path

import numpy as np

from link_learning.analysis import check
from link_learning.schedule import choice
from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed, indices
from selectivity.tables import write

from .transfer import ARMS, STEPS, design, schedule

FINAL = STEPS + 1
VIEWS = ("clean", "omit")


def judge(answers, i, d):
    def direct(k, b, v):
        return answers[k, b, i, v][0]

    def prefix(k, v):
        return all(answers[k, 0, i, v][: min(k, d)])

    absent = all(not direct(k, b, v) for b in range(d) for k in (0, b) for v in VIEWS)
    held = all(direct(k, b, v) for b in range(d) for k in range(b + 1, FINAL + 1) for v in VIEWS)
    built = all(prefix(k, v) for k in range(1, d + 1) for v in VIEWS)
    kept = all(prefix(k, v) for k in range(d, FINAL + 1) for v in VIEWS)
    return {
        key: int(value)
        for key, value in {
            "absent": absent,
            "held": held,
            "built": built,
            "kept": kept,
            "strict": absent and held and built and kept,
            "clean": prefix(FINAL, "clean"),
            "omit": prefix(FINAL, "omit"),
            "cut": prefix(FINAL, "cut"),
            "sham": prefix(FINAL, "sham"),
        }.items()
    }


def parse(s, rec, tables, prepare=schedule):
    data, fields, paths, tags = prepare(s)
    out = rec["result"]
    check(
        rec["spec"] == s
        and not rec["cost"].get("reason")
        and rec["input"] == lab.digest(data)
        and lab.digest(out) == rec["output"],
        "hash mismatch",
    )
    native = out["native"]
    frozen = not data["job"]["plastic"]
    check(not frozen or not native["changed"], "frozen change")
    check(len(out["budget"]) == (0 if frozen or not data["limits"] else 53), "boundary count")
    cells = [[set(group[:12]) for group in layer] for layer in fields]
    clock = spikes = empty = 0
    answers = {700: {}, 0: {}}
    first = {}
    for tag, frame, e in zip(tags, data["job"]["frames"], native["events"], strict=True):
        check(clock == e["at"] and not e.get("pending"), "time or intervention")
        events = e["spikes"]
        if tag is None:
            clock += 32000
            spikes += len(events)
            continue
        check(not e["changes"], "probe learning")
        k, b, i, v = tag
        if v == "empty":
            empty += len(events)
            continue
        record = {
            "id": s["id"],
            "step": k,
            "source": b,
            "cue": i,
            "view": v,
            "muted": e["muted"],
            "weight_sum": e["weight_sum"],
            "spikes": len(events),
            "hash": lab.digest(events),
        }
        for radius, results in answers.items():
            correct = []
            masks = []
            for j in range(b + 1, STEPS + 1):
                at = 1000 + (j - b) * 1500
                active = {cell for t, cell in events if abs(t - at) <= radius}
                if j == 1 and k == FINAL:
                    first[radius, i, v] = active
                counts = [len(active & g) for g in cells[j]]
                correct.append(choice(counts) == paths[i][j])
                masks.append(format(sum(1 << cell for cell in active), "x"))
            results[tag] = correct
            record[f"masks{radius}"] = " ".join(masks)
        tables["probes"].append(record)
    check(clock == native["sim_us"] == 10176000, "duration")
    tables["runs"].append(
        dict(
            **s,
            sim_us=clock,
            spikes=spikes,
            empty=empty,
            changed=len(native["changed"]),
            input=rec["input"],
            output=rec["output"],
            graph=lab.digest([native["src"], native["inh"]]),
        )
    )
    tables["resources"].append({"id": s["id"], **rec["cost"]})
    for (r, results), d, i in product(answers.items(), range(1, STEPS + 1), range(2)):
        identical = all(first[r, i, x] == first[r, i, "clean"] for x in ("cut", "sham"))
        tables["cases"].append(
            dict(**s, radius=r, depth=d, cue=i, same_first=int(identical), **judge(results, i, d))
        )


def matrix(rows, metric):
    sessions = defaultdict(list)
    for r in rows:
        sessions[r["id"]].append(r)
    check(
        len(sessions) == 12 and all([x["cue"] for x in pair] == [0, 1] for pair in sessions.values()),
        "pairing",
    )
    return crossed(
        [v[0] for v in sessions.values()], lambda r: sum(x[metric] for x in sessions[r["id"]]) / 2
    )


def summarize(tables):
    grouped = defaultdict(list)
    for r in tables["cases"]:
        grouped[r["group"], r["radius"], r["depth"], r["arm"]].append(r)
    gates = {}
    for group, radius, d in product(("one", "two"), (700, 0), range(1, STEPS + 1)):
        meta = {"group": group, "radius": radius, "depth": d}
        scores = {}
        for arm in ARMS:
            rows = grouped[group, radius, d, arm]
            scores[arm] = matrix(rows, "strict")
            counts = {
                k: sum(r[k] for r in rows)
                for k in (
                    "absent",
                    "held",
                    "built",
                    "kept",
                    "strict",
                    "clean",
                    "omit",
                    "cut",
                    "sham",
                    "same_first",
                )
            }
            tables["summary"].append(dict(**meta, arm=arm, n=len(rows), **counts))
        if not radius or d < 2:
            continue
        a, b = indices((4, 3), 4000, 8409)
        for arm, prefix in (("out", ""), ("both", "both_")):
            name = f"{arm}-{d}"
            rows = grouped[group, radius, d, arm]
            checks = [
                scores[arm].mean() >= 0.5,
                all(r["same_first"] for r in rows),
                sum(r["sham"] - r["cut"] for r in rows) >= 3,
            ]
            for ref in ("base", "frozen", "scramble"):
                x = scores[arm] - scores[prefix + ref]
                lo, hi = np.quantile(x[a[:, :, None], b[:, None, :]].mean(axis=(1, 2)), [0.025, 0.975])
                tables["effects"].append(
                    dict(
                        **meta,
                        arm=arm,
                        control=prefix + ref,
                        mean=float(x.mean()),
                        lo=float(lo),
                        hi=float(hi),
                    )
                )
                checks.append(x.mean() >= 0.10 and lo > 0)
            gates.setdefault(name, {})[group] = all(checks)
    return gates


def evaluate(raw, folder):
    tables = defaultdict(list)
    manifest = lab.load(raw / "manifest.json.gz")
    check(
        manifest["jobs"] == list(design()) and lab.load(raw / "failures.json") == {},
        "incomplete design",
    )
    for s in design():
        parse(s, lab.load(raw / (s["id"] + ".json.gz")), tables)
    graphs = defaultdict(set)
    for r in tables["runs"]:
        graphs[r["seed"]].add(r["graph"])
    check(all(len(x) == 1 for x in graphs.values()), "unpaired graph")
    gates = summarize(tables)
    folder.mkdir(parents=True, exist_ok=True)
    for table, rows in tables.items():
        write(folder / (table + (".csv" if table in ("summary", "effects") else ".csv.gz")), rows)
    lab.save(folder / "gates.json", gates)
    lab.save(folder / "manifest.json.gz", manifest)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("folder", type=Path)
    args = p.parse_args()
    evaluate(args.raw, args.folder)
