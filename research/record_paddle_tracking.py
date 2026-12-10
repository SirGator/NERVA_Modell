#!/usr/bin/env python3
"""Replay native paddle tracking and paired camera controls as a local WebM."""

import argparse
import hashlib
import json
from pathlib import Path

from record_paddle_ball import (
    HEIGHT, PIXEL, WIDTH, encode_frames, field, lit_pixels, rasterize, rect, text,
)
from record_paddle_forecast import verify

FPS = 12
ACTIONS = {None: "Halten", 1: "Links", 3: "Rechts"}
CAMERAS = {
    "closed_loop": ("Ball und Schläger live", "#98e6f4"),
    "ball_blind": ("Ballbild eingefroren", "#e7c89a"),
    "paddle_blind": ("Schlägerbild eingefroren", "#e7c89a"),
    "predictive": ("Gelernte Kontaktvorhersage", "#98e6f4"),
    "blocked_forecast": ("Vorhersagepfade blockiert", "#e7c89a"),
}
FAMILIES = {
    "unseen_lane": ("Ungeübte Startspur", "ball_blind"),
    "bounce": ("Seitlicher Abprall", "ball_blind"),
    "slow": ("Langsamer Ball", "ball_blind"),
    "fast": ("Schneller Ball", "ball_blind"),
    "settling": ("Senkrechter Aufschlag", "paddle_blind"),
}


def read_record(path, arm, protocol):
    data = path.read_bytes()
    record = json.loads(data)["record"]
    config = record["job"]["effective_config"]
    if config["protocol"] != protocol or config["arm"] != arm:
        raise ValueError(f"{path.name} enthält keine passende Benchmarkspur für {arm}")
    return record, hashlib.sha256(data).hexdigest()


def verified_view(tick):
    state = verify(tick["observed"])
    actual = sorted([0, y * 16 + x] for x, y in lit_pixels(state))
    if actual != sorted(tick["input_spikes"]):
        raise ValueError("Die angezeigte Kamera stimmt nicht mit den Eingangsspikes überein")
    return state


def camera(state, x, y):
    elements = [rect(x - 1, y - 1, 16 * 4 + 2, 16 * 4 + 2, "#5f7086"),
                rect(x, y, 16 * 4, 16 * 4, "#000000")]
    elements += [rect(x + px * 4, y + py * 4, 4, 4, "#ffffff")
                 for px, py in sorted(lit_pixels(state))]
    return "".join(elements)


