"""Confirm the two predeclared timing contrasts and both interrupted inputs on new starts."""

from .cohort import run
from .orienting import capture, check, describe
from .time_gate import REVISION
from .time_gate import designs as search

SEEDS = list(range(31450, 31474))
MODES = ("nominal", "lead22", "split22", "sweep22", "lead23", "abort1", "abort2")


def designs():
    variants = search()
    return {k: variants[k] | {"modes": list(MODES)} for k in ("copy", "idle", "fast")}


def decisions(starts):
    def counts(k, mode, field):
        return [round(312 * row[k][mode][field]) for row in starts.values()]

    def above(a, b):
        return sum(10 * (x - y) >= 312 for x, y in zip(a, b, strict=True))

    n = 312 * len(starts)
    normal = counts("copy", "lead22", "identical")
    wins = {k: above(normal, counts(k, "lead22", "identical")) for k in ("idle", "fast")}
    stop = {k: counts("copy", k, "triggered") for k in ("abort1", "abort2")}
    avoided = {k: above(counts("idle", k, "triggered"), v) for k, v in stop.items()}
    return {
        "complete": {
            "identical": sum(normal),
            "wins": wins,
            "passed": 100 * sum(normal) >= 99 * n and min(wins.values()) >= 20,
        },
        "interrupted": {
            "triggered": {k: sum(v) for k, v in stop.items()},
            "wins": avoided,
            "passed": 100 * max(map(sum, stop.values())) <= n and min(avoided.values()) >= 20,
        },
    }


def report(rows):
    x = describe(rows)
    if list(x["starts"]) != list(map(str, SEEDS)) or set(x["means"]) != set(designs()):
        raise ValueError("unexpected confirmation cohort")
    return x | {"decisions": decisions(x["starts"])}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
