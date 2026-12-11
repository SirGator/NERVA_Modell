"""Write a new memory once. No test cases or Lean output are read here."""
from itertools import product
import json
from pathlib import Path
import sys

from . import language as lang, worlds
from .engine import discover

NUMBER_INPUTS = [(1, 1)] + [xy for xy in product(range(4), repeat=2) if xy != (1, 1)]
LIST_INPUTS = [xs for n in range(1, 4) for xs in product((-2, 0, 1), repeat=n)]


def train():
    rules = lang.conjunctions(lang.FEATURES)
    return {
        "quantity": discover(lang.arithmetic(), NUMBER_INPUTS, lang.number, worlds.boxes),
        "relations": discover(rules, rules, lang.applies, worlds.implication),
        "program": discover(lang.sequences(), LIST_INPUTS, lang.sequence, worlds.last_in_order),
    }


if __name__ == "__main__":
    snapshot = train()
    with Path(sys.argv[1]).open("x") as f:
        json.dump(snapshot, f, indent=2)
        f.write("\n")
    for task, r in snapshot.items():
        print(task, len(r["weights"]) - 1, "->", r["supported"], r["program"])
