#!/usr/bin/env python3
"""Animate logged ball physics and the learned circuit in a single video."""

import argparse
import hashlib
import json
from pathlib import Path

from record_paddle_ball import encode_frames, field, rect, text
from record_paddle_forecast import verify
from record_paddle_tracking import camera, verified_view

WIDTH, HEIGHT, FPS = 1280, 720, 36
PIXEL, SUBSTEPS = 64, 8
LEFT, RIGHT, TOP, BOTTOM = 64, 896, 64, 896
COLUMNS = [2, 5, 8, 11, 13]
COURT_W, COURT_H = 338, 346
COURT_Y = 238
INK, MUTED, CYAN, YELLOW = "#e9f4f4", "#a0b7bc", "#69e0d4", "#ffd77d"
ACTION = {None: "Halten", 1: "Links", 3: "Rechts"}


def line(x1, y1, x2, y2, color, width=1, opacity=1):
    return (f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="{color}" stroke-width="{width:.2f}" opacity="{opacity:.2f}" stroke-linecap="round"/>')


def circle(x, y, radius, fill, opacity=1):
    return (f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" fill="{fill}" '
            f'opacity="{opacity:.2f}"/>')


def lerp(a, b, fraction):
    return a + (b - a) * fraction


def reflect(position, speed, low, high):
    if position < low:
        return 2 * low - position, -speed
    if position > high:
        return 2 * high - position, -speed
    return position, speed


def trajectory(tick, mode):
    state = verified_view(tick)
    after = verify(tick["after"])
    ball = state["ball"]
    x, y, vx, vy = (ball[key] for key in ("x", "y", "vx", "vy"))
    paddle = after["paddle"]
    points = [(x, y)]
    contact_step = None
    for step in range(1, SUBSTEPS + 1):
        x, vx = reflect(x + vx, vx, LEFT, RIGHT)
        y += vy
        if y < TOP:
            y, vy = 2 * TOP - y, -vy
        elif y >= BOTTOM and vy > 0:
            contact_step = step
            hit = abs(x - paddle * PIXEL) <= 2 * PIXEL
            if tick["contact"] != {"x": x, "caught": hit}:
                raise ValueError("Kontakt und protokollierte Physik weichen voneinander ab")
            if not hit:
                points.extend([(x, BOTTOM)] * (SUBSTEPS + 1 - len(points)))
                if after["ball"] is not None:
                    raise ValueError("Verfehlter Ball bleibt im Spielfeld")
                return points, contact_step
            if mode == "angled":
                offset = x - paddle * PIXEL
                impulse = (abs(offset) // 32) * (-1 if offset < 0 else 1)
                vx = min(14, max(-14, vx + impulse))
            y, vy = 2 * BOTTOM - y, -vy
        points.append((x, y))
    if after["ball"] != dict(x=x, y=y, vx=vx, vy=vy):
        raise ValueError("Rekonstruierte Bewegung stimmt nicht mit dem nächsten Zustand überein")
    return points, contact_step


class Playback:
    def __init__(self, ticks, initial, mode, start_score=0):
        self.ticks = ticks
        self.initial = initial
        self.positions = [trajectory(tick, mode) for tick in ticks]
        self.scores = []
        score = start_score
        for tick in ticks:
            score += bool(tick["contact"] and tick["contact"]["caught"])
            self.scores.append(score)
        self.start_score = start_score

    def state(self, phase):
        if phase < 0:
            ball = self.initial["ball"]
            return self.initial["paddle"], (ball["x"], ball["y"]), self.start_score, None, False
        index = min(int(phase), len(self.ticks) - 1)
        ended = phase >= len(self.ticks)
        tick = self.ticks[index]
        fraction = 1 if ended else phase - index
        first, after = tick["observed"]["state"], tick["after"]["state"]
        paddle = lerp(first["paddle"], after["paddle"], min(1, fraction * 2))
        points, contact_step = self.positions[index]
        step = min(SUBSTEPS - 1, int(fraction * SUBSTEPS))
        delta = fraction * SUBSTEPS - step
        ball = tuple(lerp(points[step][axis], points[step + 1][axis], delta) for axis in (0, 1))
        if ended and after["ball"] is None:
            ball = None
        score = self.scores[index]
        if contact_step is not None and tick["contact"]["caught"] and fraction * SUBSTEPS < contact_step:
            score -= 1
        return paddle, ball, score, tick, ended


def base(title, subtitle):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}">',
            rect(0, 0, WIDTH, HEIGHT, "#0b151e"),
            text(44, 58, title, 36, INK, heavy=True),
            text(46, 94, subtitle, 20, MUTED)]


