"""Choose the penalty on development F1 alone. No test split is read here."""
import argparse
from hashlib import sha256
from pathlib import Path
import time

from passage_memory import corpus as c, features as ft, measure
from . import corpus, policy, read


SCALES = (0, 256, 512, 1024, 1536, 2048, 3072, 4096)


def evaluate(cases, bank, ranks, predictions, scale):
    by_address = {t:i for i,t in enumerate(bank)}
    scores, decisions, correct = [], [], 0
    for case, rank, rows in zip(cases, ranks, predictions, strict=True):
        c.check(c.digest(case.question) == rank["query"], "unmatched question")
        choice = policy.audit(rank, rows, scale)
        prediction = rows[choice["winner"]]
        correct += prediction["address"] == by_address[case.text]
        scores.append(measure.credit(prediction["answer"], case.targets))
        decisions.append(choice)
    return dict(scale=scale, source=correct/len(cases), **measure.mean(scores),
                **policy.costs(decisions, sum(map(len, predictions))))


def develop(binary, weights, data, index, source, base, out):
    start = time.perf_counter()
    gate = corpus.read(source)
    c.check(gate["reader"] == read.READER_DIGESTS["semantic"], "different reader")
    bank, questions, ranks = policy.dataset(data, index, "dev")
    net = read.Reader(binary, weights, bank, ft.cached(data/"vectors"))
    full = []
    for i in range(0, len(ranks), 128):
        full.extend(policy.full(net, questions[i:i+128], ranks[i:i+128], gate))
        print(len(full), net.count, round(time.perf_counter() - start, 1), flush=True)
    corpus.write(out/"full.json", full)
    cases = corpus.question_order(corpus.load(base, None, "dev", labels=True))
    c.check(len(cases) == 977, "wrong development set")
    trials = [evaluate(cases, bank, ranks, full, s) for s in SCALES]
    winner = max(trials, key=lambda t: (t["f1"], -t["scale"]))
    corpus.write(out/"report.json", trials)
    corpus.write(out/"policy.json", dict(gate=gate, scale=winner["scale"],
                 readers=read.READER_DIGESTS, model=sha256(binary.read_bytes()).hexdigest()))
    print("best", winner, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "weights", "data", "index", "source", "base", "out"):
        parser.add_argument(name, type=Path)
    develop(**vars(parser.parse_args()))
