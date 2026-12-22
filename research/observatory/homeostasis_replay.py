"""Replay a sealed desktop recording against a fixed-topology motor checkpoint."""

import argparse
from hashlib import sha256
from itertools import islice
from pathlib import Path
from statistics import mean, median
import subprocess
from tempfile import TemporaryDirectory
import json

from . import journal


def replay(source, stimulus, binary, output, windows, *, scratch=None, frozen_input_rate=None,
           source_observer=None, without_feedback=False, allow_pending_source=False, trace=None,
           core_events=False):
    if trace is not None and trace.resolve() == output.resolve():
        raise ValueError("use different paths for the report and trace")
    if core_events and trace is None:
        raise ValueError("use --trace to retain core events")
    if windows <= 0:
        raise ValueError("use a positive window count")
    source_meta = journal.validated(source, allow_pending_snapshot=allow_pending_source)
    stimulus_meta = journal.validated(stimulus)
    model = journal.native_input(source, source_meta, observer=source_observer)
    rows = list(islice(journal.entries(stimulus), windows))
    if len(rows) != windows:
        raise ValueError("recording has fewer windows than requested")

    with TemporaryDirectory(dir=scratch or output.parent, prefix="homeostasis-frames-") as directory:
        frames = Path(directory)
        observations = []
        for row in rows:
            frame = frames / f"{row['image']}.ppm"
            if not frame.exists():
                journal.restore_frame(stimulus, row["image"], frame)
            executed = [] if without_feedback else row["executed"]
            blocked = None if without_feedback else row.get("blocked_motion")
            observations.append(journal.observation(frame, executed, blocked))
        request = {"checkpoint": str(model), "observations": observations}
        if frozen_input_rate is not None:
            request["frozen_input_rate"] = frozen_input_rate
        if core_events:
            request["include_core_events"] = True
        result = json.loads(subprocess.run(
            [binary.resolve()], input=journal.compact(request), text=True,
            stdout=subprocess.PIPE, check=True,
        ).stdout)

    offset = source_meta["native"]["offset"]
    if set(result) != {"active", "disabled"}:
        raise ValueError("missing homeostasis comparison arms")
    summary = {}
    for arm, data in result.items():
        if len(data) != windows or any(
                row["end"] != (offset + index + 1) * 50_000 for index, row in enumerate(data)):
            raise ValueError(f"{arm} replay has the wrong model clock")
        if core_events and any("core_events" not in row for row in data):
            raise ValueError(f"{arm} replay omitted requested core events")
        summary[arm] = []
        for start in range(0, windows, 100):
            chunk = data[start:start + 100]
            summary[arm].append({
                "windows": len(chunk),
                "motor_active": sum(any(row["motor"]) for row in chunk),
                "key_output_windows": sum(bool(row["keys"]) for row in chunk),
                "motor_spikes": sum(sum(row["motor"]) for row in chunk),
                "final_mean_current": mean(chunk[-1]["current"]),
                "final_median_current": median(chunk[-1]["current"]),
                "weight_changes": sum(row["weight_changes"] for row in chunk),
            })

    comparisons = []
    for start in range(0, windows, 100):
        paired = list(zip(result["active"][start:start + 100],
                          result["disabled"][start:start + 100], strict=True))
        comparisons.append({
            "windows": len(paired),
            "different_key_outputs": sum(active["keys"] != disabled["keys"] for active, disabled in paired),
            "different_nonempty_key_outputs": sum(
                bool(active["keys"] and disabled["keys"]) and active["keys"] != disabled["keys"]
                for active, disabled in paired
            ),
        })

    trace_hash = None
    if trace is not None:
        journal.store(trace, result)
        trace_hash = journal.fingerprint(trace)
    journal.store(output, {
        "source": source_meta["native"]["sha256"],
        "source_snapshot_pending": not bool(source_meta.get("completed")),
        "stimulus_journal": stimulus_meta["journal_sha256"],
        "ablation_binary": journal.fingerprint(binary),
        "observations": sha256(journal.compact(rows).encode()).hexdigest(),
        "frozen_input_rate": frozen_input_rate,
        "recorded_feedback": not without_feedback,
        "results": summary,
        "paired": comparisons,
        "trace_sha256": trace_hash,
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "stimulus", "binary", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--windows", type=int, default=400)
    parser.add_argument("--scratch", type=Path, help="directory with space for decoded frames")
    parser.add_argument("--frozen-input-rate", type=float, help="compare frozen forks at this target rate")
    parser.add_argument("--source-observer", type=Path, help="observer binary that created the checkpoint")
    parser.add_argument("--without-feedback", action="store_true", help="replay only the recorded images")
    parser.add_argument("--allow-pending-source", action="store_true",
                        help="allow a verified native source while its guest snapshot is pending")
    parser.add_argument("--trace", type=Path, help="retain the per-window native output, optionally as .json.gz")
    parser.add_argument("--core-events", action="store_true", help="retain exact core spike times in the trace")
    replay(**vars(parser.parse_args()))


if __name__ == "__main__":
    main()
