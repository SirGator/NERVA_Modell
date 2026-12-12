"""A typed grammar for finite relations. No task, answer or graph algorithm."""
from dataclasses import dataclass
from functools import lru_cache
from itertools import permutations, product


def templates(rules):
    """Quotient the recalled clauses by variable names and premise order."""
    result = set()
    for body, head in rules:
        variants = []
        if len(body) != 2 or len(head) != 2:
            raise ValueError("two binary premises required")
        for a, b in permutations(body):
            if (len(set(a)) != 2 or len(set(b)) != 2 or len(set(a) & set(b)) != 1
                    or not set(head) <= set(a) | set(b)):
                raise ValueError("expected one shared variable and a bound head")
            names = {x: i for i, x in enumerate(dict.fromkeys(a + b))}
            variants.append(tuple(tuple(names[x] for x in pair) for pair in (a, b, head)))
        result.add(min(variants))
    return tuple(sorted(result))


def binary(left, right, patterns=()):
    for a, b in product(left, right):
        for op in ("|", "&", "-"):
            yield op, a, b
        for pattern in patterns:
            yield "rule", pattern, a, b


def mirror(terms):
    return (*terms, *(("flip", p) for p in terms))


def unique(terms):
    return tuple(dict.fromkeys(terms))


def infer(pattern, left, right):
    """Unify shared variables. Distinct variables may bind to the same value."""
    first, second, head = pattern
    for p, q in product(left, right):
        binding = dict(zip(first, p, strict=True))
        rhs = dict(zip(second, q, strict=True))
        if all(binding[i] == rhs[i] for i in binding.keys() & rhs.keys()):
            binding.update(rhs)
            yield tuple(binding[i] for i in head)


def interpret(program, data):
    env = {"edges": set(map(tuple, data["edges"])), "empty": set(), "none": set(),
           "id": {(x, x) for x in data["nodes"]}}
    env.update((key, set(data[key])) for key in ("nodes", "left", "right"))

    @lru_cache(maxsize=None)
    def visit(term, current=None):
        op, *args = term
        if op in env:
            return env[op]
        if op == "state":
            return current
        if op == "grow":
            value = frozenset(visit(args[0]))
            while True:
                update = visit(args[1], value)
                if update <= value:
                    return value
                value = value | update
        a = visit(args[-1], current)
        if op == "flip":
            return {(y, x) for x, y in a}
        b = visit(args[-2], current)
        if op == "rule":
            return set(infer(args[0], b, a))
        if op == "image":
            return {y for x, y in b if x in a}
        return {"|": set.union, "&": set.intersection, "-": set.difference}[op](set(b), a)

    return sorted(visit(program))


@dataclass(frozen=True)
class Space:
    kind: str
    patterns: tuple
    known: tuple = ()

    @property
    def max_depth(self):
        return {"pairs": 3, "names": 2}[self.kind]

    @lru_cache(maxsize=24)
    def layer(self, depth):
        relations = unique(mirror((("edges",), ("id",), ("empty",),
                                   *(p for k, p in self.known if k == "pairs"))))
        if self.kind == "pairs":
            if depth == 0:
                return relations
            if depth == 1:
                return tuple(binary(relations, relations, self.patterns))
            if depth == 2:
                # A nested operation with an atomic operand on either side.
                inner = self.layer(1)
                return (*binary(relations, inner), *binary(inner, relations))
            if depth == 3:
                states = mirror((("state",),))
                operands = (*states, *relations)
                updates = unique((*states, *binary(states, operands, self.patterns),
                                  *binary(operands, states, self.patterns)))
                return tuple(("grow", seed, update) for seed, update in product(relations, updates))
        if self.kind == "names":
            names = unique((("left",), ("right",), ("nodes",), ("none",),
                            *(p for k, p in self.known if k == "names")))
            if depth == 0:
                return names
            if depth == 1:
                images = (("image", r, s) for r, s in product(relations, names))
                return (*binary(names, names), *images)
            if depth == 2:
                inner = self.layer(1)
                return (*binary(names, inner), *binary(inner, names))
        raise ValueError("unknown layer")

    def evaluate(self, program, data):
        values = interpret(program, data)
        return list(map(list, values)) if self.kind == "pairs" else values
