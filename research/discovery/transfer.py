"""Read-only scoring on new numbers, objects, lists and combinations."""
from itertools import permutations, product
import json
from pathlib import Path
import random
import sys

from . import language as lang
from .engine import digest, recall
from .reuse import compose, infer, load, pipelines


def score(cases):
    hits = total = 0
    for actual, expected in cases:
        hits += actual == expected
        total += 1
    return dict(correct=hits, total=total)


def graphs(rule):
    nodes = ("red", "tree", "smooth", "hard")
    edges = list(permutations(nodes, 2))
    # Independent semantic test on four properties. Each mask contains all
    # non-reflexive implications true under one assignment.
    masks = []
    for bits in product((False, True), repeat=len(nodes)):
        values = dict(zip(nodes, bits))
        masks.append({(a, b) for a, b in edges if not values[a] or values[b]})
    for relations in lang.conjunctions(edges):
        premise = set(relations)
        expected = set.intersection(*(m for m in masks if premise <= m))
        yield infer(rule, nodes, premise), expected


def evaluate(library, extension):
    if digest(library) != extension["library"]:
        raise ValueError("the two memories do not match")
    pipeline = recall(extension["pipeline"], pipelines(library))
    number = library["quantity"]
    program = library["program"]
    rng = random.Random(20261211)
    sequences = [tuple(rng.randint(-99, 99) for _ in range(n))
                 for n in range(4, 36) for _ in range(16)]
    sequences.extend([(-17,), (-9, -9), (-4, -11, -4), (7, 7, 7)])
    groups = [tuple((rng.randint(4, 20), rng.randint(4, 20)) for _ in range(n))
              for n in range(4, 20) for _ in range(16)]
    return dict(
        example=lang.number(number, (3, 4)),
        quantities=score((lang.number(number, (x, y)), x * y)
                         for x, y in product(range(32), repeat=2) if x >= 4 or y >= 4),
        implication_graphs=score(graphs(library["relations"])),
        lists=score((lang.sequence(program, xs), max(xs)) for xs in sequences),
        empty_list=lang.sequence(program, ()),
        combinations=score((compose(library, pipeline, gs), max(x * y for x, y in gs))
                           for gs in groups),
    )


if __name__ == "__main__":
    result = evaluate(load(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()))
    print(json.dumps(result, indent=2))
