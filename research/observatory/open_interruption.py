"""Recover one final decision interrupted between device delivery and journal write.

The original recording remains untouched. Requires a verified reconstruction
of every completed window, the exact last lossless camera input, and all
logged physical events including key release. Produces a model-only transfer,
never a resumable guest or synthetic device timestamps.
"""

import json
import os
import shutil
import time
from argparse import ArgumentParser
from pathlib import Path

from . import journal
from .live import physical_channels
from .open_sync import expected, lines


def check_events(rows, events, pointer):
    cursor = 0
    wanted = []
    for row in rows:
        wanted, pointer, blocked = expected(row["sent"], pointer)
        got = events[cursor : cursor + len(wanted)]
        if (
            [(e["type"], e["values"]) for e in got] != wanted
            or any(e["origin"] != "neuronal" for e in got)
            or row["blocked_motion"] != blocked
        ):
            raise ValueError(f"unmatched interrupted delivery at {row['i']}")
        cursor += len(wanted)
    if len(events) != cursor or not wanted:
        raise ValueError("missing or surplus physical evidence")
    return pointer


def recover(branch, replay, frame, output):
    branch = branch.resolve()
    data = json.loads((branch / "meta.json").read_text())
    old = Path(data["parent"])
    parent = journal.validated(old)
    journal.native_input(old, parent)
    check = json.loads((replay / "report.json").read_text())
    model = replay / "model.nvm"
    n = check["verified_windows"]
    if (
        check["source"] != str(old)
        or check["branch"] != str(branch)
        or check["source_hash"] != data["parent_hash"]
        or data["parent_hash"] != journal.fingerprint(old / "meta.json")
        or check["prefix_sha256"] != journal.fingerprint(branch / "journal.jsonl")
        or check["model"] != journal.fingerprint(model)
        or check["offset"] != parent["native"]["offset"] + n
        or data.get("completed")
        or not 0 < n < data["steps"]
        or data["apps"][0] != "continue"
        or 0 in data.get("rest_phases", [])
        or data["mode"] != "desktop-peak"
        or any(data[k] != check[k] or data[k] != parent[k] for k in ("config", "binary", "mode"))
    ):
        raise ValueError("not a verified interrupted initial phase")
    rows = list(journal.entries(branch))
    if (
        len(rows) != n
        or rows[-1]["sent"] != check["last_sent"]
        or rows[-1].get("blocked_motion") != check["last_blocked_motion"]
    ):
        raise ValueError("unmatched last feedback")
    output.mkdir(mode=0o700)
    for name in ("windows", "frames"):
        shutil.copytree(branch / name, output / name)
    shutil.copyfile(branch / "header.json.gz", output / "header.json.gz")
    with journal.process(data["config"], load_model=model, save_model=output / "model.nvm") as (
        hdr,
        query,
        _,
    ):
        executed, blocked = check["last_sent"], check["last_blocked_motion"]
        r = query(journal.observation(frame, executed, blocked))
        sent = physical_channels(data["mode"], hdr["keys"], r)
        if (
            hdr["offset"] != check["offset"]
            or r["identical"] is not True
            or r["end"] != (check["offset"] + 1) * 50000
            or not sent
        ):
            raise ValueError("missing final action or clock mismatch")
        actions = lines(branch / "actions.jsonl")
        pointer = check_events(
            rows, actions[: -len(expected(sent, parent["pointer"])[0])], parent["pointer"]
        )
        _, _, limit = expected(sent, pointer)
        final = {
            "i": n,
            "phase": 0,
            "app": "continue",
            "image": journal.save_frame(output, frame),
            "sent": sent,
            "executed": executed,
            "blocked_feedback": blocked,
            "blocked_motion": limit,
            "recovered": True,
            "t": None,
            "decided": None,
        }
        for k in (
            "keys",
            "motor",
            "start",
            "end",
            "model_us",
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
        ):
            final[k] = r.pop(k)
        final.update(
            formed=len(r["growth"]), removed=len(r["pruned"]), structure=r["structure"] is not None
        )
        journal.store(output / "windows" / f"{n}.json.gz", r)
    pointer = check_events([*rows, final], actions, parent["pointer"])
    with (output / "journal.jsonl").open("xb") as stream:
        stream.write((branch / "journal.jsonl").read_bytes())
        stream.write((journal.compact(final) + "\n").encode())
    native = {
        "sha256": journal.fingerprint(output / "model.nvm"),
        "offset": check["offset"] + 1,
        "last_sent": sent,
    }
    if limit is not None:
        native["last_blocked_motion"] = limit
    data.update(
        recovery={
            "branch": str(branch),
            "prefix": check["prefix_sha256"],
            "last_image": final["image"],
            "actions": journal.fingerprint(branch / "actions.jsonl"),
            "devices": len(actions),
            "model_only": True,
        },
        snapshot=None,
        observations=n + 1,
        steps=n + 1,
        apps=["continue"],
        rest_phases=[],
        pointer=pointer,
        journal_sha256=journal.fingerprint(output / "journal.jsonl"),
        native=native,
        completed=time.time(),
    )
    journal.store(output / "meta.json", data)
    journal.native_input(output, journal.validated(output))
    print(native["offset"], native["sha256"])


if __name__ == "__main__":
    os.umask(0o077)
    parser = ArgumentParser(description=__doc__)
    for name in ("branch", "replay", "frame", "output"):
        parser.add_argument(name, type=Path)
    recover(**vars(parser.parse_args()))
