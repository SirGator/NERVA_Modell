"""Capture repeated physical A/B transitions in fresh offline Debian guests."""

import argparse
import random
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from itertools import product
from multiprocessing import get_context
from pathlib import Path
from time import monotonic, sleep

from baby0.state import fingerprint
from baby0.vm import QEMU, guest, require
from context_desktop_loop import study as desktop
from ndm_desktop.vm import HEIGHT, ISO, WIDTH
from neural_scaling import runner
from sensor_adaptation.capture import place, stable

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
ERASE = (1090, 389)
SCENES = {
    "color": ((190, 194), 92301),
    "shape": ((790, 194), 92302),
    "pattern": ((1090, 194), 92303),
    "light": ((190, 394), 92304),
}
PREFIXES = {
    "acquire": ("", "a", "b", "ab"),
    "transfer": ("baa", "bab", "ababa", "bbaba"),
}
BRANCHES = (*product("ab", repeat=2), ("wait", "wait"))
ACTOR = "reaction-probe"
SCHEMA = "debian-trajectories-1"


@dataclass(frozen=True)
class Image:
    content: bytes
    key: str

    @classmethod
    def save(cls, folder, content):
        return cls(content, desktop.keep_rgb(folder, content))


def key(vm, action):
    effect = vm.act(action, ACTOR)
    expected = {} if action == "wait" else {"key": action}
    require(effect["event"] == expected, f"unexpected action acknowledgment: {action}")
    require(
        effect["xy"] == ERASE and not (effect["blocked"] or effect["clipped"]),
        "actuator moved",
    )
    return effect["event"]


def erase(vm, *, used=True):
    expected = {"click": "erase", "used": used}
    # A reset can require consecutive clicks on the same tile. Separate them
    # so GTK handles ordinary button presses, and hold each USB report long
    # enough for the guest to poll it.
    vm.read()
    vm.device.button("left", True, ACTOR)
    try:
        sleep(0.055)
    finally:
        vm.device.button("left", False, ACTOR)
    require(vm.event() == expected, "erase not acknowledged")
    sleep(0.3)


def trial(vm, folder, before, actions):
    steps = []
    after = before
    for action in actions:
        started = monotonic()
        event = key(vm, action)
        current = Image.save(folder, desktop.next_picture(vm, started))
        require(
            (current.content == after.content) == (action == "wait"),
            "unexpected visual effect",
        )
        steps.append(
            {
                "action": action,
                "event": event,
                "before": after.key,
                "after": current.key,
            }
        )
        after = current
    for action in actions:
        if action != "wait":
            erase(vm)
    restored = Image.save(folder, desktop.next_picture(vm, monotonic()))
    require(
        restored.content == before.content, "room restoration changed the visible start"
    )
    return {"restored": restored.key, "steps": steps}


def groups(seed):
    # One specified order per guest, reproducible independently of execution time.
    rng = random.Random(seed)
    for split, prefixes in PREFIXES.items():
        for prefix in prefixes:
            yield split, prefix, rng.sample(BRANCHES, k=len(BRANCHES))


def collect(folder, scene):
    folder.mkdir(mode=0o700)
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    tile, seed = SCENES[scene]
    results = []
    with guest(folder, None, desktop.ORIGIN) as vm:
        place(vm, tile)
        require(
            vm.act("click", ACTOR)["event"] == {"click": scene, "used": True},
            "wrong scene",
        )
        place(vm, ERASE)
        erase(vm, used=False)
        empty = Image.save(frames, stable(vm))
        for split, prefix, order in groups(seed):
            for action in prefix:
                key(vm, action)
            before = Image.save(frames, desktop.next_picture(vm, monotonic()))
            branches = [trial(vm, frames, before, actions) for actions in order]
            results.append(
                {
                    "split": split,
                    "prefix": prefix,
                    "before": before.key,
                    "branches": branches,
                }
            )
            for _ in prefix:
                erase(vm)
            require(
                desktop.next_picture(vm, monotonic()) == empty.content,
                "next prefix baseline changed",
            )
    result = {"scene": scene, "seed": seed, "empty": empty.key, "groups": results}
    inspect_run(result)
    runner.save(folder / "observations.json", result)
    return result


