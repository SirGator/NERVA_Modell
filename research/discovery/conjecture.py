"""Look for short equations between expressions over two binary operations."""
from collections import defaultdict
from itertools import combinations, product
import json
from pathlib import Path
import sys

from .engine import digest
from .language import number
from .reuse import load

VARIABLES = ("a", "b", "c")


def terms(depth):
    if not depth:
        return list(VARIABLES)
    smaller = terms(depth - 1)
    return list(VARIABLES) + [(op, a, b) for op, a, b in product(("+", "F"), smaller, smaller)]


def value(expr, program, env):
    if isinstance(expr, str):
        return env[expr]
    op, a, b = expr
    x, y = value(a, program, env), value(b, program, env)
    return x + y if op == "+" else number(program, (x, y))


def profile(expr):
    """Count both operations and collect the free variables."""
    if isinstance(expr, str):
        return (0, 0), {expr}
    op, a, b = expr
    (p, q), lhs = profile(a)
    (r, s), rhs = profile(b)
    return (p + r + (op == "+"), q + s + (op == "F")), lhs | rhs


def unordered(expr):
    if isinstance(expr, str):
        return expr
    op, a, b = expr
    return op, *sorted((unordered(a), unordered(b)), key=str)


def conjectures(program):
    # No formulas are templates. Group candidate expressions by observations.
    contexts = [dict(zip(VARIABLES, xs)) for xs in product(range(3), repeat=3)]
    classes = defaultdict(list)
    for term in terms(2):
        signature = tuple(value(term, program, env) for env in contexts)
        classes[signature].append(term)
    proposals = {}
    for equivalent in classes.values():
        for left, right in combinations(equivalent, 2):
            a, va = profile(left)
            b, vb = profile(right)
            if va != vb or len(va) < 2 or not a[1] + b[1]:
                continue
            # Keep one representative per operation count. Skip repeated
            # variables on both sides and redundant nested operand swaps.
            if min(sum(a), sum(b)) + 1 > len(va):
                continue
            if max(sum(a), sum(b)) > 1 and unordered(left) == unordered(right):
                continue
            key = tuple(sorted((a, b)))
            proposals.setdefault(key, dict(variables=sorted(va), left=left, right=right))
    return list(proposals.values())


if __name__ == "__main__":
    library = load(sys.argv[1])
    record = dict(library=digest(library), equations=conjectures(library["quantity"]))
    with Path(sys.argv[2]).open("x") as f:
        json.dump(record, f, indent=2)
        f.write("\n")
    for row in record["equations"]:
        print(row["left"], "=", row["right"])
