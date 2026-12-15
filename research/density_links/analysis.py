"""Audit anatomy, train/test separation and independent learning on raw native records."""

import argparse
import csv
import gzip
import shutil
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path

from link_learning.analysis import check, judge, path
from link_learning.schedule import response
from neural_scaling import runner as lab
from selectivity.tables import write

from .study import LAB, design, request


def winner(counts, width):
    peak = max(counts)
    return counts.index(peak) if peak >= width // 4 and counts.count(peak) == 1 else -1


@cache
def archive(group, table):
    with gzip.open(LAB / "link_learning/results" / group / (table + ".csv.gz"), "rt") as fp:
        return {(r["id"], int(r.get("cue", 0))): r for r in csv.DictReader(fp)}


def legacy(s, job, out, scores):
    g = "one" if s["seed"] == 80501 else "two"
    key = f"{g}-{s['seed']}-{s['family']}-{s['arm']}"
    old = archive(g, "runs")[key, 0]
    check(
        old["request"] == lab.digest({k: job[k] for k in ("seed", "plastic", "frames")}),
        "LR-0080 stimulus",
    )
    check(
        old["output"] == lab.digest({k: v for k, v in out.items() if k not in ("initial", "degree")}),
        "LR-0080 events",
    )
    for score in scores:
        check(
            all(
                str(score[k]) == v
                for k, v in archive(g, "cases")[key, score["cue"]].items()
                if k not in ("group", "id")
            ),
            "LR-0080 scores",
        )


def anatomy(s, out, sites, maps, graphs):
    n, m = s["n"], s["m"]
    degree, src, initial = out["degree"], out["src"], out["initial"]
    inh = set(out["inh"])
    check(
        len(degree) == len(initial) == n
        and sum(degree) == len(src) == m
        and max(degree) - min(degree) <= 1,
        "degree",
    )
    check(max(src) < n and min(src) >= 0 and inh <= set(range(n)), "IDs")
    cache_inh, rows = graphs.setdefault((s["seed"], n), (inh, [[] for _ in degree]))
    check(inh == cache_inh, "paired signs")
    changes = dict(out["changed"])
    check(
        len(changes) == len(out["changed"])
        and all(0 <= idx < m and 0 <= value <= 0.820001 for idx, value in changes.items()),
        "weights",
    )
    # Intended pairs are used here only for anatomical measurements.
    inputs = {}
    for b, f in enumerate(maps):
        for i, j in enumerate(f):
            excit = set(sites[b][i]) - inh
            for dest in sites[b + 1][j]:
                inputs[dest] = excit
    totals = Counter()
    offset = 0
    for post, (k, w) in enumerate(zip(degree, initial, strict=True)):
        check(abs(w - (2.08 / k if s["norm"] else 0.065)) < 1e-6, "initial magnitude")
        sources = src[offset : offset + k]
        check(len(set(sources) - {post}) == k, "repeated contact or self")
        common = min(k, len(rows[post]))
        check(rows[post][:common] == sources[:common], "unpaired contacts")
        if k > common:
            rows[post] = sources
        totals["initial_total"] += k * w
        if post in inputs:
            weights = [changes.get(offset + i, w) for i, x in enumerate(sources) if x in inputs[post]]
            totals["eligible"] += len(weights)
            totals["two_exc"] += int(len(weights) >= 2)
            totals["potential"] += int(sum(weights) >= 1)
        offset += k
    final = totals["initial_total"]
    offset = 0
    for k, w in zip(degree, initial, strict=True):
        final += sum(changes[i] - w for i in range(offset, offset + k) if i in changes)
        offset += k
    return dict(
        graph=lab.digest([src, degree, out["inh"]]),
        inh=len(inh),
        min_k=min(degree),
        max_k=max(degree),
        targets=len(inputs),
        **totals,
        final_total=final,
        changed=len(changes),
        weights=lab.digest(out["changed"]),
    )


