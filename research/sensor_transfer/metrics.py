"""Measure responses on completed histories only. No feedback to the host."""

import argparse
import gzip
from collections import defaultdict
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from ndm_scale.audit import spike_log
from ndm_scale.metrics import classify, write

from .study import HERE, SEEDS, anchor, check, checksum, design, lab, tag


def incoming(t, g, m):
    """Check measured first-hop incidence against the finite counting model."""
    hist = t["histogram"]
    check(len(hist) == 17 and sum(hist) == g["recipients"], "recipient count")
    check(not any(hist[g["k"] + 1 :]), "overfilled field")
    contacts = sum(i * n for i, n in enumerate(hist))
    check(contacts == (16 * m if g["assigned"] else 0), "direct source dose")
    q = t["possible"]
    check(q == sum(hist[3:]) and 3 * q <= contacts, "triple count")
    if g["k"] >= 3:
        check(contacts <= 2 * g["recipients"] + (g["k"] - 2) * q, "mandatory triples")
    check(
        0 <= t["confirmed"] <= min(q, t["selected_spikes"])
        and t["selected_spikes"] <= len(t["secondary"]),
        "target spikes",
    )


def validate(d):
    j = d["job"]
    g = d["geometry"]
    check(d["n"] == 16384 and d["s"] == 1048240, "size")
    check(len(d["ticks"]) == 10 and len(d["probes"]) == 28, "length")
    if j["layout"] == "base":
        check(g["assigned"] == 0 and g["recipients"] == 0, "reference inputs")
    else:
        check(
            (g["assigned"], g["k"], g["recipients"]) == (3840, 16 // j["g"], 240 * j["g"]),
            "allocation",
        )
    check(bool(g["shuffled_sources"]) == j["shuffled"], "shuffle")
    spike_log(dict(d, job=dict(j, n=d["n"])))
    for t in d["ticks"] + d["probes"]:
        for key, dt in (("primary", 2001), ("secondary", 3001), ("prior", 1501)):
            check(t[key] == [i for u, i in t["spikes"] if u == dt and not 242 <= i < 256], "slice")
        check(t["active"] == len({i for _, i in t["spikes"]}), "recruitment")
    for t in d["probes"] + (d["ticks"] if j["frozen"] else []):
        check(not t["changes"] and not t["limited"], "learning during freeze")
    for o, kind in ((0, "ports"), (14, "scattered")):
        check(len(d[kind]) == 7 and len(set().union(*map(set, d[kind]))) == 112, "port layout")
        for i, t in enumerate(d["probes"][o : o + 14]):
            expected = d[kind][i % 7][4 * (i // 7) :]
            check(
                set(t["primary"]) == set(expected) and len(t["primary"]) == len(expected),
                "primary mask",
            )
            incoming(t, g, len(expected))


def paired(data):
    base = data["base-1"]
    for key, d in data.items():
        g = d["geometry"]
        job = d["job"]
        ref = base["geometry"]
        check(
            d["initial_mass"] == base["initial_mass"] and g["degree_hash"] == ref["degree_hash"],
            "capacity",
        )
        check(
            d["ports"] == base["ports"] and d["scattered"] == base["scattered"], "changed stimulus"
        )
        check(
            all(
                (p["charge"], p["pulses"]) == (q["charge"], q["pulses"])
                for p, q in zip(d["probes"], base["probes"])
            ),
            "external charge",
        )
        if job["layout"] == "carry":
            check(
                g["source_hash"] == ref["source_hash"]
                and g["max_out_shift"] == 0
                and g["source_mass"] == ref["source_mass"]
                and d["negative_mass"] == base["negative_mass"],
                "source preservation",
            )
        else:
            check(
                g["target_hash"] == ref["target_hash"] and g["max_in_shift"] == 0,
                "target preservation",
            )
        if job["frozen"]:
            other = data[key.removesuffix("-frozen")]
            check(
                g == other["geometry"] and d["layout_hash"] == other["layout_hash"],
                "frozen mismatch",
            )
        if job["shuffled"]:
            other = data[key.removesuffix("-shuffled")]
            check(
                d["layout_hash"] != other["layout_hash"]
                and d["negative_mass"] == other["negative_mass"],
                "permutation",
            )
            for field in ("common_hash", "slot_sign_hash", "selected_mass", "source_mass"):
                check(g[field] == other["geometry"][field], "shuffle changed " + field)
    check(data["strong-1"]["layout_hash"] == data["carry-1"]["layout_hash"], "different exchange")


def block(d, key, kind, tables):
    start = 0 if kind == "tiles" else 14
    block = d["probes"][start : start + 14]
    labels = dict(key, stimulus=kind)
    full = [set(t["secondary"]) for t in block[:7]]
    correct = 0
    for i, t in enumerate(block[7:]):
        query = set(t["secondary"])
        own, competitor, ok = classify(query, full, i)
        correct += ok
        tables["pairs.csv.gz"].append(
            dict(
                labels,
                channel=i,
                full=len(full[i]),
                partial=len(query),
                own=own,
                competitor=competitor,
                correct=ok,
            )
        )

    def total(field):
        return sum(t[field] for t in block)

    return dict(
        labels,
        correct=correct,
        pairs=7,
        probes=14,
        first=sum(len(t["primary"]) for t in block),
        second=sum(len(t["secondary"]) for t in block),
        silent=sum(not t["secondary"] for t in block),
        full_codes=len(set(map(frozenset, full))),
        possible=total("possible"),
        selected=total("selected_spikes"),
        with_three=total("confirmed"),
        positive=total("selected_positive"),
        negative=total("selected_negative"),
        max_contact=max(t["max_selected"] for t in block),
        max_rest=max(t["max_rest"] for t in block),
        min_threshold=min(
            (t["min_threshold"] for t in block if t["min_threshold"] is not None), default=None
        ),
        refractory=total("refractory"),
        receptor_dose=total("charge"),
        synaptic_dose=total("abs_charge"),
        spikes=sum(len(t["spikes"]) for t in block),
        arrivals=total("arrivals"),
    )


def summary(rows):
    sums = (
        "correct",
        "pairs",
        "probes",
        "first",
        "second",
        "silent",
        "possible",
        "selected",
        "with_three",
        "spikes",
        "arrivals",
        "refractory",
    )
    return dict(
        sessions=len(rows),
        **{k: sum(r[k] for r in rows) for k in sums},
        min_hits=min(r["correct"] for r in rows),
        max_hits=max(r["correct"] for r in rows),
        max_contact=max(r["max_contact"] for r in rows),
        max_rest=max(r["max_rest"] for r in rows),
        min_threshold=min(
            (r["min_threshold"] for r in rows if r["min_threshold"] is not None), default=None
        ),
        median_synaptic=median(r["synaptic_dose"] for r in rows),
        median_assigned=median(r["positive"] - r["negative"] for r in rows),
    )


def verdict(scores):
    count = scores["carry-1"]
    ref = scores["base-1"]
    control = scores["carry-1-shuffled"]
    return {
        "hits": count,
        "base": ref,
        "shuffle": control,
        "frozen": scores["carry-1-frozen"],
        "gate": count >= 4 and count - ref >= 2 and count - control >= 2,
    }


def process(stage, archive, tables):
    jobs = design(stage)
    check(archive["manifest"]["jobs"] == jobs and set(archive["records"]) == set(jobs), "job list")
    groups = defaultdict(dict)
    for name, j in jobs.items():
        r = archive["records"][name]
        d = r["data"]
        check(r["job"] == d["job"] == j and lab.digest(d) == r["sha"], "record")
        check(r["cost"]["exit"] == 0 and 0 < r["cost"]["peak_kib"] <= 1600 * 1024, "cost")
        validate(d)
        tables["costs.csv"].append(dict(stage=stage, key=name, sha=r["sha"], **r["cost"]))
        if name == "anchor":
            anchor(d)
            continue
        groups[j["seed"], j["family"]][tag(j)] = d
    aggregates = defaultdict(list)
    for (seed, family), data in groups.items():
        paired(data)
        key = {"stage": stage, "seed": seed, "family": family}
        scores = {}
        for arm, d in data.items():
            label = dict(key, arm=arm)
            ticks = d["ticks"]
            tables["sessions.csv"].append(
                dict(
                    label,
                    layout=d["layout_hash"],
                    weight=d["initial_mass"],
                    negative=d["negative_mass"],
                    **d["geometry"],
                    loop_spikes=sum(len(t["spikes"]) for t in ticks),
                    loop_activity=sum(t["active"] for t in ticks) / (10 * d["n"]),
                    actions=sum(t["issued"] is not None for t in ticks),
                    **{
                        f: sum(t[f] for t in ticks)
                        for f in ("changes", "limited", "charge", "abs_charge", "arrivals")
                    },
                )
            )
            for kind in ("tiles", "scattered"):
                record = block(d, label, kind, tables)
                aggregates[arm, kind].append(record)
                tables["blocks.csv"].append(record)
                if kind == "tiles":
                    scores[arm] = record["correct"]
        tables["gates.csv"].append(dict(key, **verdict(scores)))
    for (arm, kind), rows in sorted(aggregates.items()):
        tables["summary.csv"].append(dict(stage=stage, arm=arm, stimulus=kind, **summary(rows)))


def load_run(folder, stage):
    p = folder / stage
    check(not lab.load(p / "failures.json"), "failed cases in " + stage)
    return {
        "manifest": lab.load(p / "manifest.json.gz"),
        "records": {k: lab.load(p / (k + ".json.gz")) for k in design(stage)},
    }


def read(path):
    return gzip.decompress(path.read_bytes()) if path.suffix == ".gz" else path.read_bytes()


def audit(folder, collect=None, replay=None):
    tables = defaultdict(list)
    binary = None
    for stage in SEEDS:
        path = folder / (stage + ".json.gz")
        if collect:
            run = load_run(collect, stage)
            lab.save(path, run)
        archive = lab.load(path)
        if binary is not None:
            check(binary == archive["manifest"]["binary"], "different host")
        binary = archive["manifest"]["binary"]
        process(stage, archive, tables)
        if replay:
            current = load_run(replay, stage)
            for key, rec in archive["records"].items():
                check(rec["data"] == current["records"][key]["data"], "replay mismatch " + key)
    hashes = {
        p.name: checksum(p)
        for p in (
            HERE / "metrics.py",
            HERE / "study.py",
            HERE / "test_metrics.py",
            HERE / "charge.py",
            HERE / "CHARGE.md",
            HERE / "verify.sh",
        )
    }
    if collect:
        lab.save(folder / "analysis.json", hashes)
    check(lab.load(folder / "analysis.json") == hashes, "analysis sources")
    with TemporaryDirectory() as tmp:
        for name, rows in tables.items():
            if collect:
                write(folder, name, rows)
            write(Path(tmp), name, rows)
            check(read(folder / name) == read(Path(tmp) / name), "table mismatch " + name)
    print("verified launches", len(tables["costs.csv"]))
    print(*tables["gates.csv"], sep="\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--collect", type=Path)
    p.add_argument("--replay", type=Path)
    p.add_argument("--folder", type=Path, default=HERE / "results")
    args = p.parse_args()
    if args.collect:
        args.folder.mkdir(exist_ok=True, parents=True)
    audit(args.folder, args.collect, args.replay)
