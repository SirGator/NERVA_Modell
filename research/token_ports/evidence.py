"""Audit the measured assignment identity, threshold and each installed source."""
from collections import Counter, defaultdict
from pathlib import Path
import math
import sys

from audit import require, rows

HERE = Path(__file__).parent
DATA = HERE / "exposure/exposure/48-9-8"


def inspect(path):
    assignments = {("paired", 0): "paired", ("paired", 1): "reversed",
                   ("independent", 0): "balanced"}
    observed = defaultdict(list)
    ports = {}
    for r in rows(DATA / "edges.tsv"):
        seed = int(r["seed"])
        arm = assignments.get((r["arm"], int(r["swap"])))
        if not arm:
            continue
        ports[seed] = set(map(int, r["ports"].split(",")))
        for batch in r["contacts_per_round"].split("/"):
            for contact in filter(None, batch.split(",")):
                source, target = map(int, contact.split(">"))
                observed[seed, arm, target].append(source)
    scores = defaultdict(list)
    worst, passed, seen = 0., Counter(), set()
    for r in rows(path):
        seed, source, target, n = (int(r[k]) for k in ("seed", "source", "target", "samples"))
        key = seed, source, target
        require(n == 16 and key not in seen and source not in ports[seed] and target in ports[seed],
                "unexpected endpoint, count or repeated edge")
        seen.add(key)
        p, q, b, d = (float(r[k]) for k in ("paired", "reversed", "balanced", "effect"))
        error = max(abs(p - b - d), abs(b - q - d))
        require(all(map(math.isfinite, (p, q, b, d))) and error < 1e-10, "identity outside tolerance")
        worst = max(worst, error)
        for arm, value in (("paired", p), ("reversed", q), ("balanced", b)):
            active = value >= .01*n
            require(str(active).lower() == r[f"passes_{arm}"], "threshold mismatch")
            if active:
                scores[seed, arm, target].append((-value, source))
        passed[p >= .01*n, q >= .01*n] += 1
    require({(s, t) for s, _, t in seen} ==
            {(s, t) for s in range(15021, 15041) for t in ports[s]}, "missing receiver")
    count = Counter()
    for k in set(scores) | set(observed):
        ranked = [source for _, source in sorted(scores[k])[:8]]
        require(observed[k] == ranked, f"source ranking differs at {k}")
        count[k[1]] += len(ranked)
    print("candidates", len(seen), "worst error", worst, "threshold", passed, "formed", count)


if __name__ == "__main__":
    inspect(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "evidence.tsv")
