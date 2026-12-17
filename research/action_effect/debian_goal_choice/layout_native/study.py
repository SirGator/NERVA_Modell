"""One independent A/B keyboard-layout switch in a fresh offline Debian instance."""

import argparse
from hashlib import sha256
from pathlib import Path
from time import monotonic

from baby0.state import fingerprint
from baby0.vm import QEMU, require
from context_desktop_loop import study as desktop
from ndm_desktop.vm import ISO
from neural_scaling import runner

from .. import physical
from ..physical import capture
from . import lab

HERE = lab.HERE
SCENE = "pattern"
SERIES = ("a", "b", "wait", "b", "a")
PHASES = (False, True, False)
ARCHIVE = HERE / "results.json"


def sources():
    files = (lab.BASE / "boot.sh", lab.BASE / "vm.py", lab.BASE / "guest.py",
             HERE / "lab.py", HERE / "guest_layout.py", HERE / "PLAN.md")
    return {str(p.relative_to(lab.LAB)): fingerprint(p) for p in files} | {
        "guest_generated": sha256(lab.guest_source().encode()).hexdigest(),
    }


def acquire(folder):
    folder.mkdir(mode=0o700)
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    output = {"iso": ISO, "qemu": fingerprint(QEMU), "sources": sources(),
              "scene": SCENE, "phases": []}
    with lab.guest(folder, None, desktop.ORIGIN) as vm:
        capture.place(vm, capture.SCENES[SCENE][0])
        require(vm.act("click", "layout-setup")["event"] == {"click": SCENE, "used": True},
                "wrong guest scene")
        capture.place(vm, capture.ERASE)
        capture.erase(vm, used=False)
        common = capture.Image.save(frames, capture.stable(vm))
        output["start"] = common.key
        for swapped in PHASES:
            layout = lab.set_layout(vm, swapped)
            print("layout", layout, flush=True)
            phase = {"swapped": swapped, "layout": layout, "rows": []}
            for action in SERIES:
                before = capture.Image.save(frames, capture.stable(vm))
                require(before.content == common.content, "start screen changed")
                log = []
                vm.device.log = log.append
                start = monotonic()
                event = lab.key(vm, action)
                sent = [p["values"] for p in log if p["type"] == "keys"]
                after = capture.Image.save(frames, desktop.next_picture(vm, start))
                if action != "wait":
                    capture.erase(vm)
                restored = capture.Image.save(frames, desktop.next_picture(vm, monotonic()))
                require(restored.content == before.content, "erase did not restore scene")
                phase["rows"].append({
                    "action": action, "reports": sent, "event": event, "before": before.key,
                    "after": after.key, "restored": restored.key,
                    "pixels": pixels(before.content, after.content),
                })
            output["phases"].append(phase)
            runner.save(folder / "manifest.json", output)
    return output


def pixels(a, b):
    return sum(a[i:i + 3] != b[i:i + 3] for i in range(0, len(a), 3))


def check(data, private=None):
    ref = physical.load_views()[1][SCENE]
    require(data["sources"] == sources() and data["iso"] == ISO and data["scene"] == SCENE,
            "unexpected setup or reference")
    require(ref["before"] == data["start"] == ref["targets"]["wait"], "wrong start image")
    expected = data["phases"][0]["layout"]["original"]
    counts = {"a": 0, "b": 0, "wait": 0}
    sizes = {}
    for phase, swapped in zip(data["phases"], PHASES, strict=True):
        receipt = phase["layout"]
        mapping = {"a": "b", "b": "a", "wait": "wait"} if swapped else {a: a for a in SERIES}
        require(phase["swapped"] == swapped and receipt["original"] == expected
                and receipt["layout"] == [mapping["a"], mapping["b"]]
                and receipt["matching_rows"] and (receipt["digest"] != expected) == swapped,
                "guest keymap did not match expected layout")
        for r, action in zip(phase["rows"], SERIES, strict=True):
            anticipated = mapping[action]
            require(r["action"] == action and r["before"] == r["restored"] == data["start"],
                    "action or start screen mismatch")
            require(r["reports"] == ([] if action == "wait" else [[action], []]), "different HID")
            event = {} if action == "wait" else {
                "hid": action, "hardware": lab.QCODE[action], "key": anticipated,
            }
            require(r["event"] == event, "wrong delivered symbol")
            require(r["after"] == ref["targets"][anticipated] and
                    0 <= r["pixels"] <= 1280 * 800 and
                    sizes.setdefault(r["after"], r["pixels"]) == r["pixels"] and
                    (r["pixels"] > 0) == (action != "wait"), "unexpected visible effect")
            if private is not None:
                rgb = [desktop.read_rgb(private / "frames", r[key]) for key in ("before", "after")]
                require(pixels(*rgb) == r["pixels"], "wrong changed pixel count")
            counts[action] += 1
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["capture", "verify", "repeat"])
    parser.add_argument("--private", type=Path)
    opt = parser.parse_args()
    if opt.command == "capture":
        require(opt.private is not None and not ARCHIVE.exists(), "fresh private output required")
        data = acquire(opt.private)
        check(data)
        runner.save(ARCHIVE, data)
    data = runner.load(ARCHIVE)
    if opt.command == "repeat":
        require(opt.private is not None, "fresh private output required")
        check(data)
        require(acquire(opt.private) == data, "new guest differs from reference")
    if opt.private is not None:
        require(data == runner.load(opt.private / "manifest.json"), "different private journal")
    print(check(data, opt.private))


if __name__ == "__main__":
    main()
