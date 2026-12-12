"""Audit the two closed-loop practice trials and the fixed-film controls in DELAY.md.

All reported windows are one-based. The offline corrected trajectory received
the baseline's frames and copies. Only its common input prefix is a replay
check for the new trial. Sustained activity alone says nothing about accuracy.
"""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re

from PIL import Image, ImageChops

from . import audit_task, delayed, journal, motor_audit

N = delayed.POINTS[-1]
CONFIG = dict(seed=61, cells=256, resolution=64, coding="poisson", rgb=False,
              keyboard="ad", plastic=True, feedback=True, fanout=4, architecture="cortical",
              verify=True, pair_stdp=False, distributed=True, motor_scale=8/102)


def frame(folder, key):
    if not re.fullmatch("[0-9a-f]{64}", key):
        raise ValueError("invalid input hash")
    with Image.open(folder / "frames" / (key + ".png")) as im:
        digest = sha256(f"{im.width},{im.height}:".encode() + im.tobytes()).hexdigest()
        if im.mode != "RGB" or digest != key:
            raise ValueError("changed model input")
        return im.copy()


def pixels(left, right):
    if left.size != right.size:
        raise ValueError("guest dimensions differ")
    r, g, b = ImageChops.difference(left, right).split()
    mask = ImageChops.lighter(r, ImageChops.lighter(g, b))
    return dict(size=left.size, changed=left.width*left.height-mask.histogram()[0],
                bbox=mask.getbbox())


def blocks(rows):
    if len(rows) != N:
        raise ValueError("expected 720 windows")
    return [delayed.activity(rows[i:i+180]) for i in range(0, N, 180)]


def trial(folder, config):
    meta = journal.validated(folder)
    stats = audit_task.audit(folder)  # includes physical press/release and next-window copies
    if (meta["config"] != config or meta["parent"] or meta["mode"] != "tap"
            or meta["delay"] != 0.2 or not meta["document"]["preopened"]
            or not meta["document"]["fixed_clock"] or stats["task"] != "Explore the keyboard."
            or stats["opportunities"] != N or stats["twin_matches"] != N):
        raise ValueError("unexpected practice protocol")
    rows = list(journal.entries(folder))
    for row in rows:
        if row["keys"] != row["sent"] or row["sent"] not in ([], ["a"], ["d"]):
            raise ValueError("non-physical or withheld action")
    if "native" in meta and meta["native"] != dict(
            sha256=journal.fingerprint(folder / "model.nvm"), offset=N, last_sent=rows[-1]["sent"]):
        raise ValueError("checkpoint or last pending copy changed")
    for key in {row["image"] for row in rows}:
        frame(folder, key)
    motor = motor_audit.audit(folder)  # rebuild the decoder, verify motor and copy traffic
    epochs = blocks(rows)
    taps = [r["i"]+1 for r in rows if r["sent"]]
    if (sum(e["active"] for e in epochs) != stats["active_outputs"]
            or sum(e["tied_max"] for e in epochs) != motor["all"]["ties_at_5"]):
        raise ValueError("physical activity or tie count differs")
    for n, epoch in zip(range(180, N+1, 180), epochs, strict=True):
        ties = sum(a == d > 0 for a, d in (row["motor"] for row in rows[n-180:n]))
        epoch.update(through=n, motor_projection=motor["structure"][n],
                     tied_positive=ties, no_press=180-epoch["active"])
    if sum(e["tied_positive"] for e in epochs) != motor["all"]["ties"]:
        raise ValueError("positive ties differ")
    summary = dict(**stats, epochs=epochs, journal=meta["journal_sha256"], binary=meta["binary"],
                   header_windows_sha256=motor["header_windows_sha256"],
                   initial_motor_projection=motor["structure"][0], pending=rows[-1]["sent"],
                   first_press=taps[0] if taps else None, last_press=taps[-1] if taps else None,
                   a=sum(e["a"] for e in epochs), d=sum(e["d"] for e in epochs),
                   tied_positive=motor["all"]["ties"], tied_max=motor["all"]["ties_at_5"])
    return meta, rows, summary


