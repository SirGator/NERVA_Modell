"""Exhaustive check on every changed search and the largest residual per test set."""
import argparse
from pathlib import Path
import time

from passage_memory import corpus as c, features as ft
from . import corpus, extend, policy, read, run, search


def audit(binary, weights, data, index, config, blind, more, out):
    start = time.perf_counter()
    plan = run.frozen(config, binary)
    fetch = ft.cached(data/"vectors")
    ceiling = extend.Ceiling(plan["gate"])
    report = []
    for split in ("xquad", "test"):
        texts, questions, ranks = policy.dataset(data, index, split)
        bank = search.Bank(texts, fetch)
        reader = read.Reader(binary, weights, texts, fetch)
        decisions = corpus.read(blind/split/"decisions.json")
        extended = [row for i in range(0,len(questions),128)
                    for row in corpus.read(more/split/f"{i:04d}.json")]
        gaps = [max(0,r["coarse"][d["opened"]]-d["value"])
                for r,d in zip(ranks,decisions,strict=True)]
        cases = {i for i,t in enumerate(extended) if t["place"] >= search.LIMIT}
        cases.add(gaps.index(max(gaps)))
        for j in sorted(cases):
            q, record = questions[j], extended[j]
            chunk = (j//64)*64
            rank = bank.candidates(questions[chunk:chunk+64], entire=True)[j-chunk]
            c.check(dict(rank,order=rank["order"][:9],coarse=rank["coarse"][:9]) == ranks[j],
                    "old ranking differs")
            pairs = [(q,i) for i in range(len(texts))]
            rows = reader.batch(pairs, plan["gate"])
            policy.check_rows(texts, pairs, rows)
            # Visit in digest order. Compute the maximum independently with
            # tie-breaking by the original fused rank. No early stop or pruning.
            ranked = []
            for k, addr in enumerate(rank["order"]):
                drive = rows[addr]["drive"]
                c.check(drive <= ceiling.before(reader,q,addr), "unsafe upper bound")
                value = rank["coarse"][k] - policy.penalty(drive,plan["scale"])
                ranked.append((value,-k,addr))
            best, neg, addr = max(ranked)
            c.check(best == record["score"] and -neg == record["place"] and rows[addr] == record["winner"],
                    "continued result differs from the exhaustive maximum")
            report.append(dict(split=split, position=j, query=c.digest(q), checked=len(rows),
                               gap=gaps[j], value=best, rank=1-neg, gain=best-decisions[j]["value"]))
            corpus.write(out/f"{split}-{j:04d}.json", rows)
            print(split,j,gaps[j],best,1-neg,round(time.perf_counter()-start,1),flush=True)
    corpus.write(out/"checks.json",report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("binary","weights","data","index","config","blind","more","out"):
        parser.add_argument(name, type=Path)
    audit(**vars(parser.parse_args()))
