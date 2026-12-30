"""Identify the slower cells independently and check unit gain against archived local measurements."""

from argparse import ArgumentParser
from pathlib import Path

from sensory_organization.trials import read

from .audit_question_layout import ROOT
from .audit_question_layout import audit as inspect
from .cohort import records


def masks():
    all_ranks = list(range(8))
    lower, upper, even, odd = all_ranks[:4], all_ranks[4:], all_ranks[::2], all_ranks[1::2]
    arms = {
        "unchanged": (all_ranks, all_ranks),
        "uniform": (all_ranks, all_ranks),
        "gate": (all_ranks, []),
        "prediction": ([], all_ranks),
        "low": (lower, lower),
        "high": (upper, upper),
        "opposite": (lower, upper),
        "reverse": (upper, lower),
        "even": (even, even),
        "odd": (odd, odd),
        "interleaved": (even, odd),
        "swapped": (odd, even),
    }
    return {
        k: {
            "gate": sum(2**i for i in g),
            "prediction": sum(2**i for i in p),
            "scale": {"unchanged": 1.0, "uniform": 0.75}.get(k, 0.5),
        }
        for k, (g, p) in arms.items()
    }


def controls(rows, reference):
    old = {}
    for item in reference:
        d = item["description"]
        if d["name"].startswith("legacy-"):
            old[d["seed"], d["name"].split("-")[1]] = item["records"]
    for row in rows:
        meta = row["description"]
        if meta["name"].startswith("unchanged-"):
            pair = old.pop((meta["seed"], meta["name"].split("-")[1]))
            for a, b in zip(row["records"], pair, strict=True):
                x, y = a["response"], b["response"]
                if (
                    x["timed_visual"] != y["timed_visual"] | {"slow": masks()["unchanged"]}
                    or x | {"timed_visual": y["timed_visual"]} != y
                ):
                    raise ValueError("unit gain changed the projected network")
        yield row
    if old:
        raise ValueError("missing unit-gain trials")


def audit(rows, x, retina, glyphs, reference):
    return inspect(controls(rows, reference), x, retina, glyphs, conditions=masks())


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--retina", type=Path, default=ROOT / "retinal-field.jsonl.xz")
    p.add_argument("--glyphs", type=Path, default=ROOT / "glyph-field.jsonl.xz")
    p.add_argument("--reference", type=Path, default=ROOT / "question-layout.jsonl.xz")
    a = p.parse_args()
    print(
        audit(
            records(a.archive),
            read(a.estimates),
            records(a.retina),
            records(a.glyphs),
            records(a.reference),
        )
    )
