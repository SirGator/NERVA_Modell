"""A generic grammar of register loops, compositions and scalar expressions."""
from functools import lru_cache
from itertools import product
import json
from pathlib import Path

from .. import language
from ..lab.grammar import LISTS
from ..lab.learner import recall

ATOMS = (0, 1, "first", "item", "state")
OPS = ("+", "-", "r0", "r1")


def comparisons():
    prior = Path(__file__).resolve().parents[1] / "lab/frozen/revised.json"
    knowledge = json.loads(prior.read_text())
    output = {}
    for key, name in zip(("r0", "r1"), ("ruler", "inverted")):
        fold, source, start, body = recall(LISTS, knowledge[name])
        if ((fold, source, start) != ("fold", "values", "first")
                or body[0] != "if_lt" or set(body[1:]) != {"state", "item"}):
            raise ValueError("the comparator requires a binary decision on the two arguments")
        output[key] = body
    return output


@lru_cache(maxsize=None)
def expressions(cost):
    if not cost:
        return ATOMS
    return tuple((op, a, b) for i in range(cost) for op in OPS
                 for a, b in product(expressions(i), expressions(cost - i - 1))
                 if (repr(a) <= repr(b) if op == "+" else a != b))


def evaluate(expr, env, tests):
    if expr in ATOMS:
        return expr if isinstance(expr, int) else env[expr]
    op, a, b = expr
    x, y = evaluate(a, env, tests), evaluate(b, env, tests)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return language.run(tests[op], {"state": x, "item": y})


def stream(program, values, tests):
    tag, *args = program
    if tag == "scan":
        seed, body = args
        state = values[0] if seed == "first" else seed
        result = []
        env = {"first": values[0]}
        for v in values:
            env.update(state=state, item=v)
            state = evaluate(body, env, tests)
            result.append(state)
        return result
    if tag == "pipe":
        a, b = args
        return stream(b, stream(a, values, tests), tests)
    if tag == "join":
        op, a, b = args
        return [evaluate((op, "state", "item"), {"state": x, "item": y}, tests)
                for x, y in zip(stream(a, values, tests), stream(b, values, tests), strict=True)]
    raise ValueError(tag)


class Space:
    max_depth = 2

    def __init__(self, tests, knowledge=()):
        self.tests = tests
        seed = [("scan", 0, atom) for atom in ATOMS if atom != "state"]
        seed += [("scan", "first", (op, "state", "item")) for op in tests]
        self.known = tuple(dict.fromkeys([*seed, *knowledge]))

    @lru_cache(maxsize=32)
    def layer(self, depth):
        if depth == 0:
            return self.known
        result = [("scan", seed, body) for body in expressions(depth) for seed in (0, "first")]
        if depth == 1:
            for a, b in product(self.known, repeat=2):
                result.append(("pipe", a, b))
                result.extend(("join", op, a, b) for op in OPS)
        return tuple(dict.fromkeys(result))

    def evaluate(self, program, values):
        return stream(program, values, self.tests)[-1]
