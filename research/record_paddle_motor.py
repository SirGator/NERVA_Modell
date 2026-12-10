#!/usr/bin/env python3
"""Replay the same ball before and after the model learns the swapped motor ports."""

import argparse
import hashlib
import json
from pathlib import Path

from record_paddle_ball import FIELD, HEIGHT, WIDTH, encode_frames, field, rasterize, rect, text
from record_paddle_forecast import anticipation, verify

FPS = 12
PORTS = {1: "A", 3: "D"}
POSITIONS = {None: "Ruhe", 1: "links", 3: "rechts"}


def artwork(cases, seed, stage, index, config, direction):
    titles = (
        "1 / 4   Gleiches Ballbild in beiden Proben",
        "2 / 4   Native Vorhersage und erster Motorpuls",
        "3 / 4   Die Schläger bewegen sich",
        "4 / 4   Erster Ballkontakt",
    )
    items = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}">',
        rect(0, 0, WIDTH, HEIGHT, "#0e141d"),
        text(32, 43, "NERVA lernt vertauschte Motorports", 29, heavy=True),
        text(32, 73, titles[stage], 17, "#dbe6f5"),
        text(647, 73, f"Seed {seed} · Flugbahn {direction}", 15, "#9eacbd", mono=True),
    ]
    for column, case in enumerate(cases):
        x = 32 + column * 450
        accent = ("#98e6f4", "#e7c89a")[column]
        title = ("Vor der Umstellung", "Nach dem Umlernen")[column]
        probe = case["native"][1]
        play = case["play"][1]
        motion = None
        if stage >= 2:
            motion = play["frames"][-1 if stage == 3 else index]
        state = verify(motion["after"] if motion else case["pictures"][1])
        items += [
            rect(x, 101, 430, 463, "#171f2b", 13),
            text(x + 24, 132, title, 19, accent, heavy=True),
            field(state, x + (430 - FIELD) // 2, 149),
        ]
        if stage:
            pulse = probe["motor_spikes"][0][1] if probe["motor_spikes"] else None
            event = anticipation(probe["vision"], config["anchor_delay_us"])
            if event is not None:
                visual_lead = config["first_input_us"] + 2 * config["frame_us"] - event[0]
                items.append(text(x + 24, 482, f"Vorhersagespike  {visual_lead} µs vor dem nächsten Bild", 14, "#a9bbcc"))
            items.append(text(x + 24, 509, f"Nativer Motorport  {PORTS.get(pulse, 'Ruhe')}", 17, accent, heavy=True))
        if motion is not None:
            action = POSITIONS[motion["action"]]
            contact = motion["contact"]
            title = f"Schlägerbewegung  {action}"
            color = "#c7d4e4"
            if contact is not None:
                title = "ABGEFANGEN" if contact["caught"] else "VERFEHLT"
                color = "#83e3ab" if contact["caught"] else "#ffb18e"
            items.append(text(x + 24, 538, title, 16, color, heavy=True))
    items += [rect(32, 580, 880, 2, "#344157"), rect(32, 580, 220 * (stage + 1), 2, "#98e6f4"), "</svg>"]
    return "".join(items).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path, help="Record of the remapped intervention")
    parser.add_argument("--lane", type=int, default=6)
    parser.add_argument("--direction", choices=("beide", "links", "rechts"), default="beide")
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
    config = record["job"]["effective_config"]
    if config["protocol"] != "NERVA-Paddle-Ball-Motor/1" or config["arm"] != "remapped":
        parser.error("Use a remapped paddle-ball motor trial")
    directions = ["links", "rechts"] if args.direction == "beide" else [args.direction]
    scenes = []
    seed = record["job"]["seed"]
    for direction in directions:
        side = -1 if direction == "links" else 1
        cases = []
        for phase in ("cases_before_remap", "cases"):
            match = [c for c in record["details"][phase] if c["lane"] == args.lane and c["direction"] == side]
            if len(match) != 1:
                parser.error("No corresponding trajectory in both layouts")
            cases.append(match[0])
        if cases[0]["pictures"] != cases[1]["pictures"]:
            parser.error("Replay needs the same input sequence in the two layouts")
        motions = [len(c["play"][1]["frames"]) for c in cases]
        if motions[0] != motions[1]:
            parser.error("Probe contact times differ")
        stages = [(0, 0)] * 12 + [(1, 0)] * 16
        stages += [(2, index) for index in range(motions[0] - 1) for _ in range(4)] + [(3, motions[0] - 1)] * 15
        scenes.append((direction, cases, stages))
    output = args.output.resolve()
    encode_frames(
        (artwork(cases, seed, stage, index, config, direction)
         for direction, cases, stages in scenes for stage, index in stages),
        output, FPS, args.ffmpeg, GdkPixbuf,
    )
    direction, cases, _ = scenes[0]
    preview = rasterize(artwork(cases, seed, 1, 0, config, direction), GdkPixbuf)
    preview.savev(str(output.with_suffix(".png")), "png", [], [])
    output.with_suffix(".json").write_text(json.dumps({
        "record": str(args.record.resolve()), "sha256": hashlib.sha256(data).hexdigest(),
        "frames": sum(len(stages) for _, _, stages in scenes), "fps": FPS,
        "lane": args.lane, "directions": directions,
        "timing": "staged replay with held frames and slowed physics",
    }, indent=2) + "\n")
    print(output)


if __name__ == "__main__":
    main()
