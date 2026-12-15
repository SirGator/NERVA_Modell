"""Read-only scoring of stationary tissue. Masks retain the original graph IDs."""

import argparse
import csv
import gzip
from collections import Counter
from pathlib import Path

from neural_scaling import runner as lab
from selectivity.tables import write
from temporal_access.study import checksum

from .study import HERE, LAB, design, request


def require(condition, message):
    if not condition:
        raise ValueError(message)


def mask(ids):
    return sum(1 << i for i in set(ids))


def overlap(a, b):
    common = (a & b).bit_count()
    union = (a | b).bit_count()
    exclusive = (a ^ b).bit_count()
    valid = int(bool(a and b))
    return dict(
        a=hex(a),
        b=hex(b),
        intersection=common,
        union=union,
        exclusive=exclusive,
        valid=valid,
        separation=exclusive / union if valid else 0.0,
        jaccard=common / union if union else None,
    )


def identities(h):
    def quiet(name):
        return ~(h[name][0] | h[name][1])

    def only(name, d=0):
        return h[name][d] & ~h[name][1 - d]

    new_a = quiet("pre") & only("early") & only("rest")
    new_b = quiet("pre") & quiet("early") & quiet("rest") & only("post", 1)
    result = dict(new_a=new_a, new_b=new_b)
    for i, k in enumerate(("a", "b")):
        held = result["new_" + k] & only("post", i) & only("quiet", i) & only("interference", i)
        result["held_" + k] = held
        result["robust_" + k] = held & only("omit", i)
    result["shared_post"] = new_a & h["post"][0] & h["post"][1]
    result["lost_silent"] = new_a & quiet("post")
    if "before_c" in h:
        result["new_c"] = quiet("before_c") & only("after_c")
        result["after_a"] = result["robust_a"] & only("after_ab")
        result["after_b"] = result["robust_b"] & only("after_ab", 1)
        result["distinct_c"] = result["new_c"] & ~(result["after_a"] | result["after_b"])
    return result


def summarize(s, record):
    job, labels = request(s)
    cfg = job["setup"]
    out = record["result"]
    require(
        s == record["spec"]
        and lab.digest(job) == record["request_sha"]
        and lab.digest(out) == record["output_sha"]
        and list(map(tuple, record["labels"])) == labels,
        "record or schedule mismatch",
    )
    initial, end = out["start"], out["end"]
    n = s["n"]
    require(initial["sites"] == end["sites"] and len(initial["sites"]) == n, "changed sites")
    ports = set(cfg["ports"])
    count = 8 * n
    require(len(initial["contacts"]) == count, "initial degree")
    balance = 64 * n if cfg["refill"] is not None else 0
    at = 0
    hits = {}
    windows = []
    totals = Counter()
    prefix = []
    for (stage, tag), e, f in zip(labels, out["events"], job["frames"], strict=True):
        st = e["stats"]
        require(
            at == e["at"] and st["spikes"] == len(e["spikes"]) and st["before"] == balance, "continuity"
        )
        require(st["demand"] == st["shortage"] + st["spent"], "cost decomposition")
        if cfg["refill"] is not None:
            require(balance + st["supplied"] == st["after"] + st["spent"] + st["discarded"], "balance")
        require(not (st["born"] or st["removed"] or st["moved"]), "position or lineage")
        if not cfg["rate"] or f["probe"]:
            require(not st["weight_changes"], "weight freeze")
        if not cfg["delay"] or f["probe"]:
            require(not st["delay_changes"], "delay freeze")
        if not f["gate"]:
            require(not (st["formed"] or st["pruned"]), "closed gate")
        if cfg["exchange"]:
            require(st["formed"] == st["pruned"], "partial exchange")
        if at < 18 * 32000 or stage == "rest":
            prefix.append(e)
        if f["probe"]:
            hits.setdefault(stage, []).append(mask(j for t, j in e["spikes"] if j not in ports))
            require(tag == "ab"[len(hits[stage]) - 1], "probe order")
        else:
            times = [t for t, j in e["spikes"] if j not in ports]
            windows.append(
                dict(
                    id=s["id"],
                    window=at // 32000,
                    stage=stage,
                    active=len({j for t, j in e["spikes"] if j not in ports}),
                    first_us=min(times, default=None),
                    home=e["home"],
                    s=e["contacts"],
                    **st,
                )
            )
            balance = st["after"]
            count += st["formed"] - st["pruned"]
            totals.update(st)
            totals.update(home=e["home"])
            at += 32000
        require(count == e["contacts"], "turnover")
    require(
        at == out["sim_us"] and len(end["contacts"]) == count and len(windows) in (50, 70), "duration"
    )
    if not cfg["rate"]:
        require(initial == end, "frozen graph changed")
    probes = []
    for stage, (a, b) in hits.items():
        require((a | b).bit_length() <= n and not (a | b) & mask(ports), "out of range")
        probes.append(
            dict(
                id=s["id"],
                stage=stage,
                n=n,
                ports=len(ports),
                ports_mask=hex(mask(ports)),
                **overlap(a, b),
                active_a=a.bit_count(),
                active_b=b.bit_count(),
                silent=int(not a) + int(not b),
                saturated=sum(10 * x.bit_count() >= 9 * (n - len(ports)) for x in (a, b)),
            )
        )
    if s["common"] == 32:
        require(all(a == b for a, b in hits.values()), "equal inputs must collide")
    sets = identities(hits)
    ids = dict(id=s["id"], **{k: hex(v) for k, v in sets.items()})
    counts = {k: v.bit_count() for k, v in sets.items()}
    for level in ("new", "held", "robust"):
        counts[level + "_joint"] = int(bool(sets[level + "_a"] and sets[level + "_b"]))
    if "new_c" in sets:
        for k in ("new_c", "distinct_c"):
            counts["joint_" + k] = int(bool(sets["after_a"] and sets["after_b"] and sets[k]))
    by_stage = {r["stage"]: r for r in probes}
    last = by_stage["interference"]
    layout = out["anatomy"]
    if s["arm"] == "random":
        require(len(layout["selected"]) == layout["eligible"][0], "random control count")
    row = dict(
        **s,
        **counts,
        initial_sha=lab.digest(initial),
        end_sha=lab.digest(end),
        prefix_sha=lab.digest(prefix),
        output_sha=record["output_sha"],
        request_sha=record["request_sha"],
        inhibition=layout["inhibitory"],
        enhanced=len(layout["selected"]),
        windows=len(windows),
        s_end=count,
        spent_50=sum(w["spent"] for w in windows[:50]),
        demand_50=sum(w["demand"] for w in windows[:50]),
        early_separation=by_stage["pre"]["separation"],
        separation=last["separation"],
        gain=last["separation"] - by_stage["pre"]["separation"],
        valid=last["valid"],
        active=last["active_a"] + last["active_b"],
        silent=last["silent"],
        saturated=last["saturated"],
        robust_separation=by_stage["omit"]["separation"],
        **{
            k: totals[k]
            for k in (
                "weight_changes",
                "delay_changes",
                "home",
                "spikes",
                "masked",
                "protected",
                "demand",
                "shortage",
                "spent",
                "rejected",
                "formed",
                "pruned",
            )
        },
    )
    return row, ids, windows, probes


