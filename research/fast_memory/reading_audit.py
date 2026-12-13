"""Measure reuse of the full statement prefix and the query, excluding previous questions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from .reading import DIGEST, NAMES, check, encode, load, syntax


def prefixes(stories, grammar):
    for story in stories:
        facts = []
        for event in story:
            if not event[0]:
                facts.append(event)
                continue
            prompt = [*facts,event]
            encoded, _, _ = encode([prompt],grammar)
            yield (tuple(words for _,words,_ in prompt),
                   tuple((r["kind"],r["x"],r["y"]) for r in encoded[0]))


def audit(archive, report):
    check(sha256(archive.read_bytes()).hexdigest()==DIGEST,"changed corpus")
    training = [s for group in load(archive,"train") for s in group]
    grammar = syntax(training)
    raw, masked = (set(x) for x in zip(*prefixes(training,grammar),strict=True))
    out = {}
    for task, stories in zip(NAMES,load(archive,"test"),strict=True):
        pairs = list(prefixes(stories,grammar))
        records = report[task]
        check(len(pairs)==records["questions"],"unmatched population")
        hits = [a==b for a,b in zip(records["output"],records["targets"],strict=True)]
        fresh = [i for i,(_,code) in enumerate(pairs) if code not in masked]
        out[task] = dict(exact_in_train=sum(row in raw for row,_ in pairs),
                         unseen_masked=len(fresh), correct_unseen_masked=sum(hits[i] for i in fresh),
                         distinct_masked=len({pairs[i][1] for i in fresh}))
    return out


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("report",type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.archive,json.loads(args.report.read_text())),indent=2))
