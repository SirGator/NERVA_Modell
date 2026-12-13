"""H202. Controlled false image associations at learned local contacts, offline only."""
import argparse
from collections import Counter
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import provisional_contact as p, feedback_contacts as base, terminal_audit as k
from .boundary_feedback import probes, test_contacts as probe
from .local_pattern import D
from .positive_contact import local_response
from .sequence_origin import archive

RULES = ("base", "provisional")


def recover_cell(w, on, a, b):
    """Reuse the H201 update. The two rules have identical weights at every step."""
    x, y = np.zeros((2, D), bool)
    x[a], y[b] = True, True
    cell = p.Provisional(1)
    cell.w[0] = w
    cell.on[0] = on
    require(np.all((0 <= w) & (w <= 4)) and np.all((w >= 2) <= on)
            and np.all(on <= (w > 0)), "invalid initial state")

    def read():
        return {key:[local_response(mask, image) for image in (x, y)]
                for key, mask in zip(RULES, (cell.w[0], cell.on[0]), strict=True)}

    def sequence(fields, mask, copied):
        result = []
        for _ in range(4):
            expected = cell.w[0].copy()
            if copied is not None:
                expected = np.clip(expected + np.where(mask, 1, -1), 0, 4)
            cell.step(fields, copied)
            require(np.array_equal(cell.w[0], expected), "weight mismatch")
            result.append(read())
        if copied is not None:
            require(np.array_equal(cell.w[0], 4*mask) and np.array_equal(cell.on[0], mask),
                    "four observations did not replace state")
        return result

    start = read()
    idle = sequence(b, y, None)
    require(np.array_equal(cell.w[0], w) and np.array_equal(cell.on[0], on)
            and idle == [start]*4, "passive observation changed memory")
    true = sequence(a, x, 0)
    cell.w[0], cell.on[0] = w, on
    false, repair = [], []
    for _ in range(4):
        expected = np.clip(cell.w[0]+np.where(y, 1, -1), 0, 4)
        cell.step(b, 0)
        require(np.array_equal(cell.w[0], expected), "false exposure weight mismatch")
        false.append(read())
        saved = cell.w.copy(), cell.on.copy()
        repair.append(sequence(a, x, 0))
        cell.w[:], cell.on[:] = saved
    require(np.array_equal(cell.w[0], 4*y) and np.array_equal(cell.on[0], y), "four misleading copies")
    return dict(start=start, passive=idle, aligned=true, misleading=false, repair=repair)


def summarize(test):
    require(bool(test), "empty pair collection")
    out = {}
    for rule in RULES:
        def tally(rows):
            return p.counts(row[rule] for row in rows)
        def series(key):
            return [tally(v[key][j] for v in test) for j in range(4)]
        repair = [[tally(v["repair"][i][j] for v in test) for j in range(4)] for i in range(4)]
        first = Counter()
        for v in test:
            responses = [v["misleading"][3], *v["repair"][3]]
            t = next((i for i, z in enumerate(responses) if z[rule][0] >= 8 > z[rule][1]), None)
            first[str(t)] += 1
        out[rule] = dict(start=tally(v["start"] for v in test),
                         passive=series("passive"), aligned=series("aligned"),
                         misleading=series("misleading"), repair=repair, first=dict(first))
    return dict(pairs=len(test), rules=out)


def replay(rows, checkpoints, arm, examples):
    model = p.Provisional()
    pending = ["r"]
    branch = [r for r in rows if r["arm"] == arm]
    require(len(branch) == 136, "training length")
    for i, row in enumerate(branch):
        base.validate(row, arm, i//17, i%17, pending)
        copied = k.PORTS.index(pending[0]) if pending else None
        gate = model.step(row["net"]["local"]["active"], copied)
        require(gate is checkpoints["gates"][i], "different consolidation history")
        pending = row["sent"]
        if i in (67, 135):
            end = checkpoints["endpoints"][str((i+1)//17)]
            require(not pending and base.digest(model.w) == end["weights"] and
                    base.digest(model.on) == end["provisional_state"]["mask"], "different checkpoint")
            for rule, mask in zip(RULES, (model.w, model.on), strict=True):
                expected = end["outcomes"][rule]
                require(all(expected[k] == v for k,v in probe(mask,examples,1).items()), "H201 probe mismatch")
    matched = sorted(set.intersection(*(set(end["outcomes"][key]["correct"]) for key in RULES)))
    records = {}
    for a in matched:
        i = k.PORTS.index(a)
        for b in sorted(examples.keys() - {a}):
            entry = recover_cell(model.w[i], model.on[i], examples[a], examples[b])
            for rule in RULES:
                scores = end["outcomes"][rule]["letters"]
                require(entry["start"][rule][0] == scores[a]["drive"], "A drive mismatch")
                # For B, read the cell belonging to A, never the B cell.
                require((entry["start"][rule][1] >= 8) == (a in scores[b]["fired"]), "B response mismatch")
            records[a+b] = entry
    require(len(records) == 25*len(matched), "pair coverage")
    return dict(matched=matched, records=records, totals=summarize(list(records.values())))


def measure(directory):
    ref = directory/"setup-H201/results.json"
    old = k.read(ref)
    examples, digest = probes(directory/"H136")
    require(old["protocol"] == "H201" and old["H136"] == digest and len(examples) == 26 and
            old["source"] == journal.fingerprint(Path(p.__file__)) and
            old["H200"] == journal.fingerprint(directory/"setup-H200/results.json"), "H201 provenance")
    groups, all_pairs = {}, []
    for name in ("H197", "H199"):
        _, audit, rows = archive(directory/name, "train")
        state = old["recordings"][name]
        require(state["training"] == audit["manifest_sha256"] and len(rows) == 272, "recording mismatch")
        for arm in base.ARMS:
            outcome = replay(rows, state["arms"][arm], arm, examples)
            groups[name+"-"+arm] = outcome
            all_pairs.extend(outcome["records"].values())
    return dict(protocol="H202", plan=journal.fingerprint(Path(__file__).with_name("H202.md")),
                source=journal.fingerprint(Path(__file__)), H201=journal.fingerprint(ref),
                H136=digest, groups=groups, totals=summarize(all_pairs))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root, output = args.archive.resolve(), args.output.resolve()
    require(not output.exists() and not args.output.is_symlink() and
            (not output.is_relative_to(root) or output.parent == root/"setup-H202"), "preserve archives")
    data = measure(root)
    output.parent.mkdir(exist_ok=True, parents=True)
    with output.open("x") as stream:
        stream.write(journal.compact(data))
    print(data["totals"]["pairs"], journal.fingerprint(output))
