"""Audit the untouched native event stream. No readout changes a simulation."""

import argparse
import shutil
from collections import Counter
from pathlib import Path

from neural_scaling import runner as lab
from selectivity.tables import write

from .schedule import assignments, choice, request, response, selection
from .study import design


def check(ok, details):
    if not ok:
        raise ValueError(details)


def path(maps, i, arm):
    result = [i]
    for b, f in enumerate(maps):
        result.append((f[result[-1]] + int(arm == f"swap{b}")) % 4)
    return result


def judge(spec, maps, answers, i):
    target = path(maps, i, spec["arm"])
    old = path(maps, i, "learn")

    def success(k, view, start=0, end=3, expected=target, all_cells=False):
        row = answers[k, start, expected[start], view]
        clocks = row[1 if all_cells else 0]
        return all(
            clocks[b - start] == expected[b + 1] + (4 * (b + 1) if all_cells else 0)
            for b in range(start, end)
        )

    r = dict(**spec, cue=i, **dict(zip("yzw", target[1:], strict=True)))

    def direct(k, view, b):
        return success(k, view, b, b + 1)

    for view in ("clean", "omit"):
        for k in range(1, 5):
            r[f"{view}{k}"] = int(success(k, view, end=min(3, k)))
        r["old_" + view] = int(success(4, view, expected=old))
        r["all16_" + view] = int(success(4, view, all_cells=True))
    for b in range(3):
        for k in range(5):
            r[f"link{b}_at{k}"] = int(direct(k, "clean", b))
    for v in ("cut", "sham"):
        r[v] = int(success(4, v))
    r["same_y"] = int(
        all(answers[4, 0, i, v][2] == answers[4, 0, i, "clean"][2] for v in ("cut", "sham"))
    )
    views = ("clean", "omit")
    for n in range(1, 4):
        before = all(not direct(0, v, b) for b in range(n) for v in views)
        held = all(direct(k, v, b) for b in range(n) for k in range(b + 1, n + 1) for v in views)
        chain = all(success(k, v, end=k) for k in range(1, n + 1) for v in views)
        r[f"strict{n}"] = int(before and held and chain)
    r["strict"] = int(
        r["strict3"] and all(success(4, v) and all(direct(4, v, b) for b in range(3)) for v in views)
    )
    r["strict_prior"] = int(r["strict"] and all(not direct(b, v, b) for b in range(3) for v in views))
    return r


