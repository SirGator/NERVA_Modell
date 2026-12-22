"""Measure responses to one substituted desktop frame with fixed action copies."""
import argparse
from itertools import islice
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from . import journal


def probe(reference, alternate, parent_observer, window, horizon, learning):
    meta = journal.validated(reference)
    if not 1 <= window <= horizon <= meta["observations"]:
        raise ValueError("the substitution and horizon must fit the reference journal")
    parent = Path(meta["parent"])
    old = journal.validated(parent)
    if meta["parent_hash"] != journal.fingerprint(parent / "meta.json"):
        raise ValueError("reference checkpoint manifest changed")
    model = journal.native_input(parent, old, observer=parent_observer)
    if (not meta.get("new_environment") or meta.get("carried_model") != old["native"]["sha256"]
            or meta.get("motor_homeostasis_input_rate") is None):
        raise ValueError("expected a carried desktop motor homeostasis trial")

    other = json.loads((alternate / "meta.json").read_text())
    if (other.get("carried_model") != meta["carried_model"]
            or other.get("config") != meta["config"]):
        raise ValueError("alternate observations must share the source and model configuration")
    rows = list(islice(journal.entries(reference), horizon))
    substitute = next(islice(journal.entries(alternate, partial=True), window - 1, None), None)
    if substitute is None or substitute["start"] != rows[window - 1]["start"]:
        raise ValueError("alternate recording has no aligned observation")

    responses = []
    for swap in (False, True):
        trace = []
        with TemporaryDirectory() as work, journal.process(
            dict(meta["config"], verify=False), load_model=model,
            motor_homeostasis_input_rate=meta["motor_homeostasis_input_rate"],
            motor_homeostasis_current_limit=meta.get("motor_homeostasis_current_limit", 0.0),
            motor_homeostasis_learning=learning != "frozen",
            motor_homeostasis_metaplasticity=learning == "adaptive",
        ) as (header, query, _):
            journal.native_feedback(old, header)
            frame = Path(work) / "input.ppm"
            for index, row in enumerate(rows, 1):
                source, image = (alternate, substitute["image"]) if swap and index == window else (
                    reference, row["image"]
                )
                journal.restore_frame(source, image, frame)
                reply = query(journal.observation(frame, row["executed"], row.get("blocked_feedback")))
                if any(reply[key] != row[key] for key in ("start", "end")):
                    raise RuntimeError(f"replay time diverged at window {index}")
                if learning == "frozen" and (reply["increase"] or reply["decrease"]):
                    raise RuntimeError(f"frozen weights changed at window {index}")
                trace.append(reply)
        responses.append(trace)
    control, changed = responses
    return dict(
        reference=meta["journal_sha256"], checkpoint=old["native"]["sha256"],
        observer=journal.fingerprint(), learning=learning, window=window, horizon=horizon,
        reference_image=rows[window - 1]["image"], alternate_image=substitute["image"],
        control_matches=sum(
            a["motor"] == b["motor"] and a["keys"] == b["keys"]
            for a, b in zip(control, rows, strict=True)
        ),
        differences={
            key: [i for i, (a, b) in enumerate(zip(control, changed, strict=True), 1) if a[key] != b[key]]
            for key in ("motor", "keys")
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("alternate", type=Path)
    parser.add_argument("parent_observer", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--window", type=int, required=True)
    parser.add_argument("--horizon", type=int, required=True)
    parser.add_argument("--learning", choices=("frozen", "stdp", "adaptive"), required=True)
    args = parser.parse_args()
    journal.store(args.output, probe(args.reference, args.alternate, args.parent_observer,
                                     args.window, args.horizon, args.learning))


if __name__ == "__main__":
    main()
