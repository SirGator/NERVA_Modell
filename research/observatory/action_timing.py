"""Compare correct and displaced action copies on the same recorded desktop trajectory."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import os
import tempfile

from . import journal, probes
from .live import DESKTOP_POINTER


def displaced(history, exposure, shift):
    if not 0 < shift < exposure - 1 or exposure >= len(history):
        raise ValueError("use a nontrivial shift ending before the shared tail")
    cues = [{k: v for k, v in entry.items() if k != "frame"} for entry in history[1:exposure]]
    rotated = cues[shift:] + cues[:shift]
    return [history[0], *(dict(cue, frame=entry["frame"])
                          for cue, entry in zip(rotated, history[1:exposure], strict=True)),
            *history[exposure:]]


def motor_outputs(panel):
    return [window for stimulus in panel["intact"]["responses"] for window in stimulus]


def contrast(aligned, shifted):
    """Measure readout changes and the size of motor-count changes."""
    windows = list(zip(motor_outputs(aligned), motor_outputs(shifted), strict=True))
    return dict(
        windows=len(windows),
        different_keys=sum(a["keys"] != b["keys"] for a, b in windows),
        different_pointer=sum(DESKTOP_POINTER.intersection(a["keys"])
                              != DESKTOP_POINTER.intersection(b["keys"]) for a, b in windows),
        motor_l1=sum(abs(l - r) for a, b in windows
                     for l, r in zip(a["motor"], b["motor"], strict=True)),
    )


def compare(source, target, binary, exposure, shift, checkpoints, stimuli, horizon, jobs):
    os.umask(0o077)
    meta, rows = probes.read(source)
    if (meta["mode"] not in ("desktop", "desktop-peak") or not meta["config"]["plastic"]
            or not meta["config"]["feedback"] or not meta["config"].get("split_desktop_motor")):
        raise ValueError("expected a plastic desktop recording with split motor feedback")
    if (not checkpoints or sorted(set(checkpoints)) != checkpoints or checkpoints[0] != 0
            or checkpoints[-1] != len(rows) or exposure not in checkpoints):
        raise ValueError("probe the initial state, exposure endpoint and end of the recording")
    if (any(not 0 <= i < len(rows) for i in stimuli)
            or len({rows[i]["image"] for i in stimuli}) < 2 or horizon <= 0):
        raise ValueError("use distinct archived probe frames and a positive horizon")
    target.mkdir(mode=0o700, parents=True)
    with tempfile.TemporaryDirectory() as work:
        frames = Path(work)
        history = [journal.observation(probes.frame(frames, source, row),
                                       row["executed"], row.get("blocked_feedback")) for row in rows]
        shifted = displaced(history, exposure, shift)
        report = dict(journal=meta["journal_sha256"], binary=journal.fingerprint(binary),
                      seed=meta["config"]["seed"], exposure=exposure, shift=shift,
                      changed_copies=sum(a != b for a, b in zip(history, shifted, strict=True)),
                      checkpoints=checkpoints, stimuli=stimuli,
                      stimulus_hashes=[rows[i]["image"] for i in stimuli], horizon=horizon)
        journal.store(target / "plan.json", report)
        common = dict(checkpoints=checkpoints, horizon=horizon, regions=False,
                      stimuli=[probes.frame(frames, source, rows[i]) for i in stimuli])

        def replay(arm):
            plastic, offset = arm
            label = ("plastic" if plastic else "frozen") + ("-shifted" if offset else "-aligned")
            plan = dict(common, settings=dict(meta["config"], verify=False, plastic=plastic),
                        history=shifted if offset else history)
            print(label, flush=True)
            summary = probes.trial(target, label, plan, rows, reference=plastic and not offset,
                                   binary=binary)
            with gzip.open(target / f"{label}.json.gz", "rt") as stream:
                return arm, label, summary, json.load(stream)

        arms = [(plastic, offset) for plastic in (True, False) for offset in (False, True)]
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            results = {arm: (label, summary, trial)
                       for arm, label, summary, trial in pool.map(replay, arms)}

    report["wall_seconds"] = {label: summary["wall_seconds"]
                              for label, summary, _ in results.values()}
    report["points"] = []
    for index, n in enumerate(checkpoints):
        panels = {arm: result[2][index]["panel"] for arm, result in results.items()}
        report["points"].append(dict(
            n=n, shared_tail=max(0, n - exposure),
            plastic=contrast(panels[True, False], panels[True, True]),
            frozen=contrast(panels[False, False], panels[False, True]),
            synapses={f"{'plastic' if p else 'frozen'}_{'shifted' if s else 'aligned'}":
                      panels[p, s]["synapses"] for p, s in arms},
        ))
    journal.store(target / "report.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--binary", type=Path, default=probes.BINARY)
    parser.add_argument("--exposure", type=int, required=True)
    parser.add_argument("--shift", type=int, required=True)
    parser.add_argument("--checkpoints", type=int, nargs="+", required=True)
    parser.add_argument("--stimuli", type=int, nargs="+", required=True)
    parser.add_argument("--horizon", type=int, default=4)
    parser.add_argument("--jobs", type=int, default=2)
    compare(**vars(parser.parse_args()))
