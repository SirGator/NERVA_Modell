"""Cross movement-copy timing during learning and frozen transfer in the native lamp circuit."""

import json
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from random import Random
from statistics import mean
from struct import pack, unpack

from sensory_organization import forecast as task
from sensory_organization.trials import collect, digest, read, write

from .build import REVISION
from .cohort import batches, checked, compact, records

ROOT = Path(__file__).parent / "results"
ARCHIVE = ROOT / "cerebellum-test.jsonl.xz"
RESULT = ROOT / "cerebellum-test-estimates.json.gz"
SEEDS = list(range(32300, 32324))
ARMS = ("split", "mixed", "middle", "early", "late")
DELAYS = (100, 400, 700, 10400)


def designs():
    return {
        f"{arm}-{swap}": task.topology(
            2, actuation=1.1, integration=3600.0, relay_timing=arm, test_delays=list(DELAYS)
        )
        | {"feedback": [3450, 3650, 3850, 4050], "swap": swap}
        for swap in (0, 1)
        for arm in ARMS
    }


def simulate(binary, folder, jobs, archive):
    stats = collect(binary, folder, SEEDS, designs(), jobs, revision=REVISION, runner=task.capture)
    print(stats, flush=True)
    compact(folder, archive, SEEDS, designs())


def wiring(contacts, arm):
    """Check all six copy contacts on each relay, separately for both movements."""
    (expected_weight,) = unpack("<I", pack("<f", 0.115))
    totals = Counter()
    graph = []
    if len(contacts) != 768:
        raise ValueError("incomplete movement projection")
    for j in range(128):
        current = contacts[6 * j : 6 * j + 6]
        sources = {s for s, *_ in current}
        pools = {(s - task.COPY) // 8 for s in sources}
        if (
            len(sources) != 6
            or len(pools) != 1
            or not pools <= {0, 1}
            or any(t != task.RELAY + j or bits != expected_weight for _, t, bits, _ in current)
        ):
            raise ValueError("different source, target or initial weight")
        delays = [d for *_, d in current]
        if arm == "split":
            if len(set(delays)) != 1 or delays[0] not in (100, 700):
                raise ValueError("expected separate early and late cells")
        elif arm == "mixed":
            if sorted(delays) != [100] * 3 + [700] * 3:
                raise ValueError("expected equal early and late inputs")
        elif delays != [{"middle": 400, "early": 100, "late": 700}[arm]] * 6:
            raise ValueError("incorrect uniform delay")
        totals.update((next(iter(pools)), d) for d in delays)
        graph.extend((s, t, bits) for s, t, bits, d in current)
    expected = {
        "split": (100, 700),
        "mixed": (100, 700),
        "middle": (400,),
        "early": (100,),
        "late": (700,),
    }[arm]
    if totals != {(p, d): 384 // len(expected) for p in (0, 1) for d in expected}:
        raise ValueError("unequal timing budgets between movement pools")
    return graph


def upstream(result):
    f = result["forecast"]
    frames = f["exposure"] + [frame for b in f["batches"] for frame in b["tests"]]
    return digest(
        [
            {k: v for k, v in result.items() if k != "forecast"},
            [
                (
                    frame["action"],
                    frame["lamp"],
                    [x for x in frame["before"] + frame["after"] if x[0] < task.RELAY],
                )
                for frame in frames
            ],
        ]
    )


def score(panels, offset, swap, senses):
    """One seed, one motor mapping and one delay. Both opposing lamp mappings are required."""
    measures = Counter(views=3, pairs=12, partial_inputs=8)
    hits = []
    for j in range(offset, offset + 12):
        pair = [panel[j] for panel in panels]
        action = (j // 2) % 2 ^ swap
        good = all(r["action"] == action for r in pair)
        measures["motor"] += good
        answers = [task.prediction(t, senses) for t in pair]
        measures["quiet"] += answers.count(-2)
        measures["ambiguous"] += answers.count(-1)
        measures["relay"] += sum(
            task.RELAY <= i < task.SENSE and t + 350 <= task.DEADLINE for i, t in pair[0]["before"]
        )
        hit = good and answers == [action ^ (j % 2), action ^ (j % 2) ^ 1]
        hits.append(hit)
        measures["hit"] += hit
    measures["strict"] = sum(all(hits[i : i + 4]) for i in (0, 4, 8))
    measures["false_alarm"] = sum(
        task.prediction(t, senses) >= 0 for panel in panels for t in panel[24:28]
    )
    return measures


def single(seed, rows):
    reference = {}
    graph_reference = None
    counts = {
        arm: {f"{stage}_{d}": Counter() for stage in ("seen", "new") for d in DELAYS}
        for arm in ARMS
    }
    for row in rows:
        meta = row["description"]
        arm, policy = meta["name"].split("-")
        swap = int(policy)
        for world, record in enumerate(row["records"]):
            response = record["response"]
            graph = wiring(response["forecast"]["copy_contacts"], arm)
            if graph_reference is None:
                graph_reference = graph
            if graph_reference != graph:
                raise ValueError("different copy assignment")
            # Lamp identities intentionally change between the two worlds.
            match = upstream(response)
            if reference.setdefault((swap, world), match) != match:
                raise ValueError("different input, policy or lamp sequence")
        senses = task.build(seed, 0, meta["spec"])["forecast"]["senses"]
        for index, d in enumerate(DELAYS):
            panels = [r["response"]["forecast"]["batches"][index]["tests"] for r in row["records"]]
            for label, offset in (("seen", 0), ("new", 12)):
                counts[arm][f"{label}_{d}"].update(score(panels, offset, swap, senses))
    return counts


def summarize(starts):
    totals = {arm: {} for arm in ARMS}
    for arm in ARMS:
        for key in next(iter(starts.values()))[arm]:
            total = Counter()
            for group in starts.values():
                total.update(group[arm][key])
            totals[arm][key] = dict(total)
    return totals


def primary(starts):
    """Percentile bootstrap over paired seeds. Each seed has 12 complete-view opportunities."""
    differences = []
    for group in starts.values():
        delta = 0
        for key in ("new_100", "new_700"):
            a, b = group["split"][key], group["mixed"][key]
            if a["views"] != 6 or b["views"] != 6:
                raise ValueError("incomplete motor panel")
            delta += a["strict"] - b["strict"]
        differences.append(delta)
    n = len(differences)
    rng = Random(32300)
    samples = sorted(sum(rng.choices(differences, k=n)) for _ in range(100000))

    def percentile(p):
        h = (len(samples) - 1) * p
        i = int(h)
        return (samples[i] + (h - i) * (samples[i + 1] - samples[i])) / (12 * n)

    return {
        "delta_counts": differences,
        "mean": mean(differences) / 12,
        "wins_ties_losses": [sum((v > 0) - (v < 0) == s for v in differences) for s in (1, 0, -1)],
        "interval": [percentile(0.025), percentile(0.975)],
    }


def evaluate(path):
    stream = checked(records(path), SEEDS, designs(), REVISION, task.check_family)
    starts = {str(seed): single(seed, rows) for seed, rows in batches(stream)}
    if list(starts) != list(map(str, SEEDS)):
        raise ValueError("incomplete cohort")
    return {"starts": starts, "totals": summarize(starts), "primary": primary(starts)}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--estimates", type=Path, default=RESULT)
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--folder", type=Path)
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--jobs", type=int, default=5, choices=range(1, 6))
    args = parser.parse_args()
    if bool(args.binary) != bool(args.folder):
        parser.error("specify both --binary and --folder")
    if args.binary:
        simulate(args.binary, args.folder, args.jobs, args.archive)
    data = evaluate(args.archive)
    if args.record:
        write(args.estimates, data)
    elif data != read(args.estimates):
        raise ValueError("mismatch with archived analysis")
    print(
        json.dumps(
            {"primary": data["primary"], "totals": data["totals"]}, indent=2, allow_nan=False
        )
    )


if __name__ == "__main__":
    main()
