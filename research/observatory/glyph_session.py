"""External terminal preparations and post-run stimuli. Never drives the learner."""
from pathlib import Path
import time

from .rig import now, request


def event(device, kind, *items):
    device.log(dict(t=now(), origin="extern", type=kind, values=list(items)))


def tap(device, *keys, delay=0.16):
    device.tap(list(keys))
    time.sleep(delay)


def prepare(device):
    event(device, "open", "terminal")
    tap(device, "ctrl", "alt", "t", delay=2)
    tap(device, "alt", "f10", delay=.7)
    for _ in range(10):
        tap(device, "ctrl", "shift", "equal")
    time.sleep(.8)
    event(device, "handover")


def collect(device, folder: Path):
    """The learner is quiescent and its VM checkpoint has already been saved."""
    event(device, "calibration")
    tap(device, "ctrl", "u")
    tap(device, "ctrl", "l", delay=.6)
    for condition in ("large", "shift", "normal"):
        if condition == "shift":
            for _ in range(5):
                tap(device, "spc")
        elif condition == "normal":
            tap(device, "ctrl", "u")
            tap(device, "ctrl", "0", delay=.6)
            tap(device, "ctrl", "l", delay=.6)
        for rep, order in enumerate(("ilawds", "swldia")):
            out = folder / ("repeat" if rep else "probes") / condition
            out.mkdir(parents=True)
            for key in order:
                tap(device, key, delay=.2)
                request(device.stream, "screendump", filename=str(out / (key + ".ppm")))
                event(device, "probe", condition, str(rep), key)
                time.sleep(.32)
                tap(device, "backspace", delay=.24)
    time.sleep(.8)
