"""Form typed expressions by applying recalled operations to new measurements."""
from functools import lru_cache
from itertools import product

from .. import language
from ..engine import digest
from . import bench, relations, session
from .grammar import NUMBERS, LISTS
from .learner import learn, recall


class Compose:
    max_depth = 3

    def __init__(self, library):
        self.binary = {k: v for k, v in library.items() if session.TYPES[k] == NUMBERS}
        self.reducers = {k: v for k, v in library.items() if session.TYPES[k] == LISTS}

    def columns(self, cost):
        if cost == 0:
            return (0, 1, 2)
        return tuple((op, a, b) for i in range(cost)
                     for op, a, b in product(("+", *self.binary), self.columns(i),
                                             self.columns(cost - i - 1)))

    def layer(self, depth):
        if depth == 0:
            return tuple(("first", i) for i in range(3))
        reducers = ("first", "last", "sum", *self.reducers)
        return tuple(product(reducers, self.columns(depth - 1)))

    @lru_cache(maxsize=16384)
    def column(self, term, row):
        if isinstance(term, int):
            return row[term]
        op, a, b = term
        x, y = self.column(a, row), self.column(b, row)
        return x + y if op == "+" else language.number(self.binary[op], (x, y))

    def evaluate(self, program, rows):
        op, expr = program
        values = [self.column(expr, tuple(row)) for row in rows]
        if op == "first":
            return values[0]
        if op == "last":
            return values[-1]
        if op == "sum":
            return sum(values)
        return language.sequence(self.reducers[op], values)


def experiments():
    import random
    rng = random.Random(217015)
    return [tuple(tuple(rng.randrange(4) for _ in range(3))
                  for _ in range(2 + i % 3)) for i in range(16)]


def extend(revised):
    knowledge = session.library(revised)
    return dict(parent=digest(revised),
                implications=relations.induce(relations.observe()),
                composite=learn(Compose(knowledge), experiments(), bench.stacks))


def recover(revised, extension):
    if digest(revised) != extension["parent"]:
        raise ValueError("the composite refers to a different training session")
    space = Compose(session.library(revised))
    return space, recall(space, extension["composite"])


if __name__ == "__main__":
    from pathlib import Path
    import json
    import sys

    prior, output = map(Path, sys.argv[1:])
    result = extend(json.loads(prior.read_text()))
    session.write_new(output, result)
    print(result["composite"]["selected"], result["composite"]["expansions"])
