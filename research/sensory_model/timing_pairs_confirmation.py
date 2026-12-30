"""Confirm the direction of local learning effects at two inhibitory strengths."""

from .cohort import run
from .orienting import capture, check, describe
from .timing_pairs import REVISION
from .timing_pairs import designs as survey

SEEDS = list(range(31500, 31520))
MODES = ("nominal", "lead22", "split22", "abort2")
NAMES = ("h4", "input", "fixed", "silent", "together", "h1", "h16", "both12", "both13", "fixed13")


def designs():
    base = survey()
    return {k: base[k] | {"modes": list(MODES)} for k in NAMES}


def decisions(starts):
    def effect(a, b, *, alarm=False):
        mode, field = ("abort2", "triggered") if alarm else ("lead22", "timely")
        sign = -1 if alarm else 1
        values = [
            sign * (round(s[a][mode][field] * 156) - round(s[b][mode][field] * 156))
            for s in starts.values()
        ]
        return {"gain": sum(values), "wins": sum(v > 0 for v in values)}

    def verdict(tests, points=10, wins=16):
        enough = all(
            t["gain"] * 100 >= points * 156 * len(starts) and t["wins"] >= wins
            for t in tests.values()
        )
        return {"comparisons": tests, "passed": enough}

    return {
        "plasticity": verdict(
            {
                k + suffix: effect("h4", k, alarm=bool(suffix))
                for k in ("input", "silent")
                for suffix in ("", "_abort")
            }
        ),
        "spacing": verdict({"together": effect("h4", "together")}, 3, 15),
        "partition": verdict({"h16": effect("h1", "h16")}, 3, 15),
        "inhibition": verdict(
            {"gain10": effect("h4", "fixed"), "gain13": effect("fixed13", "both13")}
        ),
    }


def report(rows):
    x = describe(rows)
    if list(x["starts"]) != list(map(str, SEEDS)) or set(x["means"]) != set(NAMES):
        raise ValueError("unexpected confirmation cohort")
    return x | {"decisions": decisions(x["starts"])}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
