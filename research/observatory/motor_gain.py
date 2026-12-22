"""Measure single-event motor threshold sensitivity in a sealed desktop replay."""
import argparse
import math
from pathlib import Path

from . import journal


def probe(folder, parent_observer, start, span, gains):
    meta = journal.validated(folder)
    rate = meta.get("motor_homeostasis_input_rate")
    if (rate is None or start < span or span < 1 or start + span > meta["observations"]
            or not gains or any(not math.isfinite(gain) or gain <= 0 for gain in gains)):
        raise ValueError("use a homeostasis continuation, two disjoint windows and positive finite gains")
    parent = Path(meta["parent"])
    if journal.fingerprint(parent / "meta.json") != meta["parent_hash"]:
        raise ValueError("parent manifest changed")
    old = journal.validated(parent)
    current_limit = meta.get("motor_homeostasis_current_limit", 0.0)
    if (rate != old.get("motor_homeostasis_input_rate")
            or current_limit != old.get("motor_homeostasis_current_limit", 0.0)):
        raise ValueError("continuation changed the homeostasis settings")
    model = journal.native_input(parent, old, observer=parent_observer)
    crossings = {str(offset): [0] * len(gains) for offset in (0, start)}
    spikes = dict.fromkeys(crossings, 0)
    with journal.process(
        meta["config"], load_model=model, motor_homeostasis_input_rate=rate,
        motor_homeostasis_current_limit=current_limit,
        motor_homeostasis_learning=meta.get("motor_homeostasis_learning", False),
        motor_homeostasis_metaplasticity=meta.get("motor_homeostasis_metaplasticity", False),
        resume_motor_homeostasis=True, motor_integration_audit=True,
    ) as (header, query, _):
        journal.native_feedback(old, header)
        for row, observed in journal.replay(folder, query, limit=start + span):
            index = row["i"]
            if span <= index < start:
                continue
            key = str(0 if index < span else start)
            for _, when, before, _, threshold, refractory, drive, spiked in observed["motor_integration"]:
                if spiked or when >= refractory:
                    spikes[key] += spiked
                    for j, gain in enumerate(gains):
                        crossings[key][j] += before + gain * drive >= threshold
    return dict(gains=gains, span=span, crossings=crossings, spikes=spikes,
                source=meta["journal_sha256"], checkpoint=old["native"]["sha256"],
                observer=journal.fingerprint())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("parent_observer", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--start", type=int, default=320)
    parser.add_argument("--span", type=int, default=40)
    parser.add_argument("--gains", type=float, nargs="+", default=[1, 1.01, 1.025, 1.05, 1.10])
    args = parser.parse_args()
    journal.store(args.output, probe(args.folder, args.parent_observer, args.start, args.span, args.gains))


if __name__ == "__main__":
    main()
