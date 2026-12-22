"""Rejoin a verified model replay with a guest snapshot saved after a timeout."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import tempfile
import time

from . import audit_task, journal
from .rig import request, session


def recover(guest, branch, reconstruction, output):
    guest, branch, reconstruction, output = (
        path.resolve() for path in (guest, branch, reconstruction, output)
    )
    if output.exists():
        raise FileExistsError(output)
    meta = json.loads((branch / "meta.json").read_text())
    parent_path = Path(meta["parent"])
    parent = journal.validated(parent_path)
    rows = list(journal.entries(branch))
    count = len(rows)
    fingerprint = sha256()
    for row in rows:
        fingerprint.update((journal.compact(row) + "\n").encode())
    if reconstruction == branch:
        if (not meta.get("guest_snapshot_pending") or meta.get("observations") != count
                or meta.get("journal_sha256") != journal.fingerprint(branch / "journal.jsonl")):
            raise ValueError("the retained model requires a complete pending checkpoint")
        native = meta["native"]
        replay = dict(source=str(parent_path), branch=str(branch), source_hash=meta["parent_hash"],
                      verified_windows=count, prefix_sha256=fingerprint.hexdigest(),
                      binary=meta["binary"], offset=native["offset"], last_sent=native["last_sent"],
                      last_blocked_motion=native.get("last_blocked_motion"), model=native["sha256"])
    else:
        replay = json.loads((reconstruction / "report.json").read_text())
    if (meta.get("completed") or meta.get("stop") or meta.get("new_environment")
            or meta.get("protocol") != "independent-desktop" or meta.get("apps") != ["continue"]
            or not meta.get("snapshot") or count == 0 or count != meta["steps"]
            or count != replay["verified_windows"] or replay["branch"] != str(branch)
            or replay["source"] != str(parent_path)
            or replay["source_hash"] != meta["parent_hash"]
            or replay["source_hash"] != journal.fingerprint(parent_path / "meta.json")
            or replay["binary"] != meta["binary"]
            or replay["offset"] != parent["native"]["offset"] + count
            or replay["last_sent"] != rows[-1]["sent"]
            or replay["last_blocked_motion"] != rows[-1].get("blocked_motion")):
        raise ValueError("the complete recorded block does not match the model replay")
    if fingerprint.hexdigest() != replay["prefix_sha256"]:
        raise ValueError("journal changed after reconstruction")
    model = reconstruction / "model.nvm"
    if journal.fingerprint(model) != replay["model"]:
        raise ValueError("reconstructed model changed")
    if (guest / "iso.sha256").read_text().split()[0] != meta["iso"]:
        raise ValueError("the guest image differs from the original recording")
    with session(guest / "record.sock", timeout=15) as stream:
        status = request(stream, "query-status")
        snapshots = request(stream, "human-monitor-command", **{"command-line": "info snapshots"})
    if (not isinstance(status, dict) or status.get("status") != "paused" or not isinstance(snapshots, str)
            or not any(len(line.split()) >= 2 and line.split()[1] == meta["snapshot"]
                       for line in snapshots.splitlines() if line.startswith("--"))):
        raise ValueError("the paused guest does not report the expected snapshot")
    with (branch / "actions.jsonl").open() as stream:
        actions = list(map(json.loads, stream))
    pointer = parent["pointer"]
    for action in actions:
        if action["origin"] == "neuronal" and action["type"] == "abs":
            pointer = action["values"]
    native = dict(sha256=replay["model"], offset=replay["offset"], last_sent=replay["last_sent"])
    if replay["last_blocked_motion"] is not None:
        native["last_blocked_motion"] = replay["last_blocked_motion"]
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp) / "checkpoint"
        shutil.copytree(branch, stage)
        shutil.copy2(model, stage / "model.nvm")
        meta.pop("guest_snapshot_pending", None)
        meta.update(pointer=pointer, native=native, completed=time.time(), observations=count,
                    journal_sha256=journal.fingerprint(stage / "journal.jsonl"),
                    recovery=dict(branch=str(branch), replay=str(reconstruction),
                                  snapshot=meta["snapshot"]))
        journal.store(stage / "meta.json", meta)
        audit = audit_task.audit(stage)
        if journal.fingerprint(stage / "model.nvm") != native["sha256"]:
            raise ValueError("recovered model copy changed")
        stage.rename(output)
    return audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("guest", "branch", "reconstruction", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(recover(**vars(args))))


if __name__ == "__main__":
    main()
