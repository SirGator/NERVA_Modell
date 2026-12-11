"""Generate expressions on demand in increasing numbers of operations."""
from dataclasses import dataclass
from functools import cache
from itertools import product

from .. import language


@cache
def expressions(atoms, sources, comparisons, cost):
    """The loop introduces two local variables. Loops are not nested."""
    if cost == 0:
        return atoms
    result = []
    for left_cost in range(cost):
        right_cost = cost - 1 - left_cost
        left = expressions(atoms, sources, comparisons, left_cost)
        right = expressions(atoms, sources, comparisons, right_cost)
        for a, b in product(left, right):
            # Remove additive identities and mirror copies.
            if a != 0 and b != 0 and repr(a) <= repr(b):
                result.append(("+", a, b))
        if comparisons:
            for a, b in product(atoms, repeat=2):
                if a != b:
                    result.extend(("if_lt", a, b, yes, no)
                                  for yes, no in product(left, right) if yes != no)
        if sources:
            local = ("state", "item", *atoms)
            seeds = expressions(atoms, (), comparisons, left_cost)
            bodies = expressions(local, (), comparisons, right_cost)
            for src, start, body in product(sources, seeds, bodies):
                if body != "state" and body != start:
                    result.append(("fold", src, start, body))
    return tuple(result)


@dataclass(frozen=True)
class Grammar:
    atoms: tuple
    sources: tuple
    comparisons: bool = False

    @property
    def max_depth(self):
        # Bound the generation cost before allocating the next layer.
        return 2 if self.comparisons else 3

    def layer(self, cost):
        return expressions(self.atoms, self.sources, self.comparisons, cost)

    def evaluate(self, program, inputs):
        if self.sources == ("values",):
            return language.sequence(program, inputs)
        return language.number(program, inputs)


NUMBERS = Grammar((0, 1, "x", "y"), ("x", "y"))
LISTS = Grammar((0, 1, "first"), ("values",), comparisons=True)
