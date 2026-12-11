"""Find sufficient conditions in a table of object properties."""
from dataclasses import dataclass
from itertools import combinations, permutations, product

from ..engine import Inconclusive
from .learner import learn, restore

EDGES = tuple(permutations(range(3), 2))


def objects():
    """64 small sets of individuals. No relation or query is specified."""
    profiles = list(product((False, True), repeat=3))
    for selection in product((False, True), repeat=6):
        yield [profiles[0], profiles[-1]] + [
            row for include, row in zip(selection, profiles[1:-1], strict=True) if include
        ]


def relations(rows, compare):
    properties = [{i for i, row in enumerate(rows) if row[j]} for j in range(3)]
    return tuple(edge for edge in EDGES if compare(*(properties[j] for j in edge)))


@dataclass(frozen=True)
class Conditions:
    head: tuple
    max_depth = 3

    def layer(self, depth):
        return tuple(combinations([e for e in EDGES if e != self.head], depth))

    def evaluate(self, premises, facts):
        return int(set(premises).issubset(map(tuple, facts)))


def induce(contexts):
    """Only counterexamples can refute a sufficient condition.

    An absent conclusion is a real observation. Positive contexts are held
    separately so that vacuous clauses cannot be accepted as knowledge.
    """
    result = []
    for head in EDGES:
        space = Conditions(head)
        negatives = [ctx for ctx in contexts if head not in ctx]
        if not negatives:
            raise Inconclusive("no negative evidence for this conclusion")
        memory = learn(space, negatives, lambda ctx: int(head in ctx))
        terms, _, active = restore(space, memory)
        applicable = [i for i in active if any(
            head in ctx and space.evaluate(terms[i], ctx) for ctx in contexts)]
        if len(applicable) != 1:
            raise Inconclusive("no unique non-vacuous condition")
        result.append(dict(head=head, memory=memory, index=applicable[0]))
    return result


def rules(rows):
    for row in rows:
        head = tuple(row["head"])
        terms, _, active = restore(Conditions(head), row["memory"])
        if row["index"] not in active:
            raise ValueError("unavailable implication")
        yield terms[row["index"]], head


def observe(compare=set.issubset):
    return sorted({relations(rows, compare) for rows in objects()})
