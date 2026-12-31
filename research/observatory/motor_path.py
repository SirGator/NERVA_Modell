"""Audit direct motor paths in existing free01 data. No model or guest runs.

Use the four complete guarded segments, plus exactly the first two
non-isolated phases of the next recording as a separately hashed prefix.
The unit is one 50 ms window. Matching standardizes empirical distributions,
not interventions, and the same trajectory supplies all observations.
"""

import argparse
import gzip
import json
import multiprocessing
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from statistics import fmean

from . import journal, partitions
from .line_history import continuation

TARGET = Path(__file__).resolve().parents[1] / "target/motor-path/report.json"
SIZES = (300, 12000, 12000, 12000, 4000)


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def project(headers):
    """The observer samples edges. Merge identical IDs across header strides."""
    edges = {}
    for header in headers:
        initial = header["initial"]
        if (
            len(header["cells"]) != 722
            or header["groups"][9] != 105
            or len(set(header["keys"])) != 105
            or [cell[0] for cell in header["cells"]] != list(range(722))
            or header["cells"] != headers[0]["cells"]
            or header["keys"] != headers[0]["keys"]
            or sum(v[0] for i, v in enumerate(initial["routes"]) if i % 11 == 9) != 105
        ):
            raise ValueError("incomplete or inconsistent motor population")
        for eid, source, target, _, delay in initial["edges"]:
            route = source, target, delay
            if 512 <= target < 617 and edges.setdefault(eid, route) != route:
                raise ValueError("motor projection changed")
    excitatory = {r[0] for r in headers[0]["cells"] if 256 <= r[0] < 512 and not r[5]}
    sources = {src for src, _, _ in edges.values()}
    if (
        len(edges) != 105
        or len(sources) != 105
        or not sources <= excitatory
        or {dst for _, dst, _ in edges.values()} != set(range(512, 617))
        or any(delay != 1000 for _, _, delay in edges.values())
    ):
        raise ValueError("incomplete or non-unique direct motor map")
    return edges


def evidence(root):
    parent = root / "carried"
    meta = journal.validated(parent)
    headers = []
    sources = []
    for number, n in enumerate(SIZES, 1):
        folder = root / "guarded" / f"segment-{number:04d}"
        if number < 5:
            new = continuation(folder, parent, meta, root / "bin/observe", number == 1)
            if new["observations"] != n:
                raise ValueError("unexpected segment length")
        else:
            new = json.loads((folder / "meta.json").read_bytes())
            if (
                Path(new["parent"]) != parent
                or new["parent_hash"] != journal.fingerprint(parent / "meta.json")
                or any(
                    new[k] != meta[k]
                    for k in ("config", "binary", "mode", "steps", "apps", "rest_phases")
                )
            ):
                raise ValueError("broken prefix lineage")
        header = read(folder / "header.json.gz")
        partitions.check_header(new["config"], header)
        if header["offset"] != meta["native"]["offset"] or header["window_us"] != 50000:
            raise ValueError("wrong checkpoint clock")
        headers.append(header)
        sources.append(
            (folder, n, header["offset"], parent, meta["observations"] - 1, new["steps"])
        )
        parent, meta = folder, new
    edges = project(headers[:4])
    if project(headers) != edges:
        raise ValueError("changed projection at segment 5")
    return edges, sources


def check_snapshot(edges, snapshot):
    """Check all additional partial samples, ignoring plastic changes in weight."""
    if sum(v[0] for i, v in enumerate(snapshot["routes"]) if i % 11 == 9) != len(edges):
        raise ValueError("changed projection count")
    for eid, src, dst, _, delay in snapshot["edges"]:
        if (eid in edges or 512 <= dst < 617) and edges.get(eid) != (src, dst, delay):
            raise ValueError("changed motor contact")


