"""Display a short assignment through Xfce's own visible panel settings.

Only the external facilitator uses this module. The model never gets the
instruction string, setup device, or panel coordinates.
"""
import re
import time

from .rig import now, request


def validate(text):
    if not re.fullmatch(r"[A-Z0-9]+(?: [A-Z0-9]+)*", text) or len(text) > 32:
        raise ValueError("use at most 32 uppercase ASCII letters, digits and spaces")


def present(device, text, frame, *, handover=True):
    validate(text)
    request(device.stream, "screendump", filename=str(frame))
    from PIL import Image
    with Image.open(frame) as desktop:
        if desktop.size != (1280, 800):
            raise ValueError("the panel setup expects the 1280x800 Xfce live desktop")
    device.configure_pointer()
    if device.pointer is None:
        raise ValueError("the panel setup requires an absolute mouse")
    device.log(dict(t=now(), origin="extern", type="task", values=[text]))

    def click(x, y, button="left"):
        device.move(round(x*32767/1279), round(y*32767/799), "extern", True)
        time.sleep(0.18)
        device.click(button, "extern")
        time.sleep(0.45)

    def tap(*codes):
        device.tap(codes)
        time.sleep(0.16)

    # No app launcher. Use the existing clock's plain custom date field.
    click(1132, 12, "right")
    click(1178, 73)
    time.sleep(0.45)
    click(332, 423)
    click(129, 487)
    click(320, 527)
    tap("end")
    tap("ret")
    click(215, 569)
    tap("ctrl", "a")
    for ch in text:
        codes = ["shift", ch.lower()] if ch.isalpha() else ["spc" if ch == " " else ch]
        device.tap(codes)
        time.sleep(0.035)
    click(212, 489)
    time.sleep(0.35)
    click(105, 303)
    click(305, 581)
    tap("ctrl", "a")
    tap("1")
    tap("5")
    click(379, 619)
    click(309, 673)
    click(640, 400)
    device.pointer = [16384, 16384]
    device.release()
    time.sleep(1.0)
    if handover:
        device.log(dict(t=now(), origin="extern", type="handover", values=[]))
