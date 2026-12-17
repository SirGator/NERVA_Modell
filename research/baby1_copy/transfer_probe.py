"""Probe discarded Baby-1 checkpoint forks for native effect selectivity."""

import argparse
import json
import subprocess
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import ACTIONS, require
from baby1_action_copy import study as live
from context_desktop_loop import study as desktop
from ndm_desktop.vm import HEIGHT, WIDTH
from neural_scaling import runner
from selectivity.tables import write

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
INSPECT = LAB / "target/release/examples/baby1_copy_state"
BLACK = bytes(WIDTH * HEIGHT * 3)
KEYS = ("a", "b")
POLICIES = ("immediate", "delayed", "frozen", "no-copy", "random")


def selection(record):
    rows = record["rows"]
    valid = {
        act: [
            i
            for i, row in enumerate(rows[:-1], 1)
            if row["result"]["action"] == act
            and row["before"] != row["after"]
            and row["receipt"] == {"acknowledged": True}
            and (act not in KEYS or row["event"] == {"key": act})
        ]
        for act in ACTIONS
        if act != "wait"
    }
    phases = {
        act: (ticks[0], ticks[-1])
        for act, ticks in valid.items()
        if ticks and ticks[0] <= live.RESTART < ticks[-1]
    }
    balanced = all(a in phases for a in KEYS)
    actions = KEYS if balanced else tuple(phases)[:1]
    return {
        "balanced": balanced,
        "tracks": {act: list(phases[act]) for act in actions},
        "eligible": {action: len(ticks) for action, ticks in valid.items()},
    }


def inspect(path):
    checked = subprocess.run(
        [INSPECT, path], check=True, stdout=subprocess.PIPE, timeout=30
    )
    return json.loads(checked.stdout)


def effects(initial, final):
    require(
        final["clock"] == initial["clock"] + 1
        and final["time_us"] == initial["time_us"] + 24000
        and final["effect_first_id"] == initial["effect_first_id"],
        "effect snapshot clock or identity mismatch",
    )
    out = {}
    for i, ((prior, _), (current, t)) in enumerate(
        zip(initial["effects"], final["effects"], strict=True),
        start=initial["effect_first_id"],
    ):
        growth = current - prior
        require(growth >= 0, "effect count moved backwards")
        if growth:
            require(
                initial["time_us"] <= t <= final["time_us"], "effect time outside probe"
            )
            out[i] = (growth, t - initial["time_us"])
    return out


def probe_one(job, folder, frames, before_ack, row, proposal):
    seed, _, arm = job
    initial = inspect(before_ack)
    t = proposal["step"]
    action = proposal["action"]
    require(
        initial["clock"] == t
        and initial["ticket"][0] == t
        and not initial["ticket"][2],
        "not a pre-ack state",
    )
    snapshots = {}
    for name in ("ack_blank", "blank", "actual", "prior"):
        with live.organism(folder / name, seed, arm, resume=before_ack) as model:
            if name == "ack_blank":
                require(
                    live.acknowledge(model, proposal) == row["receipt"],
                    "wrong verified receipt",
                )
            rgb = (
                BLACK
                if name.endswith("blank")
                else desktop.read_rgb(
                    frames, row["after" if name == "actual" else "before"]
                )
            )
            reply = model.step(rgb)
            if name.endswith("blank"):
                require(reply["receptor_pulses"] == 0, "blank RGB transduced events")
            if name != "ack_blank":
                require(reply["copy"]["spikes"] == [], "withheld copy appeared")
            if name == "ack_blank":
                require(
                    reply["copy"]["ack_step"] == t
                    and reply["copy"]["action"] == action,
                    "copy authorization changed",
                )
            dest = folder / f"{name}.ndm"
            model.save(dest)
            snapshots[name] = (reply["copy"], effects(initial, inspect(dest)))

    ack_diag, ack = snapshots["ack_blank"]
    blank = snapshots["blank"][1]
    target = set(snapshots["actual"][1]) - set(snapshots["prior"][1])
    onset = ack_diag["scheduled_us"]
    require(
        onset == live.COPY_ONSET_US[live.ARMS[arm][1]], "unknown admitted copy timing"
    )
    unique_spikes = {
        i: when for i, (n, when) in ack.items() if n == 1 and i not in blank
    }
    relative = {
        i
        for i, when in unique_spikes.items()
        if onset is not None and onset + 600 <= when < onset + 2_000
    }
    # Exclude the whole timed branch if a previous-window packet involving
    # the inspected sensory, efference or effect pathway was still queued.
    early = {i for i in relative if unique_spikes[i] < initial["minimum_fresh_rgb_us"]}
    if initial["pending_relevant"]:
        early.clear()
        relative.clear()
    return {
        "step": t,
        "action": action,
        "pre_ack": fingerprint(before_ack),
        "visual_before": row["before"],
        "visual_after": row["after"],
        "onset_us": onset,
        "minimum_fresh_rgb_us": initial["minimum_fresh_rgb_us"],
        "pending_relevant": initial["pending_relevant"],
        "additional_effect_cells": len(set(ack) - set(blank)),
        "multiple_spike_cells_excluded": sum(n > 1 for n, _ in ack.values()),
        "early": sorted(early),
        "relative": sorted(relative),
        "early_spikes_us": [[i, unique_spikes[i]] for i in sorted(early)],
        "relative_spikes_us": [[i, unique_spikes[i]] for i in sorted(relative)],
        "target": sorted(target),
    }


