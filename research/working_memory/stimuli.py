"""Laboratory stimuli. Only a fixed-path PPM and empty feedback cross into H100."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import random
import string


LETTERS = string.ascii_uppercase
CUES = "+=%"
ALPHABET = LETTERS + CUES + " "
# These labels belong only to the generation of demonstrations and to
# scoring. The circuit has no symbol identifying the requested action.
MEANINGS = ("hold", "reverse", "copy")
LARGE_WORDS = "ZUG ECHO PFAU BLITZ JACKE WELLE SCHIFF QUARZ MIXER VOGEL HAND YOGA".split()
FONTS = {
    "mono": (
        "/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf",
        "738db66c1f30008ddc331e46ba373f0b28c9455f54f0174e4aee670d6999193a",
    ),
    "sans": (
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "b5d64817b6331723b5e59eaaa6db90057cbed58e9733f65687f110638192359f",
    ),
}


def require(cond, why):
    if not cond:
        raise ValueError(why)


def read(path):
    return json.loads(Path(path).read_text())


def write(path, value):
    path = Path(path)
    require(not path.exists(), f"destination exists {path}")
    tmp = path.with_suffix(path.suffix + ".part")
    with tmp.open("x") as f:
        json.dump(value, f, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        f.write("\n")
    tmp.rename(path)


def digest(x):
    return sha256(x).hexdigest()


def tokens(rng, cycles):
    rows = []
    for _ in range(cycles):
        values = list(LETTERS + CUES + " " * 5)
        rng.shuffle(values)
        rows.extend(values)
    return rows


def pairs(rng, n, lengths):
    return ["".join(rng.choices(LETTERS, k=lengths[j % len(lengths)])) for j in range(n)]


def plan(part):
    config = {
        "fit": (9701, 71, 100000),
        "teach": (9702, 72, 100000),
        "tune": (9703, 73, 100000),
        "dev": (9704, 74, 100000),
        "test": (9705, 975, 1000000),
        "font": (9705, 975, 1000000),
        "large": (9711, 977, 100000000),
        "audit": (9712, 79, 100000),
        "lesson": (9801, 81, 100000),
        "old": (9802, 981, 1000000),
        "new": (9802, 981, 1000000),
    }
    seed, core, n = config[part]
    rng = random.Random(seed)
    tasks = []
    if part in ("fit", "tune", "audit", "lesson"):
        images = tokens(rng, dict(fit=36, tune=10, audit=1, lesson=8)[part])
    else:
        if part == "teach":
            words = ["".join(rng.sample(LETTERS, 2)) for _ in range(12)]
        elif part == "dev":
            words = pairs(rng, 18, [2, 3, 4])
        elif part in ("test", "font", "old", "new"):
            words = pairs(rng, 60, list(range(3, 9)))
        else:
            words = LARGE_WORDS
        jobs = [(i, s) for i in range(len(words)) for s in CUES]
        rng.shuffle(jobs)
        images = []
        for i, code in jobs:
            word = words[i]
            wait = 4 if part == "teach" else (8, 12, 16)[i % 3]
            start = len(images)
            images.extend(word + " " * wait + code + " " * 10)
            cue = start + len(word) + wait
            tasks.append(dict(index=i, start=start, word=word, hint=code, cue=cue, end=len(images)))
    frames = [
        [s, rng.choice([-12, 0, 12]), rng.choice([-10, 0, 10])] if s != " " else [s, 0, 0]
        for s in images
    ]
    return dict(
        part=part,
        n=n,
        core=core,
        font="sans" if part in ("font", "lesson", "new") else "mono",
        frames=frames,
        tasks=tasks,
    )


def target(task):
    name = MEANINGS[CUES.index(task["hint"])]
    word = task["word"]
    return dict(hold="", copy=word, reverse=word[::-1])[name]


class Display:
    def __init__(self, name):
        from PIL import ImageFont

        font, pin = FONTS[name]
        require(digest(Path(font).read_bytes()) == pin, "unexpected stimulus font")
        # Leave room for the wide W of the proportional face at both offsets.
        size = 720 if name == "mono" else 690
        self.font = ImageFont.truetype(font, size, layout_engine=ImageFont.Layout.BASIC)
        self.blank = b"P6\n1280 800\n255\n" + bytes(1280 * 800 * 3)

    def render(self, letter, x=0, y=0):
        from PIL import Image, ImageDraw

        require(letter in ALPHABET and len(letter) == 1, "unknown graphic")
        if letter == " ":
            return self.blank
        img = Image.new("L", (800, 800), 0)
        box = self.font.getbbox(letter)
        left = 400 - (box[2] + box[0]) // 2 + x
        top = 400 - (box[3] + box[1]) // 2 + y
        require(
            0 <= left + box[0]
            and left + box[2] <= 800
            and 0 <= top + box[1]
            and top + box[3] <= 800,
            "cropped graphic",
        )
        ImageDraw.Draw(img).text((left, top), letter, font=self.font, fill=255)
        data = img.resize((1280, 800), Image.Resampling.BILINEAR).convert("RGB")
        return b"P6\n1280 800\n255\n" + data.tobytes()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "part",
        choices=(
            "fit",
            "tune",
            "teach",
            "dev",
            "test",
            "font",
            "large",
            "audit",
            "lesson",
            "old",
            "new",
        ),
    )
    p.add_argument("out", type=Path)
    opt = p.parse_args()
    record = plan(opt.part)
    write(opt.out, record)
    print(opt.part, record["n"], len(record["frames"]), len(record["tasks"]), flush=True)
