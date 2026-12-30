"""Join the fixed free01 findings. No guest media, paths, keycodes or native states."""

import argparse
import gzip
import json
from collections import Counter
from hashlib import sha256
from itertools import groupby, islice
from pathlib import Path
from statistics import correlation

from . import journal, open_dynamics, open_followup, open_growth, open_pause

BLOCKS = [
    ("start", "start"),
    ("round1", "round1"),
    ("long/segment-0001", "rest"),
    ("carried", "carried"),
    ("guarded/segment-0001", "guarded"),
]


def read(path):
    return json.loads(path.read_bytes())


def describe(folder):
    """Distinguish repetition of whole motor commands from repeated population activity."""
    with gzip.open(folder / "header.json.gz") as stream:
        header = json.load(stream)
    cells = sorted(cell for part in header["hemispheres"]["parts"] for cell in part)
    if len(set(cells)) != 256:
        raise ValueError("unexpected population")
    phases = []
    rates = []
    previous = set()
    for phase, entries in groupby(journal.entries(folder), lambda row: row["phase"]):
        frames = set()
        commands = Counter()
        spikes = Counter()
        n = 0
        for row in entries:
            n += 1
            if row["sent"]:
                commands[tuple(sorted(row["sent"]))] += 1
            frames.add(row["image"])
            with gzip.open(folder / "windows" / f"{row['i']}.json.gz") as stream:
                detail = json.load(stream)
            if detail["omitted"] or len(detail["events"]) != row["spikes"]:
                raise ValueError("truncated spike train")
            spikes.update(cell for _, cell in detail["events"])
        if phase != len(phases):
            raise ValueError("unexpected phase schedule")
        rates.append([20 * spikes[cell] / n for cell in cells])
        phases.append(
            {
                "phase": phase,
                "windows": n,
                "images": len(frames),
                "distinct_actions": len(commands),
                "most_common_count": max(commands.values(), default=0),
                "silent": n - commands.total(),
                "shared_with_previous": len(previous.intersection(commands)),
                "spikes": spikes.total(),
            }
        )
        previous = set(commands)
    return phases, rates


def contrast(rates, indices):
    """Activity in two file manager phases relative to the intervening editor phase."""
    a, b, c = (rates[i] for i in indices)
    return [(x + z) / 2 - y for x, y, z in zip(a, b, c, strict=True)]


def recurrence(vectors):
    comparisons = {}
    for i, a in enumerate(vectors):
        for j, b in enumerate(vectors[:i]):
            comparisons[f"{j + 1}-{i + 1}"] = {
                "r": round(correlation(a, b), 6),
                "same_sign": sum(x * y > 0 for x, y in zip(a, b, strict=True)),
                "nonzero": sum(x * y != 0 for x, y in zip(a, b, strict=True)),
            }
    return comparisons


def bundle(root, forks):
    evidence = {}
    sync = []
    replay = []
    phases = []
    rates = []
    parent = None
    offset = 0
    folders = []
    for name, mirror in BLOCKS:
        folder = root / name
        folders.append(folder)
        meta = journal.validated(folder)
        journal.native_input(folder, meta)
        s = read(folder / "sync.json")
        m = read(root / ("mirror-" + mirror) / "report.json")
        if parent:
            journal.validate_transfer(meta, parent)
            if (
                meta["parent_hash"] != journal.fingerprint(folders[-2] / "meta.json")
                or meta["config"] != parent["config"]
                or meta["binary"] != parent["binary"]
            ):
                raise ValueError("different source")
        offset += meta["observations"]
        if not (
            meta["native"]["offset"] == offset
            and s["model"] == m["final"] == meta["native"]["sha256"]
            and s["journal"] == m["journal"] == meta["journal_sha256"]
            and s["windows"] == m["checked"] == meta["observations"]
            and m["binary"] == meta["binary"]
            and s["neural_us"] == 50000 * s["windows"]
        ):
            raise ValueError("unmatched mirror or time")
        parent = meta
        sync.append(s)
        replay.append({k: m[k] for k in ("split", "intermediate", "final", "checked", "journal")})
        p, r = describe(folder)
        phases.append(p)
        rates.append(r)
    evidence.update(
        sync=sync,
        mirror=replay,
        phases=phases,
        core_rates_hz=rates,
        repeated_contrasts=recurrence(
            [
                contrast(rates[1], (0, 1, 2)),
                contrast(rates[2], (1, 3, 4)),
                contrast(rates[4], (1, 3, 4)),
            ]
        ),
        initial=open_dynamics.report(folders[:3]),
        interrupted=open_dynamics.report([folders[3]]),
        resumed=open_dynamics.report([folders[4]]),
    )
    for key in ("growth", "onset"):
        panel = read(root / (key + ".json"))
        if panel["journal"] != sync[1]["journal"] or panel["binary"] != parent["binary"]:
            raise ValueError("different visual history")
        evidence[key] = panel
    causal = read(forks)
    if not (
        causal["verified"]
        and causal["source"] == sync[0]["model"]
        and causal["expected"] == sync[1]["model"]
        and causal["journal"] == sync[1]["journal"]
        and causal["recording_binary"] == parent["binary"]
    ):
        raise ValueError("different continuation")
    evidence["causal"] = causal
    pause = read(root / "pause.json")
    with (folders[3] / "journal.jsonl").open("rb") as stream:
        prefix = sha256(b"".join(islice(stream, open_pause.SIZE))).hexdigest()
    if (
        pause["prefix_sha256"] != prefix
        or pause["source"] != sync[2]["model"]
        or pause["binary"] != parent["binary"]
    ):
        raise ValueError("wrong prefix")
    evidence["pause"] = pause
    evidence["prelude"] = read(root / "prelude.json")
    evidence["followup"] = [
        read(root / key / "segment-0001.json") for key in ("probes-earlier", "probes")
    ]
    verify(evidence)
    return evidence


