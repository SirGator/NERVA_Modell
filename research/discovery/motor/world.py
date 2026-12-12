"""The apparatus is the only training process containing the target words."""
import json
import random
import sys

from ..cycles import world

PLAN = "e7a53631181b443cda4c8cc9f3039eaa39f9ae75"
REPLICATION = "b91cf7c2c1aadc6da1016ee20bf8df271854df0f"
CAPACITY = "9b601a961e9ed13121a54f2f60fa3e0626281d25"


def canonical(word):
    return min(word[i:] + word[:i] for i in range(len(word)))


def draw(replication=False, *, capacity=False):
    seed = CAPACITY if capacity else (REPLICATION if replication else PLAN)
    rng = random.Random(int(seed, 16))
    used = {canonical(w) for seed in (world.PLAN, world.REPLICATION) for w in world.machines(seed)}
    if replication or capacity:
        used.update(map(canonical, draw()))
    if capacity:
        used.update(map(canonical, draw(True)))
    if sum(len(w) == 2 for w in used) + 6 > len(world.STATIONS) * (len(world.STATIONS) - 1) // 2:
        raise ValueError("insufficient two-step cycles")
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
    if sys.argv[1:] not in ([], ["--replication"], ["--capacity"]):
        raise ValueError("unknown cohort")
    machines = draw("--replication" in sys.argv, capacity="--capacity" in sys.argv)
    for line in sys.stdin:
        index, inputs = json.loads(line)
        if not (0 <= index < len(machines) and len(inputs) <= 12 and all(0 <= x <= 5 for x in inputs)):
            raise ValueError("outside the training domain")
        print(world.endpoint(machines[index], inputs), flush=True)
