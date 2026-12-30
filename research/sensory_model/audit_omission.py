"""Cross-check correct selection and silence on the same pair of images."""

import random
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from sensory_organization.audit_temporal import (
    action,
    assert_equal,
    observed,
    panel,
    scores,
)
from sensory_organization.trials import read

from .audit_selectivity import selected_bits


def cases(row, reverse=False, alternate=False, *, stimuli=None, paired=False):
    d = row["description"]
    seed = d["seed"]
    ports = list(range(4))
    random.Random(f"ports/{seed}").shuffle(ports)
    goals = dict(zip("mixc" if alternate else "imcx", ports, strict=True))
    tasks = list(panel(seed, True)) if stimuli is None else stimuli
    outputs = [x["response"]["tests"] for x in row["records"]]
    rates = defaultdict(list)
    one = defaultdict(list)
    two = defaultdict(list)
    for i in [*range(72, 144), *range(192, 240)]:
        prompt, letters, q = tasks[i]
        single = None in letters
        view = (i - 192) // 16 if single else (i - 72) // 24
        for w, tests in enumerate(outputs):
            events = observed(tests[i])
            pos = int((q == "g") != bool(w)) ^ int(reverse)
            chosen = letters[pos]
            hit = action(events) == goals.get(chosen)
            copy = selected_bits(events, paired) == prompt[pos + 1]
            if single:
                one[view, letters[0] or letters[1]].append((hit, copy))
                rates["quiet" if chosen is None else "present"].append(hit)
                rates["empty" if chosen is None else "routed"].append(copy)
            else:
                two[view, tuple(sorted(letters))].append((hit, copy))
    if len(one) != 12 or len(two) != 18 or any(len(v) != 8 for v in [*one.values(), *two.values()]):
        raise ValueError("unbalanced image tests")
    rates["single"] = [all(a for a, b in trials) for trials in one.values()]
    for (view, (a, b)), trials in two.items():
        scores = trials + one[view, a] + one[view, b]
        rates["full"].append(all(x for x, y in scores))
        rates["exact"].append(all(y for x, y in scores))
    return dict(rates)


def joint(row, reverse=False, alternate=False):
    return {k: mean(x) for k, x in cases(row, reverse, alternate).items()}


def audit(data, estimates):
    totals = Counter()
    todo = {(n, k) for n in estimates["starts"] for k in estimates["means"]}
    for row in data:
        meta = row["description"]
        n, k = str(meta["seed"]), meta["name"]
        todo.remove((n, k))
        record = scores(row, False, totals)
        record["joint"] = joint(row)
        expect = estimates["starts"][n][k]
        if record.keys() != expect.keys():
            raise ValueError("missing trial type")
        for group, values in record.items():
            assert_equal(expect[group], values)
    for k, out in estimates["means"].items():
        for group, values in out.items():
            actual = {m: mean(s[k][group][m] for s in estimates["starts"].values()) for m in values}
            assert_equal(values, actual)
    if todo or not data:
        raise ValueError("missing network")
    return dict(totals)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(read(a.archive), read(a.estimates)))
