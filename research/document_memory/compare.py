"""Evaluate the exploratory continuation against the sealed eight-passage run."""
import argparse
from pathlib import Path

from passage_memory import corpus as c, measure
from . import corpus, policy, score


def compare(data, index, blind, more, base, xquad, out, split):
    bank, questions, ranks = policy.dataset(data, index, split)
    capped = corpus.read(blind/split/"live.json")
    choices = corpus.read(blind/split/"decisions.json")
    before = [rows[d["winner"]] for rows,d in zip(capped, choices, strict=True)]
    extensions = [row for i in range(0,len(questions),128)
                  for row in corpus.read(more/split/f"{i:04d}.json")]
    after = [item["winner"] for item in extensions]
    policy.check_rows(bank, [(q,r["address"]) for q,r in zip(questions,after,strict=True)], after)
    for old, rank, decision, new in zip(before, ranks, choices, extensions, strict=True):
        delta = new["score"] - decision["value"]
        residual = max(0,rank["coarse"][decision["opened"]]-decision["value"])
        c.check(0 <= delta <= residual and (delta > 0) == (new["place"] >= 8)
                and (delta > 0 or new["winner"] == old), "outside the predicted score interval")
        c.check(0 <= new["reads"] <= new["screened"] <= len(bank)-len(rank["order"])+1 and
                (not decision["certified"] or new["screened"] == 0), "invalid accounting")
    cases = corpus.question_order(corpus.load(base, xquad, split, labels=True))
    c.check(questions == [v.question for v in cases], "wrong order")
    def grade(rows):
        return [measure.credit(r["answer"],v.targets) for r,v in zip(rows,cases,strict=True)]
    first, last = grade(before), grade(after)
    labels = [v.title for v in cases]
    changed = [i for i,t in enumerate(extensions) if t["place"]>=8]
    report = dict(n=len(cases), screened=sum(t["screened"] for t in extensions),
                  reads=sum(t["reads"] for t in extensions), sampled=sum(t["audited"] for t in extensions),
                  changed=len(changed), changed_text=sum(before[i]["answer"]!=after[i]["answer"] for i in changed),
                  improved_source=sum(bank[after[i]["address"]]==cases[i].text for i in changed),
                  lost_source=sum(bank[before[i]["address"]]==cases[i].text for i in changed),
                  new_ranks=[extensions[i]["place"]+1 for i in changed],
                  capped=measure.mean(first), continued=measure.mean(last),
                  paired=score.comparison(labels,last,first))
    corpus.write(out/(split+".json"),report)
    print(split,report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data","index","blind","more","base","xquad","out"):
        parser.add_argument(name, type=Path)
    for part in ("xquad","test"):
        compare(**vars(parser.parse_args()), split=part)