def court(x, play, time, title, accent, limit):
    left = x + 17
    top = COURT_Y
    foot = top + (14.5 / 16) * COURT_H
    sx = lambda pos: left + (pos / PIXEL + 0.5) * COURT_W / 16
    sy = lambda pos: top + (pos / PIXEL + 0.5) * COURT_H / 16
    paddle, ball, score, tick, ended = play.state(time)
    drawing = [
        rect(x, 132, 372, 530, "#142631", 20),
        text(x + 19, 170, title, 24, accent, heavy=True),
        text(x + 20, 209, f"Rückschläge  {score} / {limit}", 19, INK),
        rect(left, top, COURT_W, COURT_H, "#102e39", 12),
        line(left + 8, top + 32, left + COURT_W - 8, top + 32, "#51808a", 1.4),
        line(left + 8, foot, left + COURT_W - 8, foot, "#51808a", 1.3, .65),
    ]
    if tick and not ended:
        trail_index = min(int(time), len(play.ticks) - 1)
        trail = [t["observed"]["state"]["ball"] for t in play.ticks[max(0, trail_index - 5):trail_index]]
        for k, point in enumerate(trail):
            drawing.append(circle(sx(point["x"]), sy(point["y"]), 2.3 + k * .5, YELLOW, .13 + k * .10))
        if tick.get("forecast_spikes") or tick.get("carried_spikes"):
            for _, col in tick.get("forecast_spikes") or tick["carried_spikes"]:
                drawing.append(line(sx(col * PIXEL) - 13, foot + 21, sx(col * PIXEL) + 13, foot + 21, CYAN, 4))
    center = sx(paddle * PIXEL)
    drawing.append(rect(center - 2.2 * COURT_W / 16, foot - 6, 4.4 * COURT_W / 16, 12, accent, 6))
    if ball is not None:
        drawing += [circle(sx(ball[0]), sy(ball[1]), 14, YELLOW, .14),
                    circle(sx(ball[0]), sy(ball[1]), 7.5, YELLOW)]
    if not tick:
        detail = "Gleicher Startzustand"
    elif ended and not tick["contact"]["caught"]:
        detail = "Ball verfehlt"
    elif ended:
        detail = "Ziel erreicht"
    else:
        detail = {"Links": "Schläger nach links", "Rechts": "Schläger nach rechts", "Halten": "Schläger hält"}.get(
            ACTION[tick["action"]], "Schläger hält")
    drawing.append(text(x + 20, 625, detail, 21, accent if ended else INK, heavy=ended))
    return "".join(drawing)


def weights(frame):
    return {(source, column): weight for source, column, weight in frame["connections"]}


def training_panel(frame, observed, selected):
    source_ids, column = selected
    edges = weights(frame)
    drawing = base("So lernt NERVA", "Aus beobachteten Ballbahnen entstehen Verbindungen zwischen Nervenzellen.")
    drawing += [
        rect(46, 136, 385, 520, "#142631", 20),
        text(73, 184, "Beobachtete Flugbahnen", 25, INK, heavy=True),
        text(72, 254, f"{frame['episodes']:,}".replace(",", " "), 54, CYAN, heavy=True),
        field(observed, 86, 305),
        text(74, 639, "Beispiel für NERVAs Pixelbild.", 18, MUTED),
        rect(460, 136, 773, 520, "#142631", 20),
        text(495, 184, "Zwei Signale sagen einen Landepunkt voraus", 25, INK, heavy=True),
        text(495, 221, "Dargestellt sind zwei tatsächlich gelernte Verbindungen.", 18, MUTED),
    ]
    for row, source in enumerate(source_ids):
        y = 321 + row * 104
        weight = edges.get((source, column), 0.0)
        if weight:
            drawing.append(line(715, y, 1080, 378, CYAN, 1 + 4 * weight, .78))
        drawing += [circle(703, y, 16, "#4f727b"), text(502, y + 6, f"Bewegungszelle {row + 1}", 20, INK),
                    text(842, y + (-20 if row == 0 else 29), f"Stärke {weight:.2f}".replace(".", ","), 18, CYAN)]
    lit = any(edges.get((source, column), 0.0) for source in source_ids)
    drawing += [circle(1097, 378, 25, CYAN if lit else "#4f727b"),
                text(1012, 437, f"Landespur {column}", 20, INK),
                text(495, 558, f"{len(frame['connections']):,}".replace(",", " ") +
                     " aktive gelernte Verbindungen im gesamten Netz", 22, INK, heavy=True),
                text(495, 606, "Eine dickere Linie steht für eine stärkere Verbindung.", 18, MUTED), "</svg>"]
    return "".join(drawing).encode()


