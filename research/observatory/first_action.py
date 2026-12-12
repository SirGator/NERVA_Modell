"""Counterfactual first step after a restart. No action reaches the guest."""
import argparse
import json
from pathlib import Path
import tempfile

from . import journal


def compare(initial, continuation):
    before, after = [journal.validated(p) for p in (initial, continuation)]
    if (before["parent"] or not after.get("new_environment")
            or after["parent_hash"] != journal.fingerprint(initial / "meta.json")
            or before["config"] != after["config"] or after["binary"] != before["binary"]):
        raise ValueError("use a fresh trial and its matching continuation")
    state = journal.native_input(initial, before)
    left, right = [next(journal.entries(p)) for p in (initial, continuation)]
    last = before["native"]["last_sent"]
    if (left["image"] != right["image"] or left["executed"] or right["executed"] != last
            or not last):
        raise ValueError("need identical first frames and two different histories")
    result = {}
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "camera.ppm"
        journal.restore_frame(initial, left["image"], path)
        for tag, model, copy, recorded in (
                ("fresh", None, [], left), ("copy_only", None, last, None),
                ("state_only", state, [], None), ("continued", state, last, right)):
            with journal.process(before["config"], load_model=model) as (_, query, _):
                out = query(dict(frame=str(path), feedback=copy))
                if recorded and any(out[k] != recorded[k] for k in ("start", "end", "keys", "motor")):
                    raise ValueError("reference mismatch")
                result[tag] = {k: out[k] for k in ("start", "keys", "motor", "spikes", "copies")}
    return dict(image=left["image"], pending=last, cases=result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("initial", type=Path)
    p.add_argument("continuation", type=Path)
    args = p.parse_args()
    print(json.dumps(compare(args.initial, args.continuation)))
