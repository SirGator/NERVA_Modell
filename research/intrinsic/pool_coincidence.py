"""H117. Offline local spike and weight contrasts on unaltered H114 histories."""
import argparse
from collections import Counter
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from observatory import journal
from .audit import require
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .hundred_controls import change, memory_limit, ROOT
from .long_audit import checked_lines
from .pool_build import generate, hashes, compile_models, N, PROGRAMS
from .terminal_audit import PORTS, read

WIDTHS = dict(original=128, random=256, aligned=256, shifted=256)
LABELS = {0: "neither", 8: "joint", 10: "copy", 12: "transient", 14: "either", 15: "background"}


def tables(path, coverage):
    require(coverage["ports"] == list(PORTS), "port order")
    ids = []
    for group, n in WIDTHS.items():
        p = path/(group+".bin")
        require(journal.fingerprint(p) == coverage["coverage"][group]["sha256"], "H116 provenance")
        arr = np.fromfile(p, dtype="<u4").reshape(len(PORTS), n)
        require(arr.max() < N and np.unique(arr).size == arr.size, "invalid IDs")
        ids.append(arr)
    return np.concatenate(ids, axis=1)


def instrument(root, ids):
    files = generate(root, "mixed")
    require(hashes(files) == read(root/"study.json")["records"]["mixed"]["sources"], "H114 source")
    files["hundred/coincidence.rs"] = (ROOT/"examples/hundred/coincidence.rs").read_text()
    for name in PROGRAMS:
        prefix = (f'const FIXED: bool = {str(name == "hold").lower()};\n'
                  f'static PROBES: [[usize; {ids.shape[1]}]; P] = {journal.compact(ids.tolist())};\n'
                  'include!("hundred/coincidence.rs");\n')
        text = files[name+".rs"]
        text = change(text, "struct Batch<'a> {", prefix+"struct Batch<'a> {")
        text = change(text, "            let regions = thread::scope(|scope| {",
                      """            let (probes, checks) = forks(&self.cells, &batch);
            let regions = thread::scope(|scope| {""")
        text = change(text, "            std::mem::swap(&mut self.previous, &mut self.next);",
                      """            for (i, expected) in checks {
                assert_eq!(self.cells[i], expected);
            }
            std::mem::swap(&mut self.previous, &mut self.next);""")
        files[name+".rs"] = change(text, 'json!({"planes":planes', 'json!({"probes":probes,"planes":planes')
    return files


def result(ref, ids, key, probes, group, fixed):
    col = PORTS.index(key)
    require([p[0] for p in probes] == ids.tolist(), "wrong receiver or order")
    expected = ref["t0"]["tables"][group]
    active = [p for p in probes if p[1]+p[2]]
    require(len(active) == expected["cells"][col] and sum(p[1]+p[2] for p in active) ==
            expected["pulses"][col] and sum(bool(p[1] and p[2]) for p in active) == expected["both"][col],
            "H116 contact mismatch")
    require(all(p[3] in LABELS and (p[1]+p[2] or p[3] in (0, 10, 15)) and
                (not p[4] or (p[3] == 8 and not fixed)) for p in probes), "unexpected response")
    return dict(responses=dict(Counter(LABELS[p[3]] for p in active)),
                changed=sum(p[4] for p in active), active=active)


def measure(root, source, out):
    memory_limit(100_000_000)
    folder = root/"train"
    meta, audit, cov = read(folder/"meta.json"), read(folder/"audit.json"), read(source/"coverage.json")
    require(audit["replayed"] and cov["training"] == audit["manifest_sha256"] ==
            journal.fingerprint(folder/"meta.json") and not out.exists(), "archive or destination")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    events = {x["i"]: x for x in cov["events"]}
    ids = tables(source, cov)
    files = instrument(root, ids)
    data, endpoints, peak = [], [], 0
    with TemporaryDirectory() as work:
        tmp = Path(work)
        compile_models(tmp, files)
        path, dest = tmp/"frame.ppm", tmp/"after.nvm"
        for run in meta["runs"]:
            if run["arm"] not in ("mixed", "frozen"):
                continue
            fixed = run["arm"] == "frozen"
            binary = tmp/("hold" if fixed else "balanced")
            guard = budget(folder, N, sizes(binary), peak)
            start = root/run["old"]
            require(run["count"] == 64 and journal.fingerprint(start) == run["before"], "checkpoint")
            with process(binary, N, start, dest, expected_tick=run["tick"]) as (info, query):
                for i in range(run["first"], run["first"]+run["count"]):
                    r = rows[i]
                    journal.restore_frame(folder, r["sensor"], path)
                    net = query(path, r["executed"])
                    probes = [b.pop("probes") for b in net["bins"]]
                    require(exact(net, r["net"]) and not any(probes[1:]) and
                            len(probes[0]) == ids.shape[1]*len(r["executed"]), "original replay mismatch")
                    if not r["executed"]:
                        continue
                    key, = r["executed"]
                    ref = events[i-1-128*fixed]
                    require(ref["key"] == key and r["role"] == "own", "unmatched action")
                    offset, groups = 0, {}
                    for group, n in WIDTHS.items():
                        group_slice = slice(offset, offset+n)
                        groups[group] = result(ref, ids[PORTS.index(key), group_slice], key,
                                               probes[0][group_slice], group, fixed)
                        offset += n
                    data.append(dict(i=i, key=key, arm=run["arm"], groups=groups))
            require(journal.fingerprint(dest) == run["after"] and info["peak"] < guard["reserve"], "end state")
            dest.unlink()
            peak = max(peak, info["peak"])
            endpoints.append(run["after"])
            print("verified", run["save"], flush=True)
    require(len(endpoints) == 4 and len(data) == 34 and len(events) == 17, "experiment count")
    for arm in ("mixed", "frozen"):
        for name in WIDTHS:
            gs = [v["groups"][name] for v in data if v["arm"] == arm]
            require(len(gs) == 17, "number of copies")
            counts = sum((Counter(g["responses"]) for g in gs), Counter())
            print(arm, name, counts, "keys", sum("joint" in g["responses"] for g in gs),
                  "weights", sum(g["changed"] for g in gs))
    journal.store(out, dict(training=cov["training"], tables=journal.fingerprint(source/"coverage.json"),
                            plan=journal.fingerprint(Path(__file__).with_name("H117.md")), programs=hashes(files),
                            endpoints=endpoints, peak=peak, events=data))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    for a in ("archive", "source", "output"):
        cli.add_argument(a, type=Path)
    args = cli.parse_args()
    measure(args.archive.resolve(), args.source.resolve(), args.output.resolve())