def parse(spec, record):
    seed, family, arm = spec["seed"], spec["family"], spec["arm"]
    overlap = spec.get("overlap", 0)
    initial = spec.get("input_only", False)
    groups, maps, _ = assignments(family, overlap, initial)
    unique = []
    for alternatives in groups:
        shared = set.intersection(*(set(ports) for ports in alternatives))
        unique.append([set(p) - shared for p in alternatives])
    train, test = spec.get("train", "all"), spec.get("test", "all")
    job, tags = request(seed, family, arm, overlap, initial, train, test)
    skip_train, skip_test = selection(groups, train), selection(groups, test)
    size = 16 if train == "all" else 12
    out = record["result"]
    check(
        record["spec"] == spec
        and not record["cost"].get("reason")
        and lab.digest(out) == record["output_sha"]
        and lab.digest(job) == record["request_sha"],
        "record hash",
    )
    src = out["src"]
    check(
        len(src) == 16384 and all(len(set(src[64 * i : 64 * i + 64]) - {i}) == 64 for i in range(256)),
        "graph degree",
    )
    check(
        len({i for g in groups for sites in g for i in sites})
        == 256 - 3 * overlap * (1 if initial else 4),
        "port overlap",
    )
    check(arm != "frozen" or not out["changed"], "changed frozen graph")
    sites = [s for layer in unique for s in layer]
    clock = 0
    answers = {}
    probes = []
    windows = []
    doses = Counter()
    for tag, f, e in zip(tags, job["frames"], out["events"], strict=True):
        check(clock == e["at"] and all(0 < t <= 32000 and 0 <= c < 256 for t, c in e["spikes"]), "time")
        check(not e["changes"] or job["plastic"] and not f["probe"], "probe learning")
        if not f["probe"]:
            pulses = f["pulses"]
            check(
                not f["cut"]
                and (
                    not pulses
                    or (
                        len(pulses) == 2 * size
                        and Counter(t for t, j in pulses) == {1000: size, 3000: size}
                    )
                ),
                "training frame",
            )
            doses.update(pulses)
            windows.append(
                {
                    "id": spec["id"],
                    "at": clock,
                    "spikes": len(e["spikes"]),
                    "arrivals": e["arrivals"],
                    "changes": e["changes"],
                }
            )
            clock += 32000
            continue
        k, start, i, v = tag
        check(
            not f["pulses"]
            if v == "empty"
            else set(f["pulses"])
            == {(1000, j) for j in groups[start][i][4 if v == "omit" else 0 :] if j not in skip_test},
            "probe label leak",
        )
        check(v != "empty" or not e["spikes"], "spontaneous probe")
        masks = [{j for t, j in e["spikes"] if t == 2500 + 1500 * d} for d in range(3)]
        counts = [[len(active.intersection(p)) for p in sites] for active in masks]
        local = response(unique, e["spikes"], start)
        check(
            local == [counts[d][(start + d + 1) * 4 : (start + d + 2) * 4] for d in range(3 - start)],
            "clock readout",
        )
        answers[tag] = ([choice(x) for x in local], [choice(x) for x in counts], masks[0])
        probes.append(
            dict(
                id=spec["id"],
                step=k,
                start=start,
                cue=i,
                view=v,
                spikes=len(e["spikes"]),
                **{f"at{d + 1}": hex(sum(1 << j for j in mask)) for d, mask in enumerate(masks)},
                muted=e["muted"],
                muted_exc=e["muted_exc"],
                muted_weight=e["weight_sum"],
                source_spikes=sum(j in f["cut"] for t, j in e["spikes"]),
            )
        )
    check(clock == out["sim_us"] == 206 * 32000 and len(answers) == 133, "duration")
    expected = Counter()
    for b in range(3):
        for t, side in [(1000, b), (3000, b + 1)]:
            for ports in groups[side]:
                expected.update({(t, cell): 16 for cell in ports if cell not in skip_train})
    check(doses == expected, "unbalanced input")
    run = dict(
        **spec,
        request=record["request_sha"],
        output=record["output_sha"],
        graph=lab.digest([src, out["inh"]]),
        inh=len(out["inh"]),
        changed=len(out["changed"]),
        weights=lab.digest(out["changed"]),
        sim_us=clock,
        **{k: sum(r[k] for r in windows) for k in ("spikes", "changes", "arrivals")},
    )
    phases = [index for index, t in enumerate(tags) if t and t[-1] == "empty"]
    run.update({f"prefix{k}": lab.digest(out["events"][: n + 1]) for k, n in enumerate(phases[:3])})
    scores = [judge(spec, maps, answers, i) for i in range(4)]
    return {
        "runs": [run],
        "cases": scores,
        "probes": probes,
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
    learning = {}
    for s in jobs:
        record = lab.load(here / (s["id"] + ".json.gz"))
        parsed = parse(s, record)
        row = parsed["runs"][0]
        anchor = anchors.setdefault(
            (s["seed"], s["family"], s.get("overlap"), s.get("input_only"), s.get("test")), row
        )
        arm = s["arm"]
        k = int(arm[-1]) if arm.startswith(("swap", "break")) else 0
        check(
            row["graph"] == anchor["graph"] and row[f"prefix{k}"] == anchor[f"prefix{k}"],
            "unpaired prefix",
        )
        if "train" in s:
            marker = (s["seed"], s["family"], s["train"], arm)
            tags = request(s["seed"], s["family"], arm, 4, False, s["train"], s["test"])[1]
            training = [e for e, t in zip(record["result"]["events"], tags, strict=True) if t is None]
            train_hash = lab.digest([row["weights"], training])
            check(learning.setdefault(marker, train_hash) == train_hash, "probes contaminated training")
        for key, data in parsed.items():
            tables.setdefault(key, []).extend(data)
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
