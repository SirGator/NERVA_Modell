"""Shortlist for one question. Same tie order as the native exhaustive maximum."""

from bisect import insort
from .trial import currents


def shortlist(reply, k):
    row = currents(reply)
    starts = []
    chosen = []
    prefix = 0
    for j, (left, right, inside) in enumerate(row):
        insort(starts, (prefix - 2 * left, j))
        del starts[k:]
        prefix += inside
        # A start outside this list already has k better rivals at this end.
        offset = prefix + 2 * right
        for neg, a in starts:
            insort(chosen, (neg - offset, j + 1, a))
            del chosen[k:]
    return [[a, b] for _, b, a in chosen]
