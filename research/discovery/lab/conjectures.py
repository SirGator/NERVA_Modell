"""Find short identities that connect different acquired operations."""
from itertools import product
import json
from pathlib import Path
import sys

from .. import language
from ..engine import digest
from .grammar import NUMBERS
from .learner import learn, restore
from .session import TYPES, library, write_new


def parts(expr):
    if not isinstance(expr, tuple):
        return {expr}
    op, a, b = expr
    return {expr, op} | parts(a) | parts(b)


class Equations:
    max_depth = 0

    def __init__(self, saved):
        self.binary = {k: v for k, v in library(saved).items() if TYPES[k] == NUMBERS}
        self.target = max(self.binary, key=lambda op: language.size(self.binary[op]))

    def layer(self, depth):
        atoms = ("x", "y", 0, 1)
        ops = ("+", *self.binary)
        short = atoms + tuple(product(ops, atoms, atoms))
        needed = set(self.binary) | {"x", "y"}
        # Reject circular rewrites that already contain the whole left side.
        lhs = (self.target, "x", "y")
        return tuple(expr for expr in product(ops, short, short)
                     if needed <= (nodes := parts(expr)) and lhs not in nodes)

    def evaluate(self, expr, xy):
        if not isinstance(expr, tuple):
            return {"x": xy[0], "y": xy[1]}.get(expr, expr)
        op, a, b = expr
        x, y = self.evaluate(a, xy), self.evaluate(b, xy)
        return x + y if op == "+" else language.number(self.binary[op], (x, y))


def propose(saved):
    space = Equations(saved)
    memory = learn(space, product(range(4), repeat=2),
                   lambda xy: language.number(space.binary[space.target], xy))
    return dict(parent=digest(saved), lhs=space.target, memory=memory)


def recover(saved, proposal):
    space = Equations(saved)
    if proposal["parent"] != digest(saved) or space.target != proposal["lhs"]:
        raise ValueError("the proposal refers to a different library")
    terms, _, active = restore(space, proposal["memory"])
    return space, [terms[i] for i in active]


if __name__ == "__main__":
    prior, output = map(Path, sys.argv[1:])
    saved = json.loads(prior.read_text())
    proposal = propose(saved)
    write_new(output, proposal)
    space, terms = recover(saved, proposal)
    print(space.target, len(terms), terms[:6])
