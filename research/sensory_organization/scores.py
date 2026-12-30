"""Strict native motor winners. Ties and silence never count as a correct choice."""

from statistics import mean

from .inputs import SYMBOLS, TRAIN
from .trials import NOVEL, WORLDS, check_family, targets


def choice(response, until=64000):
    spikes = response["motor"]
    if len(spikes) != 32:
        raise ValueError("need four pools of eight electrodes")
    votes = [sum(0 < t <= until for t in spikes[j : j + 8]) for j in range(0, 32, 8)]
    high = max(votes)
    if not high:
        return -2
    return votes.index(high) if votes.count(high) == 1 else -1


def transition(before, after):
    if before.keys() != after.keys():
        raise ValueError("different case identities")
    kept = sum(before[k] and after[k] for k in before)
    lost, new = sum(before.values()) - kept, sum(after.values()) - kept
    return {
        "n": len(before),
        "kept": kept,
        "lost": lost,
        "gained": new,
        "missed": len(before) - kept - lost - new,
        "rate": kept / (kept + lost) if kept + lost else None,
    }


def facts(candidate, labels, subset):
    """IDs combine the cue, visual presentation and both counterfactual worlds."""
    result = {}
    for pair, key in enumerate(("a", "b")):
        selected = [(w, v, i) for w in WORLDS for v in subset for i in range(4) if i // 2 == pair]
        results = {q: candidate[q] == labels[q[0]][q[2]] for q in selected}
        # Only one world in each pair indexes a switch. All unrelated assignments stay fixed.
        switches = {
            (w, v, i): hit and results[w ^ (1 << pair), v, i]
            for (w, v, i), hit in results.items()
            if not w & (1 << pair)
        }
        result[key] = {"items": results, "switches": switches}
    return result


def summarize(
    rows, seed, *, first=0, until=64000, views=TRAIN + NOVEL, subset=NOVEL, indices=(0, 1, 2)
):
    """Pair a/b always identifies the images, regardless of lesson order."""
    labels = [targets(seed, w) for w in WORLDS]
    if len(rows) != 4 or len(indices) != 3 or not subset or not set(subset) <= set(views):
        raise ValueError("incomplete panel")
    seen = []
    out = {}
    for stage, index in zip(("start", "first", "end"), indices, strict=True):
        candidates = {
            (w, v, i): choice(rows[w][index]["responses"][4 * j + i], until)
            for w in WORLDS
            for j, v in enumerate(views)
            for i in range(len(SYMBOLS))
        }
        scores = facts(candidates, labels, subset)
        seen.append(scores)
        current = [v for k, v in candidates.items() if k[1] in subset]
        measures = {"silent": mean(v == -2 for v in current), "tie": mean(v == -1 for v in current)}
        for key in ("a", "b"):
            measures[key] = mean(scores[key]["items"].values())
            measures[key + "_both"] = mean(scores[key]["switches"].values())
        measures["complete"] = mean(
            all(candidates[w, v, i] == labels[w][i] for i in range(4))
            for v in subset
            for w in WORLDS
        )
        measures["full"] = mean(
            all(candidates[w, v, i] == labels[w][i] for i in range(4) for w in WORLDS)
            for v in subset
        )
        out[stage] = measures
    for k in ("items", "switches"):
        key = ("a", "b")[first]
        out["retain_" + k] = transition(seen[1][key][k], seen[2][key][k])
    return out


def evaluate(record, **kwargs):
    d = record["description"]
    rows = check_family(d["seed"], d["spec"], record["records"])
    return summarize(rows, d["seed"], first=d["spec"].get("first", 0), **kwargs)


def overview(trials):
    for name in dict.fromkeys(t["description"]["name"] for t in trials):
        sample = [t for t in trials if t["description"]["name"] == name]
        first = ("a_both", "b_both")[sample[0]["description"]["spec"].get("first", 0)]
        stages = [evaluate(r) for r in sample]
        known = [evaluate(r, subset=TRAIN) for r in sample]

        def avg(when, k, rows=stages):
            return mean(r[when][k] for r in rows)

        yield {
            "name": name,
            "n": len(sample),
            "known": avg("first", first, known),
            "known_end": (avg("end", "a_both", known) + avg("end", "b_both", known)) / 2,
            "start": avg("start", "a_both"),
            "early": avg("first", first),
            "a": avg("end", "a_both"),
            "b": avg("end", "b_both"),
            "accuracy": (avg("end", "a") + avg("end", "b")) / 2,
            "end": (avg("end", "a_both") + avg("end", "b_both")) / 2,
            "silent": avg("end", "silent"),
            "tie": avg("end", "tie"),
            "complete": avg("end", "complete"),
            "full": avg("end", "full"),
        }
