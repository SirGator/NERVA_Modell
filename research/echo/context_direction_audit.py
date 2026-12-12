"""Recompute E6d pair activation sets and score each frozen trajectory."""
import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path

from observatory import journal
from .audit import require
from .context_bound import EXTRA, ordered_inputs
from .context_order import fragments, assess
from .context_report import compare_block, read_trace, timeline
from .context_scale import WIDTHS, WIRING, PRACTICE, PHASES
from .run import KEYS
from .sequence_audit import select
from .transfer_audit import archive


def predict(wires, first, second, asymmetric):
    """The threshold test applies only to two different physical ports."""
    require(first != second, "repeated port")
    return [cell for cell, group in enumerate(wires, EXTRA)
            if first in group and second in group and (not asymmetric or group[0] == second)]


def verify_pairs(records, triples, table, wires, asymmetric):
    counts = Counter()
    require(len(records) == len(triples) == 8, "pair count")
    for item, (a,x,c) in zip(records, triples):
        require(item["third"] == c["sent"] and item["rows"] == [a["i"], x["i"]], "pair changed")
        for field, p, q in (("original",a,x), ("swapped",x,a)):
            ids = predict(wires, p["port"], q["port"], asymmetric)
            counts[field] += bool(ids)
            for gap in (600,1200):
                r = item[str(gap)][field]
                require(r["ids"] == (ids if gap == 600 else []), "wrong active cells")
                require(r["order"] == p["sent"]+q["sent"], "wrong input order")
                require(len(r["drive"]) == len(table), "missing motor")
                k = select(r["drive"])
                require(r["response"] == (None if k is None else table[k]), "wrong response")
        left, right = (item["600"][key] for key in ("original","swapped"))
        counts["distinguishable"] += left["ids"] != right["ids"]
        counts["disjoint"] += set(left["ids"]).isdisjoint(right["ids"])
        counts["same_choice"] += left["response"] == right["response"]
        counts["original_correct"] += left["response"] == c["sent"]
        counts["swapped_returns_second"] += right["response"] == x["sent"]
        counts["same_after_delay"] += item["1200"]["original"]["response"] == item["1200"]["swapped"]["response"]
        counts["pairs"] += 1
    return counts


def audit(root, dest, binary):
    totals = defaultdict(Counter)
    binary_hash = journal.fingerprint(binary)
    checked = []
    for material, layout in ((7621,"normal"),(7623,"reverse")):
        table = KEYS if layout == "normal" else KEYS[::-1]
        folder = root/f"{material}-{layout}"
        base = json.loads((root/f"scale-{material}"/"results.json").read_text())
        meta, rows = archive(folder, base["binary"])
        timeline(material, rows, table)
        triples = fragments(rows)
        data = json.loads((dest/f"results-{material}.json").read_text())
        require(data["binary"] == binary_hash and data["material"] == material
                and data["journal"] == meta["hashes"]["journal.jsonl"] == base["journal"], "archive mismatch")
        ref = {(r["width"],r["seed"]):r for r in base["measurements"] if r["tau"] == 300}
        runs = {(r["width"],r["wiring"],r["asymmetric"]):r for r in data["measurements"]}
        require(len(runs) == len(data["measurements"]) == 24, "bad grid")
        for (width, wiring, asymmetric), r in runs.items():
            require(width in WIDTHS[1:] and wiring in WIRING and type(asymmetric) is bool
                    and r["material"] == material, "wrong assignment")
            tag = f"{material}-n{width}-s{wiring}-"+("unequal" if asymmetric else "equal")
            path = dest/(tag+".json.gz")
            require(r["name"] == tag and journal.fingerprint(path) == r["sha256"], "raw data changed")
            with gzip.open(path) as f:
                raw = json.load(f)
            require(raw["measurements"] == {k:v for k,v in r.items() if k != "sha256"}, "changed result")
            last = raw["training"][-1]
            record = dict(r, neurons=width+EXTRA, routes=last["routes"], edges=last["synapses"])
            read_trace(raw["training"], rows[:PRACTICE], table, record, "training", False)
            for field, key in (("tests","scores"),("blocked","blocked")):
                measured = read_trace(raw[field],rows[PRACTICE:],table,record,field,False)
                require(measured == r[key], "score differs from readout")
            earlier = ref[width,wiring]
            require(earlier["blocked"] == r["blocked"], "blocked trajectories differ")
            if not asymmetric:
                require(r["initial"] == earlier["sha_initial"] and r["checkpoint"] == earlier["sha_learned"]
                        and r["scores"] == earlier["scores"], "E6c control diverged")
            wires = list(ordered_inputs(width, wiring))
            counts = verify_pairs(raw["pairs"], triples, table, wires, asymmetric)
            records = [dict(t) for t in raw["pairs"]]
            for item in records:
                for gap in (600,1200):
                    item[gap] = item.pop(str(gap))
            require({str(k):v for k,v in assess(records).items()} == r["order"], "pair score mismatch")
            for phase in PHASES:
                block = compare_block(r["scores"][phase], ref[0,91]["scores"][phase], r["blocked"][phase])
                for name in ("forks","prefix3","prefix4","prefix6","combination"):
                    counts[name] += block[name]
            counts["changed"] += r["retained"]["changed"]
            counts["retained"] += r["retained"]["correct"]
            counts["runs"] += 1
            counts["fewer_same"] += r["order"]["600"]["same_choice"] < runs[
                width,wiring,False]["order"]["600"]["same_choice"]
            checked.append(dict(name=tag,sha256=r["sha256"],counts=counts))
            totals[width,asymmetric].update(counts)
    return dict(binary=binary_hash, checked=checked, summary=[
        dict(width=w,asymmetric=a,**counts) for (w,a), counts in sorted(totals.items())])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--binary", type=Path, required=True)
    args = parser.parse_args()
    print(journal.compact(audit(args.root, args.dest, args.binary)))
