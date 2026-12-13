"""Only intensities enter the visual path. Coordinates refer to the unmodified page."""

from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import string
import json
import numpy as np
from PIL import Image, ImageFont

HEIGHT = 24
PAD = 8
STRIDE = 3
ALPHABET = (
    " "
    + string.ascii_lowercase
    + string.ascii_uppercase
    + string.digits
    + string.punctuation
    + "äöüÄÖÜßéèàóáíçâôêëïñÉ–—„“”‚‘’»«…°€²³§×±·†"
)
require_unique = len(set(ALPHABET)) == len(ALPHABET)
if not require_unique:
    raise RuntimeError("duplicate character")
CODES = {c: i + 1 for i, c in enumerate(ALPHABET)}
FACES = Path(__file__).with_name("fonts.sha256").read_text().splitlines()
TRAIN = (0, 1, 2, 3, 5, 6, 7, 8, 9, 10)


def check(test, why):
    if not test:
        raise ValueError(why)


def read(path):
    return json.loads(Path(path).read_text())


def write(path, record):
    path = Path(path)
    check(not path.exists(), f"file exists {path}")
    tmp = path.with_suffix(path.suffix + ".part")
    with tmp.open("x", encoding="utf-8") as f:
        json.dump(record, f, allow_nan=False, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    tmp.rename(path)


def normal(text):
    return " ".join(text.split())


@lru_cache(maxsize=32)
def face_path(index):
    pin, name = FACES[index].split("  ")
    path = Path("/usr/share/fonts") / name
    check(sha256(path.read_bytes()).hexdigest() == pin, "unknown font " + name)
    return path


@lru_cache(maxsize=256)
def face(index, size):
    return ImageFont.truetype(str(face_path(index)), size, layout_engine=ImageFont.Layout.RAQM)


def strip(ink, stretch=1.0, scale=HEIGHT):
    # The same operation is used for teaching and for page crops.
    box = ink.point([0] * 32 + [255] * 224).getbbox()
    check(box is not None, "empty text line")
    area = ink.crop(box)
    w = max(1, round(scale * stretch * area.width / area.height))
    check(w <= 65536, "line too wide")
    data = area.resize((w, HEIGHT), Image.Resampling.BILINEAR)
    return np.pad(np.asarray(data).T, ((PAD, PAD), (0, 0)))


def code(text):
    return np.asarray([CODES[c] for c in text], dtype=np.uint8)


def decode(indices):
    return "".join(ALPHABET[i - 1] for i in indices if i)


def sufficient(indices):
    return len(indices) + sum(a == b for a, b in zip(indices, indices[1:]))
