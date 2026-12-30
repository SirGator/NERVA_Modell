"""Distinguish changes inside the timing tissue from changes in the six common triggers."""

from collections import Counter
from pathlib import Path

from .cohort import records

NAMES = ("h1", "h2", "h3", "h4", "h6", "h8", "h16", "cut", "wide", "clusters", "layers", "fixed")


def signature(z, mode):
    start = 156 * mode
    return [
        tuple((t, int(code, 16) >> 937) for t, code in trial["events"] if int(code, 16) >> 937)
        for trial in z["tests"][start : start + 156]
    ]


def contrast(rows, mode="split16"):
    panels = {}
    changes = {k: Counter() for k in NAMES}
    for item in rows:
        meta = item["description"]
        n, k = meta["seed"], meta["name"]
        if k not in changes:
            continue
        slot = meta["spec"]["modes"].index(mode)
        a, b = [v["response"] for v in item["records"]]
        panel = signature(a, slot)
        if panel != signature(b, slot) or k in panels.get(n, {}):
            raise ValueError("unexpected dependence on meaning or repeated measurement")
        panels.setdefault(n, {})[k] = panel
        cnt = changes[k]
        cnt["afferent"] += sum(t["changes"][3] for t in a["training"])
        cnt["recurrent"] += sum(t["changes"][4] for t in a["training"])
        cnt["spikes"] += sum(bits.bit_count() for case in panel for _, bits in case)
    if set(panels) != set(range(31440, 31443)):
        raise ValueError("missing timing tissue")
    for p in panels.values():
        for k in NAMES:
            for a, b in zip(p["h4"], p[k], strict=True):
                changes[k]["different"] += int(a != b)
                changes[k]["cases"] += 1
                # Both parts of the prefix end before 1200 µs.
                changes[k]["early"] += int(
                    [x for x in a if x[0] < 1200] != [x for x in b if x[0] < 1200]
                )
    return changes


if __name__ == "__main__":
    path = Path(__file__).parent / "results/time-suppression.jsonl.xz"
    for label, totals in contrast(records(path)).items():
        print(label, dict(totals))
