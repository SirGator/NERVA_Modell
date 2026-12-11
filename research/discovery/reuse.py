"""Compose stored operations without consulting the environments or Lean."""
from itertools import permutations, product
import json
from pathlib import Path

from . import language as lang
from .engine import recall


def load(path):
    saved = json.loads(Path(path).read_text())
    return {
        "quantity": recall(saved["quantity"], lang.arithmetic()),
        "relations": recall(saved["relations"], lang.conjunctions(lang.FEATURES)),
        "program": recall(saved["program"], lang.sequences()),
    }


def infer(rule, nodes, relations):
    """Apply the recalled clause until no new directed edges can be derived."""
    known = set(relations)
    triples = list(permutations(nodes, 3))
    while True:
        before = len(known)
        for t in triples:
            if all((t[i], t[j]) in known for i, j in rule):
                known.add((t[0], t[2]))
        if len(known) == before:
            return known


def pipelines(library):
    maps = ["x", "y", "+"]
    reducers = ["first", "last", "sum"]
    if "quantity" in library:
        maps.append("quantity")
    if "program" in library:
        reducers.append("program")
    return list(product(maps, reducers))


def compose(library, program, groups):
    mapping, reduction = program
    def transform(x, y):
        if mapping == "quantity":
            return lang.number(library[mapping], (x, y))
        return {"x": x, "y": y, "+": x + y}[mapping]
    values = [transform(*xy) for xy in groups]
    if reduction == "program":
        return lang.sequence(library[reduction], values)
    return {"first": values[0], "last": values[-1], "sum": sum(values)}[reduction]
