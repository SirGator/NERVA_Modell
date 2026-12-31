"""Verify an interrupted desktop journal on detached copies of the previous model.

Run alongside observatory.reconstruct with the archived observer. Each pass
starts from the sealed parent. This pass additionally runs the unobserved
twin and checks the raw neural observations for every finished window.
No guest is accessed. A failed next decision cannot enter this replay.
"""

import argparse
import gzip
import json
import os
import tempfile
from pathlib import Path

from . import journal
from .live import physical_channels
from .open_sync import expected, lines

KEYS = (
    "keys",
    "motor",
    "start",
    "end",
    "spikes",
    "active",
    "synapses",
    "increase",
    "decrease",
    "movement",
    "inhibitory",
    "regions",
    "homeostasis",
    "copies",
    "feedback",
    "identical",
)


def read(path):
    with gzip.open(path) as stream:
        return json.load(stream)


def verify(branch, output, windows):
    branch, output = branch.resolve(), output.resolve()
    data = json.loads((branch / "meta.json").read_bytes())
    source = Path(data["parent"])
    parent = journal.validated(source)
    if (
        windows <= 0
        or output.is_relative_to(branch)
        or output.is_relative_to(source)
        or data.get("completed")
        or data.get("new_environment")
        or data["parent_hash"] != journal.fingerprint(source / "meta.json")
        or data["mode"] != "desktop-peak"
        or not data["config"]["verify"]
        or not data["config"]["plastic"]
        or any(
            data[k] != parent[k]
            for k in ("binary", "config", "mode", "iso", "framework_revision", "display_awake")
        )
    ):
        raise ValueError("not an interrupted continuation of a verified free desktop")
    start = journal.native_input(source, parent)
    actions = [e for e in lines(branch / "actions.jsonl") if e["origin"] == "neuronal"]
    output.mkdir(mode=0o700, parents=True)
    index = count = last = 0
    pointer = parent["pointer"]
    prefix = journal.fingerprint(branch / "journal.jsonl")
    model = output / "model.nvm"
    with (
        tempfile.TemporaryDirectory(dir=output) as work,
        journal.process(data["config"], load_model=start, save_model=model) as (header, query, _),
    ):
        if header != read(branch / "header.json.gz"):
            raise ValueError("wrong starting neural state")
        pending = journal.native_feedback(parent, header)
        blocked = parent["native"].get("last_blocked_motion")
        frame = Path(work) / "input.ppm"
        previous = None
        for r in journal.entries(branch):
            i = r["i"]
            if (
                i >= windows
                or r["phase"] != i // data["steps"]
                or r["app"] != data["apps"][r["phase"]]
                or r["executed"] != pending
                or r.get("blocked_feedback") != blocked
                or r["end"] != (header["offset"] + i + 1) * 50_000
            ):
                raise ValueError(f"unmatched environment at {i}")
            if r["image"] != previous:
                journal.restore_frame(branch, r["image"], frame)
                previous = r["image"]
            result = query(journal.observation(frame, pending, blocked))
            rest = r["phase"] in data.get("rest_phases", [])
            pending = [] if rest else physical_channels(data["mode"], header["keys"], result)
            spec, pointer, blocked = ([], pointer, None) if rest else expected(pending, pointer)
            got = actions[index : index + len(spec)]
            begin = got[0]["t"] if got else r["decided"]
            finish = got[-1]["t"] if got else begin
            if (
                pending != r["sent"]
                or blocked != r.get("blocked_motion")
                or [(e["type"], e["values"]) for e in got] != spec
                or not last <= r["t"] <= r["decided"] <= begin <= finish
            ):
                raise ValueError(f"unmatched physical events at {i}")
            last = finish
            index += len(spec)
            result.pop("model_us")  # elapsed CPU time belongs to the original recording
            if (
                r["identical"] is not True
                or any(result.pop(k) != r[k] for k in KEYS)
                or len(result["growth"]) != r["formed"]
                or len(result["pruned"]) != r["removed"]
                or (result["structure"] is not None) != r["structure"]
                or result != read(branch / "windows" / f"{i}.json.gz")
            ):
                raise ValueError(f"neural observations differ at {i}")
            count += 1
            if count % 500 == 0:
                print(count, "complete raw windows checked", flush=True)
        if count != windows or prefix != journal.fingerprint(branch / "journal.jsonl"):
            raise ValueError("journal changed during verification")
    report = {
        "branch": str(branch),
        "source_hash": data["parent_hash"],
        "journal": prefix,
        "actions": journal.fingerprint(branch / "actions.jsonl"),
        "offset": header["offset"] + count,
        "windows": count,
        "model": journal.fingerprint(model),
        "pointer": pointer,
        "events": index,
        "excluded_tail": len(actions) - index,
    }
    journal.store(output / "report.json", report)
    print(count, report["offset"], report["model"])


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("branch", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--windows", type=int, required=True)
    verify(**vars(parser.parse_args()))
