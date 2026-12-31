"""Count quiet sources among recurrent contacts, free01 guarded 4 → 5.

Run from research with python3 -B -m observatory.pruning_candidates ../../.nerva-runs/free01
A source spike is a possible transmission. Neither silence nor later activity
identifies utility. These are exploratory cutoffs, with no pruning intervention.
"""

import argparse
import json
from collections import Counter
from pathlib import Path

from sensory_model.audit_visual_graph import expected

from . import journal
from .attenuation import ARCHIVE as CONTACT_STUDY
from .attenuation import summarize as summarize_contact_study
from .attenuation_replay import prefix
from .live import DESKTOP_MOVES, physical_channels
from .pair_turnover import WINDOW_US, Pairs, extract, read

HORIZONS = (1, 10, 60, 300, 600)
CORE = set(range(256, 512))


class Inventory(Pairs):
    def __init__(self, initial, inhibitory):
        super().__init__(initial)
        self.born = dict.fromkeys(initial, 0)
        self.inhibitory = inhibitory
        self.removed = Counter()

    def update(self, at, growth, pruned):
        for edge in pruned:
            self.removed[self.inhibitory[self.live[edge][0]]] += 1
        result = super().update(at, growth, pruned)
        self.born.update({edge: at for edge, *_ in growth})
        return result


def counters(folder, index, cells):
    state = read(folder / "windows" / f"{index}.json.gz")["state"]
    counts = {c[0]: s[4] for c, s in zip(cells, state, strict=True) if 1 <= c[1] <= 8}
    if set(counts) != CORE or any(type(v) is not int or v < 0 for v in counts.values()):
        raise ValueError("invalid core spike counters")
    return counts


def spikes(folder, previous, cells, horizons):
    """Check all counter differences against complete journal octant totals."""
    last = counters(folder, 11999, cells)
    boundaries = {12000 - 20 * t: t for t in horizons}
    totals = [0] * 8
    starts = {}
    with (folder / "journal.jsonl").open("rb") as stream:
        for i, line in enumerate(stream):
            if i in boundaries:
                starts[boundaries[i]] = totals.copy()
            row = json.loads(line)
            for k in range(8):
                totals[k] += row["regions"][k + 1][0]
    groups = {c[0]: c[1] for c in cells if c[0] in CORE}
    deltas = {}
    for i, seconds in boundaries.items():
        first = counters(folder, i - 1, cells) if i else previous
        delta = {s: last[s] - first[s] for s in CORE}
        sums = Counter()
        for src, n in delta.items():
            sums[groups[src]] += n
        if min(delta.values()) < 0 or any(
            sums[k + 1] != totals[k] - starts[seconds][k] for k in range(8)
        ):
            raise ValueError("invalid cumulative spike difference")
        deltas[seconds] = delta
    return last, deltas


