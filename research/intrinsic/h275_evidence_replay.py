"""Verify the H275 diagnostic build against the recorded Debian continuity trial."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from observatory import journal

from .audit import require
from .debian_development import WINDOWS
from .debian_development_controls import load, start_state
from .hundred_audit import exact
from .terminal_audit import N, SEED, TICKS


AUDIT_FILE = "NERVA_H275_EVIDENCE_FILE"
TIMEOUT_SECONDS = 180


def reference_trials(origin, archive):
    meta, audit, batches = load(archive)
    require(meta["stage"] == "continuity", "expected Debian continuity archive")
    historical = origin / "H275/joined"
    historical_sha256 = journal.fingerprint(historical)
    require(
        historical_sha256 == meta.get("observer", meta["archive"]["joined"]),
        "changed original H275 program",
    )
    recorded_replay = json.loads((archive / "replay.json").read_text())
    audit_sha256 = journal.fingerprint(archive / "audit.json")
    require(recorded_replay["depends_on"] == audit_sha256, "changed continuity audit")

    trials = []
    for index, (result, run, batch) in enumerate(
        zip(audit["results"], meta["runs"], batches, strict=True)
    ):
        if not result["carried"]:
            continue
        require(len(batch) == WINDOWS, f"incomplete recorded trial {index}")
        require(
            all(
                (row["trial"], row["slot"], row["net"]["start"], row["net"]["end"])
                == (
                    index,
                    slot,
                    (run["start"] + slot * TICKS) * 10_000 + 1,
                    (run["start"] + (slot + 1) * TICKS) * 10_000,
                )
                for slot, row in enumerate(batch)
            ),
            f"unexpected clock or order in recorded trial {index}",
        )
        checkpoint = start_state(origin, archive, index, result)
        require(
            journal.fingerprint(checkpoint) == run["before"],
            f"changed start checkpoint at trial {index}",
        )
        trials.append((index, run, batch, checkpoint))

    expected = [
        dict(trial=index, windows=len(batch), start=run["before"], end=run["after"])
        for index, run, batch, _ in trials
    ]
    require(
        len(trials) == 3 and expected == recorded_replay["results"],
        "expected the three verified carried transitions",
    )
    return trials, historical_sha256, audit_sha256


def frame_commands(archive, temporary, batch):
    frames = {}
    commands = []
    for row in batch:
        key = row["sensor"]
        if key not in frames:
            screen = temporary / f"screen-{len(frames)}.ppm"
            journal.restore_frame(archive, key, screen)
            frames[key] = screen
        commands.append(
            journal.compact(dict(frame=str(frames[key]), feedback=row["executed"]))
        )
    return "\n".join(commands) + "\n"


def replay_trial(binary, trial, commands, checkpoint_output, trace=None):
    index, run, batch, checkpoint = trial
    environment = os.environ.copy()
    environment.pop(AUDIT_FILE, None)
    if trace is not None:
        environment[AUDIT_FILE] = str(trace)
    arm = "enabled" if trace is not None else "disabled"
    completed = subprocess.run(
        [binary, str(N), str(SEED), checkpoint, checkpoint_output],
        input=commands,
        stdout=subprocess.PIPE,
        text=True,
        env=environment,
        timeout=TIMEOUT_SECONDS,
        check=True,
    )
    lines = completed.stdout.splitlines()
    require(len(lines) == len(batch) + 1, f"extra or absent response at trial {index}, {arm}")
    header = json.loads(lines[0])
    require(header == dict(n=N, tick=run["start"], seed=SEED), f"unexpected header at trial {index}")
    for slot, (line, row) in enumerate(zip(lines[1:], batch, strict=True)):
        require(exact(json.loads(line), row["net"]), f"replay differs at trial {index}, window {slot}, {arm}")
    end = journal.fingerprint(checkpoint_output)
    require(end == run["after"], f"changed end checkpoint at trial {index}, {arm}")
    report = dict(trial=index, windows=len(batch), start=run["before"], end=end)
    if trace is not None:
        require(trace.is_file() and trace.stat().st_size > 0, f"no diagnostic output at trial {index}")
        report["audit"] = trace.name
        report["audit_sha256"] = journal.fingerprint(trace)
    return report


def replay(binary, origin, archive, output, *, arms=("disabled", "enabled")):
    require(
        not any(output.is_relative_to(path) for path in (origin, archive)),
        "use an output directory outside the archives",
    )
    trials, historical_sha256, audit_sha256 = reference_trials(origin, archive)
    binary_sha256 = journal.fingerprint(binary)
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    results = {arm: [] for arm in arms}
    for trial in trials:
        index = trial[0]
        with TemporaryDirectory() as work:
            temporary = Path(work)
            commands = frame_commands(archive, temporary, trial[2])
            for arm in arms:
                trace = output / f"audit-{index:02}.jsonl" if arm == "enabled" else None
                results[arm].append(replay_trial(binary, trial, commands, temporary / f"{arm}.nvm", trace))
                print(f"H275 trial {index}, audit {arm}: matched {len(trial[2])} windows and checkpoint", flush=True)

    report = dict(
        archive_audit_sha256=audit_sha256,
        archive_journal_sha256=journal.fingerprint(archive / "journal.jsonl"),
        historical_binary_sha256=historical_sha256,
        diagnostic_binary_sha256=binary_sha256,
        windows_per_arm={arm: sum(row["windows"] for row in rows) for arm, rows in results.items()},
        arms=results,
    )
    journal.store(output / "replay.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("origin", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    replay(args.binary.resolve(), args.origin.resolve(), args.archive.resolve(), args.output.resolve())


if __name__ == "__main__":
    main()
