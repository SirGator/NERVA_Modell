"""Environments. Only the result of an observation crosses into the learner."""


def boxes(xy):
    rows, width = xy
    objects = set()
    for box in range(rows):
        for slot in range(width):
            objects.add((box, slot))
    return len(objects)


def staircase(xy):
    rows, _ = xy
    return len({(i, j) for i in range(rows) for j in range(i)})


def last_in_order(values):
    return sorted(values)[-1]


def counterexample(relations):
    """Exhaust the possible observations of a single object's three properties."""
    from itertools import product
    for assignment in product((False, True), repeat=3):
        if all(not assignment[a] or assignment[b] for a, b in relations):
            if assignment[0] and not assignment[2]:
                return assignment
    return None


def implication(relations):
    return int(counterexample(relations) is None)


def largest_collection(groups):
    return last_in_order([boxes(g) for g in groups])