def inspect_run(run):
    require(
        run["scene"] in SCENES and run["seed"] == SCENES[run["scene"]][1],
        "unknown scene or seed",
    )
    hashed_frames = {run["empty"]}
    for recorded, (split, prefix, order) in zip(
        run["groups"], groups(run["seed"]), strict=True
    ):
        content = recorded["before"]
        require(
            (recorded["split"], recorded["prefix"]) == (split, prefix),
            "unexpected prefix order",
        )
        require((not prefix) == (content == run["empty"]), "missing prefix effect")
        hashed_frames.add(content)
        first = {}
        final = {}
        for branch, actions in zip(recorded["branches"], order, strict=True):
            require(branch["restored"] == content, "unmatched restored state")
            before = content
            for step, action in zip(branch["steps"], actions, strict=True):
                require(
                    step["action"] == action and step["before"] == before,
                    "unmatched action sequence",
                )
                require(
                    step["event"] == ({} if action == "wait" else {"key": action}),
                    "unconfirmed action",
                )
                require(
                    (step["after"] == before) == (action == "wait"),
                    "unmatched visual effect",
                )
                hashed_frames.add(step["after"])
                before = step["after"]
            effect = branch["steps"][0]["after"]
            require(
                first.setdefault(actions[0], effect) == effect,
                "different effects of repeated first action",
            )
            final[actions] = before
        require(
            len(set(first.values())) == 3, "first-step effects are visually ambiguous"
        )
        require(
            len(set(final.values())) == len(BRANCHES),
            "two-step effects are visually ambiguous",
        )
    return hashed_frames


def verify(bundle, root=None):
    require(bundle["schema"] == SCHEMA, "unexpected archive version")
    require(
        tuple(run["scene"] for run in bundle["runs"]) == tuple(SCENES),
        "incomplete scene set",
    )
    for run in bundle["runs"]:
        frames = inspect_run(run)
        for frame in sorted(frames):
            require(
                len(frame) == 64 and set(frame) <= set("0123456789abcdef"),
                "invalid RGB hash",
            )
            if root is not None:
                desktop.read_rgb(root / run["scene"] / "frames", frame)
    return bundle


def capture(root):
    root.mkdir(mode=0o700)
    with ProcessPoolExecutor(max_workers=3, mp_context=get_context("spawn")) as pool:
        futures = {scene: pool.submit(collect, root / scene, scene) for scene in SCENES}
        runs = []
        for scene, future in futures.items():
            runs.append(future.result())
            print(
                f"{scene}: completed all acquisition and transfer trajectories",
                flush=True,
            )
    scripts = (
        HERE / "capture.py",
        LAB / "baby0/guest.py",
        LAB / "baby0/boot.sh",
        LAB / "baby0/vm.py",
    )
    bundle = {
        "schema": SCHEMA,
        "dimensions": [WIDTH, HEIGHT],
        "iso": ISO,
        "qemu": fingerprint(QEMU),
        "sources": {str(path.relative_to(LAB)): fingerprint(path) for path in scripts},
        "runs": runs,
    }
    runner.save(root / "manifest.json", verify(bundle, root))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    check = cli.add_mutually_exclusive_group()
    check.add_argument("--publish", type=Path)
    check.add_argument("--verify", action="store_true")
    args = cli.parse_args()
    root = args.root.resolve()
    if args.publish or args.verify:
        manifest = verify(runner.load(root / "manifest.json"), root)
        if args.publish:
            require(not args.publish.exists(), "public archive already exists")
            runner.save(args.publish, manifest)
        print("32 matched prefixes, 160 trajectories and verified physical effects")
    else:
        capture(root)


if __name__ == "__main__":
    main()
