"""Read-only external tests. None of the discovery entry points import this module."""
from itertools import permutations, product
import json
import random
import sys

from .. import language
from ..transfer import score
from .snapshot import Snapshot


def graphs(rules):
    """Compare closure under learned implications with all Boolean models."""
    nodes = ("cedar", "lime", "birch", "maple")
    edges = list(permutations(nodes, 2))
    instantiated = set()
    for before, after in rules:
        for t in permutations(nodes, 3):
            body = frozenset((t[i], t[j]) for i, j in before)
            instantiated.add((body, (t[after[0]], t[after[1]])))
    models = []
    for assignment in product((False, True), repeat=len(nodes)):
        values = dict(zip(nodes, assignment))
        models.append({(a, b) for a, b in edges if not values[a] or values[b]})
    for mask in range(1 << len(edges)):
        premises = {e for i, e in enumerate(edges) if mask & (1 << i)}
        derived = set(premises)
        while True:
            size = len(derived)
            derived.update(head for body, head in instantiated if body <= derived)
            if len(derived) == size:
                break
        yield derived, set.intersection(*(m for m in models if premises <= m))


def evaluate(snapshot):
    lib = snapshot.library
    rng = random.Random(int(snapshot.fingerprint, 16))
    pairs = [(x, y) for x, y in product(range(32), repeat=2) if x >= 4 or y >= 4]
    lists = [tuple(rng.randint(-250, 250) for _ in range(rng.randint(4, 36)))
             for _ in range(512)]
    groups = [tuple(tuple(rng.randint(4, 15) for _ in range(3))
                    for _ in range(rng.randint(5, 12))) for _ in range(512)]

    def reference(x, y):
        return x * y + x * (x - 1) // 2

    def stacks(group):
        return max(z * reference(x, y) for x, y, z in group)

    return dict(
        fingerprint=snapshot.fingerprint,
        example=language.number(lib["grid"], (3, 4)),
        grid=score((language.number(lib["grid"], (x, y)), x * y) for x, y in pairs),
        steps=score((language.number(lib["steps"], (x, y)), reference(x, y)) for x, y in pairs),
        highest=score((language.sequence(lib["ruler"], xs), max(xs)) for xs in lists),
        lowest=score((language.sequence(lib["inverted"], xs), min(xs)) for xs in lists),
        graph_closure=score(graphs(snapshot.rules)),
        stacks=score((snapshot.space.evaluate(snapshot.program, g), stacks(g)) for g in groups),
        equations=score((snapshot.equations.evaluate(expr, xy), reference(*xy))
                        for xy in pairs for expr in snapshot.terms),
    )


if __name__ == "__main__":
    print(json.dumps(evaluate(Snapshot(sys.argv[1])), indent=2))
