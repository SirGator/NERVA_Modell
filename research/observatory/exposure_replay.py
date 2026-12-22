"""Replay a recorded desktop prefix from the same model with and without exposure."""

import argparse
from hashlib import sha256
from itertools import islice
import json
from pathlib import Path
import tempfile

from . import journal
from .live import DESKTOP_MOVES
from .probes import frame


def load_plan(state_dir, windows):
    state = json.loads((state_dir / "report.json").read_text())
    model = state_dir / "model.nvm"
    archive = Path(state["branch"])
    meta = json.loads((archive / "meta.json").read_text())
    if (journal.fingerprint(model) != state["model"] or state["config"] != meta["config"]
            or state["mode"] != meta["mode"] or state["binary"] != meta["binary"]
            or state["config"].get("visual_exposure")):
        raise ValueError("expected an unchanged reconstruction without visual exposure")
    first = state["verified_windows"]
    prefix_and_tail = list(islice(journal.entries(archive, partial=True), first + windows))
    digest = sha256()
    for row in prefix_and_tail[:first]:
        digest.update((journal.compact(row) + "\n").encode())
    rows = prefix_and_tail[first:]
    if (not rows or len(rows) != windows or digest.hexdigest() != state["prefix_sha256"]
            or rows[0]["executed"] != state["last_sent"]
            or rows[0].get("blocked_feedback") != state["last_blocked_motion"]
            or rows[0]["start"] != 50_000 * state["offset"] + 1):
        raise ValueError("replay does not continue the reconstructed journal")
    return state, model, archive, rows


def compare(state_dir, output, windows, split):
    if not 0 < split < windows:
        raise ValueError("replay split must be inside the comparison interval")
    state, model, archive, rows = load_plan(state_dir, windows)
    output.mkdir(mode=0o700)
    baseline = dict(state["config"], bare=True, verify=False)
    adapted = dict(baseline, visual_exposure=True)
    fields = ("start", "end", "keys", "motor")
    with tempfile.TemporaryDirectory(dir=output) as temp:
        cache = Path(temp)
        history = [journal.observation(frame(cache, archive, row), row["executed"],
                                       row.get("blocked_feedback")) for row in rows]

        def replay(settings, load, save, inputs, enable=False):
            responses = []
            with journal.process(settings, load_model=load, save_model=save,
                                 enable_visual_exposure=enable) as (_, query, _):
                for item in inputs:
                    result = query(item)
                    responses.append({key: result[key] for key in fields})
            return responses

        base = replay(baseline, model, None, history)
        if any(result != {key: row[key] for key in fields}
               for result, row in zip(base, rows, strict=True)):
            raise ValueError("baseline changed on the recorded observation sequence")
        print(f"baseline reproduced {windows} windows", flush=True)
        saved = output / "adapted.nvm"
        exposed = replay(adapted, model, saved, history, enable=True)
        print("exposure replay finished", flush=True)
        middle, end = output / "split.nvm", output / "restarted.nvm"
        restarted = replay(adapted, model, middle, history[:split], enable=True)
        restarted.extend(replay(adapted, middle, end, history[split:]))
        if exposed != restarted or journal.fingerprint(saved) != journal.fingerprint(end):
            raise ValueError("visual exposure changed after a native restart")

    def counts(trace):
        return dict(active_windows=sum(bool(r["keys"]) for r in trace),
                    directional_windows=sum(bool(DESKTOP_MOVES.keys() & r["keys"]) for r in trace),
                    motor_spikes=sum(sum(r["motor"]) for r in trace))

    records = dict(baseline=base, visual_exposure=exposed)
    journal.store(output / "responses.json.gz", records)
    report = dict(
        source=state, input_frames_sha256=[row["image"] for row in rows],
        baseline_matched=windows, split=split, binary=journal.fingerprint(),
        final_model_sha256=journal.fingerprint(saved),
        arms={label: counts(trace) for label, trace in records.items()},
    )
    journal.store(output / "report.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state_dir", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--windows", type=int, required=True)
    parser.add_argument("--split", type=int, required=True)
    args = parser.parse_args()
    report = compare(**vars(args))
    print(json.dumps(report["arms"], indent=2))
