"""Audit each completed desktop block without changing the live campaign."""
import argparse
import json
from pathlib import Path
import time

from . import audit_task, continuous, exploration, journal


def running(pid, campaign):
    try:
        args = (Path("/proc") / str(pid) / "cmdline").read_bytes().split(b"\0")
    except FileNotFoundError:
        return False
    return b"observatory.continuous" in args and bytes(campaign) in args


def audit(campaign, output, pid=None):
    campaign, output = campaign.resolve(), output.resolve()
    plan = json.loads((campaign / "campaign.json").read_text())
    parent = Path(plan["source"])
    if journal.fingerprint(parent / "meta.json") != plan["source_hash"]:
        raise ValueError("campaign source manifest changed")
    previous = continuous.checkpoint(parent)
    output.mkdir(mode=0o700, parents=True, exist_ok=True)
    for index in range(1, plan["blocks"] + 1):
        while True:
            folder, completed = continuous.attempt(campaign, index)
            if completed:
                break
            if pid is None:
                return
            if not running(pid, campaign):
                # The child may have sealed the manifest before terminating.
                folder, completed = continuous.attempt(campaign, index)
                if completed:
                    break
                raise RuntimeError(f"campaign process stopped before block {index} was sealed")
            time.sleep(20)
        state = continuous.continuation(folder, parent, previous, plan["windows"])
        devices = audit_task.audit(folder)
        if state["config"].get("verify") and devices["windows"] != devices.get("twin_matches", 0):
            raise ValueError(f"observer twin diverged in block {index}")
        report = dict(block=index, folder=str(folder), model=state["native"]["sha256"],
                      model_seconds=state["native"]["offset"] / 20, snapshot=state["snapshot"],
                      journal=state["journal_sha256"], audit=devices,
                      exploration=exploration.report([folder], 200))
        journal.store(output / f"block-{index:02}.json", report)
        print(index, report["model_seconds"], devices, flush=True)
        if state.get("stop"):
            return
        previous, parent = state, folder


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--pid", type=int, help="follow this live campaign process")
    args = parser.parse_args()
    audit(**vars(args))


if __name__ == "__main__":
    main()
