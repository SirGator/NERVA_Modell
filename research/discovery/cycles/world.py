"""Independent apparatus. Only the endpoint count crosses the process boundary."""
from functools import cache
import json
import random
import sys

from ..lab.bench import count, scan

PLAN = "c47f97b6b0979dfa50e7c84f41b5ff7cb1bfe536"
REPLICATION = "f15fd2cedf209fcf085e35701d0fda82be23a3a4"
STATIONS = ("hold", "fill", "join", "trays", "stairs", "rotated", "upper", "lower")
START = 2
CAP = 15


def machines(seed=PLAN):
    rng = random.Random(int(seed, 16))
    hidden = []
    for period in range(1, 7):
        for _ in range(5):
            while True:
                word = tuple(rng.choice(STATIONS) for _ in range(period))
                if all(word != word[:i] * (period // i) for i in range(1, period)):
                    hidden.append(word)
                    break
    rng.shuffle(hidden)
    return hidden


@cache
def step(op, n, x):
    if op == "hold":
        value = n
    elif op == "fill":
        value = x
    elif op == "join":
        value = len({("old", i) for i in range(n)} | {("new", i) for i in range(x)})
    elif op in ("trays", "stairs", "rotated"):
        value = count((x, n) if op == "rotated" else (n, x),
                      staggered=op != "trays", reverse=True)
    elif op in ("upper", "lower"):
        value = scan([n, x], bottom=op == "lower")
    else:
        raise ValueError(op)
    return min(CAP, value)


def endpoint(word, inputs):
    n = START
    for i, x in enumerate(inputs):
        if type(x) is not int or not 0 <= x <= CAP:
            raise ValueError("outside the instrument")
        n = step(word[i % len(word)], n, x)
    return n


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--replication"]):
        raise ValueError("unknown batch")
    hidden = machines(REPLICATION if sys.argv[1:] else PLAN)
    for line in sys.stdin:
        index, inputs = json.loads(line)
        if not (0 <= index < len(hidden) and len(inputs) <= 12 and all(0 <= x <= 5 for x in inputs)):
            raise ValueError("not a training experiment")
        print(endpoint(hidden[index], inputs), flush=True)
