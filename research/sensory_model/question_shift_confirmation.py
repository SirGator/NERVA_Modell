"""Confirm strict recall and transfer on fresh histories without changing any weights."""

from .cohort import run
from .question_shift import capture, check, metrics
from .question_shift import designs as search
from .question_shift import report as observations

REVISION = "7c16ba41d0981ef997573cc917d73aa3dc6a1e34"
SEEDS = list(range(31530, 31554))
PRIMARY = "g0p55"
CONTROLS = ("g55p0", "g0p65")


def designs():
    return search(
        {
            "target": [
                {"gate": 0.0, "prediction": 0.0},
                {"gate": 0.0, "prediction": 0.55},
                {"gate": 0.55, "prediction": 0.0},
                {"gate": 0.0, "prediction": 0.65},
            ]
        }
    )


def decisions(starts):
    def cases(group, tag, field):
        count = 0
        for order in ("original", "flip"):
            a, b = [group[f"target-{order}-{k}"] for k in ("previous", "opposite")]
            count += metrics(a, b, tag, field)["returned"].bit_count()
        return count

    def test(metric, minimum, control=None):
        diffs = []
        for g in starts.values():
            ref = cases(g, control, metric) if control else 0
            diffs.append(cases(g, PRIMARY, metric) - ref)
        wins = sum(d > 0 for d in diffs)
        count = sum(diffs)
        total = (18 if metric == "transfer" else 36) * len(diffs)
        return {
            "gain": count,
            "cases": total,
            "wins": wins,
            "passed": wins >= minimum and count * (20 if control else 10) >= total,
        }

    controls = {k: test("correct", 12, k) for k in CONTROLS}
    return {
        "recall": test("correct", 16),
        "specificity": {
            "comparisons": controls,
            "passed": all(c["passed"] for c in controls.values()),
        },
        "transfer": test("transfer", 12),
    }


def report(rows):
    x = observations(rows, plans=designs())
    if list(x["starts"]) != list(map(str, SEEDS)):
        raise ValueError("unexpected recall starts")
    return x | {"decisions": decisions(x["starts"])}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
