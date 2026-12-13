"""Laboratory data producer. The visual recognizer only sees page images."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import random
import textwrap
from PIL import Image, ImageDraw
from .image import face, normal, check, write

PANEL = (0, 4)
EDGE = 36


def render_page(text, index, size=26, width=84):
    font = face(index, size)
    # No hyphenation or truncation. Preserve all tokens, even long compounds.
    lines = textwrap.wrap(normal(text), width=width, break_long_words=False, break_on_hyphens=False)
    check(lines and " ".join(lines) == normal(text), "layout changed text")
    boxes = [font.getbbox(line, anchor="ls") for line in lines]
    w = max(r for _, _, r, _ in boxes) + 2 * EDGE
    dy = round(size * 1.65)
    h = dy * len(lines) + 2 * EDGE
    check(max(r - left for left, _, r, _ in boxes) < 8192 and h < 24000, "unsupported page size")
    page = Image.new("L", (w, h), 255)
    draw = ImageDraw.Draw(page)
    for i, line in enumerate(lines):
        x, y = EDGE, EDGE + size + i * dy
        left, t, r, b = boxes[i]
        check(min(x + left, y + t) >= 0 and x + r < w and y + b < h, "line outside page")
        draw.text((x, y), line, font=font, fill=0, anchor="ls")
    return page, len(lines)


def paint(job):
    index, key, text, out = job
    page, n = render_page(text, index)
    path = out / str(index) / (key + ".png")
    with path.open("xb") as f:
        page.save(f, format="PNG", compress_level=2)
    return dict(
        face=index,
        page=key,
        lines=n,
        width=page.width,
        height=page.height,
        sha=sha256(path.read_bytes()).hexdigest(),
    )


def data(root, part, labels=False):
    from passage_memory import corpus

    if part == "mlqa":
        from context_memory.external import mlqa

        # Stable one-to-one number for each case in the checksum-pinned file.
        rows = [
            corpus.Example(i, row.prompt, row.targets)
            for i, row in enumerate(mlqa(root, labels=labels, extra=True))
        ]
    else:
        rows = corpus.read(root, part, labels=labels)
    if part == "dev":
        blocked = {corpus.article(r.prompt.context) for r in corpus.read(root, "test")}
        rows = [r for r in rows if corpus.article(r.prompt.context) not in blocked]
    texts = sorted({r.prompt.context for r in rows})
    random.Random(10121).shuffle(texts)
    keys = {t: f"{i:04d}" for i, t in enumerate(texts)}
    return rows, keys


def prepare(root, part, out):
    rows, keys = data(root, part)
    questions = [
        dict(page=keys[r.prompt.context], question=r.prompt.question, id=r.identity) for r in rows
    ]
    write(out / "questions.json", questions)
    write(out / "original.json", {k: normal(t) for t, k in keys.items()})
    faces = {"dev": PANEL, "test": (*PANEL, 11), "mlqa": (12,)}[part]
    for index in faces:
        (out / str(index)).mkdir()
    with ProcessPoolExecutor(max_workers=3) as pool:
        records = list(
            pool.map(paint, ((index, key, t, out) for t, key in keys.items() for index in faces))
        )
    write(out / "pages.json", records)
    print(
        part,
        len(keys),
        len(questions),
        len(records),
        sum(item["lines"] for item in records),
        flush=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("part", choices=("dev", "test", "mlqa"))
    p.add_argument("out", type=Path)
    prepare(**vars(p.parse_args()))
