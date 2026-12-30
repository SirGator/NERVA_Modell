"""Verify lossless guest recordings and calibrate one stimulus scale per aperture."""
import argparse
import gzip
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from .capture import KEYS, TRAIN, VIEWS

BINARY = Path(__file__).resolve().parents[1] / "target/release/examples/sensory_field"
PAIRS = KEYS[:6]


def extract(folder):
    from generalization import debian, native
    meta = debian.verify(folder)
    rows = [json.loads(line) for line in (folder / "journal.jsonl").read_text().splitlines()]
    frames = {(r["view"], r["key"]): r["frames"] for r in rows}
    keys = {(v, k) for v in VIEWS for k in KEYS + "-"}
    if set(frames) != keys or len(rows) != len(keys):
        raise ValueError("unbalanced capture")
    actions = map(json.loads, (folder / "actions.jsonl").read_text().splitlines())
    taps = [a["values"] for a in actions if a["origin"] == "demonstrator" and a["values"]]
    if taps != [[r["key"]] for r in rows if r["key"] != "-"]:
        raise ValueError("keystrokes differ from recording")
    if any(r["cleared"] != r.get("blank", r["frames"][0]) for r in rows):
        raise ValueError("screen did not return to baseline")
    for v in VIEWS:
        pre, post = zip(*(frames[v, k] for k in KEYS + "-"))
        if len(set(pre)) != 1 or len(set(post)) != len(KEYS)+1 or frames[v, "-"][0] != frames[v, "-"][1]:
            raise ValueError("unstable screen or missing effect")
    with TemporaryDirectory() as work, native.process(BINARY, folder, Path(work)) as send:
        encoded = [(v, k, send("encode", frames=pair)) for (v, k), pair in frames.items()]
    (width, height), = {(r["width"], r["height"]) for _, _, r in encoded}
    return dict(width=width, height=height, recording=meta,
                inputs=[dict(view=v, key=k, stimulus=r["stimulus"], burst=r["burst"]) for v, k, r in encoded])


def read(path):
    bundle = json.loads(gzip.decompress(path.read_bytes()))
    data = {(r["view"], r["key"]): r["stimulus"] for r in bundle["inputs"]}
    expected = {(v, k) for v in VIEWS for k in KEYS + "-"}
    if set(data) != expected or len(bundle["inputs"]) != len(expected):
        raise ValueError("unbalanced archived inputs")
    for (_, k), event in data.items():
        if bool(event["changes"]) != (k != "-") or bool(event["compact"]) != (k != "-"):
            raise ValueError("unexpected activity in archived inputs")
    return dict(width=bundle["width"], height=bundle["height"]), data


def setup(seed, arm, size, doses):
    compact = arm in ("compact", "compact_gain")
    wide = arm == "wide"
    dose = "original" if arm == "original_dose" else "wide" if wide else "regular"
    branches = None
    if arm.startswith(("branched", "repeated")):
        branches = arm.startswith("repeated")
        dose = "repeated" if branches else "branched"
    return dict(**size, branches=branches, seed=seed, wide=wide, compact=compact, stagger=arm in ("delayed", "delay_frozen"),
                regulated=arm not in ("compact", "rgb") and "no_gain" not in arm,
                afferent_learning=not compact and not arm.endswith("fixed_eye"),
                drive=1. if compact else doses[dose])


def calibrate(size, data, layouts=("regular", "wide")):
    """Fixed before learning. No image, test seed or decision adjusts its own dose."""
    from generalization import native

    doses = {}
    with native.process(BINARY, None, None) as send:
        for name in layouts:
            levels = []
            for seed in range(731, 734):
                send("start", setup=setup(seed, name, size, {name: 1.}))
                for view in TRAIN:
                    for key in PAIRS:
                        levels.append(send("step", stimulus=data[view, key], plastic=False)["level24"])
            doses[name] = 1. / median(levels)
    return doses


if __name__ == "__main__":
    from observatory import journal

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    journal.store(args.archive, extract(args.folder))
    print(calibrate(*read(args.archive)))