def tally(events, end, projected):
    core = direct = 0
    active = set()
    next_arrivals = 0
    next_motor = Counter()
    observed = Counter()
    for t, n in events:
        if not end - 50000 < t <= end:
            raise ValueError("event outside window")
        if 256 <= n < 512:
            core += 1
            if n in projected:
                direct += 1
                active.add(n)
                next_arrivals += t + 1000 > end
        elif 512 <= n < 617:
            (next_motor if t == end else observed)[n - 512] += 1
    return core, direct, len(active), next_arrivals, observed, next_motor


def scan(args):
    edges, (folder, n, offset, parent, last, steps) = args
    sources = {v[0] for v in edges.values()}
    inhibitory = {r[0] for r in read(folder / "header.json.gz")["cells"] if r[5]}
    births = inhibitory_births = removals = 0
    prev = read(parent / "windows" / f"{last}.json.gz")
    if prev["omitted"]:
        raise ValueError("incomplete boundary")
    _, _, _, carry, _, pending = tally(prev["events"], offset * 50000, sources)
    digest = sha256()
    rows = []
    with (folder / "journal.jsonl").open("rb") as stream:
        for i in range(n):
            line = stream.readline()
            digest.update(line)
            r = json.loads(line)
            end = (offset + i + 1) * 50000
            d = read(folder / "windows" / f"{i}.json.gz")
            if (
                not line.endswith(b"\n")
                or r["i"] != i
                or r["phase"] != i // steps
                or r["end"] != end
                or r["start"] != end - 49999
                or not r["identical"]
                or d["omitted"]
                or len(d["events"]) != r["spikes"]
                or len(d["state"]) != 722
                or len(d["growth"]) != r["formed"]
                or len(d["pruned"]) != r["removed"]
                or any(e in edges for e in d["pruned"])
                or any(not (256 <= a < 512 and 256 <= b < 512) for _, a, b in d["growth"])
            ):
                raise ValueError(f"{folder.name}/{i}: incomplete evidence or changed projection")
            births += len(d["growth"])
            inhibitory_births += sum(src in inhibitory for _, src, _ in d["growth"])
            removals += len(d["pruned"])
            if d["structure"] is not None:
                check_snapshot(edges, d["structure"])
            core, direct, active, late, motor, waiting = tally(d["events"], end, sources)
            motor_count = sum(motor.values()) + sum(waiting.values())
            motor.update(pending)
            arrivals = [v for v in d["traffic"] if v[0] % 11 == 9]
            count = sum(v[1] for v in arrivals)
            if (
                core != sum(g[0] for g in r["regions"][1:9])
                or motor_count != r["regions"][9][0]
                or len(r["motor"]) != 105
                or any(motor[k] != v for k, v in enumerate(r["motor"]))
                or count != carry + direct - late
                or any(v[3] for v in arrivals)
            ):
                raise ValueError(f"{folder.name}/{i}: inconsistent counts or delays")
            carry, pending = late, waiting
            rows.append(
                {
                    "phase": r["phase"],
                    "core": core,
                    "direct": direct,
                    "active": active,
                    "arrivals": count,
                    "amplitude": sum(v[2] for v in arrivals),
                    "active_core": sum(g[1] for g in r["regions"][1:9]),
                    "direct_share": direct / core if core else 0,
                    "no_arrivals": int(not count),
                    "motor_current": fmean(n[2] for n in d["state"][512:617]),
                    "motor_threshold": fmean(n[1] for n in d["state"][512:617]),
                    "motor": motor_count,
                    "silent": int(not motor_count),
                    "root_silent": int(not any(r["motor"])),
                }
            )
    if n != SIZES[-1] and digest.hexdigest() != journal.validated(folder)["journal_sha256"]:
        raise ValueError("changed journal")
    return (
        digest.hexdigest(),
        rows,
        {
            "inhibitory": inhibitory_births,
            "excitatory": births - inhibitory_births,
            "removed": removals,
        },
    )