def session(root, job, record, selected):
    if not selected["tracks"]:
        return {"case": list(job), **selected, "observed": []}
    seed, context, arm = job
    frames = root / desktop.name(seed, context, arm) / "frames"
    wanted = {
        step: (action, label)
        for action, ticks in selected["tracks"].items()
        for step, label in zip(ticks, ("early", "late"), strict=True)
    }
    observed = []
    with TemporaryDirectory(prefix="baby1-transfer-") as name:
        work = Path(name)
        with live.organism(work / "replay", seed, arm) as model:
            for t, row in enumerate(record["rows"], 1):
                proposal = model.step(desktop.read_rgb(frames, row["before"]))
                require(proposal == row["result"], "recorded model response changed")
                if t in wanted:
                    action, phase = wanted[t]
                    require(proposal["action"] == action, "selected identity changed")
                    folder = work / str(t)
                    folder.mkdir()
                    before_ack = folder / "pre.ndm"
                    model.save(before_ack)
                    reply = probe_one(job, folder, frames, before_ack, row, proposal)
                    observed.append({"phase": phase, **reply})
                require(
                    live.acknowledge(model, proposal) == row["receipt"],
                    "recorded receipt changed",
                )
                if t == live.RESTART:
                    require(
                        model.save(work / "restart.ndm") == record["restart"],
                        "restart fingerprint changed",
                    )
        # The calibrated native engine is deterministic across the real
        # restart. We replay continuously and require all stored responses.
    return {"case": list(job), **selected, "observed": observed}


def similarity(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def selective(probe, other, field):
    observed, target, rival = [
        set(x) for x in (probe[field], probe["target"], other["target"])
    ]
    return (
        not probe["pending_relevant"]
        and not other["pending_relevant"]
        and bool(target and rival)
        and target != rival
        and len(observed & target) >= 2
        and similarity(observed, target) > similarity(observed, rival)
    )


def summarize(results):
    summaries = []
    for arm, phase in product(POLICIES, ("early", "late")):
        cohort = [r for r in results if r["case"][2] == arm]
        scored = [[x for x in r["observed"] if x["phase"] == phase] for r in cohort]
        pulses = [p for sample in scored for p in sample]
        complete = []
        for sample in scored:
            if len(sample) != 2 or tuple(sorted(p["action"] for p in sample)) != KEYS:
                continue
            left, right = sample
            if left["pending_relevant"] or right["pending_relevant"]:
                continue
            if (
                not left["target"]
                or not right["target"]
                or left["target"] == right["target"]
            ):
                continue
            complete.append(sample)
        summaries.append(
            {
                "arm": arm,
                "phase": phase,
                "sessions": len(cohort),
                "eligible_probe_forks": len(pulses),
                "balanced_selected": sum(r["balanced"] for r in cohort),
                "balanced_informative": len(complete),
                "pending_excluded": sum(bool(p["pending_relevant"]) for p in pulses),
                "new_effect_cells": sum(p["additional_effect_cells"] for p in pulses),
                "multi_spike_cells_excluded": sum(
                    p["multiple_spike_cells_excluded"] for p in pulses
                ),
                "candidate_early": sum(bool(p["early"]) for p in pulses),
                "candidate_relative": sum(bool(p["relative"]) for p in pulses),
                "nonempty_visual_target": sum(bool(p["target"]) for p in pulses),
                "selective_early_pairs": sum(
                    selective(a, b, "early") and selective(b, a, "early")
                    for a, b in complete
                ),
                "selective_relative_pairs": sum(
                    selective(a, b, "relative") and selective(b, a, "relative")
                    for a, b in complete
                ),
            }
        )
    return summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    require(
        not runner.load(args.archive / "failures.json"),
        "campaign still incomplete or failed",
    )
    manifest = runner.load(args.archive / "manifest.json")
    require(
        manifest["copy_binary"] == fingerprint(live.binary("immediate")),
        "copy executable changed",
    )
    jobs = [job for job in live.design() if job[2] in POLICIES]
    records = [
        runner.load(args.archive / desktop.name(*job) / "evidence.json.gz")
        for job in jobs
    ]
    selections = [selection(r) for r in records]
    print(
        dict(
            Counter(
                (job[2], bool(s["tracks"]), s["balanced"])
                for job, s in zip(jobs, selections, strict=True)
            )
        ),
        flush=True,
    )
    if args.out:
        args.out.mkdir(parents=True, mode=0o700)
        with ProcessPoolExecutor(
            max_workers=args.workers, mp_context=get_context("spawn")
        ) as pool:
            jobs_running = [
                pool.submit(session, args.archive, job, r, s)
                for job, r, s in zip(jobs, records, selections, strict=True)
            ]
            results = [job.result() for job in jobs_running]
        runner.save(
            args.out / "observations.json.gz",
            {
                "live_manifest": fingerprint(args.archive / "manifest.json"),
                "inspector": fingerprint(INSPECT),
                "sources": {
                    str(p.relative_to(LAB)): fingerprint(p)
                    for p in (
                        Path(__file__),
                        HERE / "TRANSFER_PLAN.md",
                        LAB / "examples/baby1_copy_state.rs",
                    )
                },
                "records": results,
            },
        )
        write(args.out / "summary.csv", summarize(results))


if __name__ == "__main__":
    main()
