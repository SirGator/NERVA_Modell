"""Read-only local research display for live journals or a closed RGB archive."""

import argparse
import gzip
import json
import subprocess
import time
from contextlib import suppress
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .archive import check, decode
from .model import digest
from .vm import HEIGHT, WIDTH

INK = "#e7f1f8"
SOFT = "#a0b6c8"
MINT = "#57dcc3"
GOLD = "#ffbc70"
BLUE = "#8bb9ff"
LINE = "#30445a"
CARD = "#172839"
LABELS = {
    "left": "Links",
    "right": "Rechts",
    "up": "Oben",
    "down": "Unten",
    "click": "Klick",
    "a": "Taste a",
    "b": "Taste b",
    "wait": "Warten",
}
MODES = {
    "run": "Automatisch",
    "pause": "Pause",
    "take": "Übernahme",
    "quit": "Beendet",
    "stop": "Beendet",
    "abort": "Abgebrochen",
}


@lru_cache(maxsize=32)
def face(size, bold=False):
    return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size)


def num(value):
    return "–" if value is None else f"{value:,}".replace(",", ".")


def interpret(events):
    mode = "pause"
    ticks, image, intent, applied = [], None, None, None
    source = "Keine"
    phase = "Gast startet"
    step_us = 100000
    for entry in events:
        k = entry["kind"]
        if "rgb" in entry:
            image = entry["rgb"]
            phase = {
                "passive": "Passive Aufnahme",
                "live": "Eingabe vor der Aktion",
                "tail": "Letzte Aufnahme",
                "preview": "Vorschau",
            }.get(k, "Nach Bedienereingabe")
        if k == "start":
            mode = "run" if entry["batch"] else "pause"
            step_us = entry["step_us"]
        elif k in ("stop", "abort"):
            mode = k
        elif k == "control":
            mode = entry["state"]
        elif k == "live":
            ticks.append(entry["result"])
            intent = LABELS[ticks[-1]["action"]]
            source = "Modell"
            applied = LABELS[entry["applied"]] if entry["applied"] else "Unterdrückt"
        elif k == "manual":
            source, applied = "Bediener", LABELS[entry["action"]]
        elif k == "text":
            source, applied = "Bediener", "Textzeile"
    return {
        "mode": MODES[mode],
        "ticks": ticks,
        "image": image,
        "phase": phase,
        "source": source,
        "intent": intent or "–",
        "applied": applied or "–",
        "step_us": step_us,
    }


def render(state, raw):
    page = Image.new("RGB", (1400, 920), "#0d1825")
    draw = ImageDraw.Draw(page)

    def text(x, y, value, size=17, color=INK, bold=False, align="la"):
        draw.text((x, y), value, fill=color, font=face(size, bold), anchor=align)

    def panel(x, y, w, h):
        draw.rounded_rectangle((x, y, x + w, y + h), 14, CARD, LINE)

    def row(y, title, value, color=INK):
        text(938, y, title, 17, SOFT)
        text(1340, y - 2, value, 20, color, True, "ra")

    ticks = state["ticks"]
    last = ticks[-1] if ticks else {}
    step = last.get("step", 0)
    seconds = f"{step * state['step_us'] / 1e6:.1f}".replace(".", ",")
    text(32, 23, "NERVA", 29, MINT, True)
    text(180, 27, "NDM-0   /   Debian", 24, INK, True)
    text(
        1358,
        29,
        f"Schritt {step}     ·     {seconds} s simuliert     ·     {state['mode']}",
        19,
        SOFT,
        False,
        "ra",
    )
    panel(30, 82, 860, 584)
    text(50, 98, "Sensorbild", 20, INK, True)
    text(867, 101, state["phase"], 17, SOFT, False, "ra")
    if raw is not None:
        check(digest(raw) == state["image"], "frame hash mismatch")
        camera = Image.frombytes("RGB", (WIDTH, HEIGHT), raw)
        page.paste(camera.resize((832, 520), Image.Resampling.LANCZOS), (44, 131))

    panel(910, 82, 460, 181)
    text(938, 99, "Letzte Ausgabe", 20, INK, True)
    row(146, "Modellvorschlag", state["intent"], BLUE)
    row(184, "An den Gast", state["applied"], GOLD)
    row(222, "Quelle der Ausgabe", state["source"])
    panel(910, 278, 460, 388)
    text(938, 297, "Letzter Modellschritt", 20, INK, True)
    for i, (name, field, color) in enumerate(
        (
            ("Veränderte Pixel", "pixels", INK),
            ("Aktive Zellen", "active", INK),
            ("Spikes", "spikes", MINT),
            ("Gewichtsänderungen", "changes", GOLD),
            ("Begrenzungen", "limited", INK),
            ("Neue Kontakte", "growth", BLUE),
            ("Kontakte gesamt", "edges", INK),
        )
    ):
        row(345 + i * 44, name, num(last.get(field)), color)

    def chart(x, label, key, color):
        panel(x, 684, 435, 201)
        text(x + 18, 702, label, 18, INK, True)
        series = [tick[key] for tick in ticks[-100:]]
        peak = max(series, default=0)
        text(x + 414, 704, f"Max. {num(peak)}", 15, SOFT, False, "ra")
        for y in (746, 794, 842):
            draw.line((x + 20, y, x + 415, y), LINE, 1)
        if series:
            points = [
                (x + 20 + i * 395 / max(1, len(series) - 1), 842 - n * 95 / max(1, peak))
                for i, n in enumerate(series)
            ]
            draw.line(points, fill=color, width=3)
            px, py = points[-1]
            draw.ellipse((px - 4, py - 4, px + 4, py + 4), fill=color)
            text(x + 18, 853, f"Schritt {step - len(series) + 1}", 14, SOFT)
            text(x + 415, 853, str(step), 14, SOFT, False, "ra")

    chart(30, "Spikes", "spikes", MINT)
    chart(482, "Gewichtsänderungen", "changes", GOLD)
    chart(935, "Neue Kontakte", "growth", BLUE)
    text(
        32,
        893,
        "Nur Beobachtung    ·    Verlauf je Modellschritt    ·    Eigene Skala pro Diagramm",
        15,
        SOFT,
    )
    return page


