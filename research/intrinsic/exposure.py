"""Fixed full-frame attenuation for H102. No cropping, adaptation, labels or feedback."""
from pathlib import Path
from PIL import Image


def filter_frame(source: Path, dest: Path):
    if source.resolve() == dest.resolve():
        raise ValueError("retain unmodified evidence")
    with Image.open(source) as image:
        if image.mode != "RGB" or image.size != (1280, 800):
            raise ValueError("expected full guest RGB frame")
        image.point([i//5 for i in range(256)]*3).save(dest, format="PPM")
