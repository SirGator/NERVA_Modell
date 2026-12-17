"""Capture matched physical actions in independent netless Debian guests."""

import argparse
import time
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from multiprocessing import get_context
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import QEMU, guest, require
from context_desktop_loop import study as desktop
from ndm_desktop.vm import HEIGHT, ISO, WIDTH
from neural_scaling import runner
from sensor_adaptation.capture import place, stable

HERE = Path(__file__).resolve().parent
TILES = {"color": (190, 194), "shape": (790, 194), "pattern": (1090, 194)}
POINTERS = {"central": desktop.ORIGIN, "offset": (920, 520)}
ACTIONS = ("wait", "a", "b")


def design():
    return list(product(TILES, POINTERS, ACTIONS))


def name(tile, pointer, action):
    return f"{tile}-{pointer}-{action}"


def scene(folder, tile, pointer, action):
    images = folder / "frames"
    images.mkdir(mode=0o700, parents=True)
    with guest(folder, None, desktop.ORIGIN) as vm:
        place(vm, TILES[tile])
        require(
            vm.act("click", "paired-setup")["event"] == {"click": tile, "used": True},
            "the selected desktop tile was not activated",
        )
        place(vm, POINTERS[pointer])
        before = stable(vm)
        start = time.monotonic()
        event = vm.act(action, "paired-action")["event"]
        require(
            event == ({} if action == "wait" else {"key": action}), "undelivered action"
        )
        after = desktop.next_picture(vm, start)
        require(stable(vm) == after, "the post-action image did not remain stable")
    measured = {
        "tile": tile,
        "pointer": pointer,
        "action": action,
        "event": event,
        "before": desktop.keep_rgb(images, before),
        "after": desktop.keep_rgb(images, after),
    }
    runner.save(folder / "scene.json", measured)
    return measured


def pixel_distance(left, right):
    require(len(left) == len(right) == WIDTH * HEIGHT * 3, "expected RGB8 captures")
    return sum(
        a != b or c != d or e != f
        for a, b, c, d, e, f in zip(
            left[0::3],
            right[0::3],
            left[1::3],
            right[1::3],
            left[2::3],
            right[2::3],
            strict=True,
        )
    )


def pairs(private, records):
    require(
        [(r["tile"], r["pointer"], r["action"]) for r in records] == design(),
        "incomplete design",
    )
    grouped = {(r["tile"], r["pointer"], r["action"]): r for r in records}
    results = []
    for tile, pointer in product(TILES, POINTERS):
        snapshots = {}
        for action in ACTIONS:
            record = grouped[tile, pointer, action]
            require(
                record["event"] == ({} if action == "wait" else {"key": action}),
                "HID event",
            )
            folder = private / name(tile, pointer, action) / "frames"
            snapshots[action] = [
                desktop.read_rgb(folder, record[key]) for key in ("before", "after")
            ]
        before, waiting = snapshots["wait"]
        require(
            all(previous == before for previous, _ in snapshots.values()),
            "initial RGB mismatch",
        )
        require(waiting == before, "wait changed the desktop")
        a = snapshots["a"][1]
        b = snapshots["b"][1]
        require(
            a != before and b != before and a != b,
            "physical outcomes are not distinguishable",
        )
        results.append(
            {
                "tile": tile,
                "pointer": pointer,
                "pixels_a_wait": pixel_distance(a, waiting),
                "pixels_b_wait": pixel_distance(b, waiting),
                "pixels_a_b": pixel_distance(a, b),
            }
        )
    return results


def collect(root):
    root.mkdir(mode=0o700)
    with ProcessPoolExecutor(max_workers=3, mp_context=get_context("spawn")) as pool:
        jobs = [pool.submit(scene, root / name(*case), *case) for case in design()]
        records = []
        for job in jobs:
            record = job.result()
            records.append(record)
            print(
                record["tile"],
                record["pointer"],
                record["action"],
                "captured",
                flush=True,
            )
    provenance = {
        "dimensions": [WIDTH, HEIGHT],
        "iso": ISO,
        "qemu": fingerprint(QEMU),
        "guest": fingerprint(HERE.parents[1] / "baby0/guest.py"),
        "plan": fingerprint(HERE / "PLAN.md"),
    }
    runner.save(
        root / "manifest.json",
        {"environment": provenance, "records": records, "pairs": pairs(root, records)},
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--publish", type=Path)
    args = cli.parse_args()
    root = args.root.resolve()
    if args.publish:
        result = runner.load(root / "manifest.json")
        require(result["pairs"] == pairs(root, result["records"]), "capture integrity")
        require(not args.publish.exists(), "public summary already exists")
        runner.save(args.publish, result)
    else:
        collect(root)


if __name__ == "__main__":
    main()
