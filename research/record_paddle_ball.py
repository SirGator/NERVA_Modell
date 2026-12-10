#!/usr/bin/env python3
"""Export a local video from the pixel states and actions in paddle-ball records."""

import argparse
import hashlib
from html import escape
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

SIZE = 16
WIDTH = 944
HEIGHT = 600
PIXEL = 19
FIELD = SIZE * PIXEL
ACTIONS = {None: "Ruhe", 1: "A · links", 3: "D · rechts"}
LABELS = {
    "active": "NERVA · Plastizität aktiv",
    "frozen": "NERVA · Plastizität eingefroren",
    "all": "NERVA · Homöostase überall",
    "core": "NERVA · Homöostase im Kern",
    "sensor": "NERVA · Homöostase an den Sensoren",
    "core_sensor": "NERVA · Homöostase an Kern und Sensoren",
    "unregulated": "NERVA · Homöostase aus",
    "still": "Kontrolle · Stillhalten",
    "random": "Kontrolle · Zufallsaktionen",
}


def load_record(path, phase):
    source = path.read_bytes()
    record = json.loads(source)["record"]
    job = record["job"]
    rallies = record["details"][phase]
    config = job["effective_config"]
    protocol = config["protocol"]
    if not protocol.startswith("NERVA-Paddle-Ball/") and not protocol.startswith("NERVA-Paddle-Ball-"):
        raise ValueError(f"{path.name} enthält einen anderen Benchmark")
    if config["frame_size"] != SIZE or not rallies:
        raise ValueError(f"{path.name} enthält keine passende Bildfolge")
    return job, rallies, hashlib.sha256(source).hexdigest()


def lit_pixels(state):
    paddle = state["paddle"]
    pixels = {(x, 14) for x in range(paddle - 2, paddle + 3)}
    if ball := state["ball"]:
        x = ball["x"] // 64
        y = ball["y"] // 64
        pixels.update((x + dx, y + dy) for dx, dy in ((0, 0), (0, 1), (0, -1), (-1, 0), (1, 0)))
    if any(not (0 <= x < SIZE and 0 <= y < SIZE) for x, y in pixels):
        raise ValueError("Bildkoordinate liegt außerhalb des Sensorfelds")
    return pixels


def fingerprint(state):
    pixels = lit_pixels(state)
    value = 0xcbf29ce484222325
    for y in range(SIZE):
        for x in range(SIZE):
            channel = 255 if (x, y) in pixels else 0
            for _ in range(3):
                value = ((value ^ channel) * 0x100000001b3) & 0xffffffffffffffff
    return f"{value:016x}"


def validate_rally(rally, frame_count):
    ticks = rally["ticks"]
    if len(ticks) != frame_count:
        raise ValueError("Die Aufnahme enthält eine unvollständige Angabe")
    digest = fingerprint(rally["serve"])
    for index, tick in enumerate(ticks, 1):
        next_digest = fingerprint(tick["after"])
        if tick["pixels"] != digest or tick["next_pixels"] != next_digest:
            raise ValueError(f"Bildfingerabdruck stimmt in Bild {index} nicht überein")
        if tick["action"] not in ACTIONS:
            raise ValueError(f"Unbekannter Motorbefehl in Bild {index}")
        digest = next_digest


def text(x, y, value, size=17, color="#e5edf6", *, heavy=False, mono=False):
    family = "DejaVu Sans Mono" if mono else "DejaVu Sans"
    weight = "700" if heavy else "400"
    return (f'<text x="{x}" y="{y}" fill="{color}" font-family="{family}" '
            f'font-size="{size}" font-weight="{weight}">{escape(str(value))}</text>')


