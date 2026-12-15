"""A separate observer with read-only access to the local status cache."""

import argparse
import gzip
import json
import subprocess
import time
from contextlib import suppress
from pathlib import Path

from PIL import ImageDraw

from ndm_desktop.model import digest
from ndm_desktop.view import INK, SOFT, face, interpret, render

from .state import load
from .vm import FUNCTIONS


def tail(path):
    with path.open("rb") as f:
        size = f.seek(0, 2)
        start = max(0, size - 1024 * 1024)
        f.seek(start)
        if start:
            f.readline()
        return [json.loads(row) for row in f if row.endswith(b"\n")]


def read(path):
    for _ in range(10):
        current = load(path / "progress.json")
        raw = gzip.decompress((path / "latest.rgb.gz").read_bytes())
        if digest(raw) == current["after"]:
            break
        time.sleep(0.1)
    else:
        raise RuntimeError("no coherent progress frame")
    mode = current["mode"]
    rows = tail(path / "journal.jsonl")
    rows = [e for e in rows if e["us"] <= current["us"] and e["kind"] in ("live", "manual")]
    rows = [dict(e, kind="text") if e.get("applied") == "text" else e for e in rows]
    if mode == "stop":
        rows.append({"kind": "stop"})
    else:
        rows.append({"kind": "control", "state": mode})
    data = interpret(rows)
    data.update(image=current["after"], phase="Bild nach Ausgabe")
    page = render(data, raw)
    draw = ImageDraw.Draw(page)
    draw.rectangle((174, 18, 563, 66), fill="#0d1825")
    draw.text((180, 27), "Baby-0   /   Debian", font=face(24, True), fill=INK)
    n = current["seen"].bit_count()
    draw.text((1348, 893), f"{n}/{len(FUNCTIONS)} Felder ausgelöst", font=face(15), fill=SOFT, anchor="ra")
    return page


def watch(folder):
    with subprocess.Popen(
        ["ffplay", "-v", "error", "-autoexit", "-window_title", "Baby-0", "-an", "-f",
         "image2pipe", "-framerate", "2", "-vcodec", "ppm", "-probesize", "32",
         "-analyzeduration", "0", "-protocol_whitelist", "pipe", "-i", "pipe:0"],
        stdin=subprocess.PIPE
    ) as player:
        try:
            last = None
            while player.poll() is None:
                marker = folder / "progress.json"
                if marker.is_file():
                    stamp = marker.stat().st_mtime_ns
                    if stamp != last:
                        frame = read(folder)
                        data = f"P6\n{frame.width} {frame.height}\n255\n".encode() + frame.tobytes()
                        last = stamp
                    player.stdin.write(data)
                    player.stdin.flush()
                time.sleep(0.5)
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


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--snapshot", type=Path)
    a = p.parse_args()
    if a.snapshot:
        with a.snapshot.open("xb") as file:
            read(a.folder).save(file, format="PNG")
    else:
        watch(a.folder)