def read(path):
    with gzip.open(path, "rt") as f:
        yield from csv.DictReader(f)


def reference(probes):
    historical = {}
    for d in read(LAB / "aesm/results/windows.csv.gz"):
        if not d["id"].startswith("256-1-") or not d["id"].endswith("-fixed-mid"):
            continue
        if d["test"] == "clean" or (d["test"] == "omit" and d["stage"] == "interference"):
            seed, family = d["id"].split("-")[2:4]
            key = f"reference-{seed}-{family}-256-0-fixed"
            stage = "omit" if d["test"] == "omit" else d["stage"]
            historical[key, stage, "ab"[int(d["index"])]] = d["cells"]
    for d in read(LAB / "selectivity/results/trajectories.csv.gz"):
        if d["arm"] != "fixed" or d["cohort"] == "debian":
            continue
        key = f"reference-{d['seed']}-{d['family']}-256-0-fixed"
        for stage in ("pre", "early", "rest", "post", "quiet", "interference", "omit"):
            for k in "ab":
                historical[key, stage, k] = d[("b16" if stage == "post" else stage) + "_" + k]
    require(len(probes) == 700, "incomplete references")
    for p in probes:
        for k in "ab":
            require(
                historical[p["id"], p["stage"], k] == p[k], ("mask changed", p["id"], p["stage"], k)
            )
    print("Matched 1400 historical response masks")


def analyze(folder, dest, group):
    dest.mkdir()
    raw = folder / group
    manifest = lab.load(raw / "manifest.json.gz")
    require(
        manifest["jobs"] == list(design(group)) and not lab.load(raw / "failures.json"),
        "incomplete grid",
    )
    require(
        manifest["source"]["NERVA_Modell/research/separation/PLAN.md"] == checksum(HERE / "PLAN.md"),
        "plan drift",
    )
    rows, ids, probes, costs = [], [], [], []
    writer = None
    with gzip.open(dest / "windows.csv.gz", "wt", newline="", compresslevel=5) as f:
        for spec in design(group):
            record = lab.load(raw / (spec["id"] + ".json.gz"))
            row, cells, windows, checks = summarize(spec, record)
            rows.append(row)
            ids.append(cells)
            probes.extend(checks)
            costs.append(dict(id=spec["id"], **record["cost"]))
            if writer is None:
                writer = csv.DictWriter(f, list(windows[0]), lineterminator="\n")
                writer.writeheader()
            writer.writerows(windows)
    if group == "reference":
        reference(probes)
    for name, data in (("runs", rows), ("identities", ids), ("probes", probes), ("resources", costs)):
        write(dest / (name + ".csv.gz"), data)
    lab.save(dest / "manifest.json.gz", manifest)
    print(group, len(rows), "sessions", len(probes), "probe pairs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("raw", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("group")
    args = parser.parse_args()
    analyze(args.raw, args.dest, args.group)
