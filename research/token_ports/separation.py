"""Audit signed processing groups and visual separation without classifying in the model."""
import argparse
import csv
import gzip
import hashlib
from itertools import product
from pathlib import Path
import struct
import subprocess

import numpy as np

from audit import require, rows
from four import CYCLE
from placement import HERE, MODEL, measure

BASE = HERE / "integration/integration/gain2-tau35"
GROUPS = ("pixels", "sensors", "direct_e", "direct_i", "indirect_e", "indirect_i",
          "sources", "sum", "input", "output")
SEEDS = range(15201, 15221)
ARMS = ("paired", "base")
N = 578


def reference():
    contexts = {}
    for r in rows(BASE/"edges.tsv"):
        if r["arm"] == "paired":
            ports = tuple(map(int, r["ports"].split(",")))
            contacts = [tuple(map(int, p.split(">"))) for turn in r["contacts_per_round"].split("/")
                        for p in turn.split(",") if p]
            contexts[int(r["seed"]), int(r["swap"])] = (ports, contacts)
    original = {}
    for r in rows(BASE/"results.tsv"):
        if r["arm"] in ARMS:
            key = (int(r["seed"]), int(r["swap"]), r["arm"])
            original.setdefault(key, []).append(r)
    return contexts, original


def fields():
    counts = [0]*4
    pixels, labels, light, masks = [], [], [], []
    for c in CYCLE[::-1]*3:
        mask = 2 + counts[c]//2
        value = (190, 235)[counts[c] % 2]
        counts[c] += 1
        x = np.zeros((8, 8))
        x[:, (c % 2)*4:(c % 2 + 1)*4] = value
        x[mask] = 0
        pixels.append((x if c < 2 else x.T).flatten())
        labels.append(c)
        masks.append(mask)
        light.append(value)
    return tuple(map(np.array, (pixels, labels, light, masks)))


PIXELS, LABELS, LIGHT, MASKS = fields()
MATCH = ((LIGHT[:, None] != LIGHT) & (MASKS[:, None] != MASKS))
CLASS = np.arange(4)[None, None, :] == LABELS[None, :, None]
BLOCKS = MATCH[:, :, None] & CLASS
require((BLOCKS.sum(1) == 5).all(), "unbalanced controls")


def compare(x):
    norm = np.linalg.norm(x, axis=1, keepdims=True)
    unit = np.divide(x, norm, out=np.zeros_like(x, dtype=float), where=norm != 0)
    means = ((unit @ unit.T)[:, :, None]*BLOCKS).sum(axis=1)/5.
    same, opposite, left, right = (means[np.arange(48), LABELS ^ k] for k in range(4))
    gap = same - np.maximum.reduce([opposite, left, right])
    return np.array([same, opposite, (left+right)/2, gap]), gap > 1e-8


def block(stream, key, graph, originals):
    magic, seed, swap, base, n = struct.unpack("<8sQBBI", stream.read(22))
    require((magic, seed, swap, base, n) == (b"NVPOP01\n", key[0], key[1], ARMS.index(key[2]), N),
            "missing or reordered population")
    ids = np.frombuffer(stream.read(8*n), "<u8")
    roles = np.frombuffer(stream.read(n), "u1")
    require(len(set(ids)) == n and (roles <= 6).all(), "bad cell metadata")
    samples = np.frombuffer(stream.read(48*6*n), [("counts", "<u2", n), ("traces", "<f4", n)])
    require(np.isfinite(samples["traces"]).all() and (samples["traces"] >= 0).all(), "bad traces")
    ports, contacts = graph
    index = {int(i): j for j, i in enumerate(ids)}
    inputs, outputs = [index[i] for i in ports[:4]], [index[i] for i in ports[4:]]
    require(set(np.flatnonzero(roles == 5)) == set(inputs) and set(np.flatnonzero(roles == 6)) == set(outputs),
            "different input/output identities")
    require(set(ids[roles == 0]) == set(range(64)) | {578, 579}, "unexpected sensors")
    # Two action copies also have the Sensory role. There is no feedback in this experiment.
    for field in ("counts", "traces"):
        require(not samples[field][:, [index[578], index[579]]].any(), "unexpected action feedback")
    for field, name, ports in (("counts", "spikes", outputs), ("traces", "in", inputs), ("traces", "out", outputs)):
        expected = np.array([[float(r[name+str(i)]) for i in range(4)] for r in originals], dtype=np.float32)
        require(np.array_equal(samples[field][:, ports], expected), "activity differs from the original run")
    matrix = np.zeros((n, 4))
    for src, dst in contacts:
        if index[dst] in outputs:
            row = index[src]
            require(roles[row] in (1, 3), "unexpected source")
            matrix[row, outputs.index(index[dst])] += 1
    require(matrix.max() == 1 and np.all(matrix.sum(0) == 32), "unexpected contact count")
    return ids, roles, inputs, outputs, matrix, samples


def observations(group, data, field):
    ids, roles, inputs, outputs, weights, sample = data
    values = sample[field].astype(float)
    if group == "pixels":
        return PIXELS
    if group == "sensors":
        return values[:, ids < 64]
    if group in GROUPS[2:6]:
        return values[:, roles == GROUPS.index(group)-1]
    if group == "sources":
        return values[:, weights.sum(1) > 0]
    if group == "sum":
        return values @ weights
    return values[:, inputs if group == "input" else outputs]


def preference(x, labels):
    target = x[np.arange(48), labels]
    rivals = np.where(np.arange(4)[None, :] == labels[:, None], -np.inf, x)
    return target - rivals.max(axis=1)


