"""Resume a capped search. Derive a tighter bound using text cues only."""
import argparse
from dataclasses import dataclass
import math
from pathlib import Path
import time

from passage_memory import corpus as c, evidence, features as ft
from . import corpus, policy, read, run, search


class Ceiling:
    """Upper bound on a valid native drive, including its 1e-4 sum check."""
    DENOM = 1 << 20
    UNKNOWN = {0, 1, 4, 13}

    def __init__(self, gate):
        self.gate = gate
        self.mean, self.scale = gate["mean"], gate["scale"]
        w = gate["weights"]
        c.check(gate["part"] == "combined" and len(w) == 43 and
                len(self.mean) == len(self.scale) == 14 and
                all(abs(x) <= 64 for x in w) and all(s > 0 for s in self.scale),
                "different evidence circuit")
        # Each scaled summand rounds towards positive infinity, even when negative.
        ints = [math.ceil(x*self.DENOM) for x in w]
        self.base = ints[0] + 128
        self.fixed = []
        for i in range(14):
            first = 1+3*i
            partial = [sum(ints[first:first+k]) for k in range(4)]
            if i in self.UNKNOWN:
                self.base += max(partial)
            else:
                self.fixed.append((i, self.mean[i], self.scale[i], partial))

    def limit(self, entry):
        values = evidence.values(entry, "combined")
        c.check(len(values) == 14 and all(map(math.isfinite, values)), "invalid evidence")
        upper = self.base
        for i, mean, scale, table in self.fixed:
            z = (values[i]-mean)/scale
            upper += table[(z >= -1.) + (z >= 0.) + (z >= 1.)]
        return upper/self.DENOM

    def before(self, reader, q, addr):
        ctx = reader.sequence(reader.texts[addr])
        # Placeholder span fills only the fields explicitly discarded by limit.
        placeholder = dict(start=ctx.starts[0], end=ctx.ends[0], strength=0., margin=0.)
        entry = evidence.features(ctx, reader.sequence(q), placeholder)
        return self.limit(entry)


@dataclass
class State:
    winner: dict
    place: int
    score: int
    next_index: int
    screened: int = 0
    reads: int = 0
    audit: tuple | None = None

    def record(self):
        return dict(winner=self.winner, place=self.place, score=self.score,
                    screened=self.screened, reads=self.reads, audited=self.audit is not None)


def resume(reader, questions, ranks, reached, gate, scale, sample=False, progress=None):
    """Continue in original order. Never change a winner on equality."""
    bound = Ceiling(gate)
    states = []
    for q, rank, live in zip(questions, ranks, reached, strict=True):
        c.check(rank["query"] == c.digest(q) and
                len(rank["order"]) == len(reader.texts) == len(rank["coarse"]) and
                sorted(rank["order"]) == list(range(len(reader.texts))) and
                rank["coarse"] == sorted(rank["coarse"], reverse=True), "incomplete continuation")
        choice = policy.choose(rank, live, scale)
        c.check(choice is not None and len(live) == choice["opened"], "wrong start")
        pick = choice["winner"]
        states.append(State(live[pick], pick, choice["value"], len(live)))
    start = reader.count
    outstanding = list(range(len(states)))
    step = 0
    while outstanding:
        pending, pairs, ceilings = [], [], []
        for j in outstanding:
            state, rank, q = states[j], ranks[j], questions[j]
            n = len(rank["order"])
            while state.next_index < n:
                k = state.next_index
                coarse = rank["coarse"][k]
                if coarse <= state.score:
                    break
                addr = rank["order"][k]
                high = bound.before(reader, q, addr)
                state.next_index += 1
                state.screened += 1
                if coarse - policy.penalty(high, scale) <= state.score:
                    if sample and state.audit is None:
                        state.audit = (addr, high)
                    continue
                pairs.append((q, addr))
                ceilings.append(high)
                pending.append(j)
                break
        rows = reader.batch(pairs, gate)
        policy.check_rows(reader.texts, pairs, rows)
        for j, high, row in zip(pending, ceilings, rows, strict=True):
            c.check(row["drive"] <= high, "unsafe bound for a new candidate")
            state = states[j]
            state.reads += 1
            k = state.next_index - 1
            value = ranks[j]["coarse"][k] - policy.penalty(row["drive"], scale)
            if value > state.score:
                state.place, state.score, state.winner = k, value, row
        outstanding = pending
        step += 1
        if progress and (step % 8 == 1 or not pending):
            progress(step, len(pending), sum(s.screened for s in states), reader.count-start)
    c.check(reader.count-start == sum(s.reads for s in states), "bad continuation count")
    if sample:
        checks = [(q, s.audit) for q, s in zip(questions, states, strict=True) if s.audit]
        pairs = [(q, addr) for q, (addr, _) in checks]
        probes = reader.batch(pairs, gate)
        policy.check_rows(reader.texts, pairs, probes)
        c.check(all(r["drive"] <= high for (_, (_, high)), r in zip(checks, probes, strict=True)),
                "unsafe bound for an omitted source")
    return [s.record() for s in states]


def extend(binary, weights, data, index, config, blind, out, split):
    start = time.perf_counter()
    def log(*args):
        print(split, *args, round(time.perf_counter()-start, 1), flush=True)

    plan = run.frozen(config, binary)
    texts, questions, ranks = policy.dataset(data, index, split)
    fetch = ft.cached(data/"vectors")
    reader = read.Reader(binary, weights, texts, fetch)
    bank = search.Bank(texts, fetch)
    live = corpus.read(blind/split/"live.json")
    full = corpus.read(blind/split/"full.json")
    bound = Ceiling(plan["gate"])
    for q, block in zip(questions, full, strict=True):
        for row in block:
            c.check(row["drive"] <= bound.before(reader, q, row["address"]), "bad known bound")
    log("verified", len(full)*8)
    for begin in range(0, len(ranks), 128):
        sl = slice(begin, begin+128)
        extended = bank.candidates(questions[sl], entire=True)
        for old, new in zip(ranks[sl], extended, strict=True):
            c.check(old == dict(new, order=new["order"][:9], coarse=new["coarse"][:9]),
                    "search ranking changed")
        rows = resume(reader, questions[sl], extended, live[sl], plan["gate"],
                      plan["scale"], sample=True, progress=log)
        corpus.write(out/f"{begin:04d}.json", rows)
        log("finished", begin+len(rows), reader.count)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("binary","weights","data","index","config","blind","out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("split", choices=("xquad", "test"))
    extend(**vars(parser.parse_args()))
