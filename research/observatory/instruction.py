"""Offline facilitator. Create one ordinary assignment file using Xfce and Mousepad.

The model is idle throughout. No paste, guest commands, shared files, or
task-specific action helpers are available to the model. The only task
representation in the guest is an ordinary document.
"""
import re
import time
from pathlib import Path

from PIL import Image

from .rig import now, request

DOCUMENT = "/home/user/Desktop/Aufgabe.txt"


def validate(text):
    if (not isinstance(text, str) or len(text) > 240
            or not re.fullmatch(r"[A-Z][A-Za-z0-9]*(?: [A-Za-z0-9]+)*[.]?", text)):
        raise ValueError("use a short single-line sentence in ASCII, without shortcuts or controls")


def keypresses(text):
    for ch in text:
        if ch in " ./":
            yield [{" ": "spc", ".": "dot", "/": "slash"}[ch]]
        elif ch.isascii() and ch.isalnum():
            yield (["shift"] if ch.isupper() else []) + [ch.lower()]
        else:
            raise ValueError("unsupported physical key")


def stationary_clock(device):
    """Optional lab control. Xfce's custom clock displays a fixed dash."""
    def click(x, y, button="left"):
        device.move(round(x*32767/1279), round(y*32767/799), "extern", True)
        time.sleep(.18)
        device.click(button, "extern")
        time.sleep(.45)

    click(1132, 12, "right")
    click(1178, 73)
    time.sleep(.45)
    click(332, 423)
    click(129, 487)
    click(320, 527)
    for key in ["end", "ret"]:
        device.tap([key])
        time.sleep(.16)
    click(215, 569)
    device.tap(["ctrl", "a"])
    time.sleep(.35)
    device.tap(["minus"])
    time.sleep(.8)
    click(212, 489)
    click(379, 619)
    click(309, 673)
    click(640, 400)
    device.pointer = [16384, 16384]
    time.sleep(.6)


def check_start(frame, reference, *, panel_only=False):
    """Reject an unmatched external setup before the first neural query."""
    with Image.open(frame) as actual, Image.open(reference) as expected:
        if panel_only:
            if actual.size != (1280, 800) or expected.size != actual.size:
                raise ValueError("unexpected desktop size")
            return check_pixels(actual.crop((874, 0, 1165, 26)), expected.crop((874, 0, 1165, 26)))
        check_pixels(actual, expected)


def check_pixels(actual, expected):
    if (actual.size != expected.size or
            actual.convert("RGB").tobytes() != expected.convert("RGB").tobytes()):
        raise ValueError("unmatched starting desktop, no handover")


def display_actions(points, stage):
    """External GUI setup on the original 1280×800 desktop with blinking enabled."""
    if type(points) is not int or points not in (10, 28):
        raise ValueError("use the two measured point sizes")

    def move(x, y):
        yield "abs", [round(x*32767/1279), round(y*32767/799)], .3

    def click(x, y):
        yield from move(x, y)
        yield "button", ["left", True], 0
        yield "button", ["left", False], .55

    def tap(*codes):
        yield "keys", list(codes), .065
        yield "keys", [], .24

    if stage == "caret":
        yield from click(35, 12)  # Applications / Settings / Keyboard
        yield from move(144, 181)
        yield from move(201, 181)
        yield from click(217, 497)
        yield from click(482, 456)  # clear Show blinking
        yield from click(794, 678)
        yield from move(1190, 685)
    elif stage == "font":
        yield from tap("alt", "f10")  # maximize Mousepad
        yield from click(157, 65)  # View / Select Font
        yield from click(212, 94)
        yield from click(730, 628)
        yield from tap("ctrl", "a")
        for digit in str(points):
            yield from tap(digit)
        yield from click(808, 669)
        yield from move(1210, 680)
    else:
        raise ValueError("unknown display setup")


def display(device, points, stage):
    for kind, values, delay in display_actions(points, stage):
        if kind == "abs":
            device.move(*values, "extern", True)
            device.pointer = values
        elif kind == "keys":
            device.set_keys(values, "extern")
        else:
            device.button(*values, "extern")
        time.sleep(delay)


def present(device, text, frame, *, handover=True, preopened=False, evidence=None, fixed_clock=False,
            match_start=None, match_panel=None, steady_type=None):
    """External setup only. Video and stage images allow later inspection."""
    validate(text)
    if steady_type is not None and not (preopened and fixed_clock and evidence and handover):
        raise ValueError("controlled typography needs an open task and a recorded fixed clock")
    device.configure_pointer()
    if device.pointer is None:
        raise ValueError("the file setup requires an absolute mouse")

    def mark(kind, *values):
        device.log(dict(t=now(), origin="extern", type=kind, values=list(values)))

    def camera(stage):
        request(device.stream, "screendump", filename=str(frame))
        with Image.open(frame) as desktop:
            if desktop.size != (1280, 800):
                raise ValueError("expected the isolated 1280x800 Xfce live desktop")
            if evidence:
                desktop.save(Path(evidence) / (stage+".png"))

    def write(value):
        for codes in keypresses(value):
            device.tap(codes)
            time.sleep(.045)

    def center():
        device.move(16384, 16384, "extern", True)
        device.pointer = [16384, 16384]
        time.sleep(.3)
        device.click("left", "extern")
        time.sleep(.5)

    camera("initial")
    mark("document", "open" if preopened else "closed")
    if fixed_clock:
        stationary_clock(device)
        camera("clock")
        if match_panel is not None:
            check_start(frame, match_panel, panel_only=True)
    if steady_type is not None:
        mark("caret")
        display(device, steady_type, "caret")
        mark("editor")
    device.launch("mousepad")
    time.sleep(.6)
    if steady_type is not None:
        mark("font", steady_type)
        display(device, steady_type, "font")
    mark("compose")
    write(text)
    time.sleep(.5)
    camera("composed")
    mark("save")
    device.tap(["ctrl", "s"])
    time.sleep(1.0)
    device.tap(["ctrl", "a"])
    write(DOCUMENT)
    time.sleep(.55)
    camera("destination")
    device.tap(["ret"])
    time.sleep(1.6)
    camera("saved")
    if not preopened:
        device.tap(["alt", "f4"])
        time.sleep(.85)
        center()
    device.release()
    time.sleep(.65)
    camera("start")
    if steady_type is not None:
        # A local setup check before the first query. The full prefix is
        # audited again offline even if these samples happen to coincide.
        for i in range(4):
            time.sleep(.36)
            camera(f"steady{i}")
            check_start(frame, Path(evidence)/"start.png")
    if match_start is not None:
        check_start(frame, match_start)
    if handover:
        mark("handover")
