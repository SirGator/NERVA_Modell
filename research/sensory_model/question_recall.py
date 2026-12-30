"""Cross the initial association with identical later practice and a disposable final projection."""

from collections import Counter
from itertools import product

from sensory_organization.trials import digest

from .cohort import batches, run
from .question_confirmation import designs as baseline
from .question_memory import capture, check
from .question_memory import report as answers
from .question_rates import REVISION

SEEDS = list(range(31370, 31394))
ARMS = ("target", "threshold")
ORDERS = ("original", "flip")
HISTORIES = ("previous", "opposite")
MODES = ("control", "q130")


def designs():
    base = baseline()
    return {
        f"{arm}-{order}-{history}-{mode}": base["physical-" + arm]
        | {
            "layout": "legacy",
            "flip": order == "flip",
            "program": "SSNNNN" if history == "previous" else "NNNNNN",
            "retrieval": None if mode == "control" else {"question": 1.3},
        }
        for arm, order, history, mode in product(ARMS, ORDERS, HISTORIES, MODES)
    }


def same_training(rows):
    for _, group in batches(rows):
        signatures = {}
        for row in group:
            variant, mode = row["description"]["name"].rsplit("-", 1)
            for w, record in enumerate(row["records"]):
                r = record["response"]
                if "exchange" in r or (mode == "control") == ("retrieval" in r):
                    raise ValueError("unexpected retrieval intervention")
                signed = digest({k: v for k, v in r.items() if k not in ("retrieval", "tests")})
                if signatures.setdefault((variant, w), signed) != signed:
                    raise ValueError("different pre-intervention states")
            yield row


def paired(block, arm, order, field="correct"):
    def read(history, mode, step="288", phase="first"):
        return block[f"{arm}-{order}-{history}-{mode}"]["masks"][step][phase][field]

    original = read("previous", "control", "96")
    opposite = read("opposite", "control", "96")
    before = read("previous", "control")
    after = read("previous", "q130")
    other = read("opposite", "q130")
    b = read("previous", "q130", phase="second")
    other_b = read("opposite", "q130", phase="second")
    eligible = original & opposite & ~before
    returned = eligible & after & other
    return {
        "initial": original,
        "eligible": eligible,
        "before": before,
        "after": after,
        "lost": original & before & ~after,
        "simple": original & ~before & after,
        "returned": returned,
        "new_before": read("previous", "control", phase="second"),
        "new_after": b,
        "joint_before": original & before & read("previous", "control", phase="second"),
        "joint": original & after & b,
        "both": returned & b & other_b,
    }


def summarize(starts):
    totals = {}
    counts = {}
    for n, block in starts.items():
        counts[n] = {}
        for arm, order in product(ARMS, ORDERS):
            for field in ("correct", "transfer", "internal"):
                masks = paired(block, arm, order, field)
                numbers = {k: v.bit_count() for k, v in masks.items()}
                for key in [arm, f"{arm}-{order}"]:
                    totals.setdefault(key, {}).setdefault(field, Counter()).update(numbers)
                if field == "correct":
                    counts[n][arm] = counts[n].get(arm, 0) + numbers["returned"]
                    for i, view in enumerate(("zoom2", "joint", "bold")):
                        rows = {k: ((v >> (6 * i)) & 63).bit_count() for k, v in masks.items()}
                        totals.setdefault(f"{arm}-{view}", {}).setdefault(field, Counter()).update(
                            rows
                        )
    return {"totals": totals, "counts": counts}


def report(rows):
    data = answers(same_training(rows))
    return data | summarize(data["starts"])


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
