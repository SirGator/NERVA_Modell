"""Reconstruct the visual weight trajectory from recorded spikes without running a VM.

free01, NERVA 4f2a8de. See learning/pair_stdp.rs (nearest arrival and
last target spike, window_mask_real), learning/bounds.rs (soft_update),
runtime/simulation.rs (arrival before integration), and model/topology.rs.
This conditions on the actual spike history. It cannot predict how changing
a rule would alter future spikes. Check float32 replay against every archived
visual route and sampled synapse rather than assuming a bit-identical libm.

Control: rotate processing spike times by half of each 50 ms window without
changing neuron IDs, counts or visual arrivals. Integrate the same local update
from the same initial weights without feeding weights back into the recordings.
This is a timing reference only. Wrapping can change refractory intervals.
"""

import argparse
import gzip
import json
import multiprocessing
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from sensory_model.audit_visual_graph import draws, shuffled

from . import journal

REVISION = "4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51"
WIDTH = 50000
DELAY = 1000
WINDOW = 100000
TAU = 20000
PLUS = np.float32(0.00010)
MINUS = np.float32(0.00012)
NEVER = 10**14


def wiring(seed):
    g = draws(seed)
    for _ in range(255 + 3 * 256):
        next(g)  # shuffled polarities and three position jitters per cell
    samples = []
    for _ in range(256):
        for _ in range(23):
            next(g)
        samples.extend(next(g) % 10000 for _ in range(4))
    weights = np.float32(0.55) + np.array(samples, dtype=np.float32) * np.float32(0.00002)
    separate = draws(seed ^ 0x564953494F4E)
    ranks = shuffled(range(256), separate)
    cells = shuffled(range(256, 512), separate)
    targets = np.array([cells[(4 * r + i) % 256] for r in ranks for i in range(4)])
    return weights, targets


def kernel():
    t = np.arange(WINDOW + 1)
    taper = np.minimum((WINDOW - t) / (WINDOW / 16), 1) ** 2
    return np.exp(-t.astype(np.float32) / TAU) * taper.astype(np.float32)


def publish(weight, delta):
    room = np.where(delta >= 0, 2 - weight, weight)
    with np.errstate(divide="ignore", invalid="ignore", over="ignore", under="ignore"):
        step = room * -np.expm1(-np.abs(delta) / room)
        result = weight + np.copysign(step, delta)
        # Native lower-bound cancellation fallback.
        lost = (result <= 0) & (room > 0) & (delta < 0)
        if lost.any():
            d = room[lost].astype(np.float64)
            result[lost] = d * np.exp(delta[lost] / d)
    return np.where(room > 0, result, weight).clip(0, 2)


def table(events):
    """One sorted spike-time column per sensory or processing neuron."""
    times, ids = events.T
    valid = ids < 512
    ids = ids[valid]
    order = ids.argsort(kind="stable")
    counts = np.bincount(ids, minlength=512)
    data = np.full((counts.max() + 1, 512), NEVER, dtype=np.int64)
    rank = np.arange(len(ids)) - np.repeat(counts.cumsum() - counts, counts)
    data[rank, ids[order]] = times[valid][order]
    return data


