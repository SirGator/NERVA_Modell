"""External, identity-preserving readout. No simulation input depends on these measures."""
import argparse
from collections import Counter
import csv
import gzip
from pathlib import Path

from aesm.analysis import mask
from neural_scaling import runner as lab
from temporal_access.study import checksum
from .study import ARMS, BANK, NOVEL, VIEWS, design, request

PHASES = ("pre", "early", "rest", *(f"b{i:02d}" for i in range(1, 17)), "quiet", "interference", "omit")
CUTS = ("cut_all", "cut_new", "cut_old")
TRIAL = ("id", "cohort", "arm", "seed", "family", "n")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def classify(a, b, focus):
    return {"a": focus & (a - b), "both": focus & a & b,
            "reverse": focus & (b - a), "silent": focus - a - b}


def readout(hits):
    """Learned A cases must be absent at baseline and survive the two-window pause."""
    def any_response(stage):
        return hits[stage]["a"] | hits[stage]["b"]

    def only(stage, direction):
        other = "b" if direction == "a" else "a"
        return hits[stage][direction] - hits[stage][other]

    new_a = (only("early", "a") & only("rest", "a")) - any_response("pre")
    new_b = only("b16", "b") - any_response("pre") - any_response("early") - any_response("rest")
    sets = {"new_a": new_a, "new_b": new_b}
    for k in ("a", "b"):
        kept = sets["new_" + k] & only("b16", k) & only("quiet", k) & only("interference", k)
        sets["held_" + k] = kept
        sets["robust_" + k] = kept & only("omit", k)
    losses = {name: set() for name in ("first_both", "first_silent", "first_reverse")}
    running = new_a.copy()
    curve = []
    for i in range(1, 17):
        step = hits[f"b{i:02d}"]
        labels = classify(step["a"], step["b"], new_a)
        first = {"first_" + k: running & group for k, group in labels.items() if k != "a"}
        for k, cases in first.items():
            losses[k].update(cases)
        running &= labels["a"]
        curve.append(dict(step=i, new_a=len(new_a), uninterrupted=len(running),
                          **{k: len(v) for k, v in (labels | first).items()}))
    sets.update(losses, recovered=(new_a - running) & only("b16", "a"), uninterrupted=running)
    require(sum(len(x) for x in losses.values()) + len(running) == len(new_a), "first-loss partition")
    counts = {k: len(v) for k, v in sets.items()}
    for level in ("new", "held", "robust"):
        counts[level + "_joint"] = int(bool(sets[level + "_a"] and sets[level + "_b"]))
    counts["post_both"] = len(new_a & hits["b16"]["a"] & hits["b16"]["b"])
    counts["post_a"] = len(new_a & only("b16", "a"))
    counts["post_silent"] = len(new_a - any_response("b16"))
    for cut in CUTS:
        restored = new_a & only(cut, "a") - only("b16", "a")
        counts[cut + "_restored"] = len(restored)
        counts[cut + "_both_to_a"] = len(restored & hits["b16"]["a"] & hits["b16"]["b"])
        counts[cut + "_silenced"] = len(new_a & any_response("b16") - any_response(cut))
        counts[cut + "_lost_a"] = len(new_a & only("b16", "a") - only(cut, "a"))
    if "zoom" in hits:
        for view in VIEWS:
            for k in ("a", "b"):
                counts[view + "_" + k] = len(sets["held_" + k] & only(view, k))
            counts[view + "_joint"] = int(bool(counts[view + "_a"] and counts[view + "_b"]))
    return sets, counts, curve


