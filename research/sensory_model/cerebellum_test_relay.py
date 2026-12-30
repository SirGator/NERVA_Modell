"""Independently replay the nonplastic relay layer of the lamp experiment."""

from collections import Counter, defaultdict
from functools import cache
from math import comb, dist, exp

from sensory_organization import forecast as task
from sensory_organization.audit_draw import Draw


@cache
def visual_sources(seed):
    draw = Draw(seed ^ 0x9ACF_4AD5)
    sources = list(range(task.STATE, task.COPY))
    visual = []
    for _ in range(128):
        draw.shuffle(sources)
        visual.append(sources[:16])
    return visual


@cache
def arrival(source, target):
    def position(i):
        return (i % 10 * 0.1, i // 10 % 8 * 0.1, i // 80 * 0.1)

    strength = 0.13 if source < task.COPY else 0.115
    return strength * exp(-dist(position(source), position(target)) / 5)


def replay(seed, contacts, frame):
    """Match first relay spikes with enough time remaining to reach the lamp cells."""
    synapses = visual_sources(seed)
    spikes = {cell: t for cell, t in frame["before"]}
    totals = Counter()
    for j, sources in enumerate(synapses):
        target = task.RELAY + j
        history = defaultdict(float)
        for source in sources:
            if source in spikes:
                history[spikes[source] + 1790] += arrival(source, target)
        for source, _, _, delay in contacts[6 * j : 6 * j + 6]:
            if source in spikes:
                history[spikes[source] + delay] += arrival(source, target)
        level, last = 0, 0
        predicted = None
        for t, signal in sorted(history.items()):
            if t + 350 > task.DEADLINE:
                break
            level = level * exp((last - t) / 3600) + signal
            last = t
            if level >= 1:
                predicted = t
                break
        actual = spikes.get(target)
        if actual and actual + 350 > task.DEADLINE:
            actual = None
        if actual != predicted:
            raise ValueError((seed, target, actual, predicted, level, dict(history)))
        totals["checked"] += 1
        totals["fired"] += predicted is not None
        available = sum(v for t, v in history.items() if t + 350 <= task.DEADLINE)
        totals["without_decay"] += available >= 1
        totals["lost_to_decay"] += predicted is None and available >= 1
    return totals


def verify(rows):
    by_arm = defaultdict(Counter)
    count = 0
    early = 0
    for row in rows:
        meta = row["description"]
        name = meta["name"].split("-")[0]
        f = row["records"][0]["response"]["forecast"]
        for batch in f["batches"]:
            for index, frame in enumerate(batch["tests"][:24]):
                values = replay(meta["seed"], f["copy_contacts"], frame)
                count += values["checked"]
                early += values["fired"]
                if index >= 12:
                    by_arm[name, batch["delay"]].update(values)
    return count, early, by_arm


if __name__ == "__main__":
    from .cerebellum_test import ARCHIVE, ARMS, DELAYS, RESULT, primary, read, records

    checked, fired, totals = verify(records(ARCHIVE))
    scores = read(RESULT)
    ref = scores["totals"]
    baseline = primary(
        {s: {"split": v["split"], "mixed": v["middle"]} for s, v in scores["starts"].items()}
    )
    print("post hoc split vs middle", baseline)
    wins, _, losses = scores["primary"]["wins_ties_losses"]
    n = wins + losses
    print(
        "two-sided sign test",
        min(1.0, 2 * sum(comb(n, k) for k in range(min(wins, losses) + 1)) / 2**n),
    )
    print("checked", checked, "fired", fired)
    for arm in ARMS:
        for d in DELAYS:
            v = totals[arm, d]
            if (
                v["fired"] != ref[arm][f"new_{d}"]["relay"]
                or v["fired"] + v["lost_to_decay"] != v["without_decay"]
            ):
                raise ValueError(f"{arm} {d} count mismatch")
            print(arm, d, dict(v))
