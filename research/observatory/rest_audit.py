"""Reconstruct A/D motor pulses and external release gates from local journals.

One-based windows. Arrival times are microseconds relative to the window
start. The strict-count comparison ends at the first differing candidate
or transmitted action, respectively. It is not a closed-loop replay.
"""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path

from . import audit_task, journal

KEYS = ("a", "d")
KINDS = ("no_pulses", "exact_tie", "earlier_first", "strict_win")


def read(path):
    with gzip.open(path) as stream:
        return json.load(stream)


def layout(header):
    groups = header["groups"]
    base = sum(groups[:9])
    ids = [cell[0] for cell in header["cells"] if cell[1] == 9]
    if (header["keys"] != list(KEYS) or groups[9] != 2 or ids != [base, base+1]
            or header["window_us"] != 50_000):
        raise ValueError("unexpected A/D motor layout")
    return base


def arrivals(path, row, base):
    events = read(path/"windows"/f"{row['i']}.json.gz")["events"]
    motor = [(t+1, j-base) for t, j in events if base <= j < base+2]
    if (len(motor) != row["regions"][9][0]
            or any(not row["start"] < t <= row["end"]+1 for t, _ in motor)):
        raise ValueError(f"{path.name} missing or misplaced motor emission at {row['i']+1}")
    return motor


def initial(meta, header, base):
    if not meta.get("parent"):
        if header.get("offset", 0):
            raise ValueError("offset without a checkpoint")
        return [], []
    parent = Path(meta["parent"])
    source = journal.validated(parent)
    old = read(parent/"header.json.gz")
    rows = list(journal.entries(parent))
    if (not rows or len(rows) != source["observations"] or meta["config"] != source["config"]
            or journal.fingerprint(parent/"meta.json") != meta["parent_hash"]
            or journal.fingerprint(parent/"model.nvm") != source["native"]["sha256"]
            or layout(old) != base or rows[-1]["sent"] != source["native"]["last_sent"]
            or rows[-1]["end"] != header["offset"]*header["window_us"]):
        raise ValueError("changed checkpoint or motor mapping")
    last = rows[-1]
    pending = [event for event in arrivals(parent, last, base) if event[0] > last["end"]]
    return journal.native_feedback(source, header), pending


def decision(pulses):
    counts = [len(seq) for seq in pulses]
    first = [min(seq) if seq else None for seq in pulses]
    gap = abs(first[0]-first[1]) if min(counts) else None
    if counts == [0, 0]:
        kind, winner = "no_pulses", []
    elif counts[0] != counts[1]:
        kind, winner = "strict_win", [KEYS[counts.index(max(counts))]]
    elif gap == 0:
        kind, winner = "exact_tie", []
    else:
        kind, winner = "earlier_first", [KEYS[first.index(min(first))]]
    return dict(kind=kind, motor=counts, first_us=first, gap_us=gap, keys=winner)


def reconstruct(rows, folder, base, offset, width, period, previous, pending):
    windows = []
    for i, row in enumerate(rows, 1):
        start, end = row["start"], row["end"]
        if start != (offset+i-1)*width+1 or end != start+width-1 or row["executed"] != previous:
            raise ValueError(f"window {i} time or executed copy differs")
        emitted = arrivals(folder, row, base)
        pulses = [[], []]
        for t, k in pending+emitted:
            if t < start:
                raise ValueError("stale motor pulse")
            if t <= end:
                pulses[k].append(t-start)
        pending = [event for event in emitted if event[0] > end]
        actual = decision(pulses)
        released = i % period == 0
        sent = actual["keys"] if released else []
        if actual["motor"] != row["motor"] or actual["keys"] != row["keys"] or sent != row["sent"]:
            raise ValueError(f"window {i} motor, keys or sent differs")
        windows.append(dict(window=i, **actual, released=released, sent=sent, executed=previous,
                            arrivals_us=pulses, emitted=len(emitted)))
        previous = sent
    return windows, pending


def prefix(windows, field):
    """Compare masked and unmasked sequences separately, stopping at their own first change."""
    actual, strict = "", ""
    for w in windows:
        key = (w[field] or ["-"])[0]
        actual += key
        strict += key if w["kind"] == "strict_win" else "-"
        if strict[-1] != key:
            return dict(first_difference=w["window"], observed=actual, strict=strict)
    return dict(first_difference=None, observed=actual, strict=strict)


def summarize(windows):
    released = [w for w in windows if w["released"]]

    def kinds(seq):
        amounts = Counter(w["kind"] for w in seq)
        return {k: amounts[k] for k in KINDS}

    taps = Counter(k for w in windows for k in w["sent"])
    return dict(windows=len(windows), all=kinds(windows), opportunities=len(released),
                released=kinds(released), blocked=len(windows)-len(released),
                withheld=sum(bool(w["keys"]) and not w["released"] for w in windows),
                sent=sum(taps.values()), a=taps["a"], d=taps["d"],
                emitted=sum(w["emitted"] for w in windows),
                delivered=[sum(w["motor"][k] for w in windows) for k in range(2)])


def audit(folder):
    folder = Path(folder)
    meta = journal.validated(folder)
    period = meta.get("act_every", 1)
    if (meta["mode"] != "tap" or meta["config"]["keyboard"] != "ad"
            or type(period) is not int or not 1 <= period <= meta["steps"]):
        raise ValueError("expected an A/D tap trial")
    physical = audit_task.audit(folder)
    header = read(folder/"header.json.gz")
    base = layout(header)
    previous, pending = initial(meta, header, base)
    rows = list(journal.entries(folder))
    if "native" in meta:
        native = meta["native"]
        if (native["offset"] != header.get("offset", 0)+len(rows)
                or native["last_sent"] != rows[-1]["sent"]
                or native["sha256"] != journal.fingerprint(folder/"model.nvm")):
            raise ValueError("final checkpoint or pending copy differs")
    windows, remaining = reconstruct(rows, folder, base, header.get("offset", 0),
                                     header["window_us"], period, previous, pending)
    totals = summarize(windows)
    if (totals["sent"] != physical["active_outputs"] or totals["opportunities"] != physical["opportunities"]
            or sum(totals["delivered"])+len(remaining) != totals["emitted"]+len(pending)):
        raise ValueError("device or pulse totals differ")
    return dict(folder=folder.name, task=physical["task"], journal=meta["journal_sha256"],
                motor_scale=meta["config"].get("motor_scale"), act_every=period,
                incoming=[KEYS[k] for _, k in pending], outgoing=[KEYS[k] for _, k in remaining],
                totals=totals, strict_candidates=prefix(windows, "keys"), strict_device=prefix(windows, "sent"),
                transmitted="".join(k for w in windows for k in w["sent"]), decisions=windows)


def report(folders, details=False):
    paths = [Path(p).resolve() for p in folders]
    if not paths or len(set(paths)) != len(paths):
        raise ValueError("expected distinct trial folders")
    trials = [audit(p) for p in paths]
    totals = summarize([w for trial in trials for w in trial["decisions"]])
    if not details:
        for trial in trials:
            del trial["decisions"]
    return dict(totals=totals, trials=trials)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--windows", action="store_true", help="include each measured pulse train")
    args = parser.parse_args()
    print(json.dumps(report(args.folders, args.windows), indent=2))