def neural_panel(tick, selected, final, pulse):
    _, selected_column = selected
    forecast = {column for _, column in tick.get("forecast_spikes", [])} if tick else set()
    carry = {column for _, column in tick.get("carried_spikes", [])} if tick else set()
    signals = [source for _, source in tick.get("motion_spikes", [])] if tick else []
    output = [port for _, port in tick["output_spikes"]] if tick else []
    drawing = [
        rect(815, 132, 419, 530, "#142631", 20),
        text(840, 170, "Was im Netz passiert", 24, INK, heavy=True),
        text(840, 204, "Leuchtend = Zelle feuert", 17, MUTED),
        text(840, 247, "1  Das Netz sieht den Ball", 19, INK, heavy=True),
        text(840, 299, "2  Es erkennt die Bewegung", 19, INK, heavy=True),
    ]
    if tick:
        drawing.append(camera(tick["observed"]["state"], 1144, 225))
    for k, source in enumerate(signals[:2]):
        x = 1002 + 74 * k
        drawing += [circle(x, 326, 16, CYAN, .18 + (.25 * pulse)), circle(x, 326, 8, CYAN)]
        for col in forecast:
            weight = final.get((source, col), 0)
            if weight:
                destination = 867 + 75 * COLUMNS.index(col)
                drawing.append(line(x, 338, destination, 398, CYAN, 1 + 2.8 * weight, .64))
    for k, col in enumerate(COLUMNS):
        x = 867 + 75 * k
        color = CYAN if col in forecast else "#c0adff" if col in carry else "#405b65"
        if col in forecast or col in carry:
            drawing.append(circle(x, 413, 20, color, .30))
        drawing += [circle(x, 413, 10, color), text(x - 6, 449, str(col), 15, MUTED)]
    label = ("Ziel aus dem vorigen Bild" if carry else "Neue Landespur erkannt" if forecast else "Steuerung folgt dem sichtbaren Ball")
    drawing += [
        text(840, 474, "3  Es schätzt die Landespur", 18, INK, heavy=True),
        text(840, 499, label, 16, CYAN if forecast or carry else MUTED),
        text(840, 537, "4  Eine Zelle bewegt den Schläger", 18, INK, heavy=True),
    ]
    for k, port in enumerate((1, 3)):
        x = 923 + 184 * k
        drawing.append(circle(x, 566, 12, YELLOW if port in output else "#405b65"))
        drawing.append(text(x - 30, 606, "Motor A" if port == 1 else "Motor D", 17, MUTED))
    if tick and selected_column in forecast:
        drawing.append(text(840, 638, f"Diese Landespur wurde im Training gelernt: {selected_column}", 14, CYAN))
    return "".join(drawing)


def game_scene(left, right, time, phase, limit, selected, graph, mode):
    gaming = "Gleicher Zustand nach dem ersten Rückschlag" if phase == "checkpoint" else "Kontinuierlicher Ballwechsel"
    subtitle = f"{gaming} · " + ("Winkel hängt vom Auftreffpunkt ab" if mode == "angled" else "Gerader Abprall")
    drawing = base("NERVA hält den Ball im Spiel", subtitle)
    drawing += [court(45, left, time, "Mit Vorhersage", CYAN, limit),
                court(431, right, time, "Ohne Vorhersage", "#e7b6a5", limit)]
    _, _, _, tick, ended = left.state(time)
    drawing += [neural_panel(tick if not ended else None, selected, graph, 1 - max(0, time) % 1),
                text(46, 695, "Zeitlupe aus aufgezeichneten Simulationsschritten", 16, MUTED),
                "</svg>"]
    return "".join(drawing).encode()


