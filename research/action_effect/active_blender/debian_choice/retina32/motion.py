"""Fixed local motion detector on all previously acknowledged actions. No motor feedback."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import export

HOST = "96319282b9e9c9559cc896a9c6243716f68ab0c7a913e5a7c76f68a9c8acc9d4"
MODES = ("intact", "cut_before", "cut_after", "delayed_after", "permuted_after", "reversed")
ARCHIVE = export.RESULTS / "motion.json.gz"
REPORT = export.RESULTS / "summary.json"
TABLE = export.RESULTS / "steps.csv"


def request(mode, samples):
    reverse = mode == "reversed"
    first, last = ("after", "before") if reverse else ("before", "after")
    return {"mode": "intact" if reverse else mode,
            "pairs": [{"before": r[first], "after": r[last]} for r in samples]}


def identity(row):
    return row["before_sha256"] + "-" + row["after_sha256"]


def measure(binary, samples):
    """Send every pair. Only identical replies for identical RGB pairs share storage."""
    def evaluate(mode):
        payload = request(mode, samples)
        result = json.loads(check_output([binary], input=runner.encode(payload), timeout=300))
        require(result["mode"] == payload["mode"], "motion intervention mismatch")
        inventory = {key: value for key, value in result.items() if key != "trials"}
        inventory["trials"] = {}
        for source, trial in zip(samples, result["trials"], strict=True):
            stored = inventory["trials"].setdefault(identity(source), trial)
            require(stored == trial, "native response depends on earlier trial order")
        return mode, inventory

    with ThreadPoolExecutor(max_workers=2) as pool:
        return dict(pool.map(evaluate, MODES))


def opposite(event):
    x, y, colour, dx = event
    return x + dx, y, colour, -dx


def events(trial, previous, following):
    for side, pulses, t in (("before", previous, 3500), ("after", following, 11500)):
        require(trial[side] == [[t, a] for a in sorted({i for _, i in pulses})], "incomplete signed latches")
    packets = {}
    for stage, t in (("paired", 12100), ("evidence", 12500)):
        packets[stage] = {(r["x"], r["y"], r["channel"], r["dx"]) for r in trial[stage]}
        require(len(packets[stage]) == len(trial[stage]) and all(r["time_us"] == t for r in trial[stage]),
                "non-unique or mistimed motion spikes")
        require(all(0 <= x < 32 and 0 <= x + dx < 32 and 0 <= y < 20 and 0 <= c < 6 and abs(dx) in (1, 2)
                    for x, y, c, dx in packets[stage]), "invalid local motion event")
    pairs = packets["paired"]
    require(packets["evidence"] == {p for p in pairs if opposite(p) not in pairs},
            "local comparison differs from ordered pair events")
    return packets["evidence"]


def direction(output):
    signed = sum(1 if dx > 0 else -1 for _, _, _, dx in output)
    return 0 if not output or abs(signed) * 10 < len(output) else (1 if signed > 0 else -1)


def summarize(rows):
    moving = [r for r in rows if r["truth"]]
    stationary = [r for r in rows if not r["truth"]]
    return {"moving": len(moving), "stationary": len(stationary),
            "correct": sum(r["intact"] == r["truth"] for r in moving),
            "permuted_correct": sum(r["permuted_after"] == r["truth"] for r in moving),
            "static_false_alarms": sum(r["intact_spikes"] > 0 for r in stationary),
            "permuted_static_spikes": sum(r["permuted_after_spikes"] > 0 for r in stationary),
            "silent_temporal_controls": sum(r["silent_controls"] for r in rows),
            "exact_reversals": sum(r["reverse_match"] for r in rows)}


def evaluate(samples, labels, modes):
    inventory = {tuple(run[k] for k in ("cells", "contacts", "width", "height", "channels"))
                 for run in modes.values()}
    require(set(modes) == set(MODES) and inventory == {(59281, 88560, 32, 20, 6)}, "wrong graph budget")
    for mode, run in modes.items():
        require(run["mode"] == ("intact" if mode == "reversed" else mode)
                and run["offsets"] == [1, 2] and set(run["trials"]) == set(map(identity, samples)),
                "incomplete set of physical transitions")
    rows, unique = [], {}
    for sample, gold in zip(samples, labels, strict=True):
        pair = identity(sample)
        output = {}
        for name in MODES:
            before, after = ("after", "before") if name == "reversed" else ("before", "after")
            output[name] = events(modes[name]["trials"][pair], sample[before], sample[after])
        row = {k: sample[k] for k in ("seed", "arm", "step", "key", "before_pose", "after_pose")}
        row.update(truth=gold["retinal_direction"], blocked=int(gold["blocked"]),
                   silent_controls=int(all(not output[name] for name in MODES[1:4])),
                   reverse_match=int(output["reversed"] == {opposite(e) for e in output["intact"]}))
        for name, result in output.items():
            row[name] = direction(result)
            row[name + "_spikes"] = len(result)
        rows.append(row)
        unique.setdefault(pair, row)
    summary = {"all": summarize(rows), "unique_pairs": summarize(list(unique.values())),
               "arms": {arm: summarize([r for r in rows if r["arm"] == arm]) for arm in export.live.ARMS}}
    return summary, rows


def pins():
    return {"host": HOST, "stimuli": fingerprint(export.STIMULI), "observer": fingerprint(export.OBSERVER),
            "measurement": fingerprint(Path(__file__))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "verify"))
    parser.add_argument("--binary", type=Path)
    args = parser.parse_args()
    pairs, labels = export.verify_export()
    samples = pairs["rows"]
    if args.command == "record":
        require(not ARCHIVE.exists() and args.binary and fingerprint(args.binary) == HOST,
                "fresh measurement needs pinned binary")
        bundle = {"sources": pins(), "native": measure(args.binary, samples)}
        require(fingerprint(args.binary) == HOST, "host changed during run")
        runner.save(ARCHIVE, bundle)
    else:
        bundle = runner.load(ARCHIVE)
        if args.binary:
            require(measure(args.binary, samples) == bundle["native"], "native replay diverged")
    require(bundle["sources"] == pins(), "archived inputs changed")
    summary, rows = evaluate(samples, labels["rows"], bundle["native"])
    if args.command == "record":
        write(TABLE, rows)
        runner.save(REPORT, summary)
    else:
        with TemporaryDirectory() as work:
            scratch = Path(work) / TABLE.name
            write(scratch, rows)
            require(TABLE.read_bytes() == scratch.read_bytes() and runner.load(REPORT) == summary,
                    "changed public summary")
    print(summary)


if __name__ == "__main__":
    main()