def scene(seed, trials, arms, step):
    active = trials[0]
    family, _ = FAMILIES[active["family"]]
    direction = " · gespiegelt" if active["mirrored"] else ""
    items = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}">',
        rect(0, 0, WIDTH, HEIGHT, "#0e141d"),
        text(32, 45, "NERVA spielt Schläger-Ball", 28, heavy=True),
        text(32, 76, family + direction, 18),
        text(655, 76, f"Seed {seed} · Zeitlupe", 15, "#9eacbd", mono=True),
    ]
    for column, (trial, arm) in enumerate(zip(trials, arms)):
        x = 32 + column * 450
        title, accent = CAMERAS[arm]
        tick = trial["ticks"][step] if step >= 0 else None
        state = verify(tick["after"] if tick else trial["initial"])
        sensor = verified_view(tick) if tick else state
        items += [
            rect(x, 101, 430, 463, "#171f2b", 13),
            text(x + 24, 132, title, 19, accent, heavy=True),
            text(x + 24, 160, "Spielfeld nach der Aktion", 14, "#a9bbcc"),
            field(state, x + 24, 174),
            text(x + 336, 160, "Sensor", 14, "#a9bbcc"),
            camera(sensor, x + 336, 174),
        ]
        if tick:
            forecast = tick.get("forecast_spikes", [])
            carry = tick.get("carried_spikes", [])
            band = forecast or carry
            marker = "#98e6f4" if forecast else "#b1a7ec"
            caption = "Neue Kontaktvorhersage" if forecast else "Vorhersage aus dem vorigen Bild"
            for _, column in band:
                items.append(rect(x + 24 + column * PIXEL, 174 + 15 * PIXEL + 12,
                                  PIXEL, 4, marker))
            if band:
                items.append(text(x + 24, 495, caption + "  " +
                                  ", ".join(str(column) for _, column in band), 14, marker))
        if tick is None:
            action, detail, color = "Startbild", "", "#c7d4e4"
        else:
            action = ACTIONS[tick["action"]]
            ports = ", ".join({1: "A", 3: "D"}[port] for _, port in tick["output_spikes"])
            detail = f"Motorport {ports}" if ports else "Kein Motorpuls"
            color = "#c7d4e4"
            if hit := tick["contact"]:
                action += " · " + ("Abgefangen" if hit["caught"] else "Verfehlt")
                color = "#83e3ab" if hit["caught"] else "#ffb18e"
        items += [
            text(x + 24, 521, action, 18, color, heavy=True),
            text(x + 24, 547, detail, 15, "#a9bbcc"),
        ]
    items += [
        text(32, 586, f"Bild {step + 1} von {len(active['ticks'])} · Simulation 50 ms pro Schritt",
             13, "#a9bbcc"),
        "</svg>",
    ]
    return "".join(items).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("closed_loop", type=Path)
    parser.add_argument("ball_blind", type=Path)
    parser.add_argument("paddle_blind", type=Path, nargs="?")
    parser.add_argument("--intercept", action="store_true",
                        help="Use predictive and blocked_forecast records as the two inputs")
    parser.add_argument("--all", action="store_true", help="Include every serve from the recorded seed")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--ffmpeg")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".webm":
        parser.error("Die Ausgabedatei muss auf .webm enden")

    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf

    records, hashes = {}, {}
    if args.intercept:
        if args.paddle_blind is not None:
            parser.error("Die Vorhersageaufnahme benötigt zwei Spuren")
        primary = "predictive"
        inputs = {primary: args.closed_loop, "blocked_forecast": args.ball_blind}
        protocol = "NERVA-Paddle-Ball-Intercept/1"
    else:
        if args.paddle_blind is None:
            parser.error("Die Tracking-Aufnahme benötigt drei Spuren")
        primary = "closed_loop"
        inputs = {arm: getattr(args, arm) for arm in ("closed_loop", "ball_blind", "paddle_blind")}
        protocol = "NERVA-Paddle-Ball-Tracking/1"
    for arm, path in inputs.items():
        records[arm], hashes[arm] = read_record(path, arm, protocol)
    seed = records[primary]["job"]["seed"]
    if any(record["job"]["seed"] != seed for record in records.values()):
        parser.error("Alle Spuren müssen denselben Seed haben")
    active = records[primary]["details"]["trials"]
    chosen = range(len(active)) if args.all else [
        next(i for i, trial in enumerate(active) if trial["family"] == family)
        for family in ("fast", "bounce", "settling")
    ]
    scenes = []
    for index in chosen:
        trial = active[index]
        _, camera_control = FAMILIES[trial["family"]]
        control = "blocked_forecast" if args.intercept else camera_control
        comparison = records[control]["details"]["trials"][index]
        if (trial["initial"], trial["still_contact"], len(trial["ticks"])) != (
            comparison["initial"], comparison["still_contact"], len(comparison["ticks"])
        ):
            parser.error("Die Spuren enthalten keinen passenden Vergleich")
        for play in (trial, comparison):
            for tick in play["ticks"]:
                verified_view(tick)
        scenes.append((index, (trial, comparison), (primary, control)))
    rendered_frames = 0

    def frames():
        nonlocal rendered_frames
        for _, trials, arms in scenes:
            size = len(trials[0]["ticks"])
            for step in range(-1, size):
                repeats = (10 if step in (-1, size - 1) else 4) if not args.all else (
                    6 if step in (-1, size - 1) else 2
                )
                svg = scene(seed, trials, arms, step)
                rendered_frames += repeats
                yield from (svg for _ in range(repeats))

    output = args.output.resolve()
    encode_frames(frames(), output, FPS, args.ffmpeg, GdkPixbuf)
    poster_family = "bounce" if args.intercept else "settling"
    _, trials, arms = next(item for item in scenes if item[1][0]["family"] == poster_family)
    poster_steps = [i for i, tick in enumerate(trials[0]["ticks"]) if tick.get("forecast_spikes")]
    poster_step = poster_steps[0] if poster_steps else len(trials[0]["ticks"]) - 1
    poster = scene(seed, trials, arms, poster_step)
    rasterize(poster, GdkPixbuf).savev(str(output.with_suffix(".png")), "png", [], [])
    output.with_suffix(".json").write_text(json.dumps({
        "seed": seed,
        "fps": FPS,
        "frames": rendered_frames,
        "seconds": rendered_frames / FPS,
        "timing": "held start and result; slowed replay of logged simulation steps",
        "clips": [{"trial_index": i, "family": pair[0]["family"], "control": arms[1]}
                  for i, pair, arms in scenes],
        "records": {arm: {"file": path.name, "sha256": hashes[arm]} for arm, path in inputs.items()},
        "video_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
    }, indent=2) + "\n")
    print(output)


if __name__ == "__main__":
    main()
