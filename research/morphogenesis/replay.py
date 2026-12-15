"""Reproduce the published tables, optionally checking both full-frame archives."""
import argparse
import json
from pathlib import Path

from observatory import journal
from . import followup, observer, omission, retention, study

RESULTS = Path(__file__).parent / "results"


def transduce(folder):
    inputs = []
    for (view, key), burst in sorted(study.read(folder).items()):
        # Only counts actually available to the 128 electrodes are retained.
        clipped = {k: min(4, n) for k, n in burst.items()}
        inputs.append(dict(view=view, key=key, burst=clipped))
    return dict(capture=journal.fingerprint(folder / "meta.json"), inputs=inputs)


def check(name, path):
    if path.read_bytes() != (RESULTS / f"{name}.csv").read_bytes():
        raise ValueError(f"{name} did not reproduce")
    print(name, journal.fingerprint(path), flush=True)


def replay(output, archive):
    output.mkdir(mode=0o700)
    observer.compare(RESULTS, output / "observer.csv")
    check("observer", output / "observer.csv")
    for view, suffix, series in (("keyboard", "", "main"), ("cursor", "-controlled", "controlled")):
        inputs = RESULTS / f"{view}.json"
        if archive and transduce(archive / view) != json.loads(inputs.read_text()):
            raise ValueError(f"{view} burst mismatch")
        if view == "keyboard":
            for speed in ("fast", "slow"):
                study.study(inputs, output / speed, range(1, 4), speed == "fast")
                check(speed, output / speed / "tissue.csv")
        study.study(inputs, output / series, range(101, 117))
        check(series, output / series / "tissue.csv")
        timing = output / ("next" + suffix)
        followup.study(inputs, timing)
        check(timing.name, timing / "timing.csv")
        blank = output / ("wait" + suffix)
        omission.study(inputs, timing, blank)
        check(blank.name, blank / "omission.csv")
        memory = output / ("memory" + suffix)
        retention.study(inputs, timing, memory)
        check(memory.name, memory / "retention.csv")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    replay(args.output, args.archive)
