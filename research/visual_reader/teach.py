"""Generate strips and whole-line targets, with no character boxes or questions."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import random
import string
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from .image import (
    ALPHABET,
    CODES,
    HEIGHT,
    STRIDE,
    TRAIN,
    check,
    code,
    face,
    normal,
    strip,
    sufficient,
    write,
)

WIDTH = 384
LIMIT = 32
SIZES = (20, 22, 24, 26, 28, 30, 32, 36, 40)
SYMBOLS = ALPHABET[63:]
NUM = string.digits * 7 + " .,/-()%"
WORDS = string.ascii_letters * 3 + "äöüÄÖÜß" + string.digits * 2 + " .,;:-?!()"
TEXT = WORDS * 3 + SYMBOLS


def texts(root):
    from passage_memory import corpus

    blocked = {corpus.article(r.prompt.context) for r in corpus.read(root, "test")}
    result = {}
    for part in ("fit", "dev"):
        paragraphs = sorted(
            {
                r.prompt.context
                for r in corpus.read(root, part)
                if corpus.article(r.prompt.context) not in blocked
            }
        )
        titles = {corpus.article(s) for s in paragraphs}
        check(titles and not titles & blocked, "article overlap")
        lines = [normal("".join(c if c in CODES else " " for c in s)) for s in paragraphs]
        print(part, len(titles), len(lines), sum(map(len, lines)), flush=True)
        result[part] = " ".join(lines)
    return result


def line(rng, text):
    k = rng.randint(7, 24)
    p = rng.random()
    if p < 0.58:
        a = rng.randrange(len(text) - k)
        return normal(text[a : a + k])
    if p < 0.67:
        return normal("".join(rng.choices(NUM, k=k)))
    if p < 0.76:
        letters = string.ascii_uppercase + "ÄÖÜ " + string.digits
    elif p < 0.94:
        letters = WORDS
    else:
        letters = TEXT
    return normal("".join(rng.choices(letters, k=k)))


def render(text, font):
    left, top, right, bottom = font.getbbox(text)
    im = Image.new("L", (right - left + 8, bottom - top + 8))
    ImageDraw.Draw(im).text((4 - left, 4 - top), text, font=font, fill=255)
    return im


def generate(job):
    idx, part, source, count, out = job
    rng = random.Random((10101 if part == "fit" else 10102) * 1000 + idx)
    xs = np.zeros((count, WIDTH, HEIGHT), dtype=np.uint8)
    ys = np.zeros((count, LIMIT), dtype=np.uint8)
    lens = np.zeros((count, 2), dtype=np.int32)
    i = 0
    while i < count:
        text = line(rng, source)
        if not text:
            continue
        y = code(text)
        image = render(text, face(rng.choice(TRAIN), rng.choice(SIZES)))
        if rng.random() < 0.18:
            image = image.filter(ImageFilter.GaussianBlur(radius=rng.uniform(0.25, 0.7)))
        x = strip(image, stretch=rng.uniform(0.92, 1.08))
        if len(x) > WIDTH or sufficient(y) > (len(x) + STRIDE - 1) // STRIDE:
            continue
        xs[i, : len(x)] = x
        ys[i, : len(y)] = y
        lens[i] = (len(x), len(y))
        i += 1
    file = out / f"{part}-{idx:02d}.npz"
    with file.open("xb") as f:
        np.savez(f, x=xs, y=ys, lens=lens)
    return part, idx, count, int(lens[:, 1].sum())


def generate_all(root, out, blocks=32):
    data = texts(root)
    jobs = [
        (i, part, data[part], 2048, out)
        for part, size in (("dev", 1), ("fit", blocks))
        for i in range(size)
    ]
    records = []
    with ProcessPoolExecutor(max_workers=4) as pool:
        for record in pool.map(generate, jobs):
            print(*record, flush=True)
            records.append(record)
    write(out / "set.json", dict(alphabet=ALPHABET, records=records))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--blocks", type=int, default=32)
    generate_all(**vars(p.parse_args()))