def parse(s, record, graphs):
    job, tags, sites, maps = request(s)
    n, w = s["n"], s["width"]
    out = record["result"]
    check(
        record["spec"] == s
        and not record["cost"].get("reason")
        and lab.digest(out) == record["output_sha"]
        and lab.digest(job) == record["request_sha"],
        "record hash",
    )
    check(job["plastic"] or not out["changed"], "frozen")
    check(len({x for layer in sites for p in layer for x in p}) == 16 * w, "group collision")
    anatomy_row = anatomy(s, out, sites, maps, graphs)
    clock = 0
    missing = set()
    answers = {}
    probes, windows, depth = [], [], []
    doses = Counter()
    for tag, f, e in zip(tags, job["frames"], out["events"], strict=True):
        if e.get("pending"):
            check(
                f["cut"] and f["probe"] and tag[-1] in ("cut", "sham") and clock == e["at"],
                "invalid censoring",
            )
            missing.add(tag)
            answers[tag] = ([-1] * 3, [-1] * 3, set())
            k, start, i, v = tag
            probes.append(
                {
                    "id": s["id"],
                    "at": clock,
                    "step": k,
                    "start": start,
                    "cue": i,
                    "view": v,
                    "missing": "pending",
                }
            )
            continue
        spikes = e["spikes"]
        check(
            clock == e["at"] and all(0 < t <= 32000 and 0 <= c < n for t, c in spikes), "clock or cell"
        )
        check(not e["changes"] or job["plastic"] and not f["probe"], "probe learning")
        base = {
            "id": s["id"],
            "at": clock,
            "spikes": len(spikes),
            "arrivals": e["arrivals"],
            "changes": e["changes"],
        }
        if not f["probe"]:
            pulses = f["pulses"]
            check(
                tag is None
                and not f["cut"]
                and (not pulses or Counter(t for t, j in pulses) == {1000: w, 3000: w}),
                "training",
            )
            doses.update(pulses)
            windows.append(base)
            clock += 32000
            continue
        k, start, i, v = tag
        ports = [] if v == "empty" else sites[start][i][w // 4 if v == "omit" else 0 :]
        check(f["pulses"] == [(1000, j) for j in ports], "cue")
        masks = [{j for t, j in spikes if t == 2500 + 1500 * d} for d in range(3)]
        counts = [[len(active.intersection(p)) for layer in sites for p in layer] for active in masks]
        local = response(sites, spikes, start)
        check(
            local == [counts[d][(start + d + 1) * 4 : (start + d + 2) * 4] for d in range(3 - start)],
            "clock readout",
        )
        answers[tag] = ([winner(c, w) for c in local], [winner(c, w) for c in counts], masks[0])
        probes.append(
            dict(
                **base,
                step=k,
                start=start,
                cue=i,
                view=v,
                **{f"at{d + 1}": hex(sum(1 << j for j in mask)) for d, mask in enumerate(masks)},
                muted=e["muted"],
                muted_exc=e["muted_exc"],
                muted_weight=e["weight_sum"],
                source_spikes=sum(j in f["cut"] for t, j in spikes),
            )
        )
        if k in (0, 4) and start == 0 and v == "clean":
            expected = path(maps, i, s["arm"])
            for d, c in enumerate(local):
                target = expected[d + 1]
                other = max(v2 for j, v2 in enumerate(c) if j != target)
                depth.append(
                    {
                        "id": s["id"],
                        "cue": i,
                        "step": k,
                        "depth": d + 1,
                        "active": len(masks[d]),
                        "target": c[target],
                        "other": other,
                        "margin": c[target] - other,
                        "coactive": int(other >= w // 4),
                        "silent": int(not sum(c)),
                        "full": int(sum(c) == 4 * w),
                        "correct": int(winner(c, w) == target),
                    }
                )
    check(clock == out["sim_us"] == 206 * 32000 and len(answers) == 133, "duration")
    expected = Counter()
    for b in range(3):
        for t, side in [(1000, b), (3000, b + 1)]:
            for ports in sites[side]:
                expected.update({(t, cell): 16 for cell in ports})
    check(doses == expected, "input balance")
    phases = [i for i, t in enumerate(tags) if t and t[-1] == "empty"]
    run = dict(
        **s,
        request=record["request_sha"],
        output=record["output_sha"],
        **anatomy_row,
        sim_us=clock,
        prefix=lab.digest(out["events"][: phases[0] + 1]),
        empty_spikes=sum(r["spikes"] for r in probes if r["view"] == "empty"),
        **{key: sum(r[key] for r in windows) for key in ("spikes", "changes", "arrivals")},
    )
    scores = [judge(s, maps, answers, i) for i in range(4)]
    for _, _, i, v in missing:
        scores[i][v] = None
        scores[i]["same_y"] = None
    if s["group"] == "reference":
        legacy(s, job, out, scores)
    return {
        "runs": [run],
        "cases": scores,
        "probes": probes,
        "windows": windows,
        "depth": depth,
        "resources": [dict(id=s["id"], **record["cost"])],
    }


def analyze(raw, folder, group):
    here = raw / group
    folder.mkdir(parents=True)
    jobs = list(design(group))
    check(
        not lab.load(here / "failures.json") and jobs == lab.load(here / "manifest.json.gz")["jobs"],
        "design",
    )
    tables = defaultdict(list)
    anchors, graphs = {}, {}
    for s in jobs:
        parsed = parse(s, lab.load(here / (s["id"] + ".json.gz")), graphs)
        row = parsed["runs"][0]
        anchor = tuple(s[k] for k in ("seed", "family", "n", "m", "norm", "width"))
        check(anchors.setdefault(anchor, row["prefix"]) == row["prefix"], "unpaired starting state")
        for key, data in parsed.items():
            tables[key].extend(data)
    for key, data in tables.items():
        write(folder / (key + ".csv.gz"), data)
    shutil.copyfile(here / "manifest.json.gz", folder / "manifest.json.gz")
    print(group, len(tables["runs"]), "sessions", len(tables["cases"]), "cases", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("results", type=Path)
    p.add_argument("groups", nargs="+")
    args = p.parse_args()
    for group in args.groups:
        analyze(args.raw, args.results / group, group)
