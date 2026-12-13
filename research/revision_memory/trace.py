"""Export integer readout tables and full candidate correctness masks for Lean."""

import argparse
from pathlib import Path
from capability_lab.experiment import read, signature, check
from corroboration.evaluate import read as load
from event_memory.pairs import labels
from event_memory.trial import SCALE
from response_memory.verify import scaled
from .course import SOURCES, RANKERS, parts, correct
from .policy import verify, resolve, margin
from .passages import answers
from .decision import evidence


def trace(old, root, raw, out):
    with (out / "switches.txt").open("x") as f, (out / "summary.csv").open("x") as csv:
        for index, name in enumerate(SOURCES):
            path = root / name
            data = (
                root / "data"
                if name == "paragraph"
                else old / ("data" if name == "bank" else "free")
            )
            policy = load(path / "use/policy.json")
            check(policy["choice"] == "full", "unexpected reader")
            for part in parts(name):
                cal = part == "cal"
                x, t, y, s, meta = verify(data, path / "tips", path / "net", part, cal)
                check(meta == policy["models"], "policy mismatch")
                picks = resolve(s, t, policy)
                if not cal:
                    doc = read(path / "use" / (part + "_choices.json.gz"))
                    check(
                        picks == doc["choices"] and doc["policy"] == signature(policy),
                        "changed choices",
                    )
                    y = (
                        answers(data, part, x, raw)
                        if name == "paragraph"
                        else labels(data, part, "targets")
                    )
                truth = [correct(name, q, r, a) for q, r, a in zip(x, t, y, strict=True)]
                pos = [name != "paragraph" or a["present"] for a in y]
                for mode in RANKERS if cal else ["full"]:
                    threshold = policy["stats"][mode]["selected"]["boundary"]
                    ids = picks[mode + "_cal"]
                    print(index, part, mode, len(ids), threshold, file=f)
                    hits = switches = won = lost = robust = guard = 0
                    gains = []
                    for i, (current, g, j) in enumerate(zip(s[mode], truth, ids, strict=True)):
                        row = [scaled(v) for v in current]
                        mask = sum(1 << k for k in g)
                        print(i, int(pos[i]), mask, j, *row, file=f)
                        hits += j in g
                        switches += j != 0
                        won += j in g and 0 not in g
                        lost += j not in g and 0 in g
                        values = [row[0] + threshold, *row[1:]]
                        rivals = [v for k, v in enumerate(values) if k != j]
                        robust += not rivals or 10 * (values[j] - max(rivals)) >= SCALE + int(
                            j != 0
                        )
                        b = max(range(len(row)), key=row.__getitem__)
                        d = row[b] - row[0]
                        if b not in g and 0 in g:
                            guard = max(guard, d)
                        if b in g and 0 not in g:
                            gains.append(d)
                    if cal:
                        rule = policy["stats"][mode]["selected"]
                        check(
                            rule["hits"] == hits and rule["switches"] == switches,
                            "calibration mismatch",
                        )
                    print(
                        index,
                        part,
                        mode,
                        len(ids),
                        hits,
                        switches,
                        won,
                        lost,
                        robust,
                        sum(d > guard for d in gains),
                        sep=",",
                        file=csv,
                    )
                if name == "paragraph":
                    with (out / (part + "_accept.txt")).open("x") as a:
                        print(
                            len(x),
                            policy["evidence"]["boundary"],
                            policy["gap"]["boundary"],
                            file=a,
                        )
                        for i, c in enumerate(t):
                            print(
                                i,
                                int(pos[i]),
                                evidence(s["evidence"][i]),
                                margin(c),
                                int(picks["evidence"][i] >= 0),
                                int(picks["gap"][i] >= 0),
                                file=a,
                            )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("old", "root", "raw", "out"):
        p.add_argument(k, type=Path)
    trace(**vars(p.parse_args()))