def verify(data):
    """Check the published counts without access to the private VM or raw stimuli."""
    sync = data["sync"]
    if [row["windows"] for row in sync] != [200, 600, 300, 1453, 300]:
        raise ValueError("unexpected recording lengths")
    for s, mirror in zip(sync, data["mirror"], strict=True):
        if (
            s["model"] != mirror["final"]
            or s["journal"] != mirror["journal"]
            or s["windows"] != mirror["checked"]
            or s["neural_us"] != s["windows"] * 50000
        ):
            raise ValueError("inconsistent observation boundary")
    panels = data["growth"]["starts"]
    if set(panels) != set(map(str, open_growth.SEEDS)):
        raise ValueError("missing seed")
    for panel in panels.values():
        if set(panel) != set(open_growth.CONDITIONS):
            raise ValueError("incomplete growth panel")
        for arm in panel.values():
            if arm["initial"] != 2783 or arm["new"] != sum(arm["early"]) + arm["later"]:
                raise ValueError("growth imbalance")
    onset = data["onset"]["starts"]
    if set(onset) != set(map(str, range(33033, 33041))):
        raise ValueError("incorrect onset panel")
    for panel in onset.values():
        for delay in ("0", "20", "40"):
            arm = panel[delay]
            counts = arm["per_cell"]
            if (
                arm["delay_windows"] != int(delay)
                or sum(counts.values()) != 256
                or sum(int(k) * v for k, v in counts.items()) != arm["new"]
                or sum(v for k, v in counts.items() if int(k) >= 5) != arm["fifth"]
            ):
                raise ValueError("wrong per-cell counts")
    arms = data["pause"]["arms"]
    if {(a["keep"], a["substitute"]) for a in arms} != (
        {(7, None)} | {(n, i) for i in open_pause.REFERENCES for n in range(7)}
    ) or len(arms) != 22:
        raise ValueError("missing visual control")
    prelude = data["prelude"]
    if any(
        prelude[k] != data["pause"][k]
        for k in ("source", "binary", "prefix_sha256", "mean_rgb", "windows")
    ):
        raise ValueError("different prelude source")
    if len(prelude["arms"]) != 12 or {(a["keep"], a.get("prelude")) for a in prelude["arms"]} != {
        (n, i) for i in (None, *open_pause.REFERENCES) for n in (5, 6, 7)
    }:
        raise ValueError("missing prelude control")
    for a in prelude["arms"]:
        base = next(b for b in arms if b["keep"] == a["keep"] and b["substitute"] in (14, None))
        if ("prelude" not in a and a != base) or a["series"][:15] != base["series"][:15]:
            raise ValueError("prelude control changed")
    for checkpoint, block in zip(data["followup"], (2, 4), strict=True):
        if (
            checkpoint["model"] != sync[block]["model"]
            or checkpoint["journal"] != sync[block]["journal"]
            or checkpoint["binary"] != prelude["binary"]
            or set(checkpoint["phases"]) != {"thunar", "mousepad"}
        ):
            raise ValueError("different checkpoint probe")
        for panel in checkpoint["phases"].values():
            if panel != open_followup.compare(
                [open_followup.evaluate(a["series"], a["dark"]) for a in panel["arms"]]
            ):
                raise ValueError("inconsistent probe comparison")
    for arm in arms + prelude["arms"]:
        n = 3807
        if [r["i"] for r in arm["series"]] != list(range(open_pause.SIZE)):
            raise ValueError("timing mismatch")
        if arm["removed"] != [[r["i"], r["pruned"]] for r in arm["series"] if r["pruned"]]:
            raise ValueError("incorrect removal summary")
        for row in arm["series"]:
            n += row["formed"] - len(row["pruned"])
            if row["synapses"] != n:
                raise ValueError("incorrect synapse count")
    if len(data["causal"]["isolated"]["panels"]) != 60 or not data["causal"]["verified"]:
        raise ValueError("incomplete fork panel")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--forks", type=Path, default=Path("target/open-forks/verified.json"))
    parser.add_argument(
        "--archive", type=Path, default=Path(__file__).with_name("open-results.json.gz")
    )
    args = parser.parse_args()
    if args.root:
        result = bundle(args.root, args.forks)
        raw = json.dumps(result, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()
        with args.archive.open("xb") as f:
            f.write(gzip.compress(raw, mtime=0))
    with gzip.open(args.archive) as f:
        data = json.load(f)
    verify(data)
    print(
        "verified", sum(s["windows"] for s in data["sync"]), "windows", data["repeated_contrasts"]
    )
