"""Test equal-mass visual donor profiles without altering either developmental line."""

import argparse
from pathlib import Path

from . import intrinsic_peer as peer
from . import journal
from . import line_information as info
from . import rate_information as rate
from .line_evidence import check
from .line_history import read

RESULT = Path(__file__).with_name("intrinsic-profiles.json.gz")
MODES = ("active", "off", "visual", "rotated", "per_target", "global", "reverse")


def summarize(panel, observations):
    result = {"panel": panel, "rows": {}}
    for arm, raw in observations.items():
        rate.check_frozen(raw)
        check(raw["framework"] == panel["framework"], "other framework")
        for i, pair in enumerate(raw["pairs"]):
            for conditions in pair["responses"]:
                check(set(conditions) == set(MODES), "missing matched condition")
                for name, r in conditions.items():
                    check(len(r["windows"]) == info.LAGS, "missing window")
                    for lag, w in enumerate(r["windows"]):
                        check(
                            w["end"] == (peer.OFFSET + 2 * i + 3 + lag) * 50000
                            and not any(w[k] for k in ("changes", "copies", "formed", "removed")),
                            "mismatched timing or learning",
                        )
                    check(
                        r["transfer"][::2] == ([0, 0] if name in ("active", "off") else [1024, 0]),
                        "unmatched transfer",
                    )
        ref, _ = rate.core_readout(raw, panel, "active")
        rows = {}
        for name in MODES:
            train, test = rate.core_readout(raw, panel, name)
            votes = info.classify(train, test)
            rows[name] = {
                "votes": votes,
                "fixed": info.classify(ref, test),
                "counts": test.sum(axis=-1).tolist(),
                "nonzero": int((test > 0).any(axis=(0, 1)).sum()),
            }
        result["rows"][arm] = rows
    return result


def verify(data):
    old = read(peer.RESULT)
    peer.verify(old)
    check(
        old["panel"] | {"binary": data["panel"]["binary"]} == data["panel"],
        "changed panel or models",
    )
    check(set(data["rows"]) == set("AB"), "missing reciprocal transfer")
    for arm, rows in data["rows"].items():
        check(set(rows) == set(MODES) and rows["active"] == rows["off"], "incomplete controls")
        for name, row in rows.items():
            check(
                len(row["counts"]) == rate.SIZE
                and 0 <= row["nonzero"] <= 256
                and all(len(c) == 2 and min(c) >= 0 for c in row["counts"])
                and all(
                    len(row[k]) == rate.SIZE
                    and all(len(p) == 2 and set(p) <= {0, 1} for p in row[k])
                    for k in ("fixed", "votes")
                ),
                "invalid scores",
            )
            if name in ("active", "off", "visual", "rotated"):
                baseline = old["recipients"][arm][name]
                check(
                    row["votes"] == baseline["votes"]
                    and row["fixed"] == baseline["fixed_votes"]
                    and row["counts"] == baseline["core_test"],
                    "changed reference",
                )


def show(data):
    verify(data)
    print("recipient profile spikes active_cells correct fixed swap_tail_vs_visual")
    for arm, rows in data["rows"].items():
        for name, r in rows.items():
            print(
                arm,
                name,
                sum(map(sum, r["counts"])),
                r["nonzero"],
                info.stats(r["votes"])["correct"],
                info.stats(r["fixed"])["correct"],
                info.paired_gain(rows["visual"]["votes"], r["votes"])["swap_tail"],
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", nargs=2, type=Path, metavar=("ROOT", "PILOT"))
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    if args.build:
        peer.build()
    if args.collect:
        root, path = args.collect
        data = summarize(*peer.measure(root, path / str(peer.OFFSET), visual_controls=True))
        verify(data)
        journal.store(RESULT, data)
    show(read(RESULT))