def summarize(rows):
    if not rows:
        return {"windows": 0}
    return {
        "windows": len(rows),
        "range": [min(r["core"] for r in rows), max(r["core"] for r in rows)],
        "silent_count": sum(r["silent"] for r in rows),
        **{k: fmean(r[k] for r in rows) for k in rows[0] if k != "phase"},
    }


def matched(a, b, fields=("phase", "core")):
    """Retain the smaller stratum count as weight. Use every observed outcome within it."""

    def strata(rows):
        result = defaultdict(list)
        for row in rows:
            result[tuple(row[k] for k in fields)].append(row)
        return result

    early, late = strata(a), strata(b)
    shared = {k: min(len(early[k]), len(late[k])) for k in sorted(early.keys() & late.keys())}
    n = sum(shared.values())
    if not n:
        return {"weight": 0}
    metrics = [k for k in a[0] if k != "phase"]

    def means(groups):
        return {
            key: sum(w * fmean(row[key] for row in groups[k]) for k, w in shared.items()) / n
            for key in metrics
        }

    return {
        "fields": fields,
        "weight": n,
        "strata": len(shared),
        "range": [
            min(k[fields.index("core")] for k in shared),
            max(k[fields.index("core")] for k in shared),
        ],
        "early": means(early),
        "late": means(late),
    }


def analysis(data):
    a, b, c, d, prefix = [rows for _, rows, _ in data]
    tail = d[-2000:]
    frames = [q for q in d if q["phase"] != 2]
    frames3 = [q for q in c if q["phase"] != 2]
    contrasts = {
        "2_to_3": ([q for q in b if q["phase"] != 2], frames3),
        "3_to_4": (frames3, frames),
        "4_last_phase_halves": (tail[:1000], tail[1000:]),
        "4_to_5_prefix": (d[:4000], prefix),
        "5_phase0_halves": (prefix[:1000], prefix[1000:2000]),
        "5_phase1_halves": (prefix[2000:3000], prefix[3000:4000]),
    }
    groups = {
        "all_1": a,
        "all_2": b,
        "all_3": c,
        "all_4": d,
        "prefix_5": prefix,
        "4_last_phase_first": tail[:1000],
        "4_last_phase_second": tail[1000:],
        "4_last_phase_silent": [r for r in tail if r["silent"]],
        "4_last_phase_firing": [r for r in tail if not r["silent"]],
    }
    return {
        "segments": [
            {"sha256": digest, "windows": len(rows), "sealed": i < 4, "changes": changes}
            for i, (digest, rows, changes) in enumerate(data)
        ],
        "tail_silent_vs_firing": matched(
            groups["4_last_phase_silent"], groups["4_last_phase_firing"]
        ),
        "summary": {name: summarize(rows) for name, rows in groups.items()},
        "matched": {k: matched(*v) for k, v in contrasts.items()},
        "also_direct": {
            k: matched(*v, fields=("phase", "core", "direct")) for k, v in contrasts.items()
        },
        "also_arrivals": {
            k: matched(*v, fields=("phase", "core", "arrivals")) for k, v in contrasts.items()
        },
        "tail_by_count": {
            lo: [
                summarize([r for r in part if lo <= r["core"] < lo + 10])
                for part in (tail[:1000], tail[1000:])
            ]
            for lo in range(50, 101, 10)
        },
    }


def run(root, workers):
    edges, parts = evidence(root.resolve())
    with ProcessPoolExecutor(
        max_workers=workers, mp_context=multiprocessing.get_context("spawn")
    ) as pool:
        data = list(pool.map(scan, [(edges, p) for p in parts]))
    return {
        "sources": len(edges),
        "mapping_sha256": sha256(journal.compact(sorted(edges.items())).encode()).hexdigest(),
        **analysis(data),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--report", type=Path, default=TARGET)
    args = parser.parse_args()
    report = run(args.root, args.workers)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    journal.store(args.report, report)
    print(args.report)
