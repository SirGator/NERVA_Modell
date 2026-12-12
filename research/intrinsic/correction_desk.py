"""H174. Set up four new documents using the physical keyboard on the lab desktop."""
import argparse
from pathlib import Path
import time

from observatory import classroom, file_choice as bench, instruction, journal
from observatory.rig import now, snapshot
from .audit import require
from . import clause_desk as old
from . import variety_desk as prior

BLANK = old.BLANK
TASKS = prior.TASKS + tuple(s.replace("Please", "Simply") for s in old.TASKS[34:38])
INDICES = tuple(range(34,46))


def taps(i):
    require(i in INDICES, "assignment")
    if i < 38:
        return
    for sentence in TASKS[i].split(". "):
        instruction.validate(sentence)
    yield ["alt", "tab"], .35
    for keys in instruction.keypresses(TASKS[i]):
        yield keys, .012
    yield ["ctrl", "s"], .35
    # Allow temporary decorations to disappear before any perception.
    yield ["alt", "tab"], 2.55


def arrange(device, i, trial):
    device.log(dict(t=now(), origin="extern", type="restore", values=[trial, 0, i]))
    snapshot(device.stream, name=old.name(i) if i < 38 else BLANK)
    time.sleep(.6)
    for keys, pause in taps(i):
        device.tap(keys, "extern", .060)
        time.sleep(pause)


def check(state, folder):
    entries = []
    with bench.record(state, folder, BLANK) as (device, camera, take, tmp):
        devices = classroom.check_device(device.stream, state, training=False)
        for j, i in enumerate(INDICES):
            arrange(device, i, j)
            end = take(tmp/"view.ppm")
            image = journal.save_frame(folder, tmp/"view.ppm")
            entries.append(dict(index=i, task=TASKS[i], end=end, image=image))
            print(i, image, flush=True)
            time.sleep(.5)
    journal.store(folder/"meta.json", dict(protocol="H174", role="setup", clock=camera.start,
        iso=(state/"iso.sha256").read_text().split()[0], entries=entries, devices=devices,
        source=journal.fingerprint(Path(__file__)), completed=time.time(),
        hashes={f:journal.fingerprint(folder/f) for f in ("actions.jsonl","clock.jsonl","guest.mp4")}))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("guest",type=Path)
    cli.add_argument("folder",type=Path)
    args = cli.parse_args()
    check(args.guest.resolve(), args.folder.resolve())
