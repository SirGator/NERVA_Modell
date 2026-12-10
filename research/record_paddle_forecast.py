#!/usr/bin/env python3
"""Replay matched forecast cases with the native pixel spike and tested A/D action."""

import argparse
import hashlib
import json
from pathlib import Path

from record_paddle_ball import (
    ACTIONS, FIELD, HEIGHT, WIDTH, encode_frames, field, fingerprint, rasterize, rect, text,
)

FPS = 12


def verify(picture):
    if fingerprint(picture["state"]) != picture["fingerprint"]:
        raise ValueError("Bildfingerabdruck stimmt mit dem Versuch nicht überein")
    return picture["state"]


def anticipation(probe, anchor_delay):
    centers = {(at + anchor_delay, pixel) for at, pixel in probe["centers"]}
    early = [(at, pixel) for at, pixel in probe["forecasts"] if (at, pixel) not in centers]
    if len(early) != 1:
        return None
    return early[0]


def artwork(cases, seed, lane, stage, index, cfg):
    phases = [
        "1 / 4   Vorheriges Bild",
        "2 / 4   Dasselbe aktuelle Bild",
        "3 / 4   Native Vorhersage vor dem nächsten Bild",
        "4 / 4   Physik mit dem A/D-Prüfcontroller",
    ]
    items = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}">',
        rect(0, 0, WIDTH, HEIGHT, "#0e141d"),
        text(32, 43, "NERVA sagt die Flugrichtung voraus", 29, heavy=True),
        text(32, 73, phases[stage], 17, "#dbe6f5"),
        text(647, 73, f"Seed {seed} · Spur {lane}", 15, "#9eacbd", mono=True),
    ]
    for column, case in enumerate(cases):
        x = 32 + column * 450
        accent = ("#98e6f4", "#e7c89a")[column]
        items += [
            rect(x, 101, 430, 463, "#171f2b", 13),
            text(x + 24, 132, ("Flugbahn nach links", "Flugbahn nach rechts")[column], 19, accent, heavy=True),
        ]
        play = case["play"][1]
        motion = None
        if stage == 3:
            motion = play["frames"][min(index, len(play["frames"]) - 1)]
            state = verify(motion["after"])
        else:
            state = verify(case["pictures"][min(stage, 1)])
        items.append(field(state, x + (430 - FIELD) // 2, 149))
        spike = anticipation(case["regular"][1], cfg["anchor_delay_us"])
        if stage >= 2 and spike is not None:
            at, pixel = spike
            current = case["pictures"][1]["state"]["ball"]["x"] // 64
            predicted = pixel % cfg["frame_size"]
            direction = "links" if predicted < current else "rechts" if predicted > current else "gerade"
            # The current and future exposures are the second and third frames.
            lead = cfg["first_input_us"] + 2 * cfg["frame_us"] - at
            items.append(text(x + 24, 482, f"Native Vorhersage  {direction}", 16, accent, heavy=True))
            items.append(text(x + 24, 509, f"Frühspike  {lead} µs vor dem nächsten Bild", 14, "#a9bbcc"))
        elif stage >= 2:
            items.append(text(x + 24, 482, "Keine eindeutige Vorhersage", 16, "#ffb18e"))
        if motion is not None:
            if motion["contact"] is None:
                title = f"A/D-Prüfcontroller  {ACTIONS[motion['action']]}"
                color = "#c7d4e4"
            else:
                caught = motion["contact"]["caught"]
                title = "ABGEFANGEN" if caught else "VERFEHLT"
                color = "#83e3ab" if caught else "#ffb18e"
            items.append(text(x + 24, 538, title, 16, color, heavy=True))
    items += [rect(32, 580, 880, 2, "#344157"), rect(32, 580, 220 * (stage + 1), 2, "#98e6f4"), "</svg>"]
    return "".join(items).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("--lane", type=int, default=6)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--ffmpeg")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".webm":
        parser.error("Use a .webm output path")
    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf

    data = args.record.read_bytes()
    record = json.loads(data)["record"]
    cfg = record["job"]["effective_config"]
    if cfg["protocol"] != "NERVA-Paddle-Ball-Forecast/1":
        parser.error("Use a paddle-ball forecast trial")
    cases = sorted((case for case in record["details"]["cases"] if case["lane"] == args.lane),
                   key=lambda case: case["direction"])
    if [case["direction"] for case in cases] != [-1, 1]:
        parser.error("The lane must have both recorded trajectories")
    if cases[0]["pictures"][1]["fingerprint"] != cases[1]["pictures"][1]["fingerprint"]:
        parser.error("The current pictures do not match")
    seed = record["job"]["seed"]
    motions = max(len(case["play"][1]["frames"]) for case in cases)
    stages = [(0, 0)] * 9 + [(1, 0)] * 12 + [(2, 0)] * 14
    stages += [(3, index) for index in range(motions) for _ in range(3)] + [(3, motions - 1)] * 12
    encode_frames(
        (artwork(cases, seed, args.lane, stage, index, cfg) for stage, index in stages),
        args.output, FPS, args.ffmpeg, GdkPixbuf,
    )
    preview = rasterize(artwork(cases, seed, args.lane, 2, 0, cfg), GdkPixbuf)
    preview.savev(str(args.output.with_suffix(".png")), "png", [], [])
    args.output.with_suffix(".json").write_text(json.dumps({
        "record": str(args.record.resolve()), "sha256": hashlib.sha256(data).hexdigest(),
        "frames": len(stages), "fps": FPS, "lane": args.lane,
        "timing": "staged replay with held frames and slowed physics",
    }, indent=2) + "\n")
    print(args.output.resolve())


if __name__ == "__main__":
    main()
