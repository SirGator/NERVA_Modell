"""A small, terminating expression language. No world or verifier imports."""
from itertools import combinations, combinations_with_replacement, permutations, product

# All directed relations on three positions except the query.
FEATURES = tuple(e for e in permutations(range(3), 2) if e != (0, 2))


def size(term):
    return 1 + sum(map(size, term[1:])) if isinstance(term, (tuple, list)) else 1


def run(term, env):
    if isinstance(term, int):
        return term
    if isinstance(term, str):
        return env[term]
    op, *args = term
    if op == "+":
        return run(args[0], env) + run(args[1], env)
    if op == "fold":
        source, initial, body = args
        items = run(source, env)
        state = run(initial, env)
        for item in (range(items) if isinstance(items, int) else items):
            state = run(body, dict(env, state=state, item=item))
        return state
    if op == "if_lt":
        a, b, yes, no = args
        return run(yes if run(a, env) < run(b, env) else no, env)
    raise ValueError(op)


def sums(atoms):
    yield from atoms
    for a, b in combinations_with_replacement(atoms, 2):
        yield ("+", a, b)


def arithmetic(loops=True):
    atoms = (0, 1, "x", "y")
    terms = list(sums(atoms))
    if loops:
        bodies = sums(("state", "item", *atoms))
        terms.extend(("fold", src, init, body)
                     for src, init, body in product(("x", "y"), atoms, bodies))
    return sorted(terms, key=size)


def number(program, xy):
    x, y = xy
    return run(program, dict(x=x, y=y))


def sequences():
    atoms = ("state", "item", "first", 0)
    bodies = list(sums(atoms))
    bodies.extend(("if_lt", a, b, yes, no)
                  for a, b, yes, no in product(atoms, repeat=4)
                  if a != b and yes != no)
    terms = [0, "first"]
    terms.extend(("fold", "values", initial, body)
                 for initial, body in product((0, "first"), bodies))
    return sorted(terms, key=size)


def sequence(program, values):
    if not values:
        return None
    return run(program, dict(first=values[0], values=values))


def conjunctions(features):
    return [subset for count in range(len(features) + 1)
            for subset in combinations(features, count)]


def applies(rule, relations):
    return int(all(edge in relations for edge in rule))
