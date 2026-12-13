"""Evaluate already sealed searches. Only this stage gets the official answer key."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np

from passage_memory import corpus as c, features as ft, measure
from . import corpus, policy, read, run, search


def comparison(articles, a, b):
    """Fixed-model paired differences, resampling whole articles with replacement."""
    groups = defaultdict(list)
    for title, x, y in zip(articles, a, b, strict=True):
        groups[title].append(x["f1"] - y["f1"])
    sizes = np.asarray([len(groups[t]) for t in sorted(groups)])
    sums = np.asarray([sum(groups[t]) for t in sorted(groups)])
    resample = np.random.default_rng(7102).integers(len(groups), size=(2000, len(groups)))
    differences = sums[resample].sum(1)/sizes[resample].sum(1)
    return dict(articles=len(groups), difference=float(sums.sum()/sizes.sum()),
                interval=np.quantile(differences, [.025, .975]).tolist(),
                wins=sum(x > 0 for g in groups.values() for x in g),
                losses=sum(x < 0 for g in groups.values() for x in g))


def shifted(cases, picks):
    groups = defaultdict(list)
    for i, case in enumerate(cases):
        groups[case.text].append(i)
    before, after, changed = [], [], 0
    for ids in groups.values():
        for j, i in enumerate(ids):
            norm = lambda k:" ".join(cases[k].question.casefold().split())
            k = next((k for k in ids[j+1:]+ids[:j] if norm(i) != norm(k)), None)
            if k is None:
                continue
            before.append(measure.credit(picks[i]["answer"], cases[i].targets))
            after.append(measure.credit(picks[k]["answer"], cases[i].targets))
            changed += picks[k]["answer"] != picks[i]["answer"]
    return dict(n=len(before), changed=changed, original=measure.mean(before),
                swapped=measure.mean(after))


def results(cases, ids, predictions, ranks, decisions):
    summary, credits = {}, {}
    for mode, rows in predictions.items():
        scores = [measure.credit(row["answer"], case.targets)
                  for row, case in zip(rows, cases, strict=True)]
        hits = sum(row["address"] == i for row, i in zip(rows, ids, strict=True))
        summary[mode] = dict(**measure.mean(scores), source=hits/len(ids), hits=hits)
        credits[mode] = scores
    for view in (*search.VIEWS, "fusion"):
        lists = [(r["order"] if view == "fusion" else r["views"][view]) for r in ranks]
        summary[view]["recall8"] = sum(i in order[:8] for i, order in zip(ids, lists, strict=True))/len(ids)
    articles = [case.title for case in cases]
    diffs = {view:comparison(articles, credits["active"], credits[view]) for view in ("bm25", "fusion")}
    gaps = [max(0, r["coarse"][d["opened"]] - d["value"])
            for d, r in zip(decisions, ranks, strict=True)]
    c.check(all((g == 0) == d["certified"] for g, d in zip(gaps, decisions, strict=True)),
            "inconsistent residual")
    by_stop = {}
    for definite in [True, False]:
        group = [s for s, d in zip(credits["active"], decisions, strict=True)
                 if d["certified"] == definite]
        if group:
            by_stop["certified" if definite else "limited"] = dict(n=len(group), **measure.mean(group))
    return dict(n=len(cases), references=sum(len(case.targets) for case in cases),
                scores=summary, paired=diffs, by_stop=by_stop,
                maximum_score_gap=max(gaps), mean_score_gap=sum(gaps)/len(gaps),
                question_swap=shifted(cases, predictions["active"]))


def score(binary, weights, data, index, config, blind, base, xquad, out, split):
    plan = run.frozen(config, binary)
    texts, questions, ranks = policy.dataset(data, index, split)
    folder = blind/split
    live = corpus.read(folder/"live.json")
    full = corpus.read(folder/"full.json")
    decisions = [policy.audit(r, block, plan["scale"], opened)
                 for r, block, opened in zip(ranks, full, live, strict=True)]
    c.check(decisions == corpus.read(folder/"decisions.json"), "replay failure")
    views = corpus.read(folder/"views.json")
    main = [opened[d["winner"]] for opened, d in zip(live, decisions, strict=True)]
    picks = dict(active=main, fusion=[rows[0] for rows in full])
    for name in (*search.VIEWS, "own"):
        picks[name] = [row[name] for row in views]
        c.check(all(p["address"] == r["views"]["bm25" if name == "own" else name][0]
                    for p, r in zip(picks[name], ranks, strict=True)), "view mismatch")
    for rows in picks.values():
        policy.check_rows(texts, [(q, row["address"]) for q,row in zip(questions,rows,strict=True)], rows)

    cases = corpus.question_order(corpus.load(base, xquad, split, labels=True))
    c.check(questions == [v.question for v in cases], "test order changed")
    by_text = {text:i for i,text in enumerate(texts)}
    ids = [by_text[v.text] for v in cases]
    # The given-text comparison runs only after all blind answers have been sealed.
    reader = read.Reader(binary, weights, texts, ft.cached(data/"vectors"))
    pairs = list(zip(questions, ids, strict=True))
    given = reader.batch(pairs)
    policy.check_rows(texts, pairs, given)
    for row, block in zip(given, full, strict=True):
        for other in block:
            if row["address"] == other["address"]:
                c.check(all(row[k] == other[k] for k in row), "source-dependent leakage")
    picks["given"] = given
    corpus.write(out/(split+"-given.json"), given)
    report = results(cases, ids, picks, ranks, decisions)
    report["costs"] = corpus.read(folder/"costs.json")
    corpus.write(out/(split+".json"), report)
    print(split, report["n"], report["scores"]["active"], report["paired"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("binary","weights","data","index","config","blind","base","xquad","out"):
        parser.add_argument(name, type=Path)
    args = vars(parser.parse_args())
    for name in ("xquad", "test"):
        score(**args, split=name)