def report(root):
    root = root.resolve()
    previous = None
    offset = 0
    seals = {}
    for step in ("start", "round1", "long/segment-0001", "carried", *range(1, 6)):
        guarded = isinstance(step, int)
        folder = root / "guarded" / f"segment-{step:04d}" if guarded else root / step
        meta = journal.validated(folder)
        header = read(folder / "header.json.gz")
        if previous is None:
            cfg = meta["config"]
            layout = ([64] * 4, 1, {"Clusters": 4})
            if (
                cfg["seed"],
                cfg["cells"],
                cfg["resolution"],
                cfg["fanout"],
                cfg["rgb"],
                cfg["distributed"],
                cfg["hemispheres"],
            ) != (
                33024,
                256,
                16,
                4,
                False,
                True,
                dict(zip(("sizes", "bridges", "tissue"), layout)),
            ):
                raise ValueError("unexpected initial graph")
            cells = header["cells"]
            inhibitory = {c[0]: c[5] for c in cells if 1 <= c[1] <= 8}
            if set(inhibitory) != CORE or sum(inhibitory.values()) != 51:
                raise ValueError("core population differs")
            parts, graph = expected(33024, layout, 256)
            log = Inventory(
                {
                    1024 + 4 * (src - 256) + i: (src, dst)
                    for src, targets in graph.items()
                    for i, dst in enumerate(targets)
                },
                inhibitory,
            )
        elif (
            meta["parent"] != str(previous)
            or meta["parent_hash"] != journal.fingerprint(previous / "meta.json")
            or meta["config"] != cfg
            or cells != header["cells"]
            or bool(meta.get("new_environment")) != (step == 1)
        ):
            raise ValueError("different parent, model or cell ordering")
        if step == 1:
            journal.validate_transfer(meta, read(previous / "meta.json"))
        log.removed.clear()
        offset = extract(folder, meta, log, offset, parts)["end_offset"]
        if guarded:
            if read(folder.parent / f"{folder.name}-summary.json")["offset"] != offset:
                raise ValueError("seal offset mismatch")
            if step >= 3:
                if (
                    offset != 26853 + (step - 3) * 12000
                    or meta["observations"] != 12000
                    or WINDOW_US != 50000
                    or journal.fingerprint(folder / "model.nvm") != meta["native"]["sha256"]
                    or header["framework_revision"] != "4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51"
                ):
                    raise ValueError("unexpected horizon, checkpoint or framework")
                seals[step] = {"offset": offset, "journal_sha256": meta["journal_sha256"]}
        if step == 2:
            earlier = counters(folder, 11999, cells)
        if step == 3:
            before, past = spikes(folder, earlier, cells, (600,))
        if step == 4:
            end, lookback = spikes(folder, before, cells, HORIZONS)
            inventory = dict(log.live)
            removed = log.removed.copy()
        if step == 5:
            _, follow = spikes(folder, end, cells, (600,))
            sampled = {e[0] for e in header["initial"]["edges"]}
        previous = folder

    result = {
        "seals": seals,
        "clock": "simulated seconds",
        "window_us": WINDOW_US,
        "criterion": "zero source spikes over entire lifetime-qualified lookback",
        "scope": "core to core, IDs alive at end of guarded 4",
        "followup": "same IDs still present at end of guarded 5, source spikes in those 600 s",
        "limits": "Exploratory. No delivery, utility or safe removal inferred.",
    }
    for sign, label in ((False, "excitatory"), (True, "inhibitory")):
        ids = {e for e, (src, _) in inventory.items() if inhibitory[src] == sign}
        rows = {}
        for seconds, counts in lookback.items():
            eligible = {e for e in ids if log.born[e] <= seals[4]["offset"] - seconds * 20}
            quiet = {e for e in eligible if counts[inventory[e][0]] == 0}
            retained = quiet.intersection(log.live)
            active = {e for e in retained if follow[600][inventory[e][0]] > 0}
            rows[seconds] = {
                "eligible": len(eligible),
                "quiet": len(quiet),
                "quiet_sources": len({inventory[e][0] for e in quiet}),
                "retained": len(retained),
                "active_again": len(active),
                "active_again_sources": len({inventory[e][0] for e in active}),
            }
        result[label] = {
            "contacts": len(ids),
            "sampled_at_transition": len(ids & sampled),
            "actual_removals_during_4": removed[sign],
            "lookback_s": rows,
        }
    # Inspect the longest quiet cohort, including its history before stage 4.
    result["quiet_through_4_and_5"] = [
        {
            "id": e,
            "source": src,
            "target": dst,
            "inhibitory": inhibitory[src],
            "born_offset": log.born[e],
            "source_spikes_stage_3": past[600][src],
        }
        for e, (src, dst) in sorted(inventory.items())
        if log.born[e] <= seals[3]["offset"]
        and e in log.live
        and lookback[600][src] == 0
        and follow[600][src] == 0
    ]
    return result


def boundary_replay(root, archive):
    """Count repeats after a recorded direction limit on the existing frozen forks."""
    results = []
    for i, original in enumerate(read(CONTACT_STUDY)["ages"]):
        raw = read(archive / f"age-{i + 1}.json.gz")
        child = root / "guarded" / f"segment-{i + 2:04d}"
        records = prefix(child, i)
        rebuilt = summarize_contact_study(raw, original["setup"]["start"] // WINDOW_US)
        if {k: v for k, v in rebuilt.items() if k != "binary"} != {
            k: v for k, v in original.items() if k != "binary"
        }:
            raise ValueError("unmatched intervention archive")
        counts = {
            arm: Counter(repeat=0, other=0, none=0)
            for arm in ("frozen", "cut_added", "cut_inhibitory", "cut_excitatory")
        }
        processed = 0
        for row, response in zip(records, raw["rows"], strict=True):
            original_output = physical_channels("desktop-peak", raw["layout"], response["intact"])
            if response["intact"]["end"] != row["end"] or original_output != row["sent"]:
                raise ValueError("unaligned direction replay")
            feedback = row.get("blocked_feedback")
            if feedback is None:
                continue
            if feedback not in DESKTOP_MOVES or feedback not in row["executed"]:
                raise ValueError("unexpected physical limit")
            processed += 1
            for arm, c in counts.items():
                selected = physical_channels("desktop-peak", raw["layout"], response[arm])
                directions = set(selected) & DESKTOP_MOVES.keys()
                c["repeat" if feedback in directions else "other" if directions else "none"] += 1
        results.append(
            {
                "offset": (records[0]["start"] - 1) // WINDOW_US,
                "windows": processed,
                "prefix": raw["prefix"],
                "arms": counts,
            }
        )
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--boundary-replay", type=Path)
    args = parser.parse_args()
    data = report(args.root)
    if args.boundary_replay:
        data["boundary_replay"] = boundary_replay(args.root, args.boundary_replay)
    print(json.dumps(data, indent=2))