def choose_example(record, mode):
    for index, rally in enumerate(record["details"]["modes"][mode]["rallies"]):
        after = rally["after_first"]
        if after and rally["predictive"]["returns"] >= 2 and after["blocked"]["returns"] == 0:
            start = after["start_frame"]
            active = rally["predictive"]["ticks"]
            end = next(i for i in range(start, len(active)) if active[i]["contact"]) + 1
            return index, rally, start, end
    raise ValueError("Keine gewonnene zweite Begegnung mit gepaartem Start")


def teaching_example(ticks, graph):
    for tick in ticks:
        sources = {i for _, i in tick.get("motion_spikes", [])}
        for _, col in tick.get("forecast_spikes", []):
            paths = [source for source in sorted(sources) if graph.get((source, col), 0) > 0]
            if len(paths) == 2 and sum(graph[(source, col)] for source in paths) >= 2.3:
                return paths, col
    raise ValueError("Keine bestätigte Vorhersage mit zwei gemessenen Eingängen")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("--mode", choices=("angled", "mirror"), default="angled")
    parser.add_argument("--full-rally", action="store_true", help="Play the selected complete rally instead of the learning explainer")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.suffix.lower() != ".webm":
        parser.error("Die Ausgabedatei muss auf .webm enden")

    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf
    from record_paddle_ball import rasterize

    data = args.record.read_bytes()
    record = json.loads(data)["record"]
    config = record["job"]["effective_config"]
    if config["protocol"] != "NERVA-Paddle-Ball-Rally/1" or not config.get("record_neurons"):
        parser.error("Es wird eine Ballwechsel-Aufnahme mit gespeicherten Neuronendaten benötigt")
    learning = record["details"]["learning"]
    index, rally, start, end = choose_example(record, args.mode)
    active = rally["predictive"]["ticks"]
    graph = weights(learning[-1])
    selected = teaching_example(active[start:end], graph)
    if args.full_rally:
        start_score, limit, phase = 0, 4, "rally"
        initial = verify(rally["initial"])
        left = Playback(active, initial, args.mode)
        right = Playback(rally["reactive"]["ticks"], initial, args.mode)
        intro = []
    else:
        start_score, limit, phase = 1, 2, "checkpoint"
        initial = verify(active[start - 1]["after"])
        left = Playback(active[start:end], initial, args.mode, start_score)
        right = Playback(rally["after_first"]["blocked"]["ticks"], initial, args.mode, start_score)
        intro = [(training_panel(frame, initial, selected), FPS if i else FPS * 2)
                 for i, frame in enumerate(learning)]
    steps = max(len(left.ticks), len(right.ticks))
    frames_per_step = 4
    hold_in, hold_out = FPS, FPS * 2
    total_frames = sum(repeat for _, repeat in intro) + hold_in + steps * frames_per_step + hold_out

    def visuals():
        for svg, repeat in intro:
            yield from (svg for _ in range(repeat))
        yield from (game_scene(left, right, -1, phase, limit, selected, graph, args.mode)
                    for _ in range(hold_in))
        for frame in range(steps * frames_per_step):
            yield game_scene(left, right, frame / frames_per_step, phase, limit, selected, graph, args.mode)
        final = game_scene(left, right, steps, phase, limit, selected, graph, args.mode)
        yield from (final for _ in range(hold_out))

    # The shared encoder's implicit canvas comes from the SVG dimensions.
    encode_frames(visuals(), args.output, FPS, None, GdkPixbuf)
    still = next(i for i, tick in enumerate(left.ticks) if tick.get("forecast_spikes"))
    poster = game_scene(left, right, still + .5, phase, limit, selected, graph, args.mode)
    rasterize(poster, GdkPixbuf).savev(str(args.output.with_suffix(".png")), "png", [], [])
    args.output.with_suffix(".json").write_text(json.dumps({
        "record": args.record.name, "record_sha256": hashlib.sha256(data).hexdigest(),
        "seed": record["job"]["seed"], "rally_index": index, "mode": args.mode, "phase": phase,
        "forecast_example": {"motion_neurons": selected[0], "column": selected[1]},
        "animation": "substeps reconstructed from verified game states; smoothed between steps",
        "fps": FPS, "frames": total_frames, "seconds": total_frames / FPS,
        "video_sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
    }, indent=2) + "\n")
    print(args.output)


if __name__ == "__main__":
    main()
