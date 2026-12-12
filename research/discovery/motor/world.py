"""The apparatus is the only training process containing the target words."""
import json
import random
import sys

from ..cycles import world

PLAN = "e7a53631181b443cda4c8cc9f3039eaa39f9ae75"


def canonical(word):
    return min(word[i:] + word[:i] for i in range(len(word)))


def draw():
    rng = random.Random(int(PLAN, 16))
    used = {canonical(w) for seed in (world.PLAN, world.REPLICATION) for w in world.machines(seed)}
    hidden = []
    for period in range(2, 7):
        for _ in range(6):
            while True:
                word = tuple(rng.choice(world.STATIONS) for _ in range(period))
                if canonical(word) in used or any(word == word[:i] * (period // i)
                                                  for i in range(1, period)):
                    continue
                used.add(canonical(word))
                hidden.append(word)
                break
    rng.shuffle(hidden)
    return hidden


if __name__ == "__main__":
    machines = draw()
    for line in sys.stdin:
        index, inputs = json.loads(line)
        if not (0 <= index < len(machines) and len(inputs) <= 12 and all(0 <= x <= 5 for x in inputs)):
            raise ValueError("outside the training domain")
        print(world.endpoint(machines[index], inputs), flush=True)
