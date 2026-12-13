"""Run blind live searches first and independent controls second. No answer key."""
import argparse
from pathlib import Path
import time

from passage_memory import corpus as c, features as ft
from . import corpus, policy, read, search


def frozen(path, binary):
    plan = corpus.read(path)
    c.verify(binary, plan["model"])
    c.check(plan["readers"] == read.READER_DIGESTS and
            plan["gate"]["reader"] == plan["readers"]["semantic"], "different reader")
    return plan


def batches(net, questions, ranks, plan, live, log):
    rows = []
    for i in range(0, len(ranks), 128):
        block = questions[i:i+128], ranks[i:i+128], plan["gate"]
        if live:
            rows.extend(policy.active(net, *block, plan["scale"]))
        else:
            rows.extend(policy.full(net, *block))
        log("live" if live else "control", len(rows), net.count)
    return rows


def controls(net, own, questions, ranks, full):
    # Reuse only the answer at the same question and address. The drive
    # never affects which document an individual view chooses.
    def representatives(i):
        return [ranks[i]["views"][v][0] for v in search.VIEWS]

    cache = [{row["address"]:row for row in block} for block in full]
    missing = [(i, addr) for i in range(len(ranks))
               for addr in sorted(set(representatives(i))-cache[i].keys())]
    unseen = [(questions[i], addr) for i, addr in missing]
    extras = net.batch(unseen)
    policy.check_rows(net.texts, unseen, extras)
    for (i, addr), row in zip(missing, extras, strict=True):
        cache[i][addr] = row
    pairs = [(q, rank["views"]["bm25"][0]) for q, rank in zip(questions, ranks, strict=True)]
    small = own.batch(pairs)
    policy.check_rows(own.texts, pairs, small)
    result = []
    for i, row in enumerate(small):
        views = {v:cache[i][a] for v, a in zip(search.VIEWS, representatives(i), strict=True)}
        result.append(dict(own=row, **views))
    return result


def blind(binary, weights, data, index, config, split, out):
    start = time.perf_counter()

    def log(*args):
        print(split, *args, round(time.perf_counter()-start, 2), flush=True)

    plan = frozen(config, binary)
    texts, questions, ranks = policy.dataset(data, index, split)
    c.check(len(texts) == 3254 and len(questions) == {"xquad":1190, "test":2204}[split],
            "incomplete test")
    fetch = ft.cached(data/"vectors")
    net = read.Reader(binary, weights, texts, fetch)
    live = batches(net, questions, ranks, plan, True, log)
    measured = net.count
    corpus.write(out/"live.json", live)
    full = batches(net, questions, ranks, plan, False, log)
    corpus.write(out/"full.json", full)
    decisions = [policy.audit(r, rows, plan["scale"], actual)
                 for r, rows, actual in zip(ranks, full, live, strict=True)]
    costs = policy.costs(decisions, net.count-measured)
    c.check(costs["opened"] == measured, "incorrect access log")
    corpus.write(out/"decisions.json", decisions)
    own = read.Reader(binary, weights, texts, None, kind="own")
    separate = controls(net, own, questions, ranks, full)
    corpus.write(out/"views.json", separate)
    corpus.write(out/"costs.json", dict(**costs, extra=net.count-measured-costs["full"],
                                        own=own.count))
    log("complete", costs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "weights", "data", "index", "config", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("split", choices=("xquad", "test"))
    blind(**vars(parser.parse_args()))