def verify_matches(out):
    original = {e[0] for e in out["initial"]["contacts"]}
    final = {e[0]: e for e in out["end"]["contacts"]}
    matched = out["matched"]
    # There is no structural editing after B. Weights can still change.
    require(set(matched["all"]) == final.keys() - original, "wrong ablation set")
    totals = {k + "_" + stat: 0. for k in ("new", "old")
              for stat in ("weight", "delay", "attenuation", "impulse")}
    used = set()
    for new, old in matched["pairs"]:
        require(new[1] == old[1] and new[0] not in original and old[0] in original, "source pairing")
        for group, (edge, pre, post, delay, weight, attenuation) in (("new", new), ("old", old)):
            require(edge not in used and final[edge][1:3] == [pre, post], "reused intervention ID")
            used.add(edge)
            totals[group + "_weight"] += weight
            totals[group + "_delay"] += delay
            totals[group + "_attenuation"] += attenuation
            totals[group + "_impulse"] += weight * attenuation
    return dict(live_new=len(matched["all"]), matched=len(matched["pairs"]), **totals)


def summarize(spec, record, banks):
    job, tags = request(spec, banks)
    out = record["result"]
    require(spec == record["spec"] and lab.digest(job) == record["request_sha"]
            and lab.digest(out) == record["output_sha"] and list(map(tuple, record["tags"])) == tags,
            "spec or digest mismatch")
    channels = set(job["ports"])
    count = spec["n"] - len(channels)
    time, balance = 0, 64 * spec["n"]
    contacts = len(out["initial"]["contacts"])
    require(contacts == 2048 and out["initial"]["sites"] == out["end"]["sites"], "anatomy")
    totals = Counter()
    latest_id = max(e[0] for e in out["initial"]["contacts"])
    entries = Counter(entry_mass=0., entry_k=0, entry_below_three=0)
    hits, windows, prefix = {}, [], []
    for (stage, tag), event, frame in zip(tags, out["events"], job["frames"], strict=True):
        stats = event["stats"]
        require(event["at"] == time and stats["before"] == balance, "time or state continuity")
        require(balance + stats["supplied"] == stats["after"] + stats["spent"] + stats["discarded"]
                and stats["spent"] + stats["shortage"] == stats["demand"], "unbalanced ledger")
        require(stats["spikes"] == len(event["spikes"]), "spike count")
        require(not any(stats[k] for k in ("delay_changes", "born", "removed", "moved")), "fixed features")
        require((frame["form"] or not stats["formed"]) and (frame["prune"] or not stats["pruned"]),
                "closed wiring gate")
        if "entry" in job:
            changes = event.get("entries", [])
            require(len(changes) == stats["formed"], "incomplete entry log")
            for edge, post, k, weight in changes:
                require(edge > latest_id and 0 <= post < spec["n"] and k >= 0, "contact identity")
                latest_id = edge
                rule = job["entry"]
                divisor = 1 if rule == "Full" else 1 + k if rule == "InputShare" else rule["FixedDivisor"]
                require(0 < weight <= 0.4 / divisor + 1e-6, "entry cap")
                if not job["exchange"]:
                    require(abs(weight - 0.4 / divisor) < 1e-6, "wrong formation weight")
                entries.update(entry_mass=weight, entry_k=k, entry_below_three=int(k < 3))
        if job["exchange"]:
            require(stats["formed"] == stats["pruned"], "partial exchange")
        if time < 18 * 32000 or stage == "rest":
            prefix.append(event)
        if frame["probe"] or not job["stdp"]:
            require(not stats["weight_changes"], "weight update in control")
        times = [t for t, j in event["spikes"] if j not in channels]
        active = {j for t, j in event["spikes"] if j not in channels}
        if frame["probe"]:
            hits.setdefault(stage, {})[tag] = active
        else:
            contacts += stats["formed"] - stats["pruned"]
            balance = stats["after"]
            time += 32000
            totals.update(stats)
        require(contacts == event["s"], "turnover")
        windows.append(dict(id=spec["id"], stage=stage, direction=tag, at=event["at"], s=contacts,
                            cells=mask(active), active=len(active), silent=int(not active),
                            saturated=int(10 * len(active) >= 9 * count),
                            first_us=min(times, default=None), prior=sum(t < 1000 for t in times), **stats))
    require(time == out["sim_us"] == 1600000 and len(out["end"]["contacts"]) == contacts, "horizon")
    if job["exchange"]:
        require(Counter(e[2] for e in out["initial"]["contacts"]) ==
                Counter(e[2] for e in out["end"]["contacts"]), "local degree drift")
    if spec["arm"] == "frozen":
        require(out["initial"] == out["end"], "frozen graph changed")
    for cut in CUTS:
        if not out["matched"]["all" if cut == "cut_all" else "pairs"]:
            require(hits[cut] == hits["b16"], "empty intervention changed responses")
    sets, metrics, curve = readout(hits)
    if "entry" in job:
        metrics.update(entries)
    trajectory = {k: spec[k] for k in TRIAL}
    trajectory.update({k: mask(group) for k, group in sets.items()})
    for phase in PHASES:
        for k in ("a", "b"):
            trajectory[phase + "_" + k] = mask(hits[phase][k])
    for phase in ("rest", "b16", "interference"):
        obs = [w for w in windows if w["stage"] == phase and w["direction"] != "train"]
        for k in ("active", "silent", "saturated", "prior"):
            metrics[phase + "_" + k] = sum(w[k] for w in obs)
        metrics[phase + "_latency_us"] = sum(w["first_us"] or 0 for w in obs)
    row = dict(**spec, **metrics, **verify_matches(out), end_s=contacts,
               **{k: totals[k] for k in ("weight_changes", "spikes", "arrivals", "formed", "pruned",
                                          "demand", "spent", "shortage", "masked", "rejected")},
               initial_sha=lab.digest(out["initial"]), prefix_sha=lab.digest([prefix, out["before"]]),
               end_sha=lab.digest(out["end"]), request_sha=record["request_sha"],
               output_sha=record["output_sha"])
    return row, trajectory, windows, curve


