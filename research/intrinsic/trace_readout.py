"""H141. Passive, label-blind L1 comparisons between the two recorded instructions."""
import argparse
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import trace_study as lab, trace_replay, long_audit as history, terminal_audit as k

FIELDS = ("receptor", "local", "core", "motor_arrivals", "motor", "choice")


def channel(row, name):
    """Sparse nonnegative vectors. The key denotes a coordinate, not a feature value."""
    net = row["net"]
    if name == "receptor":
        return {(t, c): n for t, tick in enumerate(net["visual_trace"]) for c, n in tick if n}
    if name == "local":
        return dict.fromkeys(net["local"]["active"], 1)
    if name == "choice":
        return dict.fromkeys(net["keys"], 1)
    require(name in ("core", "motor_arrivals", "motor"), "unknown channel")
    return {(t, c): n for t, tick in enumerate(net["bins"]) for c, n in enumerate(tick[name]) if n}


def l1(a, b):
    # L1 distance equals the total mass less twice the common mass.
    if len(a) > len(b):
        a, b = b, a
    return sum(a.values()) + sum(b.values()) - 2*sum(min(n, b[j]) for j, n in a.items() if j in b)


def assign(matrix, ids):
    results = []
    for i in ids:
        best = min(matrix[i][j] for j in ids)
        near = [j for j in ids if matrix[i][j] == best]
        results.append(near[0] if len(near) == 1 else None)
    hit = sum(i == j for i, j in zip(ids, results, strict=True))
    tie = results.count(None)
    return dict(correct=hit, wrong=len(ids)-tie-hit, tie=tie, mean=(len(ids)-tie)/len(ids),
                nearest=[k.PORTS[i] if i is not None else None for i in results])


def paired(left, right, clean):
    require(len(left) == len(right) == 26, "alphabet")
    matrix = [[l1(a, b) for b in right] for a in left]
    out = dict(matrix=matrix)
    for name, ids in (("all", list(range(26))), ("same_history", clean)):
        if not ids:
            out[name] = None
            continue
        def count(rows):
            return len({frozenset(rows[i].items()) for i in ids})
        out[name] = dict(n=len(ids), distinct=[count(left), count(right)],
                         forward=assign(matrix, ids), reverse=assign(list(zip(*matrix)), ids))
    return out


def evaluate(rows):
    groups = {arm: [rows[(offset+i)*6:(offset+i+1)*6] for i in range(26)]
              for arm, offset in zip(lab.ARMS, (0, 27), strict=True)}
    require(all([g[0]["cue"] for g in groups[arm]] == [[x] for x in k.PORTS[:26]] for arm in lab.ARMS),
            "alphabet order")
    # Retrospective sensitivity analysis. Remove every cue with any own key in either arm.
    clean = [i for i in range(26) if all(not r["sent"] for group in groups.values() for r in group[i])]
    summary = []
    for slot in range(6):
        by_arm = [[group[i][slot] for i in range(26)] for group in groups.values()]
        report = dict(slot=slot, images=[len({r["sensor"] for r in s}) for s in by_arm],
                      copies=[len({tuple(r["executed"]) for r in s}) for s in by_arm])
        if slot >= 2:
            require(all(len({series[i]["sensor"] for i in clean}) <= 1 for series in by_arm),
                    "unmatched post-removal images in the silent group")
        for name in FIELDS:
            a, b = ([channel(r, name) for r in series] for series in by_arm)
            report[name] = paired(a, b, clean)
        summary.append(report)
    return dict(letters=list(k.PORTS[:26]), clean=[k.PORTS[i] for i in clean], slots=summary)


def measure(root, output):
    folder = root/"tests"
    study = lab.verify(root)
    require(not output.exists() and not output.resolve().is_relative_to(root), "private result")
    meta = k.read(folder/"meta.json")
    require(meta.get("completed") and meta["protocol"] == "H141"
            and meta["study"] == journal.fingerprint(root/"study.json"), "source")
    rows = history.checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == 324, "sample size")
    for run, condition in zip(meta["runs"], lab.schedule(), strict=True):
        i = condition[2]*6
        trace_replay.validate(study, run, rows[i:i+6], condition)
    result = evaluate(rows)
    for entry in result["slots"]:
        print(entry["slot"], [(n, entry[n]["all"]["distinct"], entry[n]["all"]["forward"]["correct"],
                              entry[n]["all"]["reverse"]["correct"]) for n in FIELDS], flush=True)
    journal.store(output, dict(manifest=journal.fingerprint(folder/"meta.json"),
                  source=journal.fingerprint(Path(__file__)), **result))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    measure(args.archive.resolve(), args.output.resolve())
