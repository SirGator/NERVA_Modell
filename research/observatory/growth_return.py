"""Audit seven sealed desktop segments. No guest or model replay.

Inspect the first new target after the initial burst. Input rates are inferred
from two residuals and the debit at consecutive 100 ms deadlines. These are
approximate due to binary32 arithmetic. They are distinct from spike rates.
"""

import gzip
import json
import math
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

LINE = (
    "start",
    "round1",
    "long/segment-0001",
    "carried",
    "guarded/segment-0001",
    "guarded/segment-0002",
    "guarded/segment-0003",
)
STEP = 50_000
PERIOD = 100_000
THRESHOLD = COST = 0.5
SOURCE, TARGET = 396, 397


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    with gzip.open(path) as src:
        return json.load(src)


def phase(cell):
    """homeostasis_initial_phase in NERVA 4f2a8de, plus its first microsecond."""
    mask = 2**64 - 1
    x = (cell + 0x9E3779B97F4A7C15) & mask
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & mask
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & mask
    return (x ^ (x >> 31)) % PERIOD + 1


def inspect(root):
    parent = previous = first = None
    windows = earlier = waiting = 0
    stock = next_id = 2783
    targets, history, slots, event_times = {}, [], {}, {}
    threshold_only = 0
    late = LINE[-2:]
    for name in LINE:
        folder = root / name
        raw = (folder / "meta.json").read_bytes()
        meta = json.loads(raw)
        header = read(folder / "header.json.gz")
        journal = (folder / "journal.jsonl").read_bytes()
        check(meta.get("completed") and meta.get("parent_hash") == parent, "broken lineage")
        check(sha256(journal).hexdigest() == meta["journal_sha256"], "journal")
        check(header.get("offset", 0) == windows and header["window_us"] == STEP, "clock")
        check(header["initial"]["synapses"] == stock and meta["config"]["fanout"] == 4, "stock")
        check(header["framework_revision"] == "4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51", "runtime")
        parent = sha256(raw).hexdigest()
        cells = header["cells"]
        core = {c[0] for c in cells if 1 <= c[1] <= 8}
        check(core == set(range(256, 512)) and all(cells[j][0] == j for j in core), "core")
        part = {c: h for h, group in enumerate(header["hemispheres"]["parts"]) for c in group}
        for eid, src, dst, *_ in header["initial"]["edges"]:
            if eid < 2783 and src == SOURCE and dst in core:
                check(slots.setdefault(eid, dst) == dst, "changed original contact")
        rows = journal.splitlines()
        check(len(rows) == meta["observations"], "incomplete run")
        for i, line in enumerate(rows):
            row = json.loads(line)
            windows += 1
            t = row["end"]
            check(row["i"] == i and t == STEP * windows and row["start"] == t - STEP + 1, "time")
            stock += row["formed"] - row["removed"]
            check(row["synapses"] == stock, "synapse accounting")
            if t % PERIOD:
                check(not row["formed"] and not row["removed"], "off-clock growth")
                continue
            frame = read(folder / "windows" / f"{i}.json.gz")
            changes = frame["growth"]
            check(
                len(changes) == row["formed"] and len(frame["pruned"]) == row["removed"], "changes"
            )
            check(len({dst for _, _, dst in changes}) == len(changes), "duplicate target")
            state = frame["state"]
            if name in late and first is None and not changes:
                check(max(state[j][3] for j in core) <= THRESHOLD, "earlier open search")
                earlier += 1
            prior_wait = waiting
            if (
                name in late
                and state[TARGET][3] > THRESHOLD
                and not any(g[2] == TARGET for g in changes)
            ):
                waiting += 1
                threshold_only += 1
            else:
                waiting = 0
            for eid in frame["pruned"]:
                if eid in targets:
                    check("removed_us" not in targets[eid], "repeat deletion")
                    targets[eid]["removed_us"] = t
            for eid, src, dst in changes:
                check(eid == next_id and src in core and dst in core and src != dst, "contact")
                next_id += 1
                if name in late:
                    if first is None:
                        check((src, dst) == (SOURCE, TARGET), "unexpected first growth")
                        first = (folder, i, t)
                    event_times[name] = event_times.get(name, 0) + 1
                if dst != TARGET:
                    continue
                old = next((e for e in reversed(history) if e["source"] == src), None)
                check(old is None or old.get("removed_us", t) < t, "unretired predecessor")
                item = {"id": eid, "source": src, "end_us": t, "previous_id": old and old["id"]}
                history.append(item)
                targets[eid] = item
                if name in late:
                    # No other development deadline lies between consecutive samples.
                    pre = state[dst][3] + COST
                    prior = previous[dst][3]
                    check(0 < prior < 3 and THRESHOLD < pre < 3, "clipped or closed search")
                    item.update(
                        prior=prior,
                        before_debit=pre,
                        residual=state[dst][3],
                        prior_open_deadlines_without_growth=prior_wait,
                        estimated_input_rate=round(50 - (pre - prior) / (0.002 * 0.1), 6),
                        source_spikes_100ms=state[src][4] - previous[src][4],
                        target_spikes_100ms=state[dst][4] - previous[dst][4],
                    )
            previous = state
    check(first and len(slots) == 4 and TARGET not in slots.values(), "incomplete source history")
    folder, index, at = first
    near = []
    for j in range(index - 4, index + 10):
        frame = read(folder / "windows" / f"{j}.json.gz")
        state = frame["state"]
        near.append([at + (j - index) * STEP, state[TARGET][3], state[TARGET][4], state[SOURCE][4]])
    check(near[3][1] == near[4][1] + COST and near[3][1] > THRESHOLD, "first debit")
    return {
        "through_us": windows * STEP,
        "last_segment": LINE[-1],
        "first_index_in_segment_2": index,
        "first_end_us": at,
        "earlier_closed_deadlines_in_segment_2": earlier,
        "first_local_maintenance_us": at - PERIOD + phase(TARGET),
        "first_source_original_core_slots": slots,
        "first_source_target_hemispheres": [part[SOURCE], part[TARGET]],
        "first_source_target_inhibitory": [cells[SOURCE][5], cells[TARGET][5]],
        "first_distance": math.dist(cells[SOURCE][2:5], cells[TARGET][2:5]),
        "growth_per_guarded_segment": event_times,
        "target": TARGET,
        "target_open_without_growth_segments_2_3": threshold_only,
        "regrowths_of_previously_formed_pairs": sum(e["previous_id"] is not None for e in history),
        "first_trace_end_us_drive_target_count_source_count": near,
        "target_growth_history": history,
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("line", type=Path, help="directory containing start and guarded")
    print(json.dumps(inspect(parser.parse_args().line), indent=2, allow_nan=False))