def read(folder, step=None):
    if (folder / "journal.jsonl.gz").is_file():
        events, images = decode(folder)
        if step is not None:
            stop = next(
                (
                    i + 1
                    for i, e in enumerate(events)
                    if e["kind"] == "live" and e["result"]["step"] == step
                ),
                None,
            )
            check(stop is not None, "unknown model step")
            events = events[:stop]
        state = interpret(events)
        return render(state, images[state["image"]])
    check(step is None, "--step needs a compact archive")
    rows = (folder / "journal.jsonl").read_bytes().splitlines(keepends=True)
    state = interpret(json.loads(row) for row in rows if row.endswith(b"\n"))
    raw = None
    if state["image"]:
        key = state["image"]
        check(len(key) == 64 and key.isalnum(), "hash syntax")
        raw = gzip.decompress((folder / "frames" / f"{key}.rgb.gz").read_bytes())
    return render(state, raw)


def show(folder, step):
    source = folder / "journal.jsonl"
    player = subprocess.Popen(
        [
            "ffplay",
            "-v",
            "error",
            "-autoexit",
            "-window_title",
            "NERVA · NDM-0",
            "-an",
            "-f",
            "image2pipe",
            "-framerate",
            "5",
            "-vcodec",
            "ppm",
            "-probesize",
            "32",
            "-analyzeduration",
            "0",
            "-protocol_whitelist",
            "pipe",
            "-i",
            "pipe:0",
        ],
        stdin=subprocess.PIPE,
    )
    try:
        version = None
        while player.poll() is None:
            stamp = source.stat().st_size if source.is_file() else -1
            if stamp != version:
                frame = read(folder, step)
                buffer = f"P6\n{frame.width} {frame.height}\n255\n".encode() + frame.tobytes()
                version = stamp
            player.stdin.write(buffer)
            player.stdin.flush()
            time.sleep(0.2)
    except (BrokenPipeError, KeyboardInterrupt):
        pass
    finally:
        with suppress(BrokenPipeError):
            player.stdin.close()
        if player.poll() is None:
            player.terminate()
        try:
            player.wait(timeout=3)
        except subprocess.TimeoutExpired:
            player.kill()
            player.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--step", type=int, help="inspect an archived model step")
    parser.add_argument("--snapshot", type=Path, help="new PNG file instead of a window")
    args = parser.parse_args()
    if args.snapshot:
        page = read(args.folder, args.step)
        with args.snapshot.open("xb") as file:
            page.save(file, format="PNG")
    else:
        show(args.folder, args.step)
