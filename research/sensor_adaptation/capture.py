"""Acquire test images in fresh isolated Debian instances."""

import argparse
import random
import time
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import HEIGHT, QEMU, WIDTH, guest
from ndm_desktop.model import digest
from ndm_desktop.vm import ISO
from neural_scaling import runner

HERE = Path(__file__).resolve().parent
TILES = ("color", "count", "shape", "pattern", "light")
CURSORS = ((98, 124), (1080, 670), (665, 748))
STARTS = (88081, 88082, 88083, 88084)


def place(vm, xy):
    x, y = xy
    vm.device.move(
        round(x * 32767 / (WIDTH - 1)),
        round(y * 32767 / (HEIGHT - 1)),
        "sensor-adaptation",
        absolute=True,
    )
    vm.xy = xy
    time.sleep(0.20)


def stable(vm):
    previous = None
    streak = 0
    for _ in range(35):
        frame = vm.read()
        streak = streak + 1 if frame == previous else 1
        if streak == 3:
            return frame
        previous = frame
        time.sleep(0.05)
    raise RuntimeError("no repeatable GTK frame")


def acquire(root, seed):
    root.mkdir(exist_ok=False, parents=True, mode=0o700)
    draw = random.Random(seed)
    order = draw.sample(range(len(TILES)), k=len(TILES))
    positions = draw.sample(CURSORS, k=2)
    scenes = []
    with guest(root, None, (640, 400)) as vm:
        for index, tile in enumerate([None, *order]):
            event = None
            if tile is not None:
                place(vm, (190 + 300 * (tile % 4), 194 + 200 * (tile // 4)))
                event = vm.act("click", "sensor-adaptation")["event"]
                if event != {"click": TILES[tile], "used": True}:
                    raise RuntimeError("GTK tile was not activated")
            scene = {"state": index, "event": event, "images": {}}
            for role, xy in zip(("reference", "probe"), positions, strict=True):
                place(vm, xy)
                image = stable(vm)
                (root / f"{index}-{role}.rgb").write_bytes(image)
                scene["images"][role] = {"xy": xy, "sha256": digest(image)}
            scenes.append(scene)
    runner.save(
        root / "capture.json",
        {
            "seed": seed,
            "dimensions": [WIDTH, HEIGHT],
            "iso": ISO,
            "qemu": fingerprint(QEMU),
            "guest": fingerprint(HERE.parent / "baby0/guest.py"),
            "scenes": scenes,
        },
    )
    print(seed, "verified", len(scenes) * 2, "fresh Debian images")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("seed", type=int, choices=STARTS)
    args = parser.parse_args()
    acquire(args.root / str(args.seed), args.seed)
