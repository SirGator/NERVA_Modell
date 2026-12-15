"""Exploratory ceiling audit after the technical pilot. No replacement success criterion."""

from collections import Counter

from .study import check


def diagnosis(r, key, row, pair):
    """Count what could still be learned under the original seven-channel design."""
    n = r["seconds"] // 2
    probes = r["probes"]
    ports = list(map(set, r["ports"]))
    wins = []
    for p in probes:
        correct = set()
        for i, spikes in enumerate(p["motor"]):
            counts = [len(c.intersection(spikes)) for c in ports]
            if counts[i] >= 4 and counts.count(max(counts)) == 1 and counts[i] == max(counts):
                correct.add(i)
        wins.append(correct)
    outcomes = [v for w in r["windows"] for v in w["effects"]]
    mid = len(outcomes) // 2
    check(probes[2]["sec"] == n, "half check")
    a, b = set(outcomes[:mid]) - {-1}, set(outcomes[mid:]) - {-1}
    acquired = (wins[2] - wins[0]) & a
    retained = acquired & wins[3] & wins[4]
    eligible = set(range(7)) - set.union(*wins[:3])
    possible = eligible & b
    fresh = possible & wins[4]
    check(
        (len(acquired), len(retained), len(fresh))
        == (row["learned"], row["retained"], row["fresh"]),
        "unexpected retention count",
    )
    counts = Counter(v for v in outcomes[:mid] if v >= 0)
    act = row["stable_activity"]
    both = act * row["visual_pass"]
    held = both * int(len(retained) >= 2)
    plus = held * int(bool(fresh))
    all_criteria = plus * pair["diverse"]
    check(all_criteria == pair["together"], "incorrect gate intersection")
    return dict(
        key,
        first_half_exposed=len(a),
        least_first_half_exposures=min(counts[i] for i in range(7)),
        acquired=len(acquired),
        retained=len(retained),
        unrecognized=len(eligible),
        still_possible=len(possible),
        fresh=len(fresh),
        ceiling=int(not eligible),
        activity=act,
        with_vision=both,
        with_retention=held,
        with_fresh=plus,
        without_fresh=held * pair["diverse"],
        all_criteria=all_criteria,
        blocked_only_by_ceiling=held * pair["diverse"] * int(not eligible),
    )


def summarize(stage, records, tables):
    pairs = {(r["seed"], r["family"]): r for r in tables["pairs.csv"] if r["series"] == stage}
    rows = []
    for row in tables["sessions.csv"]:
        if row["series"] != stage or row["arm"] != "joint":
            continue
        s, f = row["seed"], row["family"]
        rows.append(
            diagnosis(
                records[f"{s}-{f}-joint"],
                {"series": stage, "seed": s, "family": f},
                row,
                pairs[s, f],
            )
        )
    tables["ceiling.csv"].extend(rows)
    totals = {
        k: sum(r[k] for r in rows)
        for k in rows[0]
        if k not in ("seed", "series", "family", "least_first_half_exposures")
    }
    tables["cumulative.csv"].append(dict(series=stage, sessions=len(rows), **totals))
