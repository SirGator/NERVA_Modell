"""Independent, depth-major calculation with byte dictionaries and scalar probabilities."""
import argparse
from collections import Counter
import hashlib
import json
from math import exp, fsum, isclose, log2, sqrt
from pathlib import Path
from statistics import median

CORPUS = "86c4e6aa9db7c042ec79f339dcb96d42b0075e16b8fc2e86bf0ca57e2dc565ed"
SPLIT = 1_003_854
DEPTH = 10
BASE = 1/256


def require(cond, message):
    if not cond:
        raise ValueError(message)


def longest(train, generated):
    """Longest common substring, excluding both the initial prompt and newline."""
    low, high = 0, len(generated)+1
    while low+1 < high:
        n = (high+low)//2
        if any(generated[i:i+n] in train for i in range(len(generated)-n+1)):
            low = n
        else:
            high = n
    return low


def train_layer(train, depth, past, gates):
    # For each depth, process the whole text anew. The shorter-context
    # prediction at a position comes from the earlier pass before its update.
    vocab = {}
    weights = {}
    for i in range(depth, len(train)):
        ctx, y = train[i-depth:i], train[i]
        if ctx not in vocab:
            vocab[ctx] = [1, {y: 1}]
            continue
        n, follows = vocab[ctx]
        t, k = len(follows), follows.get(y, 0)
        bucket = (n.bit_length()-1, t.bit_length()-1)
        b, energy = weights.get(bucket, (0., 0.))
        mass = t*exp(b)
        g = n/(n+mass)
        prob = (k+mass*past[i])/(n+mass)
        grad = g*(k/n/prob-1)
        energy += grad**2
        weights[bucket] = max(-6., min(6., b-.25*grad/sqrt(1+energy))), energy
        past[i] = prob
        follows[y] = k+1
        vocab[ctx][0] += 1
    for (a, b), (scale, _) in weights.items():
        gates[(32*depth+a)*9+b] = scale
    return vocab, weights


def factor(n, t, weights):
    return t*exp(weights.get((n.bit_length()-1, t.bit_length()-1), (0.,))[0])


def scores(p, report):
    width = len(p)//10
    sections = [-fsum(map(log2,p[i:i+width]))/width for i in range(0,len(p),width)]
    require(report["bytes"] == len(p) and len(sections) == len(report["blocks"]) == 10, "wrong sample size")
    require(isclose(report["bpb"], fsum(sections)/10, abs_tol=1e-9), "changed log loss")
    require(max(abs(x-y) for x,y in zip(sections,report["blocks"])) < 1e-9, "block scores differ")
    return fsum(sections)/10


def audit_probabilities(train, test, report):
    # Only the true target needs to be evaluated on all positions for log loss.
    past = [BASE]*len(train)
    fixed, learned, reverse = ([BASE]*len(test) for _ in range(3))
    full = {i: [BASE]*256 for i in range(0,len(test),500)}
    prior = [test[max(0,i-DEPTH):i][::-1] for i in range(len(test))]
    gates = [0.]*((DEPTH+1)*32*9)
    results = {}
    minimum = report.get("minimum", 1)
    contexts, outcomes = Counter(), Counter()
    for d in range(DEPTH+1):
        table, scales = train_layer(train, d, past, gates)
        for n, counts in table.values():
            contexts[n] += 1
            outcomes[n] += len(counts)
        for i in range(d,len(test)):
            entry = table.get(test[i-d:i])
            if entry is not None and entry[0] >= minimum:
                n, counts = entry
                k, t = counts.get(test[i], 0), len(counts)
                a = factor(n, t, scales)
                learned[i] = (k+a*learned[i])/(n+a)
                fixed[i] = (k+t*fixed[i])/(n+t)
                if i in full:
                    full[i] = [(counts.get(j,0)+a*prob)/(n+a) for j,prob in enumerate(full[i])]
            rev = table.get(prior[i][-d:] if d else b"")
            if rev is not None and rev[0] >= minimum:
                n, counts = rev
                a = factor(n,len(counts),scales)
                reverse[i] = (counts.get(test[i],0)+a*reverse[i])/(n+a)
        del table
        if d in (0,1,4,10):
            key = {0:"marginal",1:"bigram",4:"wb4",10:"wb10"}[d]
            results[key] = scores(fixed,report["metrics"][key])
    results["adaptive"] = scores(learned,report["metrics"]["adaptive"])
    results["reversed"] = scores(reverse,report["metrics"]["reversed"])
    error = max(abs(a-b) for a,b in zip(gates,report["gates"],strict=True))
    require(error < 1e-8, "gate update mismatch")
    require([c["offset"] for c in report["checks"]] == list(full), "wrong simulation probes")
    voltage = max(abs(a-b) for c in report["checks"] for a,b in zip(full[c["offset"]],c["p"],strict=True))
    require(voltage < 1e-5, "unexpected potential")
    remaining = [n for n in contexts if n >= minimum]
    nodes = sum(contexts[n] for n in remaining)
    edges = sum(outcomes[n] for n in remaining)
    require(nodes == report["nodes"] and edges == report["edges"], "unexpected table size")
    if "budget" in report:
        # Layout exported by the native program, including vector descriptors and sentinel.
        layout = report["layout"]
        def needed(n, m):
            return layout["overhead"] + n*layout["node"] + (1+m)*layout["edge"]
        require(needed(nodes,edges)==report["bytes_used"]<=report["bytes_allocated"]<=report["budget"],
                "incorrect memory accounting")
        require(minimum == 1 or needed(nodes+contexts[minimum-1],edges+outcomes[minimum-1]) > report["budget"],
                "premature pruning")
    return dict(bpb=results, gate_error=error, voltage_error=voltage)


def audit_samples(train, samples):
    observed = []
    design = [(p,s) for p in ("I ","The ","What ","My ") for s in range(741,745)]
    require([(r["prompt"],r["seed"]) for r in samples] == design, "changed prompts")
    for row in samples:
        raw = bytes(row["bytes"])
        require(0 < len(raw) <= 160 and raw.decode(errors="replace") == row["text"], "incorrect byte sample")
        require(row["ended"] == raw.endswith(b"\n") and b"\n" not in raw[:-1]
                and (row["ended"] or len(raw) == 160), "wrong stop")
        body = raw.removesuffix(b"\n")
        observed.append(dict(seed=row["seed"], prompt=row["prompt"], length=len(body),
                             longest=longest(train,body), verbatim=bool(body) and body in train))
    return dict(ended=sum(r["ended"] for r in samples),
                complete_copies=sum(r["verbatim"] for r in observed),
                median_length=median(r["length"] for r in observed),
                median_match=median(r["longest"] for r in observed), details=observed)


def audit(folder, corpus=None):
    train, test = (((corpus or folder)/f"{part}.txt").read_bytes() for part in ("train","test"))
    require(len(train) == SPLIT and hashlib.sha256(train+test).hexdigest() == CORPUS, "incorrect split")
    report = json.loads((folder/"report.json").read_text())
    return dict(validation=audit_probabilities(train,test,report), samples=audit_samples(train,report["samples"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--corpus", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.folder,args.corpus), indent=2, allow_nan=False))
