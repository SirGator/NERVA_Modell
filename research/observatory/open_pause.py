"""Replay the first unplanned motor pause on copies of the 55 s checkpoint.

The source can still be growing. Bind the analysis only to a fixed prefix,
its lossless images and the sealed parent. Never connect to the guest.
"""

import gzip
import json
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import islice, product
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageStat

from . import journal
from .live import physical_channels

BEGIN, END, SIZE = 16, 23, 40
REFERENCES = (13, 14, 23)


def replacement(i, keep, reference):
    """Keep the first 'keep' dim frames, substitute the rest of that interval."""
    if not 0 <= keep <= END - BEGIN or reference not in REFERENCES:
        raise ValueError("unexpected visual control")
    return reference if BEGIN + keep <= i < END else i


def read_prefix(source):
    meta = json.loads((source / "meta.json").read_text())
    parent = Path(meta["parent"])
    old = journal.validated(parent)
    path = journal.native_input(parent, old)
    if (
        meta["parent_hash"] != journal.fingerprint(parent / "meta.json")
        or old["native"]["offset"] != 1100
        or old["mode"] != "desktop-peak"
        or not old["config"]["verify"]
        or any(old[key] != meta[key] for key in ("binary", "framework_revision", "config", "mode"))
    ):
        raise ValueError("unexpected source lineage")
    with (source / "journal.jsonl").open("rb") as stream:
        lines = list(islice(stream, SIZE))
    if len(lines) != SIZE or not lines[-1].endswith(b"\n"):
        raise ValueError("incomplete prefix")
    rows = [json.loads(line) for line in lines]
    previous = old["native"]["last_sent"]
    blocked = old["native"].get("last_blocked_motion")
    for i, row in enumerate(rows):
        if (
            row["i"] != i
            or row["phase"] != 0
            or row["app"] != "continue"
            or row.get("motor_rest")
            or row["identical"] is not True
            or row["end"] != (1101 + i) * 50000
            or row["executed"] != previous
            or row.get("blocked_feedback") != blocked
        ):
            raise ValueError("discontinuous prefix")
        previous, blocked = row["sent"], row.get("blocked_motion")
        with gzip.open(source / "windows" / f"{i}.json.gz") as stream:
            row["pruned"] = json.load(stream)["pruned"]
    return old, path, rows, sha256(b"".join(lines)).hexdigest()


def replay(old, path, rows, images, keep, reference, prelude=None):
    series = []
    with journal.process(old["config"], load_model=path) as (header, query, _):
        journal.native_feedback(old, header)
        for i, row in enumerate(rows):
            j = (
                prelude
                if prelude is not None and i == BEGIN - 1
                else replacement(i, keep, reference)
            )
            r = query(journal.observation(images[j], row["executed"], row.get("blocked_feedback")))
            sent = physical_channels(old["mode"], header["keys"], r)
            if r["identical"] is not True or r["end"] != row["end"] or r["start"] != row["start"]:
                raise ValueError("observer or timing mismatch")
            baseline = (
                i < BEGIN - 1 if prelude is not None else (keep == END - BEGIN or i < BEGIN + keep)
            )
            if baseline and (
                sent != row["sent"]
                or any(
                    r[k] != row[k]
                    for k in (
                        "spikes",
                        "keys",
                        "motor",
                        "regions",
                        "increase",
                        "decrease",
                        "movement",
                        "synapses",
                        "pruned",
                        "copies",
                        "feedback",
                    )
                )
                or len(r["growth"]) != row["formed"]
            ):
                raise ValueError(f"baseline mismatch at {i}")
            series.append(
                {
                    "i": i,
                    "visual": r["regions"][0][0],
                    "core": sum(g[0] for g in r["regions"][1:9]),
                    "motor": r["regions"][9][0],
                    "actions": len(sent),
                    "pruned": r["pruned"],
                    "formed": len(r["growth"]),
                    "synapses": r["synapses"],
                }
            )
    return {
        "keep": keep,
        **({"prelude": prelude} if prelude is not None else {}),
        "substitute": None if keep == END - BEGIN else reference,
        "empty_outputs": [s["i"] for s in series if not s["actions"]],
        "removed": [[s["i"], s["pruned"]] for s in series if s["pruned"]],
        "formed": sum(s["formed"] for s in series),
        "series": series,
    }


def study(source, workers, *, prelude=False):
    old, path, rows, digest = read_prefix(source)
    with TemporaryDirectory() as tmp:
        images = []
        means = []
        for i, row in enumerate(rows):
            image = Path(tmp) / f"{i}.ppm"
            journal.restore_frame(source, row["image"], image)
            images.append(image)
            with Image.open(image) as im:
                means.append(ImageStat.Stat(im).mean)

        def run(pair):
            return replay(old, path, rows, images, *pair)

        cases = [(END - BEGIN, 14), *product(range(END - BEGIN), REFERENCES)]
        if prelude:
            # One control per duration retains the dimming input; all other
            # comparisons change exactly one frame at the preceding index.
            cases = list(product((5, 6, 7), (14,), (None, *REFERENCES)))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            arms = list(pool.map(run, cases))
    if read_prefix(source)[3] != digest:
        raise ValueError("prefix changed")
    return {
        "source": old["native"]["sha256"],
        "binary": old["binary"],
        "prefix_sha256": digest,
        "windows": SIZE,
        "mean_rgb": means,
        "arms": arms,
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--workers", type=int, default=5)
    parser.add_argument(
        "--prelude", action="store_true", help="vary the single frame just before darkness"
    )
    args = parser.parse_args()
    result = study(args.source, args.workers, prelude=args.prelude)
    with args.out.open("x") as stream:
        json.dump(result, stream, sort_keys=True, allow_nan=False)
    for arm in result["arms"]:
        print(
            arm["keep"],
            arm.get("prelude") if args.prelude else arm["substitute"],
            len(arm["empty_outputs"]),
            arm["removed"],
        )
