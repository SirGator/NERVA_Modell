"""Identify the demonstrated side from physical events and verify old and reversed choices."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from statistics import mean

from sensory_organization.audit_temporal import assert_equal, input_bits, observed
from sensory_organization.trials import read

from .audit_omission import joint
from .audit_retention import reread


def activity(outputs):
    totals = []
    for start in range(0, len(outputs[0]["training"]), 48):
        active = Counter()
        for result in outputs:
            for t in result["training"][start : start + 48]:
                ev = observed(t)
                paired = (ev.get(6201, 0) >> 128) & 0xFFFFFFFF
                _, a, b = input_bits(ev)
                if bool(a) == bool(b) or paired.bit_count() not in (0, 8):
                    raise ValueError("unbalanced teaching input")
                for time, x in ev.items():
                    onset = x >> 192
                    early = (onset & 65535).bit_count()
                    late = (onset >> 16 & 65535).bit_count()
                    if time == 7401:
                        active["paired" if paired else "unpaired"] += early if a else late
                        active["opposite"] += late if a else early
                    else:
                        active["else"] += early + late
        totals.append(
            {
                "taught": active["paired"],
                "unpaired": active["unpaired"],
                "other": active["opposite"],
                "off_time": active["else"],
            }
        )
    return totals


def inverted_transfer(outputs):
    # Consecutive groups of four presentations reverse the sign order and the question.
    passed = 0
    for start in range(240, 276, 4):
        ok = True
        for w, result in enumerate(outputs):
            for i, t in enumerate(result["tests"][start : start + 4]):
                ev = observed(t)
                _, a, b = input_bits(ev)
                correct = a if w != i % 2 else b
                ok = ok and (ev.get(7901, 0) >> 480) % 2**128 == correct
        passed += ok
    return passed / 9


def audit(rows, x, seeds=None):
    if seeds is not None and set(x["starts"]) != set(map(str, seeds)):
        raise ValueError("wrong starting networks")
    counts = Counter()
    todo = {(s, k) for s in x["starts"] for k in x["means"]}
    training = {}
    for row in rows:
        meta = row["description"]
        n, k = str(meta["seed"]), meta["name"]
        todo.remove((n, k))
        outputs = [r["response"] for r in row["records"]]
        result = reread(row, counts)
        result["reverse_inside"] = joint(row, reverse=True)["exact"]
        result["reverse_transfer"] = inverted_transfer(outputs)
        assert_equal(result, x["starts"][n][k])
        training.setdefault(n, {})[k] = activity(outputs)
        counts["blocks"] += len(training[n][k])
    if todo or not counts["blocks"] or training != x["training"]:
        raise ValueError("missing runs or mismatched practice signals")
    for k, out in x["means"].items():
        fields = {m: mean(s[k][m] for s in x["starts"].values()) for m in out}
        assert_equal(fields, out)
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(read(a.archive), read(a.estimates), range(30691, 30695)))