def rect(x, y, w, h, color, radius=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{color}"/>'


def field(state, left, top):
    drawn = [rect(left - 2, top - 2, FIELD + 4, FIELD + 4, "#3c4d61"),
             rect(left, top, FIELD, FIELD, "#000000")]
    for px, py in sorted(lit_pixels(state)):
        drawn.append(rect(left + px * PIXEL, top + py * PIXEL, PIXEL, PIXEL, "#ffffff"))
    return "".join(drawn)


def panel(x, job, rally, index, totals, accent):
    drawn = [rect(x, 101, 430, 463, "#171f2b", 13)]
    label = LABELS.get(job["intervention"], job["intervention"])
    drawn.append(text(x + 24, 132, label, 19, accent, heavy=True))
    left = x + (430 - FIELD) // 2
    top = 149
    tick = rally["ticks"][index - 1] if index else None
    state = rally["serve"] if tick is None else tick["after"]
    drawn.append(field(state, left, top))
    as_of = rally["ticks"][:index]
    contact = next((t["contact"] for t in reversed(as_of) if t["contact"] is not None), None)
    first = next((t["contact"] for t in as_of if t["contact"] is not None), None)
    catches, attempts = totals
    if first is not None:
        catches += int(first["caught"])
        attempts += 1
    action = "Start" if tick is None else ACTIONS[tick["action"]]
    result = "Ball im Spiel" if contact is None else ("ABGEFANGEN" if contact["caught"] else "VERFEHLT")
    result_color = "#9eacbd" if contact is None else ("#83e3ab" if contact["caught"] else "#ffb18e")
    drawn.append(text(x + 24, 482, f"Motor  {action}", 16, "#c7d4e4", mono=True))
    drawn.append(text(x + 24, 509, result, 17, result_color, heavy=True))
    drawn.append(text(x + 24, 538, f"Erste Kontakte  {catches} / {attempts}", 15, "#9eacbd", mono=True))
    if tick is not None and job["intervention"] not in ("still", "random"):
        a, d = tick["motor"]["counts"]
        drawn.append(text(x + 254, 482, f"Pulse  {a} | {d}", 15, "#a9bbcc", mono=True))
    return "".join(drawn)


def slide(jobs, rallies, index, serve, count, totals, frame_us, fps):
    effective = jobs[0]["effective_config"]
    seed = jobs[0]["seed"]
    physical = effective["processing_neurons"] + SIZE * SIZE + 4
    milliseconds = index * frame_us // 1000
    speed = fps * frame_us / 1_000_000
    items = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}">',
        rect(0, 0, WIDTH, HEIGHT, "#0e141d"),
        text(32, 43, "NERVA spielt Schläger–Ball", 30, heavy=True),
        text(32, 73, f"Seed {seed}   ·   {physical} Zellen   ·   Angabe {serve} / {count}",
             16, "#a9bbcc", mono=True),
        text(564, 73, f"{milliseconds / 1000:0.2f} s simuliert   ·   {speed:g}×", 16, "#a9bbcc", mono=True),
    ]
    panel_x = (32, 482) if len(jobs) == 2 else ((WIDTH - 430) // 2,)
    for (x, job, rally, total, accent) in zip(panel_x, jobs, rallies, totals, ("#98e6f4", "#e7c89a")):
        items.append(panel(x, job, rally, index, total, accent))
    items += [
        rect(32, 579, 880, 2, "#354255"),
        rect(32, 579, 880 * index / len(rallies[0]["ticks"]), 2, "#98e6f4"),
        "</svg>",
    ]
    return "".join(items).encode()


def rasterize(svg, GdkPixbuf):
    loader = GdkPixbuf.PixbufLoader.new_with_type("svg")
    loader.write(svg)
    loader.close()
    return loader.get_pixbuf()


def find_ffmpeg(explicit):
    if explicit:
        return explicit
    if command := shutil.which("ffmpeg"):
        return command
    bundled = sorted(Path.home().glob(".cache/ms-playwright/ffmpeg-*/ffmpeg-linux"))
    if bundled:
        return str(bundled[-1])
    raise ValueError("FFmpeg fehlt. Mit --ffmpeg lässt sich der lokale Pfad angeben.")


def encode_frames(frames, output, fps, ffmpeg, GdkPixbuf):
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="paddle-capture-", dir=output.parent) as tmp:
        movie = Path(tmp) / "recording.webm"
        command = [
            find_ffmpeg(ffmpeg), "-hide_banner", "-loglevel", "error", "-f", "image2pipe",
            "-framerate", str(fps), "-c:v", "mjpeg", "-i", "pipe:0", "-an",
            "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "17", "-pix_fmt", "yuv420p",
            "-deadline", "realtime", "-cpu-used", "5", "-threads", "4", str(movie),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            try:
                for svg in frames:
                    pixbuf = rasterize(svg, GdkPixbuf)
                    ok, jpeg = pixbuf.save_to_bufferv("jpeg", ["quality"], ["94"])
                    if not ok:
                        raise ValueError("Ein Bild konnte nicht kodiert werden")
                    encoder.stdin.write(jpeg)
            finally:
                encoder.stdin.close()
            if encoder.wait() != 0:
                raise ValueError("FFmpeg konnte die Aufnahme nicht speichern")
        movie.replace(output)


def add_result(totals, rally):
    contact = next((tick["contact"] for tick in rally["ticks"] if tick["contact"] is not None), None)
    if contact is None:
        return totals
    catches, attempts = totals
    return catches + int(contact["caught"]), attempts + 1


def export(args):
    import gi

    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf

    sources = [args.record, args.compare] if args.compare else [args.record]
    jobs, series, shas = zip(*(load_record(path, args.phase) for path in sources))
    count = len(series[0])
    config = jobs[0]["effective_config"]
    frame_us = config["frame_us"]
    frame_count = config["frames_per_serve"]
    if len(jobs) == 2:
        if jobs[0]["seed"] != jobs[1]["seed"] or len(series[1]) != count:
            raise ValueError("Vergleich benötigt denselben Seed und dieselbe Zahl von Angaben")
        for key in ("frame_size", "frame_us", "frames_per_serve"):
            if jobs[1]["effective_config"][key] != config[key]:
                raise ValueError(f"Abweichende Bildkonfiguration im Vergleich: {key}")
    serves = args.serve or list(range(1, count + 1))
    if any(not 1 <= serve <= count for serve in serves):
        raise ValueError(f"Angabe muss zwischen 1 und {count} liegen")
    chosen = [tuple(rows[serve - 1] for rows in series) for serve in serves]
    for rallies in chosen:
        if len(jobs) == 2 and rallies[0]["serve"] != rallies[1]["serve"]:
            raise ValueError("Vergleich benötigt dieselben Ballstarts")
        for rally in rallies:
            validate_rally(rally, frame_count)
    def frames():
        totals = [(0, 0)] * len(jobs)
        for serve, rallies in zip(serves, chosen):
            for index in range(frame_count + 1):
                yield slide(jobs, rallies, index, serve, count, totals, frame_us, args.fps)
            totals = [add_result(total, rally) for total, rally in zip(totals, rallies)]

    output = args.output.resolve()
    encode_frames(frames(), output, args.fps, args.ffmpeg, GdkPixbuf)
    metadata = {
        "sources": [{"record": str(path.resolve()), "sha256": sha, "id": job["id"]}
                    for path, sha, job in zip(sources, shas, jobs)],
        "phase": args.phase, "serves": serves, "match": len(jobs) == 2,
        "width": WIDTH, "height": HEIGHT, "fps": args.fps,
        "frames": len(serves) * (frame_count + 1), "frame_us": frame_us,
        "verified_rasters": len(serves) * len(jobs) * (frame_count + 1),
    }
    output.with_suffix(".json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path, help="NERVA trial JSON in records/")
    parser.add_argument("--compare", type=Path, help="Optional matched trial for side-by-side playback")
    parser.add_argument("--phase", choices=("training", "testing"), default="testing")
    parser.add_argument("--serve", type=int, action="append", help="One-based serve number; repeat for a clip")
    parser.add_argument("--fps", type=int, default=20, help="Playback frame rate; 20 matches 50 ms simulation ticks")
    parser.add_argument("--output", required=True, type=Path, help="Local .webm output path")
    parser.add_argument("--ffmpeg", help="Override the local FFmpeg executable")
    args = parser.parse_args()
    if args.fps <= 0 or args.output.suffix.lower() != ".webm":
        parser.error("Use a positive frame rate and a .webm output path")
    try:
        export(args)
    except (ImportError, OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Aufnahme: {error}\n")


if __name__ == "__main__":
    main()
