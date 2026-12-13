"""Paired application tests, controls mixing the two domains and an integer Lean trace."""

import argparse
from collections import defaultdict
from pathlib import Path
import random

from capability_lab.experiment import check, read, signature
from corroboration.evaluate import write, read as load
from response_memory.verify import scaled
from revision_memory import reference
from revision_memory.passages import extract
from revision_memory.course import digest
from .assessment import comparison, points, marks, summary
from .corpus import inputs, labels, identity
from .reference import open_sample
from .release import top, score


def budget(values, requested):
    return {k: top(values, sum(m["evidence"])) for k, m in requested.items() if k != "single"}


def columns(plan, sig, y, pts):
    result = []
    for k in ("standard", "small", "quarter", "half"):
        mask = plan[k]["selected"]
        v = min(x for x, m in zip(sig, mask, strict=True) if m)
        u = max(x for x, m in zip(sig, mask, strict=True) if not m)
        row = summary(pts, y, mask)
        check(u <= v, "not sorted")
        result.extend([sum(mask), row["right"], row["unsupported"], row["exact"], v - u])
    return result


def pooled(old, data, work, raw, squad, other, earlier, out):
    info = {}
    mix = []
    combined = {}
    reports = []
    for part in ("test", "reviews", "wiki"):
        x = inputs(old, data, part)
        y = labels(old, data, part, x, raw, squad)
        d = read(work / "decisions" / (part + "_decisions.json.gz"))
        z = read(work / "grades" / (part + "_judged.json.gz"))
        check(
            d["ids"] == digest(x) == z["digest"] and z["source"] == signature(d), "stale decisions"
        )
        pos = z["positive"]
        m = d["masks"]
        check(pos == [a["present"] for a in y], "truth mismatch")
        scores = d["scores"]["selected"]
        ordered = columns(m, scores, pos, [(v, float(v)) for v in z["hits"]])
        reports.append([len(x), sum(pos), *ordered])
        with (out / (part + ".txt")).open("x") as f:
            for i, (s, h, p, v) in enumerate(
                zip(scores, z["hits"], pos, d["volts"]["selected"], strict=True)
            ):
                check(s == score(v), "channel signs")
                print(
                    i,
                    int(p),
                    h,
                    scaled(v[0]),
                    scaled(v[1]),
                    *(int(m[k]["selected"][i]) for k in ("standard", "small", "quarter", "half")),
                    file=f,
                )
        if part == "wiki":
            continue
        joint = read(work / "joint" / (part + "_joint.json.gz"))
        reg = read(work / "regions" / (part + "_regions.json.gz"))
        old_rows = read(work / "old_values" / (part + "_read.json.gz"))
        check(joint["digest"] == reg["digest"] == old_rows["digest"] == digest(x), "prior mismatch")
        records = joint["rows"]
        predicted = [v["margin"] for v in records]
        actions = budget(predicted, m)
        actions.update(always=[True] * len(x), positive=[s > 0 for s in predicted])
        new = points([extract(q, v["span"]) for q, v in zip(x, records, strict=True)], y)
        original = points(
            [extract(q, s) for q, s in zip(x, reg["spans"]["original"], strict=True)], y
        )
        continued = points(
            [extract(q, s) for q, s in zip(x, reg["spans"]["continued"], strict=True)], y
        )
        region = points(
            [extract(q, s) for q, s in zip(x, reg["spans"]["continued_gate"], strict=True)], y
        )
        groups = [v.get("article", v["group"]) for v in x]
        rows = {}
        for k, selected in actions.items():
            rows[k] = summary(new, pos, selected)
            if k in m:
                rows[k]["paired"] = comparison(
                    marks(new, pos, selected),
                    marks([(v, 0) for v in z["hits"]], pos, m[k]["evidence"]),
                    groups,
                )
        sample = reference.open_sample(old / "data") if part == "test" else open_sample(data)
        directory = earlier if part == "test" else other
        check(signature(sample) == load(directory / "settings.json")["items"], "changed prompts")
        index = {v["key"]: i for i, v in enumerate(x)}
        ids = [index[q["key"]] for q in sample]

        def sampled(bits):
            return summary([new[i] for i in ids], [pos[i] for i in ids], bits)

        qwen = load(directory / "qwen.json")
        same_k = sum(a != "NO_ANSWER" for a in qwen)
        rows["sample"] = {k: sampled([bits[i] for i in ids]) for k, bits in actions.items()}
        rows["sample"]["equal"] = sampled(top([predicted[i] for i in ids], same_k))
        if part == "reviews":
            known = {identity(v["question"]) for v in inputs(old, data, "reviews_train")}
            novel = [i for i, q in enumerate(x) if identity(q["question"]) not in known and pos[i]]
            rows["novel"] = dict(
                n=len(novel),
                original=sum(original[i][0] for i in novel),
                continued=sum(continued[i][0] for i in novel),
                routed=sum(region[i][0] for i in novel),
            )
            majority = [a["yes"] * 2 > a["votes"] for a in y]
            rows["majority"] = summary(
                [v if p else (0, 0.0) for v, p in zip(new, majority, strict=True)],
                majority,
                actions["positive"],
            )
        for i, q in enumerate(x):
            r = records[i]
            check(
                r["gate"] == reg["margins"][i] and r["margin"] == score(r["volts"]), "routing value"
            )
            t = old_rows["tips"][i]
            expected = (
                reg["spans"]["continued"][i]
                if r["gate"] > 0
                else t["spans"][old_rows["rows"][i]["pick"]]
            )
            check(r["span"] == expected, "reader switch")
            mix.append(
                (
                    part,
                    pos[i],
                    original[i][0],
                    continued[i][0],
                    region[i][0],
                    r["gate"],
                    joint["style"][i],
                )
            )
        info[part] = rows
        combined[part] = (new, pos, predicted, actions["standard"])
        print(part, rows["positive"], rows["sample"]["positive"], flush=True)
    total = sum(sum(v[3]) for v in combined.values())
    info["joint_budget"] = summary(
        [s for v in combined.values() for s in v[0]],
        [p for v in combined.values() for p in v[1]],
        top([d for v in combined.values() for d in v[2]], total),
    )
    a = [int(v[5] > 0) for v in mix]
    random.Random(22009).shuffle(a)
    rng = random.Random(22011)
    b = [rng.randrange(2) for _ in mix]
    pool = {}
    groups = defaultdict(set)
    mapping = {}
    gains = []
    with (out / "routes.txt").open("x") as f:
        for i, (domain, pos, old_hit, new_hit, actual, gate, code) in enumerate(mix):
            d = pool.setdefault(
                domain,
                dict(n=0, positive=0, old=0, new=0, routed=0, oracle=0, shuffled=0, coin=0, take=0),
            )
            d["n"] += 1
            d["take"] += int(gate > 0)
            check(actual == (new_hit if gate > 0 else old_hit), "region outcome")
            key = mapping.setdefault(code, len(mapping))
            print(i, int(pos), old_hit, new_hit, gate, actual, key, file=f)
            if pos:
                d["positive"] += 1
                d["old"] += old_hit
                d["new"] += new_hit
                d["routed"] += actual
                d["oracle"] += max(old_hit, new_hit)
                d["shuffled"] += new_hit if a[i] else old_hit
                d["coin"] += new_hit if b[i] else old_hit
                groups[key].add(new_hit - old_hit)
        for key in ("test", "reviews"):
            d = pool[key]
            gains.extend(d[k] for k in ("positive", "old", "new", "routed", "oracle", "take"))
    obstacle = sum(-1 in g and 1 in g for g in groups.values())
    info.update(pool=pool, patterns=len(mapping), conflicts=obstacle)
    reports.append([*gains, len(mapping), obstacle])
    with (out / "summary.csv").open("x") as f:
        for row in reports:
            print(*row, sep=",", file=f)
    write(out / "audit.json", info)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("old", "data", "work", "raw", "squad", "other", "earlier", "out"):
        p.add_argument(key, type=Path)
    pooled(**vars(p.parse_args()))
