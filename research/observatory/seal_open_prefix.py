"""Publish a verified, model-only continuation after interrupted desktop output.

Use the archived NERVA_OBSERVER_BINARY throughout. Run observatory.reconstruct
and observatory.verify_open_prefix from the same sealed parent first. Both
reports and models must agree byte for byte on the completed neural state.
The directory is only a --carry-model source. There is no guest snapshot.
"""

import argparse
import json
import os
import shutil
import tempfile
import time
from pathlib import Path

from . import journal, open_line


def match(branch, replay, verified):
    data = json.loads((branch / "meta.json").read_bytes())
    source = Path(data["parent"])
    parent = journal.validated(source)
    journal.native_input(source, parent)
    first = json.loads((replay / "report.json").read_bytes())
    second = json.loads((verified / "report.json").read_bytes())
    count = first["verified_windows"]
    prefix = journal.fingerprint(branch / "journal.jsonl")
    model = journal.fingerprint(replay / "model.nvm")
    if (
        data.get("completed")
        or data.get("new_environment")
        or data.get("task")
        or not 0 < count < data["steps"] * len(data["apps"])
        or str(source) != first["source"]
        or str(branch) != first["branch"]
        or str(branch) != second["branch"]
        or data["parent_hash"] != journal.fingerprint(source / "meta.json")
        or any(rep["source_hash"] != data["parent_hash"] for rep in (first, second))
        or any(rep["offset"] != parent["native"]["offset"] + count for rep in (first, second))
        or any(rep["model"] != model for rep in (first, second))
        or model != journal.fingerprint(verified / "model.nvm")
        or second["windows"] != count
        or first["prefix_sha256"] != prefix
        or second["journal"] != prefix
        or second["actions"] != journal.fingerprint(branch / "actions.jsonl")
        or any(data[k] != first[k] or data[k] != parent[k] for k in ("config", "binary", "mode"))
    ):
        raise ValueError("the independent model reconstructions disagree")
    last = None
    for last in journal.entries(branch):
        pass
    if (
        not last
        or last["i"] != count - 1
        or last["sent"] != first["last_sent"]
        or last.get("blocked_motion") != first["last_blocked_motion"]
    ):
        raise ValueError("unmatched last feedback")
    native = {"offset": first["offset"], "sha256": model, "last_sent": last["sent"]}
    if first["last_blocked_motion"] is not None:
        native["last_blocked_motion"] = first["last_blocked_motion"]
    # The transfer reader requires a whole number of equally sized blocks.
    # Its one logical block contains the untouched multi-phase raw journal.
    schedule = {k: data[k] for k in ("steps", "apps", "rest_phases")}
    data.update(
        recovery={
            "model_only": True,
            "branch": str(branch),
            "branch_metadata": journal.fingerprint(branch / "meta.json"),
            "original_schedule": schedule,
            "last_image": last["image"],
            "prefix": prefix,
            "actions": second["actions"],
            "devices": second["events"],
            "excluded_device_events": second["excluded_tail"],
            "verified_raw_windows": count,
            "independent_replays": 2,
        },
        apps=["continue"],
        steps=count,
        rest_phases=[],
        observations=count,
        journal_sha256=prefix,
        pointer=second["pointer"],
        snapshot=None,
        native=native,
        completed=time.time(),
    )
    return data


def seal(branch, replay, verified, output):
    branch, replay, verified, output = (p.resolve() for p in (branch, replay, verified, output))
    if output.exists() or output.is_relative_to(branch):
        raise ValueError("use a new transfer directory separate from the archive")
    data = match(branch, replay, verified)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp) / "carried"
        stage.mkdir(mode=0o700)
        for name in ("frames", "windows"):
            shutil.copytree(branch / name, stage / name)
        for name in ("header.json.gz", "journal.jsonl"):
            shutil.copyfile(branch / name, stage / name)
        model = stage / "model.nvm"
        shutil.copyfile(replay / "model.nvm", model)
        journal.store(stage / "meta.json", data)
        checked = open_line.lineage(stage, transfer=True)
        roundtrip = Path(temp) / "checked.nvm"
        with journal.process(data["config"], load_model=model, save_model=roundtrip) as (
            header,
            _,
            _,
        ):
            journal.native_feedback(checked, header)
            if header["framework_revision"] != checked["framework_revision"]:
                raise ValueError("unexpected observer build")
        if journal.fingerprint(roundtrip) != checked["native"]["sha256"]:
            raise ValueError("loading and saving changed the recovered model")
        stage.rename(output)
    print(checked["observations"], checked["native"]["offset"], checked["native"]["sha256"])


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("branch", "replay", "verified", "output"):
        parser.add_argument(name, type=Path)
    seal(**vars(parser.parse_args()))