class Reconstruction:
    def __init__(self, seed):
        self.w, self.dst = wiring(seed)
        self.src = np.arange(1024) // 4
        self.post = np.full(1024, -WINDOW, dtype=np.int64)
        self.pre = self.post.copy()
        self.pending = np.empty((0, 2), dtype=np.int64)
        self.lookup = kernel()
        self.max_route_error = 0.0
        self.max_edge_error = 0.0
        self.checks = 0

    def advance(self, events, end):
        """Merge pre and post event streams independently at all 1024 synapses."""
        events = events[events[:, 1] < 512].copy()
        events[events[:, 1] < 256, 0] += DELAY
        events = np.concatenate((self.pending, events))
        self.pending = events[events[:, 0] > end]
        data = table(events[events[:, 0] <= end])
        i = np.zeros(1024, dtype=np.int64)
        j = i.copy()
        totals = Counter()
        before = float(self.w.sum(dtype=np.float64))
        while True:
            pre = data[i, self.src]
            post = data[j, self.dst]
            at = np.minimum(pre, post)
            if at.min() == NEVER:
                break
            arriving = (pre <= post) & (pre < NEVER)
            firing = post < pre
            gap = at - np.where(arriving, self.post, self.pre)
            value = self.lookup[np.minimum(gap, WINDOW)]
            delta = value * np.where(arriving, -MINUS, PLUS)
            old = self.w
            self.w = publish(old, delta)
            actual = self.w - old
            totals.update(
                coincident=int((gap == 0).sum()),
                ltp_events=int((delta > 0).sum()),
                ltd_events=int((delta < 0).sum()),
                ltp_raw=float(delta[delta > 0].sum(dtype=np.float64)),
                ltd_raw=-float(delta[delta < 0].sum(dtype=np.float64)),
                ltp=float(actual[actual > 0].sum(dtype=np.float64)),
                ltd=-float(actual[actual < 0].sum(dtype=np.float64)),
            )
            self.pre = np.where(arriving, at, self.pre)
            self.post = np.where(firing, at, self.post)
            i += arriving
            j += firing
        totals["arrivals"] = int(i.sum())
        totals["post_spikes"] = int(j.sum() // 4)
        after = float(self.w.sum(dtype=np.float64))
        if abs(after - before - totals["ltp"] + totals["ltd"]) > 1e-5:
            raise ValueError("unbalanced updates")
        return totals

    def verify(self, snapshot, groups):
        routes = snapshot["routes"][1:9]
        if sum(r[0] for r in routes) != 1024 or any(r[1] for r in routes):
            raise ValueError("missing visual projection")
        replay = np.bincount(groups[self.dst], weights=self.w, minlength=9)[1:9]
        observed = np.array([r[2] for r in routes])
        route_error = float(abs(replay - observed).max())
        edge_error = 0.0
        for edge, a, b, w, delay in snapshot["edges"]:
            if a < 256:
                if (a, b, delay) != (self.src[edge], self.dst[edge], DELAY):
                    raise ValueError("different projection")
                edge_error = max(edge_error, abs(w - float(self.w[edge])))
        self.max_edge_error = max(self.max_edge_error, edge_error)
        self.max_route_error = max(self.max_route_error, route_error)
        self.checks += 1
        if route_error > 0.001 or edge_error > 0.0001:
            raise ValueError(f"mismatch at snapshot {self.checks}: {route_error} / {edge_error}")
        return float(observed.sum())


def shift_post(events):
    shifted = events.copy()
    mask = (shifted[:, 1] >= 256) & (shifted[:, 1] < 512)
    t = shifted[mask, 0] - 1
    shifted[mask, 0] = 1 + (t // WIDTH) * WIDTH + (t + WIDTH // 2) % WIDTH
    return shifted[shifted[:, 0].argsort(kind="stable")]


def batch(args):
    folder, first, last = args
    events = []
    arrivals = 0
    count = 0
    for i in range(first, last):
        with gzip.open(folder / "windows" / f"{i}.json.gz") as stream:
            raw = stream.read()
        row = json.loads(raw)
        if row["omitted"] or (row["structure"] is not None and i != last - 1):
            raise ValueError("incomplete events or skipped structure")
        count += len(row["events"])
        events.extend(row["events"])
        arrivals += sum(n for route, n, *_ in row["traffic"] if 1 <= route <= 8)
    return np.array(events, dtype=np.int64).reshape(-1, 2), arrivals, count, row["structure"]


def batches(pool, jobs):
    # Bound accumulated decoded event buffers even on Python before 3.14.
    for i in range(0, len(jobs), 32):
        yield from pool.map(batch, jobs[i : i + 32])


def balance(phases):
    """Magnitudes count positive/negative mass independently, before and after soft bounds."""
    keys = (
        "arrivals",
        "post_spikes",
        "coincident",
        "ltp_events",
        "ltd_events",
        "ltp_raw",
        "ltd_raw",
        "ltp",
        "ltd",
    )
    totals = {k: sum(p[k] for p in phases) for k in keys}
    return {
        **totals,
        "raw_net": totals["ltp_raw"] - totals["ltd_raw"],
        "raw_equal_amplitudes_net": totals["ltp_raw"]
        - totals["ltd_raw"] * float(PLUS) / float(MINUS),
        "published_net": phases[-1]["end_weight"] - phases[0]["start_weight"],
    }


def report(root, workers=4):
    root = root.resolve()
    previous = None
    end = 0
    segments = []
    with ProcessPoolExecutor(
        max_workers=workers, mp_context=multiprocessing.get_context("spawn")
    ) as pool:
        for index, path in enumerate(
            [
                "start",
                "round1",
                "long/segment-0001",
                "carried",
                *(f"guarded/segment-{i:04d}" for i in range(1, 5)),
            ]
        ):
            folder = root / path
            meta = journal.validated(folder)
            journal.native_input(folder, meta, observer=root / "bin" / "observe")
            with gzip.open(folder / "header.json.gz") as stream:
                header = json.load(stream)
            if (
                header["framework_revision"] != REVISION
                or header.get("offset", 0) != end
                or header["window_us"] != WIDTH
                or not meta["config"]["plastic"]
            ):
                raise ValueError("unexpected build or clock")
            if previous is None:
                config = meta["config"]
                if (
                    config["architecture"] != "cortical"
                    or config.get("rate_correction")
                    or config.get("neuromodulation")
                    or config.get("synaptic_competition")
                    or not config["distributed"]
                    or config["coding"] != "poisson"
                    or config["cells"] != 256
                    or config["resolution"] != 16
                    or config["rgb"]
                ):
                    raise ValueError("unexpected visual or STDP configuration")
                replay = Reconstruction(config["seed"])
                shifted = Reconstruction(config["seed"])
            elif meta["config"] != config or meta["parent_hash"] != journal.fingerprint(
                previous / "meta.json"
            ):
                raise ValueError("discontinuous lineage")
            previous = folder
            groups = np.array([g for _, g, *_ in sorted(header["cells"])])
            initial = replay.verify(header["initial"], groups)
            rows = list(journal.entries(folder))
            jobs = []
            first = 0
            for r in rows:
                i = r["i"]
                if r["end"] != (end + i + 1) * WIDTH or r["identical"] is not True:
                    raise ValueError("bad clock or observer")
                if r["structure"] or (i + 1) % meta["steps"] == 0 or i + 1 == len(rows):
                    jobs.append((folder, first, i + 1))
                    first = i + 1
            phases = []
            measured = initial
            at = end
            for (_, first, last), (events, arrivals, count, snapshot) in zip(
                jobs, batches(pool, jobs), strict=True
            ):
                if first % meta["steps"] == 0:
                    totals = Counter()
                    control = Counter()
                    control_start = float(shifted.w.sum(dtype=np.float64))
                    start = float(replay.w.sum(dtype=np.float64))
                delta = replay.advance(events, (end + last) * WIDTH)
                alternate = shifted.advance(shift_post(events), (end + last) * WIDTH)
                if (
                    arrivals != delta["arrivals"]
                    or arrivals != alternate["arrivals"]
                    or delta["post_spikes"] != alternate["post_spikes"]
                    or delta["post_spikes"]
                    != sum(sum(g[0] for g in r["regions"][1:9]) for r in rows[first:last])
                    or count != sum(r["spikes"] for r in rows[first:last])
                ):
                    raise ValueError("spike or arrival mismatch")
                totals.update(delta)
                control.update(alternate)
                if snapshot:
                    measured = replay.verify(snapshot, groups)
                    at = end + last
                if last % meta["steps"] == 0:
                    phase = rows[first]["phase"]
                    phases.append(
                        {
                            "phase": phase,
                            "end": end + last,
                            "isolated": phase in meta.get("rest_phases", []),
                            "start_weight": start,
                            "end_weight": float(replay.w.sum(dtype=np.float64)),
                            "measured_at": at,
                            "measured": measured,
                            "zero": int((replay.w == 0).sum()),
                            "below_0.01": int((replay.w < 0.01).sum()),
                            **totals,
                            "shifted_post": {
                                "start_weight": control_start,
                                "end_weight": float(shifted.w.sum(dtype=np.float64)),
                                **control,
                            },
                        }
                    )
            end += len(rows)
            print(index, end, initial, phases[-1]["end_weight"], replay.max_route_error, flush=True)
            if index >= 4:
                segments.append(
                    {
                        "segment": index - 3,
                        "journal_sha256": meta["journal_sha256"],
                        "recorded_balance": balance(phases),
                        "shifted_balance": balance([p["shifted_post"] for p in phases]),
                        "phases": phases,
                    }
                )
    return {
        "framework": REVISION,
        "post_rotation_us": WIDTH // 2,
        "snapshots": replay.checks,
        "max_route_error": replay.max_route_error,
        "max_sampled_edge_error": replay.max_edge_error,
        "segments": segments,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = Path("target/visual-drift/report.json")
    data = report(args.root, args.workers)
    output.parent.mkdir(exist_ok=True, parents=True)
    journal.store(output, data)
