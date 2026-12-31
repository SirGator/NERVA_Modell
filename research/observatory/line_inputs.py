"""Sample the preregistered real desktop cues and run the offline paired probe."""

import gzip
import json
import subprocess
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageStat

from . import journal, open_line, partitions

BINARY = Path("target/line-information/release/examples/line_information")
OFFSETS = (2853, 14853, 26853)
SIZE = 24


def contrast(path):
    with Image.open(path) as im:
        if im.mode != "RGB" or im.width % 16:
            raise ValueError("unexpected visual layout")

        def level(side):
            box = (side * im.width // 2, 0, (side + 1) * im.width // 2, im.height)
            return sum(
                c * w
                for c, w in zip(
                    ImageStat.Stat(im.crop(box)).mean, (0.2126, 0.7152, 0.0722), strict=True
                )
            )

        return level(0) - level(1)


def select(candidates, seen, *, minimum_contrast=12):
    strata = ({}, {})
    for i, delta, digest in candidates:
        if abs(delta) < minimum_contrast or digest in seen:
            continue
        strata[int(delta > 0)].setdefault(i // 100, (i, delta, digest))
    selected = []
    for group in strata:
        values = list(group.values())
        if len(values) < SIZE // 2:
            raise ValueError("insufficient balanced cues")
        for i in range(SIZE // 2):
            # Spread the fixed budget over the entire eligible time range.
            item = values[i * (len(values) - 1) // (SIZE // 2 - 1)]
            if item[2] in seen:
                raise ValueError("repeated image")
            selected.append(item)
            seen.add(item[2])
    return sorted(selected)


def prepare(root, tmp):
    folders = [root / "guarded" / f"segment-{i:04d}" for i in (1, 2, 3)]
    meta = [open_line.lineage(p) for p in folders]
    for i, m in enumerate(meta):
        if (
            m["native"]["offset"] != OFFSETS[i]
            or m["config"] != meta[0]["config"]
            or m["framework_revision"] != meta[0]["framework_revision"]
            or m["apps"] != list(open_line.APPS)
            or m["rest_phases"] != [2]
            or (
                i
                and (
                    m["parent_hash"] != journal.fingerprint(folders[i - 1] / "meta.json")
                    or m.get("new_environment")
                )
            )
        ):
            raise ValueError("unexpected age, schedule or lineage")
    with gzip.open(folders[0] / "header.json.gz") as stream:
        hdr = json.load(stream)
    partitions.check_header(meta[0]["config"], hdr)
    groups = [[x - 256 for x in part] for part in hdr["hemispheres"]["parts"]]
    if sorted(cell for part in groups for cell in part) != list(range(256)):
        raise ValueError("unknown cell order")
    first = root / "start"
    source = journal.validated(first)
    background = []
    for row in islice(journal.entries(first), 4 * SIZE):
        frame = tmp / f"history-{row['i']}.ppm"
        journal.restore_frame(first, row["image"], frame)
        background.append(str(frame))
    images = []
    samples = []
    seen = set()
    for folder in folders[1:]:

        def choices(folder=folder):
            for row in journal.entries(folder):
                if row["phase"] != 2 and row["i"] % 10 == 0:
                    key = row["image"]
                    yield row["i"], contrast(folder / "frames" / (key + ".png")), key

        for index, delta, key in select(choices(), seen):
            frame = tmp / f"probe-{len(images)}.ppm"
            journal.restore_frame(folder, key, frame)
            images.append(str(frame))
            samples.append([index, round(delta, 5)])
    return (
        folders,
        meta,
        images,
        background,
        {
            "images": samples,
            "groups": groups,
            "source": source["journal_sha256"],
            "journals": [m["journal_sha256"] for m in meta],
            "checkpoints": [m["native"]["sha256"] for m in meta],
            "framework": meta[0]["framework_revision"],
            "offsets": list(OFFSETS),
        },
    )


def simulate(folder, meta, images, background, binary, donor=None):
    native = meta["native"]
    request = {
        "checkpoint": str(folder / "model.nvm"),
        "offset": native["offset"],
        "donor": str(donor) if donor else None,
        "feedback": native["last_sent"],
        "blocked": native.get("last_blocked_motion"),
        "background": background,
        "images": images,
    }
    result = json.loads(subprocess.check_output([binary], input=journal.compact(request).encode()))
    if result["framework"] != meta["framework_revision"] or len(result["pairs"]) != 2 * SIZE:
        raise ValueError("unmatched engine or panel")
    if journal.fingerprint(folder / "model.nvm") != native["sha256"]:
        raise ValueError("source changed")
    return result


def run(root, output):
    output.mkdir(parents=True, mode=0o700)
    with TemporaryDirectory() as work:
        folders, meta, images, background, report = prepare(root, Path(work))
        report["binary"] = journal.fingerprint(BINARY)
        journal.store(output / "panel.json", report)
        print("input panel ready", flush=True)

        def one(i):
            native = meta[i]["native"]
            result = simulate(
                folders[i],
                meta[i],
                images,
                background,
                BINARY,
                folders[0] / "model.nvm" if i == 2 else None,
            )
            journal.store(output / f"age-{i}.json.gz", result)
            print("simulated", native["offset"], flush=True)

        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(one, range(len(folders))))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
