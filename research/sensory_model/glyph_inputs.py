"""Create new grayscale RGB changes from local fonts for offline sensory experiments."""

from argparse import ArgumentParser
from functools import cache
from hashlib import sha256
from pathlib import Path

from sensory_organization.trials import NOVEL, TRAIN, digest, read, write

VIEWS = TRAIN + NOVEL
FACES = (
    ("TTF/DejaVuSansMono.ttf", 17),
    ("TTF/DejaVuSansMono.ttf", 19),
    ("liberation/LiberationMono-Regular.ttf", 17),
    ("TTF/DejaVuSansMono.ttf", 23),
    ("TTF/Hack-Regular.ttf", 19),
    ("TTF/DejaVuSansMono-Bold.ttf", 19),
)
ALPHABETS = ("adklotv", "benpqsz")
QUESTIONS = "uf"
ALL = "".join(ALPHABETS) + QUESTIONS
SOURCE = Path(__file__).parent / "results" / "glyph-inputs.json.gz"
CHECKSUM = "ac01a7746af9485fb2b2cfa27e3e48846618c9644bd0cab997508ba9d10bd0db"


def rasterize(directory):
    import PIL
    from PIL import ImageFont, features

    data = {}
    meta = {}
    for view, (name, size) in zip(VIEWS, FACES, strict=True):
        file = directory / name
        font = ImageFont.truetype(str(file), size, layout_engine=ImageFont.Layout.BASIC)
        meta[view] = {"font": name, "size": size, "sha256": sha256(file.read_bytes()).hexdigest()}
        fields = {}
        for letter in ALL:
            mask = font.getmask(letter, mode="L")
            width, height = mask.size
            if max(width, height) > 32:
                raise ValueError("unexpected font extent")
            points = []
            for j, intensity in enumerate(mask):
                if intensity:
                    y, x = divmod(j, width)
                    points.append([(264 + y) * 1280 + 381 + x, [intensity] * 3])
            fields[letter] = points
        data[view] = fields
    return {
        "width": 1280,
        "height": 800,
        "views": meta,
        "rasterizer": {"Pillow": PIL.__version__, "FreeType": features.version("freetype2")},
        "changes": data,
    }


@cache
def inputs():
    source = read(SOURCE)
    if digest(source) != CHECKSUM:
        raise ValueError("changed synthetic stimulus archive")
    if (source["width"], source["height"]) != (1280, 800):
        raise ValueError("changed image size")
    return source["changes"]


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--fonts", type=Path, default=Path("/usr/share/fonts"))
    args = p.parse_args()
    record = rasterize(args.fonts)
    write(args.archive, record)
    print(digest(record), record["rasterizer"])
