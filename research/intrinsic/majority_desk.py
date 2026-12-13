"""H183. Laboratory-only keyboard setup of eight new visible instructions."""
import argparse
from pathlib import Path
import time

from observatory import classroom, file_choice as bench, instruction, journal
from observatory.rig import now, snapshot
from .audit import require
from .panel_desk import BLANK, TOP, TASKS as OLD

WORDS = ("Just", "Next")
TASKS = OLD + tuple(s.replace("Please", w) for w in WORDS for s in OLD[34:38])
INDICES = tuple(range(62, 70))


def layout(i):
    require(i in INDICES, "unknown wording")
    return "A"


def plan(i, fresh):
    layout(i)
    for sentence in TASKS[i].split(". "):
        instruction.validate(sentence)
    if not fresh:
        yield ["ctrl", "u"], .12
    yield ["alt", "tab"], .4
    yield ["ctrl", "a"], .1
    for keys in instruction.keypresses(TASKS[i]):
        yield keys, .012
    yield ["ctrl", "s"], .3
    yield ["alt", "tab"], 1.


def arrange(device, i, trial, fresh):
    device.log(dict(t=now(), origin="extern", type="restore", values=[trial, 0, i]))
    if fresh:
        snapshot(device.stream, name=BLANK)
        time.sleep(1)
    for keys, pause in plan(i, fresh):
        device.tap(keys, seconds=.06)
        time.sleep(pause)


def check(state, folder):
    entries = []
    with bench.record(state, folder, BLANK) as (device, camera, take, tmp):
        devices = classroom.check_device(device.stream, state, training=False)
        for j, i in enumerate(INDICES):
            fresh = j % 4 == 0
            arrange(device, i, j, fresh)
            end = take(tmp/"view.ppm")
            image = journal.save_frame(folder, tmp/"view.ppm")
            entries.append(dict(index=i, task=TASKS[i], scene=layout(i), fresh=fresh, end=end, image=image))
            print(j, i, TASKS[i], image, flush=True)
            time.sleep(.65)
    journal.store(folder/"meta.json", dict(protocol="H183", role="setup", clock=camera.start,
            iso=(state/"iso.sha256").read_text().split()[0], entries=entries, devices=devices,
            source=journal.fingerprint(Path(__file__)), completed=time.time(),
            plan=journal.fingerprint(Path(__file__).with_name("H183.md")),
            hashes={p:journal.fingerprint(folder/p) for p in ("actions.jsonl","clock.jsonl","guest.mp4")}))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("guest", type=Path)
    cli.add_argument("folder", type=Path)
    args = cli.parse_args()
    check(args.guest.resolve(), args.folder.resolve())
