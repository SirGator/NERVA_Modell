"""Intervene on a disposable, untrained copy after the second visual rule has been practiced."""

from sensory_organization.trials import digest

from .cohort import batches, run
from .question_confirmation import designs as baseline
from .question_memory import SEEDS, capture, check
from .question_memory import report as answers
from .question_rates import REVISION

LIMITS = {
    "control": None,
    **{f"q{i}": {"question": i / 100} for i in [40, 55, 70, 85, 100, 115, 130]},
    "gate": {"gate": 1.075},
    "prediction": {"prediction": 1.0},
    "both": {"gate": 1.075, "prediction": 1.0},
}


def designs():
    base = baseline()
    return {
        f"{arm}-{name}": base["physical-" + arm] | {"retrieval": caps}
        for arm in ("source", "threshold", "target")
        for name, caps in LIMITS.items()
    }


def same_practice(rows):
    for _, block in batches(rows):
        signatures = {}
        for row in block:
            meta = row["description"]
            k = meta["name"].split("-")[0]
            for w, record in enumerate(row["records"]):
                z = record["response"]
                if (
                    "exchange" in z
                    or "retrieval" in z
                    and z["retrieval"]["boundary"]["step"] != 288
                ):
                    raise ValueError("unapproved change of state")
                common = {k: v for k, v in z.items() if k not in ("retrieval", "tests")}
                d = digest(common)
                if signatures.setdefault((w, k), d) != d:
                    raise ValueError("practice or training state changed before retrieval")
            yield row


def report(rows):
    return answers(same_practice(rows))


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
