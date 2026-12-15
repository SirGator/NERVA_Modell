"""Reconstruct strict exclusive choices, contact prefixes and paired source cuts."""

import argparse
import shutil
from collections import Counter, defaultdict
from pathlib import Path

from density_links.analysis import anatomy
from link_learning.analysis import check, judge, path
from link_learning.schedule import assignments, choice, response
from neural_scaling import runner as lab
from selectivity.tables import write

from .study import design, request


def partition(groups, overlap):
    common = [set.intersection(*(set(g) for g in layer)) for layer in groups]
    check(all(len(x) == overlap for x in common), "overlap")
    private = [
        [[j for j in g if j not in shared] for g in layer]
        for layer, shared in zip(groups, common, strict=True)
    ]
    unique = {j for layer in private for g in layer for j in g}
    check(
        len(unique) == 16 * (16 - overlap) and len(unique.union(*common)) == 256 - 12 * overlap,
        "private sites",
    )
    return private, common


def parse(s, rec, graphs):
    job, tags = request(s)
    groups, maps, _ = assignments(s["family"], s["overlap"])
    private, common = partition(groups, s["overlap"])
    out = rec["result"]
    check(
        s == rec["spec"]
        and lab.digest(job) == rec["request_sha"]
        and lab.digest(out) == rec["output_sha"]
        and not rec["cost"].get("reason"),
        s["id"],
    )
    check(job["plastic"] or not out["changed"], "frozen")
    # Anatomy of the exclusive source-to-target pairs only. The physical inputs
    # remain unchanged, including ALL shared sites.
    anatomy_row = anatomy(s, out, private, maps, graphs)
    clock = 0
    answers = {}
    windows, probes, depth = [], [], []
    missing = []
    doses = Counter()
    for tag, f, e in zip(tags, job["frames"], out["events"], strict=True):
        check(bool(tag) == f["probe"] and clock == e["at"], "time")
        cut = f["cut"]
        if tag and tag[-1] in ("cut", "sham"):
            y = (maps[0][tag[2]] + int(tag[-1] == "sham")) % 4
            check(cut == private[1][y] and len(cut) == 16 - s["overlap"], "private source cut")
        else:
            check(not cut, "unexpected cut")
        if e.get("pending"):
            check(bool(cut), "invalid missing decision")
            missing.append(tag)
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
        check(all(0 < us <= 32000 and 0 <= c < 256 for us, c in spikes), "events")
        check(not e["changes"] or job["plastic"] and not tag, "learning")
        base = {
            "id": s["id"],
            "at": clock,
            "spikes": len(spikes),
            "arrivals": e["arrivals"],
            "changes": e["changes"],
        }
        if not tag:
            pulses = f["pulses"]
            check(not pulses or Counter(t for t, j in pulses) == {1000: 16, 3000: 16}, "pulse dose")
            doses.update(pulses)
            windows.append(dict(**base, pulses=len(pulses)))
            clock += 32000
            continue
        k, start, i, v = tag
        ports = [] if v == "empty" else groups[start][i][4 if v == "omit" else 0 :]
        check(f["pulses"] == [(1000, c) for c in ports], "cue")
        masks = [{j for t, j in spikes if t == 2500 + d * 1500} for d in range(3)]
        counts = [
            [len(active.intersection(p)) for layer in private for p in layer] for active in masks
        ]
        local = response(private, spikes, start)
        check(
            local
            == [counts[d][(start + d + 1) * 4 : (start + d + 2) * 4] for d in range(3 - start)],
            "clock",
        )
        answers[tag] = ([choice(c) for c in local], [choice(c) for c in counts], masks[0])
        probes.append(
            dict(
                **base,
                step=k,
                start=start,
                cue=i,
                view=v,
                missing="",
                cut_cells=len(cut),
                **{
                    f"at{d + 1}": hex(sum(1 << j for j in active)) for d, active in enumerate(masks)
                },
                muted=e["muted"],
                muted_exc=e["muted_exc"],
                muted_weight=e["weight_sum"],
                source_spikes=sum(j in cut for _, j in spikes),
            )
        )
        if k == 4 and start == 0 and v in ("clean", "omit"):
            expected = path(maps, i, s["arm"])
            for d, c in enumerate(local):
                target = expected[d + 1]
                other = max(n for j, n in enumerate(c) if j != target)
                depth.append(
                    {
                        "id": s["id"],
                        "cue": i,
                        "view": v,
                        "hop": d + 1,
                        "active": len(masks[d]),
                        "shared": len(masks[d] & common[d + 1]),
                        "target": c[target],
                        "other": other,
                        "margin": c[target] - other,
                        "coactive": int(other >= 4),
                        "silent": int(not sum(c)),
                        "full": int(sum(c) == 4 * (16 - s["overlap"])),
                        "correct": int(choice(c) == target),
                    }
                )
    check(clock == out["sim_us"] == 206 * 32000 and len(answers) == 133, "duration")
    expected = Counter()
    for b in range(3):
        for t, side in ((1000, b), (3000, b + 1)):
            for ports in groups[side]:
                expected.update({(t, cell): 16 for cell in ports})
    check(expected == doses, "unbalanced inputs")
    prefix = tags.index((0, 0, 0, "empty")) + 1
    run = dict(
        **s,
        **anatomy_row,
        request=rec["request_sha"],
        output=rec["output_sha"],
        prefix=lab.digest(out["events"][:prefix]),
        sim_us=clock,
        missing=len(missing),
        blank_spikes=sum(r["spikes"] for r in probes if r["view"] == "empty"),
        **{k: sum(r[k] for r in windows) for k in ("spikes", "arrivals", "changes")},
    )
    cases = [judge(s, maps, answers, i) for i in range(4)]
    for _, _, i, v in missing:
        cases[i][v] = None
        cases[i]["same_y"] = None
    return {
        "runs": [run],
        "cases": cases,
        "windows": windows,
        "probes": probes,
        "depth": depth,
        "resources": [dict(id=s["id"], **rec["cost"])],
    }


def analyze(raw, folder):
    jobs = list(design())
    check(
        not lab.load(raw / "failures.json") and jobs == lab.load(raw / "manifest.json.gz")["jobs"],
        "design",
    )
    tables = defaultdict(list)
    graphs, starts, same_inputs = {}, {}, {}
    for s in jobs:
        parsed = parse(s, lab.load(raw / (s["id"] + ".json.gz")), graphs)
        r = parsed["runs"][0]
        key = (s["seed"], s["family"], s["overlap"])
        check(starts.setdefault((*key, s["model"]), r["prefix"]) == r["prefix"], "starting state")
        job, _ = request(s)
        pulse = lab.digest(job["frames"])
        check(same_inputs.setdefault((*key, s["arm"] == "scramble"), pulse) == pulse, "inputs")
        for table, data in parsed.items():
            tables[table].extend(data)
    folder.mkdir(parents=True, exist_ok=True)
    for table, data in tables.items():
        write(folder / (table + ".csv.gz"), data)
    shutil.copyfile(raw / "manifest.json.gz", folder / "manifest.json.gz")
    print({k: len(v) for k, v in tables.items()})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("folder", type=Path)
    args = p.parse_args()
    analyze(args.raw, args.folder)