def table(path, rows):
    from .tables import write
    write(path, rows)


def analyze(folder, dest, cohorts):
    dest.mkdir()
    rows, masks, curves, costs = [], [], [], []
    writer = None
    with gzip.GzipFile(dest / "windows.csv.gz", mode="wb", mtime=0) as compressed:
        import io
        with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as stream:
            for cohort in cohorts:
                root = folder / cohort
                manifest = lab.load(root / "manifest.json.gz")
                require(manifest["jobs"] == list(design(cohort)) and not lab.load(root / "failures.json"),
                        "missing runs")
                files = [BANK, NOVEL] if cohort == "debian" else []
                require(manifest["banks"] == {p.name: checksum(p) for p in files}, "changed source images")
                banks = list(map(lab.load, files))
                lab.save(dest / f"{cohort}_manifest.json.gz", manifest)
                for spec in design(cohort):
                    record = lab.load(root / (spec["id"] + ".json.gz"))
                    r, ids, windows, curve = summarize(spec, record, banks)
                    if writer is None:
                        writer = csv.DictWriter(stream, list(windows[0]), lineterminator="\n")
                        writer.writeheader()
                    writer.writerows(windows)
                    costs.append(dict(id=spec["id"], **record["cost"]))
                    rows.append(r)
                    masks.append(ids)
                    curves.extend(dict(id=spec["id"], **step) for step in curve)
                print(cohort, "verified", flush=True)
    for i in range(0, len(rows), len(ARMS)):
        group = rows[i:i + len(ARMS)]
        require(len({r["initial_sha"] for r in group}) == 1, "unpaired initial graph")
        require(len({r["prefix_sha"] for r in group if r["arm"] != "frozen"}) == 1, "unpaired A")
    table(dest / "runs.csv.gz", rows)
    table(dest / "trajectories.csv.gz", masks)
    table(dest / "steps.csv.gz", curves)
    table(dest / "resources.csv.gz", costs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--cohorts", nargs="+", default=["one", "two", "debian"])
    args = parser.parse_args()
    analyze(args.folder, args.dest, args.cohorts)