def analyze(stream):
    context, originals = reference()
    for seed in SEEDS:
        series, identity = {}, None
        for swap, arm in product(range(4), ARMS):
            key = seed, swap, arm
            data = block(stream, key, context[seed, swap], originals[key])
            if identity is None:
                identity = data[:2]
            require(all(np.array_equal(a,b) for a,b in zip(identity, data[:2])), "unit labels changed")
            output = observations("output", data, "traces")
            counts = observations("output", data, "counts")
            labels = (LABELS + swap) % 4
            target = output[np.arange(48), labels]
            success = ((target == output.max(1)) & ((target[:, None] == output).sum(1) == 1)
                       & (counts[np.arange(48), labels] > 0))
            for group in GROUPS:
                active = observations(group, data, "counts")
                for field in ("counts", "traces"):
                    values = observations(group, data, field)
                    similarity, wins = compare(values)
                    margin = preference(values, labels) if group in ("input", "output", "sum") else np.full(48, np.nan)
                    series.setdefault((arm, group, field), []).append(
                        (values.shape[1], (active > 0).mean(), similarity, wins, success, margin))
        for (arm, group, field), samples in series.items():
            n, density, similarities, wins, success, margin = (np.array(s) for s in zip(*samples))
            native = margin > 0
            rankable = group in ("input", "output", "sum")
            additional = dict(rank=native.sum(), rank_all=native.all(0).sum(), rank_ties=(margin == 0).sum(),
                              lost=(native & ~success).sum(), gained=(~native & success).sum()) if rankable else {}
            hits = wins.all(0)
            response = success.all(0)
            yield dict(seed=seed, arm=arm, group=group, field=field, mean_size=n.mean(),
                       density=density.mean(), **dict(zip(("same", "opposite", "overlap", "gap"),
                                                          similarities.mean(axis=(0, 2)))),
                       wins=wins.sum(), all_four=hits.sum(), functional=response.sum(),
                       separated_and_correct=(hits & response).sum(), separated_but_wrong=(hits & ~response).sum(),
                       singles=success.sum(), **{k: additional.get(k, "-") for k in
                           ("rank", "rank_all", "rank_ties", "lost", "gained")})
    require(not stream.read(1), "unexpected additional graph")


def audit(raw):
    for name in ("edges.tsv", "results.tsv"):
        with gzip.open(BASE/(name + ".gz"), "rb") as ref:
            require(ref.read() == (raw/name).read_bytes(), "changed reference trajectory " + name)
    with (raw/"pop.bin").open("rb") as stream:
        return list(analyze(stream))


def write(path, data):
    with path.open("x") as f:
        out = csv.DictWriter(f, fieldnames=data[0], delimiter="\t", lineterminator="\n")
        out.writeheader()
        out.writerows(data)


def report(path):
    table = list(rows(path/"observations.tsv"))
    expected = set(product(SEEDS, ARMS, GROUPS, ("counts", "traces")))
    for r in table:
        expected.remove((int(r["seed"]), r["arm"], r["group"], r["field"]))
        correct, solved, total, common, wrong = (int(r[k]) for k in
            ("functional", "all_four", "wins", "separated_and_correct", "separated_but_wrong"))
        require(0 <= common <= correct <= 48 and 0 <= wrong <= 48-correct and common+wrong == solved
                and 0 <= 4*solved <= total <= 192 and 0 <= float(r["density"]) <= 1
                and -1 <= float(r["gap"]) <= 1, "invalid geometry")
        if r["group"] in ("input", "output", "sum"):
            pref, strict, ties, lost, gained = (int(r[k]) for k in ("rank", "rank_all", "rank_ties", "lost", "gained"))
            require(0 <= 4*strict <= pref <= 192 - ties and 0 <= lost <= pref and 0 <= gained <= 192 - pref
                    and pref - lost + gained == int(r["singles"]), "broken paired comparisons")
    require(not expected, "missing results")
    for arm in ARMS:
        print(arm, "n active same opposite overlap gap hits strict functional separated-but-wrong")
        for group, field in product(GROUPS, ("counts", "traces")):
            subset = [r for r in table if (r["arm"],r["group"],r["field"]) == (arm,group,field)]
            if arm == "paired":
                require(sum(int(r["functional"]) for r in subset) == 417, "reference changed")
            if group in ("input", "output", "sum"):
                print("rank", group, field, *(sum(int(r[k]) for r in subset)
                      for k in ("rank", "rank_all", "rank_ties", "lost", "gained")))
            print(group, field, *(f"{np.mean([float(r[k]) for r in subset]):.4f}" for k in
                   ("mean_size", "density", "same", "opposite", "overlap", "gap")),
                  *(sum(int(r[k]) for r in subset) for k in
                    ("wins", "all_four", "functional", "separated_but_wrong")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--collect", type=Path)
    source.add_argument("--raw", type=Path)
    source.add_argument("--report", type=Path, default=HERE/"separation")
    args = parser.parse_args()
    path = args.collect or args.raw
    if args.collect:
        subprocess.run(["cargo", "build", "--release", "--example", "token_binding", "--locked"],
                       cwd=MODEL, check=True)
        elapsed, peak = measure(path, ["--four", "--separation", path.resolve()/"pop.bin",
                                        "--integration","2","35","integration","32","50"])
        write(path/"resources.tsv", [dict(elapsed_s=elapsed, peak_KiB=peak)])
    if path:
        results = audit(path)
        metadata, = list(rows(path/"resources.tsv"))
        metadata.update(sha256=hashlib.sha256((path/"pop.bin").read_bytes()).hexdigest(),
                        raw_bytes=(path/"pop.bin").stat().st_size)
        write(path/"observations.tsv", results)
        write(path/"record.tsv", [metadata])
    report(path or args.report)


if __name__ == "__main__":
    main()
