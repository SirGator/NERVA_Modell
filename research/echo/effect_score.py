"""E7b external scoring. Never pass words or group assignments into the model."""
from collections import Counter
from fractions import Fraction
from itertools import permutations
import math

WORDS = ("ls", "pwd", "zq", "vjk")
VALID = frozenset(WORDS[:2])
SLOTS = 6
SIZE = 1152
ACTIVE = 80
CHANCE = ACTIVE**2/SIZE


def overlap(vector, active):
    """Expected shared channels with uniform sampling inside the cutoff tie."""
    cutoff = sorted(vector, reverse=True)[ACTIVE-1]
    places = ACTIVE-sum(v > cutoff for v in vector)
    shared = sum(vector[i] > cutoff for i in active)
    tied = sum(vector[i] == cutoff for i in active)
    return shared + places*tied/vector.count(cutoff)


def evaluate(word, vector, targets):
    """Compare exact sums of the measured binary potentials before rounding for JSON."""
    totals = {w:sum(Fraction(vector[i]) for i in targets[w]) for w in WORDS}
    best = max(totals.values())
    margin = totals[word] - max(totals[w] for w in WORDS if w != word)
    other = [w for w in WORDS if (w in VALID) != (word in VALID)]
    group_margin = totals[word] - max(totals[w] for w in other)
    return dict(scores={w:float(s) for w,s in totals.items()},
                leaders=[w for w in WORDS if totals[w] == best],
                hit=margin>0, tie=margin==0, margin=float(margin),
                group_hit=group_margin>0, group_tie=group_margin==0,
                group_margin=float(group_margin), overlap=overlap(vector, targets[word]))


def totals(trials):
    """Denominators exclude only four-way comparisons that could not be made."""
    n = len(trials)
    hits = sum(t["hit"] for t in trials)
    ties = sum(t["tie"] for t in trials)
    group = sum(t["group_hit"] for t in trials)
    return dict(scored=n, hits=hits, ties=ties, misses=n-hits-ties,
                rate=hits/n if n else None, group_hits=group,
                group_ties=sum(t["group_tie"] for t in trials), group_rate=group/n if n else None,
                overlap=math.fsum(t["overlap"] for t in trials)/n if n else None, chance=CHANCE)


def reassign(block):
    """Each permutation assigns a different target to each original forecast.

    The identity assignment is included. This is a finite descriptive
    comparison on the same four observed responses.
    """
    if not block["complete"]:
        return dict(block=block["block"], complete=False, observed=None, histogram=None,
                    at_least=None, total=0, fraction=None, issues=block["issues"])
    # A row tied for first has no strict hit under any relabelling.
    winners = [t["leaders"][0] if len(t["leaders"]) == 1 else None for t in block["trials"]]
    histogram = [0]*5
    for assignment in permutations(WORDS):
        count = sum(x == y for x,y in zip(winners, assignment, strict=True))
        histogram[count] += 1
    observed = block["hits"]
    ge = sum(histogram[observed:])
    return dict(block=block["block"], complete=True, observed=observed, histogram=histogram,
                at_least=ge, total=sum(histogram), fraction=ge/sum(histogram))


def extract(rows, forecasts, trial):
    """Pair the actual Enter choice with the following observation inside this trial."""
    start = trial*SLOTS
    group = rows[start:start+SLOTS]
    item = dict(trial=trial, word=None, forecast_row=None, observation_row=None, forecast_index=None)
    if any(row.get("trial",trial) != trial or row.get("slot",slot) != slot for slot,row in enumerate(group)):
        return item, "wrong_trial_order"
    enter = [slot for slot,row in enumerate(group) if row.get("sent") == "ret"]
    if len(enter) != 1:
        return item, "multiple_enter" if enter else "missing_enter"
    pos = start+enter[0]
    row = rows[pos]
    item["forecast_index"] = pos
    item["forecast_row"] = row.get("i",pos)
    if enter[0] == SLOTS-1:
        return item, "no_following_window"
    following = rows[pos+1]
    item["observation_row"] = following.get("i",pos+1)
    if item["observation_row"] != item["forecast_row"]+1:
        return item, "nonconsecutive_observation"
    if (row.get("origin","neuronal") != "neuronal" or row.get("port",26) != 26 or
            row.get("net",{}).get("choice",26) != 26 or following.get("copy",26) != 26):
        return item, "unverified_enter"
    sent = [r.get("sent") for r in group[:enter[0]] if r.get("sent") is not None]
    word = "".join(sent)
    item["word"] = word
    if word not in WORDS or sent != list(word):
        return item, "unexpected_input"
    ids = following.get("net",{}).get("active")
    if not isinstance(ids, (list,tuple)) or len(ids) != ACTIVE:
        return item, "incomplete_image"
    if not all(type(i) is int and 0 <= i < SIZE for i in ids) or len(set(ids)) != ACTIVE:
        return item, "invalid_active_channels"
    vector = forecasts[pos]
    if not isinstance(vector, (list,tuple)) or len(vector) != SIZE:
        return item, "missing_forecast"
    if not all(type(v) in (float,int) and math.isfinite(v) and v >= 0 for v in vector):
        return item, "invalid_forecast"
    return item, None


def block_score(rows, forecasts, number):
    items, issues = [], []
    for trial in range(4*number, 4*number+4):
        item, issue = extract(rows, forecasts, trial)
        items.append(item)
        if issue:
            issues.append(dict(trial=trial, reason=issue))
    if not issues and Counter(t["word"] for t in items) != Counter(WORDS):
        issues.append(dict(reason="incomplete_word_set"))
    if not issues:
        targets = {t["word"]:rows[t["forecast_index"]+1]["net"]["active"] for t in items}
        for t in items:
            t.update(evaluate(t["word"], forecasts[t["forecast_index"]], targets))
    return dict(block=number, complete=not issues, issues=issues, trials=items,
                **totals(items if not issues else []))


def score(rows, forecasts):
    """Score one directory, preserving two separate sets of four alternatives."""
    if len(rows) != 48 or len(forecasts) != 48:
        raise ValueError("one directory requires 48 rows and 48 aligned forecasts")
    phase = rows[0]["phase"]
    if phase not in ("home", "usr", "var") or any(r["phase"] != phase for r in rows):
        raise ValueError("expected one terminal directory")
    blocks = [block_score(rows, forecasts, number) for number in range(2)]
    trials = [t for block in blocks if block["complete"] for t in block["trials"]]
    return dict(phase=phase, complete=all(b["complete"] for b in blocks), expected=8,
                **totals(trials), valid=totals([t for t in trials if t["word"] in VALID]),
                invalid=totals([t for t in trials if t["word"] not in VALID]),
                blocks=blocks, permutations=[reassign(b) for b in blocks])
