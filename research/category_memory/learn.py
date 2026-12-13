"""Spherical clustering of binary context profiles. No role data in this stage."""

import argparse
from collections import Counter, defaultdict
from math import fsum, sqrt
from pathlib import Path
from allocation.corpus import draw
from allocation.freeze import verify
from capability_lab.choice import call
from capability_lab.experiment import check, save, signature
from corroboration.evaluate import write
from role_feedback.corpus import sample

SIZES = (32, 128)
MAX_WIDTH = 128
STEPS = 16


def observations(sentence, i):
    def at(j):
        return sentence[j] if 0 <= j < len(sentence) else None

    for j in (-2, -1, 1, 2):
        yield (j, at(i + j))
    yield (0, at(i - 1), at(i + 1))


def profiles(sentences):
    counts = Counter()
    seen = defaultdict(Counter)
    for words in sentences:
        for i, w in enumerate(words):
            counts[w] += 1
            seen[w].update(observations(words, i))
    by_word = {}
    support = Counter()
    for w, stats in seen.items():
        values = {
            repr((key, k)): n for key, n in stats.items() for k in range(min(6, n.bit_length()))
        }
        by_word[w] = values
        support.update(values.keys())
    # Frequency then selectivity within equally frequent observations.
    chosen = {}
    for w, values in by_word.items():
        keys = (x for x in values if support[x] >= 2)
        chosen[w] = sorted(keys, key=lambda x: (-values[x], support[x], x))[:MAX_WIDTH]
    vocab = sorted({x for row in chosen.values() for x in row})
    ids = {x: i for i, x in enumerate(vocab)}
    words = sorted(w for w, row in chosen.items() if row)
    queries = [sorted(ids[x] for x in chosen[w]) for w in words]
    return counts, words, vocab, queries


def mass(cue):
    # Positive integer approximation to 10 / sqrt(number of active contacts).
    return max(1, round(10 / sqrt(len(cue))))


def sums(cues, labels, size, width):
    centers = [Counter() for _ in range(size)]
    for cue, j in zip(cues, labels, strict=True):
        check(0 <= j < size and cue, "invalid assignment")
        delta = mass(cue)
        for i in cue:
            centers[j][i] += delta
    rows = [[] for _ in range(width)]
    for j, center in enumerate(centers):
        for i, n in center.items():
            rows[i].append([j, n])
    norms = [sum(n * n for n in center.values()) for center in centers]
    return dict(rows=rows, outputs=size), norms


def winner(counts, norms, prior):
    # Compare squared projections by integer cross products, including near ties.
    best = prior
    num, den = counts[best] ** 2, norms[best] or 1
    for i, x in enumerate(counts):
        if not x:
            continue
        d = norms[i]
        if x * x * den > num * d:
            best, num, den = i, x * x, d
    return best


def assign(binary, queries, state, norms, previous):
    (answer,) = call(binary, "allocate", [dict(op="probe", state=state, probes=queries)])
    verify(state, queries, answer)
    result = []
    for row, old in zip(answer["currents"], previous, strict=True):
        check(all(0 <= x < 2**24 and x == int(x) for x in row), "nonintegral response")
        result.append(winner(list(map(int, row)), norms, old))
    return result


def learn(binary, words, counts, queries, width, size):
    # At most ten integer units per word. Every partial sum is exact in f32.
    check(0 < len(words) <= 10000 and max(map(len, queries)) <= MAX_WIDTH, "profile capacity")
    seeds = []
    used = set()
    for i in sorted(
        range(len(words)), key=lambda i: (counts[words[i]] < 5, draw(words[i], 17001 + size))
    ):
        cue = tuple(queries[i])
        if cue in used:
            continue
        used.add(cue)
        seeds.append(i)
        if len(seeds) == size:
            break
    check(len(seeds) == size, "too few distinct seeds")
    state, norms = sums([queries[i] for i in seeds], range(size), size, width)
    labels = assign(binary, queries, state, norms, [0] * len(words))
    frames = []
    for step in range(STEPS + 1):
        state, norms = sums(queries, labels, size, width)
        value = fsum(sqrt(x) for x in norms)
        if frames:
            check(value > frames[-1]["objective"], "no strict progress")
        frame = dict(labels=labels, norms=norms, objective=value, active=sum(n > 0 for n in norms))
        frames.append(frame)
        new = assign(binary, queries, state, norms, labels)
        changed = sum(a != b for a, b in zip(labels, new, strict=True))
        frame["pending"] = changed
        print(size, step, frame["active"], changed, round(value, 5), flush=True)
        if not changed:
            break
        labels = new
    return dict(size=size, seeds=seeds, frames=frames)


def run(binary, data, out):
    lines, targets, nested = sample(data, "train")
    check(targets is None and nested is None, "unexpected labels")
    sentences = [q.terms for q in lines]
    counts, words, vocab, cues = profiles(sentences)
    print(len(lines), len(counts), len(words), len(vocab), sum(map(len, cues)), flush=True)
    records = [learn(binary, words, counts, cues, len(vocab), size) for size in SIZES]
    groups = {w: [r["frames"][-1]["labels"][i] for r in records] for i, w in enumerate(words)}
    dictionary = dict(source=signature(sentences), counts=counts, groups=groups, sizes=SIZES)
    save(out / "words.json.gz", dictionary)
    save(out / "learning.json.gz", dict(words=words, vocab=vocab, cues=cues, records=records))
    write(
        out / "groups.json",
        dict(
            dictionary=signature(dictionary),
            sizes=[len(lines), len(counts), len(words), len(vocab)],
            steps=[len(r["frames"]) - 1 for r in records],
            pending=[r["frames"][-1]["pending"] for r in records],
        ),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