def control(folder, run, seed, arm, base):
    tag = f"{seed}-{arm}"
    path = folder / (tag + ".json.gz")
    settings = dict(CONFIG, seed=seed, verify=False, plastic=arm != "static")
    if arm == "double":
        settings["motor_scale"] *= 2
    if (journal.fingerprint(path) != run["sha256"] or run["settings"] != settings
            or run["rate_correction"] != (arm == "corrected")
            or run["reference"] != (tag == "61-full")):
        raise ValueError(f"{tag} replay file or settings differ")
    with gzip.open(path) as stream:
        points = json.load(stream)
    trace = []
    for n, data in zip(delayed.POINTS, points, strict=True):
        trace.extend(data["prefix"])
        pending = delayed.feedback(base[n-1]["sent"] if n else [], arm)
        if (len(trace) != n or data["n"] != n or data["pending"] != pending
                or any(data[k]["initial_time"] != n*50_000+1 for k in ("panel", "with_copy"))
                or (not pending and data["panel"] != data["with_copy"])):
            raise ValueError(f"{tag} checkpoint or pending copy differs at {n}")
        expected = dict(pending=pending, with_copy=delayed.panel(data["with_copy"]),
                        no_pending=delayed.panel(data["panel"]))
        if run["checkpoints"][str(n)] != expected:
            raise ValueError(f"{tag} checkpoint report differs at {n}")
    if blocks(trace) != run["blocks"]:
        raise ValueError(f"{tag} replay activity differs")
    return trace


def fidelity(rows, trace, length):
    if len(rows) != len(trace) or not 0 <= length <= len(rows):
        raise ValueError("incomplete replay")
    for i in range(length):
        if any(rows[i][k] != trace[i][k] for k in ("keys", "motor")):
            raise ValueError(f"replay diverges at window {i+1}")
    return True if length else None


def compare(base, rate, trace):
    def step(row):
        return {k: row[k] for k in ("executed", "motor", "sent")}

    pairs = list(zip(base, rate, strict=True))
    first = {k: next((i for i, (x, y) in enumerate(pairs, 1) if x[k] != y[k]), None)
             for k in ("image", "executed", "motor", "sent")}
    prefix = min(first[k] or len(pairs)+1 for k in ("image", "executed"))-1
    matches = fidelity(rate, trace, prefix)
    timeline = []
    for n in sorted({1, prefix, *first.values()} - {None, 0}):
        left, right = pairs[n-1]
        timeline.append(dict(window=n, same_frame=left["image"] == right["image"],
                             baseline=step(left), corrected=step(right), offline=trace[n-1]))
    return dict(first_difference=first, shared_input_windows=prefix,
                corrected_replay_matches=matches, timeline=timeline)


def audit(baseline, corrected, controls):
    original, base, left = trial(baseline, CONFIG)
    current, rate, right = trial(corrected, dict(CONFIG, rate_correction=True))
    if (any(original[k] != current[k] for k in ("document", "iso"))
            or journal.fingerprint(baseline/"header.json.gz") != journal.fingerprint(corrected/"header.json.gz")):
        raise ValueError("different initial environment or model header")
    report = json.loads((controls/"report.json").read_text())
    if not report["complete"] or report["journal"] != original["journal_sha256"]:
        raise ValueError("incomplete controls or wrong practice journal")
    arms = delayed.ARMS + delayed.PERSISTENCE[1:]
    runs = report["runs"]
    traces = {f"{s}-{a}": control(controls, runs[f"{s}-{a}"], s, a, base)
              for s in delayed.SEEDS for a in arms}
    fidelity(base, traces["61-full"], N)
    differences = compare(base, rate, traces["61-corrected"])

    def delta(n):
        return pixels(frame(baseline, base[n-1]["image"]), frame(corrected, rate[n-1]["image"]))

    first = differences["first_difference"]["image"]
    return dict(baseline=left, corrected=right, handover=delta(1),
                first_changed_image=delta(first) if first else None, **differences,
                checked_controls=len(traces), offline_corrected=runs["61-corrected"]["blocks"],
                sustained=delayed.sustained(left["epochs"][-1], right["epochs"][-1]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("practice61", "practiceRate61", "delayed_complete61"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.practice61, args.practiceRate61, args.delayed_complete61), indent=2))
