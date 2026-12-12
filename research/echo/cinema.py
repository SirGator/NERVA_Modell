"""Offline video export. Run python3 -B -m echo.cinema RUN from research/."""
import argparse
from bisect import bisect_right
from dataclasses import asdict, dataclass
from fractions import Fraction
from functools import cache
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

from . import cinema_command, cinema_sequence
from .cinema_text import editions, transfer_section

SIZE = (1920, 1080)
SCREEN = (32, 132, 1280, 800)
HISTORY = 52
KEYS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
BG, PANEL, GRID = "#0a131c", "#12212e", "#304251"
WHITE, MUTED = "#f3f8ff", "#a8bed2"
MINT, GOLD, LILAC, BLUE, RED = "#58e7c1", "#ffcb81", "#ccb2ff", "#70befb", "#ff897f"
ORIGIN = {"exploration": ("PRACTICE", LILAC), "extern": ("EXTERNAL", GOLD),
          "demonstration": ("LAB DEMO", LILAC),
          "spontaneous": ("SPONTANEOUS", LILAC), "neuronal": ("NEURAL", MINT)}
PHASE = {"practice": "Externally driven practice", "shift": "New position",
         "zoom": "New size", "font": "New typeface", "chain": "Successive prompts"}
TRANSFER = {
    **cinema_command.SECTIONS,
    **cinema_sequence.SECTIONS,
    "loaded": "External setup    /    Saved network loaded",
    "transfer_chain": "1    /    Monospace · Block cursor · Keep replies",
    "setup_cursor": "External setup    /    Changing the cursor",
    "transfer_cursor": "2    /    Monospace · I-beam cursor · Erase replies",
    "setup_font": "External setup    /    Changing the typeface and cursor",
    "transfer_font": "3    /    Nimbus Mono PS Regular · Block cursor · Erase replies",
    "setup_practice": "External setup    /    Changing to an I-beam cursor",
    "adapt_practice": "Scheduled practice    /    I-beam cursor · Learning active",
    "setup_shift": "Process change    /    External setup · Five spaces right",
    "adapt_shift": "1    /    Frozen after restart · I-beam cursor · Five spaces right",
    "setup_zoom": "External setup    /    Reducing text size",
    "adapt_zoom": "2    /    Frozen · I-beam cursor · Smaller text · Five spaces right",
    "setup_retention": "External setup    /    Restoring text size and block cursor",
    "adapt_retention": "3    /    Frozen · Block cursor · Original size · Five spaces right",
}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n")


def lines(source, field):
    data = [json.loads(row) for row in source.read_text().splitlines()]
    times = [r[field] for r in data]
    if not times or not all(type(t) is int for t in times) or times != sorted(times):
        raise ValueError(f"Missing or unordered {field} in {source}")
    return data


@dataclass(frozen=True)
class Mark:
    captured: int
    sample: int
    action: int
    resource: int


@dataclass(frozen=True)
class ExplorationMark(Mark):
    proposal: int


def timeline(clock, rows, actions):
    """Align the last complete observation and device event at each exposure.

    A missed exposure repeats the entire prior image. Indices start at zero,
    with -1 before the first measurement. No future measurements are shown.
    """
    base = clock[0]["start"]
    fps = clock[0]["fps"]
    if fps != 10 or clock[0]["captured"] < base:
        raise ValueError("Expected the 10 Hz camera clock")
    for i, row in enumerate(rows):
        if row["i"] != i or not base <= row["t"] <= row["decided"]:
            raise ValueError("Invalid sample order or time")
    observed = [r["decided"] for r in rows]
    proposed = []
    for i, row in enumerate(rows):
        if "noise" in row:
            if (i != len(proposed) or row["phase"] != "practice" or
                    not row["t"] <= row["proposed"] <= row["seen"] <= row["decided"] or
                    i and row["proposed"] <= observed[i-1]):
                raise ValueError("Invalid spontaneous decision time or order")
            proposed.append(row["proposed"])
    sent = [r["t"] for r in actions]
    if sent[0] < base:
        raise ValueError("Device log begins before recording")
    frames = []
    # The first pilot lacks resource timestamps. Its next frame pair supplies
    # a conservative upper bound for completion of the preceding measurement.
    readings = [r.get("sampled", rows[i+1]["t"] if i+1 < len(rows) else clock[-1]["captured"])
                for i, r in enumerate(rows)]
    previous = Mark(base, -1, -1, -1)
    if proposed:
        previous = ExplorationMark(base, -1, -1, -1, -1)
    for entry in clock:
        repeats = entry["repeated"]
        if (entry["start"] != base or entry["fps"] != fps or repeats < 0
                or entry["frame"] != len(frames) + repeats or repeats and not frames):
            raise ValueError("Discontinuous camera clock")
        t = entry["captured"]
        mark = Mark(t, bisect_right(observed, t) - 1, bisect_right(sent, t) - 1,
                    bisect_right(readings, t) - 1)
        if proposed:
            mark = ExplorationMark(t, mark.sample, mark.action, mark.resource, bisect_right(proposed, t)-1)
            if mark.proposal - previous.proposal > 1:
                raise ValueError("A spontaneous decision would be absent from the film")
        if mark.sample - previous.sample > 1 or mark.action - previous.action > 5:
            raise ValueError("An observation or device event would be absent from the film")
        frames.extend([previous] * repeats)
        frames.append(mark)
        previous = mark
    if previous.sample != len(rows) - 1 or previous.action != len(actions) - 1:
        raise ValueError("Camera ended before the last observation or action")
    return frames


@cache
def face(size, bold):
    # Resolve font collections with the correct face, including on Debian.
    name = "Inter:style=" + ("Bold" if bold else "Regular")
    result = subprocess.check_output(["fc-match", name, "-f", "%{file}\n%{index}"], text=True)
    file, index = result.splitlines()
    return ImageFont.truetype(file, size=size, index=int(index))


def label(draw, x, y, value, size=20, color=WHITE, *, anchor="lm", bold=False, limit=None):
    text = str(value)
    font = face(size, bold)
    if limit:
        while font.getlength(text) > limit and size > 13:
            size -= 1
            font = face(size, bold)
        if font.getlength(text) > limit:
            raise ValueError(f"Label exceeds allotted space: {text!r}")
    draw.text((x, y), text, fill=color, font=font, anchor=anchor)


def seconds(us):
    tenth = us // 100_000
    return f"{tenth//600:02}:{tenth//10%60:02}.{tenth%10}"


def actions_text(actions, *, command=False):
    def key_name(key):
        return "ENTER" if command and key == "ret" else key.upper()

    held = []
    labels = []
    for action in actions:
        kind, values = action["type"], action["values"]
        if kind == "keys":
            pressed = [key for key in values if key not in held]
            released = [key for key in held if key not in values]
            parts = []
            for prefix, keys in (("Up ", released), ("Down ", pressed)):
                if keys:
                    parts.append(prefix + "+".join(key_name(key) for key in keys))
            text = "  ".join(parts) or ("Hold " + "+".join(values) if values else "Rest")
            held = values
        elif kind == "button":
            text = f"{values[0]} {'down' if values[1] else 'up'}"
        else:
            text = " ".join([{"abs": "Pointer", "rel": "Move"}.get(kind, kind), *map(str, values)])
        labels.append(text)
    return labels


def bars(draw, y, title, values, maximum, color, winner, *, threshold=None, peak=False, root=False,
         ports=KEYS):
    def pixels(value):
        return round(48 * (value / maximum)**0.5) if root else round(48 * value / maximum)

    label(draw, 1352, y, title, 21, bold=True)
    scale = f"0 – {maximum:g}"
    if root:
        scale = f"Peak {max(values):.3f}   /   √ scale  0 – {maximum:.2f}"
    elif peak:
        scale = f"Peak {max(values):.3f}   /   {scale}"
    label(draw, 1880, y, scale, 17, MUTED, anchor="rm", limit=255 if root else None)
    floor = y + 75
    draw.line((1352, floor, 1880, floor), GRID)
    for i, (letter, value) in enumerate(zip(ports, values, strict=True)):
        cx = 1366 + round(i * 500 / (len(ports)-1))
        ink = MINT if i == winner else color
        height = pixels(value)
        if height or (value and not peak):
            draw.rectangle((cx-6, floor-max(1, height), cx+6, floor-1), ink)
        label(draw, cx, floor+15, letter, 16, ink if i == winner else MUTED, anchor="mm", bold=True)
    if threshold is not None:
        cutoff = floor-pixels(threshold)
        for x in range(1352,1877,10):
            draw.line((x, cutoff, x+4, cutoff), GOLD)


def trace(draw, y, title, data, maximum, color, digits=0):
    label(draw, 1352, y, title, 18, MUTED)
    label(draw, 1880, y, f"{data[-1]:,.{digits}f}", 20, color, anchor="rm", bold=True)
    draw.line((1515, y+13, 1775, y+13), GRID)
    for offset, value in enumerate(reversed(data)):
        x = 1771 - 5 * offset
        if value:
            draw.rectangle((x, y+13-max(1, round(26 * value / maximum)), x+3, y+12), color)


def thermal(draw, x, y, active, sign, color):
    draw.rectangle((x, y, x+144, y+144), BG)
    for i in range(0, 145, 36):
        draw.line((x+i, y, x+i, y+144), GRID)
        draw.line((x, y+i, x+144, y+i), GRID)
    rows = [i % 576 for i in active if i // 576 == sign]
    for i in rows:
        px, py = x+6*(i % 24), y+6*(i // 24)
        draw.rectangle((px, py, px+5, py+5), fill=color)
    label(draw, x+72, y+21+144, f"{'OFF' if sign else 'ON'}  {len(rows)}", 19, color,
          anchor="mm", bold=True)


class Layout:
    """Fixed scales per signal. E5 separates visual and feedback readout ranges."""
    def __init__(self, base, meta, rows, actions):
        self.base, self.meta, self.rows = base, meta, rows
        self.nets = [r["net"] for r in rows]
        self.command = meta.get("command", False)
        self.actions, self.events = actions, actions_text(actions, command=self.command)
        self.cue_actions = set()
        if self.command:
            times = [a["t"] for a in actions]
            for row in rows:
                if row["phase"] != "practice" and row["slot"] == 0:
                    first = bisect_right(times, row["t"]-1)
                    self.cue_actions.update(range(first, bisect_right(times, row["seen"])))
        self.ports = KEYS + (cinema_command.ENTER if self.command else "")
        motor = 1152 + len(self.ports)
        added = motor + len(self.ports)
        self.counts = [sum(k < 1152 for _, k in n["spikes"]) for n in self.nets]
        self.copies = [sum(1152 <= k < motor for _, k in n["spikes"]) for n in self.nets]
        self.moves = [n["movement"] for n in self.nets]
        self.max_drive = max(1, max(max(n["drive"]) for n in self.nets))
        self.spontaneous = meta.get("noise", False)
        self.transfer = meta.get("transfer", False)
        self.adapt = meta.get("adapt", False)
        self.context = meta.get("context", False) and not self.command
        self.has_added = self.context or self.command
        self.normalize = self.context and meta.get("normalize", False)
        self.sequence = meta.get("sequence", False) or self.has_added
        self.resumed = self.transfer or self.adapt or self.sequence
        if self.spontaneous:
            practice = [r for r in rows if r["phase"] == "practice"]
            self.max_noise = max(1, max(max(r["noise"]["drive"]) for r in practice))
            for r in practice:
                impulse, port = r["noise"], r["port"]
                if (impulse["choice"] != port or (port is None) != (r["sent"] is None)
                        or not r["net"]["start"] <= impulse["at"] < r["net"]["end"]):
                    raise ValueError("Invalid practice input")
        self.max_edges = max(1, max(max(n["edges"]) for n in self.nets))
        self.max_spikes = max(1, max(self.counts))
        self.max_move = max(self.moves) or 1
        if self.sequence:
            self.scores = cinema_sequence.scores(rows)
            if self.context:
                self.branches = cinema_sequence.context_scores(rows)
            if self.has_added:
                self.added = [len({k for _, k in n["spikes"] if added <= k < n["neurons"]}) for n in self.nets]
                self.max_added = max(1, max(self.added))
            self.max_feedback = max(1, max(max(r["net"]["drive"]) for r in rows
                                           if r["phase"] == "practice" or r["slot"] > 0))
            return
        self.scores = []
        correct = total = 0
        for i, row in enumerate(rows):
            if self.resumed and i and row["phase"] != rows[i-1]["phase"]:
                correct = total = 0
            if row["expected"] is not None:
                total += 1
                correct += row["sent"] == row["expected"]
            self.scores.append((correct, total))

    def panel(self, i):
        image = Image.new("RGB", SIZE, BG)
        d = ImageDraw.Draw(image)
        d.rectangle((0, 0, 1919, 77), PANEL)
        d.line((34, 54, 34, 24, 64, 54, 64, 24), MINT, 7)
        label(d, 83, 39, "NERVA", 32, bold=True)
        title = "Learning from keystrokes"
        if self.command:
            title = "From editor to terminal"
        elif self.context:
            title = "The third key · 1/64 test" if self.normalize else "The third key"
        elif self.sequence:
            title = "From pairs to sequences"
        elif self.adapt:
            title = "Cursor adaptation"
        elif self.transfer:
            title = "Frozen transfer test"
        elif self.spontaneous:
            title = "Spontaneous key choices" if i < 0 or self.rows[i]["phase"] == "practice" else "Frozen visual responses"
        label(d, 231, 39, title, 27)
        seed = f"Seed {self.meta['seed']}   /   {self.meta['layout'].title()} layout"
        if self.resumed:
            seed = f"Parent {self.meta['parent_seed']}   /   {seed}"
        label(d, 660, 39, seed, 21, MUTED)
        label(d, 1240, 39, "Recording", 19, MUTED)
        label(d, 1560, 39, "Sim. pair end" if self.spontaneous else "Simulation", 19, MUTED)
        initial = f"{(self.nets[0]['start']-1)/1e6:.4f} s" if self.resumed else "—"
        label(d, 1886, 39, initial if i < 0 else f"{self.nets[i]['end']/1e6:.4f} s", 24, anchor="rm")
        label(d, 32, 105, "DEBIAN 13    /    XFCE", 19, MUTED, bold=True)
        if not self.resumed and (not self.spontaneous or i >= 0 and self.rows[i]["phase"] != "practice"):
            label(d, 1312, 105, "External setup" if i < 0 else PHASE[self.rows[i]["phase"]],
                  22, GOLD if i < 0 else LILAC if self.rows[i]["phase"] == "practice" else MINT, anchor="rm", bold=True)
        d.rectangle((1336, 89, 1900, 1018), PANEL)
        if i < 0:
            label(d, 1352, 127, "Before the first observation", 26, bold=True)
            intro = [
                ("External input", "The experimenter sets up the terminal.", GOLD),
                ("Practice", "Equal-rate Poisson input drives each motor cell." if self.spontaneous
                 else "A shuffled key schedule drives the ports.", LILAC),
                ("Neural response", "The network can choose a key or stay idle.", MINT)]
            if self.command:
                intro = [
                    ("Earlier training", "208 letter trials replayed with 4,096 added cells.", WHITE),
                    ("Text editor", "The lab types pairs of keys, including Enter.", LILAC),
                    ("Frozen terminal tests", "One letter gives the network six turns.", MINT)]
            elif self.context:
                intro = [
                    ("Earlier training", "208 trials replayed with 16,384 added cells.", WHITE),
                    ("External practice", "The lab types fragments of two or three keys.", LILAC),
                    ("Frozen tests", "One cue gives the network six turns.", MINT)]
                if self.normalize:
                    intro[-1] = ("Frozen tests only", "Learned links from added cells to motors × 1/64.", MINT)
            elif self.sequence:
                intro = [
                    ("Saved state", "The network has completed 832 earlier trials.", WHITE),
                    ("External practice", "The lab types 136 pairs of keys.", LILAC),
                    ("Frozen tests", "One cue gives the network six turns.", MINT)]
            elif self.adapt:
                intro = [
                    ("Saved state", "624 trials with a block cursor are complete.", WHITE),
                    ("External practice", "The lab drives each port eight times.", LILAC),
                    ("Frozen tests", "A new process will load the adapted network.", MINT)]
            elif self.transfer:
                intro = [
                    ("Saved state", "624 practice trials complete. Learning is frozen.", LILAC),
                    ("External input", "The lab shows one letter and erases it.", GOLD),
                    ("Neural response", "The network can choose a key or stay idle.", MINT)]
            for k, (title, text, color) in enumerate(intro):
                label(d, 1352, 230+124*k, title, 24, color, bold=True)
                label(d, 1352, 268+124*k, text, 21, limit=520)
            y = 670 if self.spontaneous else 760
            question = (("Can it adapt to an I-beam cursor", "and still copy with a block cursor?")
                        if self.adapt else ("Can the network reproduce one letter", "after seeing its effect on the screen?"))
            if self.command:
                question = ("Can the network type a command", "after practising pairs in an editor?")
            elif self.context:
                question = ("Can two different starts lead to", "different third keys after a shared key?")
            elif self.sequence:
                question = ("Can the network finish a chain", "and stop at the right moment?")
            for j, line in enumerate(question):
                label(d, 1352, y+35*j, line, 24)
            return image
        net, row = self.nets[i], self.rows[i]
        visual = "Encoded visual input" if self.sequence else "Visual change"
        if self.command and row["phase"] != "practice" and row["copy"] == 26:
            visual = "Visual input after Enter"
        label(d, 1352, 115, visual, 23, bold=True)
        unit = "Window" if self.sequence else "Last pair"
        label(d, 1880, 115, f"{unit}   {i+1} / {len(self.rows)}", 19, MUTED, anchor="rm")
        thermal(d, 1352, 144, net["active"], 0, MINT)
        thermal(d, 1510, 144, net["active"], 1, GOLD)
        readings = [("Neurons", net["neurons"]), ("Synapses", net["synapses"]),
                    ("New / removed", f"{net['formed']} / {net['removed']}")]
        if self.sequence:
            readings = [("Window length", f"{net['end']-net['start']+1:,} µs"),
                        ("Cells / synapses", f"{net['neurons']:,} / {net['synapses']:,}"),
                        ("Copy → motor links", net["routes"])]
            if self.has_added:
                readings.append(("Added → motor links", net["context_edges"]))
        for k, (name, value) in enumerate(readings):
            y = 145+47*k if self.has_added else 151+61*k
            label(d, 1680, y, name, 16 if self.has_added else 17, MUTED)
            label(d, 1680, y+(21 if self.has_added else 27),
                  format(value, ",") if isinstance(value, int) else value, 20 if self.has_added else 23)
        title = "Motor potential"
        scale, threshold = self.max_drive, None
        if self.spontaneous or self.adapt:
            title = "Visual response · unsent" if row["phase"] == "practice" else "Visual response · test"
        if self.sequence:
            title = "Motor potential · cue"
            if row["phase"] == "practice" or row["slot"] > 0:
                scale, threshold = self.max_feedback, self.meta["threshold"]
                title = "Motor potential · unsent" if row["phase"] == "practice" else "Motor potential · feedback"
        if self.has_added:
            threshold = self.meta["threshold"]
        bars(d, 348, title, net["drive"], scale, BLUE, net["choice"],
             threshold=threshold, peak=self.sequence, root=self.has_added, ports=self.ports)
        bars(d, 466, "Learned inputs per motor port" if self.transfer else "Plastic inputs per motor port",
             net["edges"], self.max_edges, LILAC, None, ports=self.ports)
        d.line((1352, 587, 1880, 587), GRID)
        units = "windows" if self.sequence else "pairs"
        span = "First window" if self.sequence and not i else f"Last {min(i+1, HISTORY)} {units}"
        label(d, 1352, 611, span, 21, bold=True)
        label(d, 1880, 611, f"Weight updates   +{net['increase']}  /  −{net['decrease']}",
              17, MUTED, anchor="rm")
        recent = slice(max(0, i-HISTORY+1), i+1)
        trace(d, 642 if self.has_added else 650, "Sensor spikes", self.counts[recent], self.max_spikes, BLUE)
        trace(d, 676 if self.has_added else 690, "Copy spikes", self.copies[recent], 1, LILAC)
        if self.has_added:
            trace(d, 710, "Added cells firing", self.added[recent], self.max_added, GOLD)
        trace(d, 744 if self.has_added else 730, "Total |Δw|", self.moves[recent], self.max_move, MINT, 3)
        d.line((1352, 762, 1880, 762), GRID)
        if self.sequence:
            self.sequence_result(d, i)
        elif row["phase"] == "practice":
            if self.spontaneous:
                return image  # The earlier motor decision has a separate clock.
            name = f"External practice    {i+1} / 208" if self.adapt else "Last practice input"
            label(d, 1352, 793, name, 21, LILAC, bold=True)
            label(d, 1352, 844, f"Port {KEYS[row['port']]}    →    Key {row['sent'].upper()}", 33, bold=True)
            label(d, 1352, 892, "The network observes the result of this key.", 20, MUTED, limit=525)
        else:
            correct, total = self.scores[i]
            response = row["sent"]
            result = "Idle" if response is None else "Match" if response == row["expected"] else "Mismatch"
            ink = MINT if result == "Match" else GOLD if result == "Idle" else RED
            label(d, 1352, 793, "Last frozen response", 21, MINT, bold=True)
            score = f"{correct} / {total} key matches"
            if self.resumed:
                score = f"{row['phase'].title()}    {correct} / {total} matches"
            label(d, 1880, 793, score, 20, WHITE, anchor="rm", limit=274)
            for x, name, value in ((1352, "Prompt", row["expected"]), (1495, "Port", None if row["port"] is None
                                  else KEYS[row["port"]]), (1617, "Response", response)):
                label(d, x, 837, name, 18, MUTED)
                label(d, x, 878, value.upper() if value else "—", 32, bold=True)
            label(d, 1880, 878, result, 25, ink, anchor="rm", bold=True)
        d.line((1352, 921, 1880, 921), GRID)
        return image

    def sequence_result(self, d, i):
        row = self.rows[i]
        slot = row["slot"]
        first = i-slot
        if row["phase"] == "practice":
            if self.context:
                label(d, 1352, 793, f"External fragment   {row['trial']+1} / 128", 21, LILAC, bold=True)
                label(d, 1880, 793, f"Key {slot+1}", 19, MUTED, anchor="rm")
                letters = "   →   ".join(r["sent"].upper() for r in self.rows[first:i+1])
                label(d, 1352, 843, letters, 31, bold=True)
                label(d, 1880, 843, f"Copy port   {KEYS[row['copy']]}", 22, LILAC, anchor="rm")
                label(d, 1352, 887, "Visual input is delayed by 8 ms.", 19, MUTED)
                return
            pairs = self.meta["restart_at"]//2 if self.command else 136
            label(d, 1352, 793, f"External pair   {row['trial']+1} / {pairs}", 21, LILAC, bold=True)
            label(d, 1880, 793, f"Key {slot+1} of 2", 19, MUTED, anchor="rm")
            letters = cinema_command.symbol(self.rows[first]["sent"]) + "   →   " + (
                cinema_command.symbol(row["sent"]) if slot else "·")
            label(d, 1352, 843, letters, 31, bold=True)
            label(d, 1880, 843, f"Copy port   {self.ports[row['copy']]}", 22, LILAC, anchor="rm")
            note = "Both visual inputs arrive in this window." if slot else "Visual input is delayed by 8 ms."
            if self.command:
                note = "In the editor, ↵ starts a new line."
            label(d, 1352, 887, note, 19, MUTED)
            return
        exact, done = self.scores[i]
        if self.context:
            paired, pairs, third, count = self.branches[i]
            def result(correct, total):
                return f"{correct}/{total}" if total else "—"
            label(d, 1352, 793, f"{row['phase'].title()}   {row['trial']+1}/8", 19, MINT, bold=True)
            label(d, 1490, 793, f"Forks  {result(paired, pairs)}", 18)
            label(d, 1622, 793, f"Third  {result(third, count)}", 18, GOLD)
            label(d, 1880, 793, f"Exact  {result(exact, done)}", 18, anchor="rm")
        else:
            place = cinema_command.DIRECTORIES[row["phase"]] if self.command else row["phase"].title()
            label(d, 1352, 793, f"{place}   {row['trial']+1} / {8 if self.command else 26}", 21, MINT, bold=True)
            score = f"Exact trials   {exact} / {done}" if done else "First trial in progress"
            if self.command:
                score = f"Exact key sequences   {exact} / {done}" if done else "First sequence in progress"
            label(d, 1880, 793, score, 19, anchor="rm")
        for y, field, title in ((836, "expected", "Target"), (882, "sent", "Output")):
            label(d, 1352, y, title, 19, MUTED)
            for j in range(cinema_sequence.SLOTS):
                x = 1454 + j*44
                char, color = "·", MUTED
                if j <= slot:
                    step = self.rows[first+j]
                    char = cinema_command.symbol(step[field])
                    color = WHITE if field == "expected" else MINT if step[field] == step["expected"] else RED
                if j == slot:
                    d.rectangle((x-19, y-18, x+19, y+18), GRID)
                if self.context and j == 2:
                    d.line((x-16, y+17, x+16, y+17), GOLD, 2)
                label(d, x, y, char, 23, color, anchor="mm", bold=True)
        for y, key, title in ((836, "copy", "Copy port"), (882, "port", "Output port")):
            label(d, 1720, y, title, 18, MUTED)
            label(d, 1880, y, "—" if row[key] is None else self.ports[row[key]], 21, anchor="rm", bold=True)

    def exploration(self, d, proposal):
        if proposal < 0:
            label(d, 1312, 105, "External setup", 22, GOLD, anchor="rm", bold=True)
            return
        row = self.rows[proposal]
        noise, port = row["noise"], row["port"]
        session = "Resumed in a new process" if proposal >= self.meta["restart_at"] else "First process"
        label(d, 1312, 105, f"Spontaneous practice    /    {session}", 22, LILAC, anchor="rm", bold=True)
        bars(d, 786, f"Before input · Trial {proposal+1}", noise["drive"], self.max_noise, LILAC, port)
        selection = "Idle · no key" if port is None else f"Port {KEYS[port]}  →  Key {row['sent'].upper()}"
        label(d, 1352, 901, selection, 20, LILAC, bold=True)
        label(d, 1880, 901, f"{len(noise['arrivals'])} pulses    /    {noise['at']/1e6:.6f} s",
              17, MUTED, anchor="rm", limit=315)
        d.line((1352, 921, 1880, 921), GRID)

    def draw(self, image, mark):
        d = ImageDraw.Draw(image)
        stats = self.rows[mark.resource]["system"] if mark.resource >= 0 else {}
        if self.resumed:
            section = transfer_section(self.rows, mark, self.adapt, self.sequence, self.context, self.command)
            color = MINT if section.startswith(("transfer_", "adapt_", "sequence_", "context_", "command_")) else GOLD
            if section in ("adapt_practice", "sequence_practice", "context_practice", "command_practice"):
                color = LILAC
            if section in ("sequence_loaded", "context_loaded", "command_loaded"):
                color = GOLD
            caption = TRANSFER[section]
            if self.normalize and section in ("context_shift", "context_zoom"):
                caption = caption.replace("Six choices per cue", "Learned links from added cells to motors × 1/64")
            label(d, 1312, 105, caption, 22, color,
                  anchor="rm", bold=True, limit=975)
            if self.adapt and section in ("setup_shift", "adapt_shift") and mark.resource < 208:
                stats = {}
            if (self.sequence and section in ("setup_shift", "sequence_shift", "context_shift", "setup_home", "command_home")
                    and mark.resource < self.meta["restart_at"]):
                stats = {}
        if self.spontaneous and (mark.sample < 0 or self.rows[mark.sample]["phase"] == "practice"):
            self.exploration(d, mark.proposal)
            if mark.resource < self.meta["restart_at"] <= mark.proposal:
                stats = {}
        for x, key, title, unit in ((1352, "cpu", "CPU", "%"), (1477, "ram", "RAM", " MiB"),
                                    (1620, "gpu", "GPU", "%"), (1740, "vram", "VRAM", " MiB")):
            label(d, x, 951, title, 17, MUTED)
            val = stats.get(key)
            label(d, x, 982, f"{val:.1f}{unit}" if val is not None else "—", 20, limit=140)
        label(d, 1480, 39, seconds(mark.captured-self.base), 24, anchor="rm")
        for slot, i in enumerate(range(max(0, mark.action-4), mark.action+1)):
            a = self.actions[i]
            name, color = ORIGIN[a["origin"]]
            if self.command and a["origin"] == "extern":
                if i in self.cue_actions:
                    name = "LAB CUE"
                elif a["type"] == "snapshot":
                    name = "LAB RESTORE"
            x = 32 + 257 * slot
            d.rectangle((x, 943, x+250, 1018), PANEL)
            d.rectangle((x, 943, x+3, 1018), color)
            label(d, x+13, 964, name, 16, color, bold=True)
            label(d, x+237, 964, seconds(a["t"]-self.base), 16, MUTED, anchor="rm")
            label(d, x+13, 994, self.events[i], 20, bold=True, limit=228)
        return image


def probe(file, frames, rate, size):
    info, = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
        "-show_entries", "stream=width,height,avg_frame_rate,nb_read_frames,codec_name,pix_fmt",
        "-of", "json", file]))["streams"]
    if ((info["width"], info["height"]) != size or int(info["nb_read_frames"]) != frames
            or Fraction(info["avg_frame_rate"]) != rate):
        raise ValueError(f"{file} does not match the capture clock: {info}")
    return dict(info, sha256=digest(file))


def similarity(source, edition, frames):
    # A duplicate at the head and a dropped tail can still pass a length check.
    scores = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-i", source, "-i", edition, "-filter_complex",
        "[0:v]settb=1/10,setpts=N[s];[1:v]crop=1280:800:32:132,settb=1/10,setpts=N[t];"
        "[s][t]ssim=stats_file=-", "-f", "null", "-"], text=True)
    values = [float(line.split("All:")[1].split()[0]) for line in scores.splitlines()]
    if len(values) != frames or min(values) < 0.999:
        raise ValueError(f"Check frame alignment and guest fidelity for {edition.name}")
    return dict(ssim_min=min(values), ssim_mean=sum(values)/frames)


def encode(source, folder, frames, fps, speed, layout):
    # Work in frame numbers. The MP4 from the recorder can have a nonzero PTS origin.
    rate = int(fps * speed)
    align = f"settb=1/{fps},setpts=N"
    status = "Last completed window" if layout.sequence else "Last completed pair"
    filters = (f"[0:v]{align},format=yuv420p[panel];[1:v]{align}[guest];"
               f"[panel][guest]overlay={SCREEN[0]}:{SCREEN[1]}:shortest=1,split[study][fast];"
               "[study]drawtext=font=sans:fontcolor=0xb3cde0:fontsize=22:"
               f"text='1×   /   {status}     •     Device events in recording order"
               "     •     CPU and RAM per process     •     GPU and VRAM per device':"
               "x=(w-text_w)/2:y=1040[full];"
               f"[fast]settb=1/{rate},setpts=N,fps={rate},"
               "subtitles=Guide-overlay.srt:force_style='FontName=Inter,FontSize=8,MarginV=4,"
               "Outline=0,Shadow=0,PrimaryColour=&H00F3F8FF',"
               f"drawtext=font=sans:fontsize=23:fontcolor=0x58e7c1:text='{speed:g}× guide':x=32:y=1040[guide]")
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-video_size", "1920x1080", "-framerate", str(fps), "-i", "pipe:0", "-i", source,
           "-filter_complex_threads", "3", "-filter_complex", filters]
    for name, hz in (("Full", fps), ("Guide", rate)):
        cmd.extend(["-map", f"[{name.lower()}]", "-c:v", "libx264", "-threads", "4", "-preset", "veryfast",
                    "-crf", "16", "-pix_fmt", "yuv420p", "-enc_time_base", f"1:{hz}",
                    "-fps_mode", "passthrough", "-frames:v", str(len(frames)), "-movflags", "+faststart", name+".mp4"])
    with subprocess.Popen(cmd, cwd=folder, stdin=subprocess.PIPE) as encoder:
        previous = None
        for mark in frames:
            if previous is None or mark.sample != previous.sample:
                image = layout.panel(mark.sample)
            if mark != previous:
                data = layout.draw(image.copy(), mark).tobytes()
            encoder.stdin.write(data)
            previous = mark
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video export failed")


def thumbnail(source, folder, frames, layout):
    # Use the first test prompt irrespective of whether its answer was correct.
    i = next((i for i, row in enumerate(layout.rows) if row["expected"] is not None), 0)
    frame = bisect_right([mark.captured for mark in frames], layout.rows[i]["seen"]) - 1
    if frame < 0:
        raise ValueError("No recorded image at first prompt")
    raw = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-i", source, "-vf",
        f"select=eq(n\\,{frame}),crop=960:124:0:0", "-frames:v", "1",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"])
    guest = Image.frombytes("RGB", (960, 124), raw)
    thumb = Image.new("RGB", (1280, 720), BG)
    d = ImageDraw.Draw(thumb)
    label(d, 52, 65, "NERVA    /    DEBIAN LAB", 32, MINT, bold=True)
    first, second = ("Can it finish", "the chain?") if layout.sequence else ("Can it copy", "a letter?")
    if layout.command:
        first, second = "Can it type", "a command?"
    label(d, 42, 212, first, 110, bold=True, limit=670)
    label(d, 42, 341, second, 110, GOLD, bold=True, limit=670 if layout.command else None)
    subtitle = "Spontaneous practice" if layout.spontaneous else "One keystroke at a time"
    if layout.adapt:
        subtitle = "After the cursor changes"
    if layout.sequence:
        subtitle = "One cue, six choices"
    if layout.context:
        subtitle = "Weaker links at test" if layout.normalize else "Which key comes third?"
    if layout.command:
        subtitle = "From editor to terminal"
    label(d, 49, 454, "New cursor, new typeface" if layout.transfer else subtitle, 42, MUTED)
    sensors = layout.panel(i).crop((1352, 144, 1655, 289))
    thumb.paste(sensors.resize((484, 232), Image.Resampling.NEAREST), (751, 174))
    label(d, 992, 454, "ON   /   OFF", 29, MUTED, anchor="mm", bold=True)
    thumb.paste(guest.resize((1280, 165), Image.Resampling.LANCZOS), (0, 555))
    thumb.save(folder / "Thumbnail.jpg", quality=94, subsampling=0)
    return dict(frame=frame, sample=i)


def validate_transfer(rows, actions, adapt=False):
    """Verify the saved-state protocol before labelling practice or frozen tests."""
    first_test = 208 if adapt else 0
    phases = ("shift", "zoom", "retention") if adapt else ("chain", "cursor", "font")
    if adapt:
        restarts = [i for i in range(1, len(rows)) if rows[i-1]["pid"] != rows[i]["pid"]]
        ports = [r["port"] for r in rows[:first_test]]
        if restarts != [first_test] or any(sorted(ports[i:i+26]) != list(range(26)) for i in range(0, first_test, 26)):
            raise ValueError("Expected balanced practice followed by one restart")
    for j, phase in enumerate(phases):
        offset = first_test + 26*j
        block = rows[offset:offset+26]
        if (len(rows) != first_test+78 or any(r["phase"] != phase for r in block)
                or sorted(r["expected"] for r in block) != list(KEYS.lower())):
            raise ValueError("Expected three transfer blocks of 26 single prompts")
    for i, row in enumerate(rows):
        net = row["net"]
        if ("noise" in row or net["start"] != 31_200_001 + i*50_000 or
                net["end"] != net["start"]+49_999):
            raise ValueError(f"Unexpected transfer observation at pair {i+1}")
        copies = [cell-1152 for _, cell in net["spikes"] if 1152 <= cell < 1178]
        if i < first_test:
            if (row["phase"] != "practice" or row["expected"] is not None
                    or not row["sent"] or copies != [row["port"]]):
                raise ValueError(f"Unexpected external practice input at pair {i+1}")
        elif (copies or net["choice"] != row["port"] or
              any(net[k] for k in ("increase", "decrease", "movement", "formed", "removed"))):
            raise ValueError(f"Unexpected frozen test response at pair {i+1}")
    origins = ("extern", "neuronal", "exploration") if adapt else ("extern", "neuronal")
    if any(a["origin"] not in origins or
           a["type"] == "keys" and {"ret", "kp_enter"}.intersection(a["values"]) for a in actions):
        raise ValueError("Unexpected device event in transfer experiment")
    emitted = [(a["origin"], a["type"], a["values"]) for a in actions if a["origin"] != "extern"]
    expected = [("exploration" if i < first_test else "neuronal", "keys", state)
                for i, row in enumerate(rows) if row["sent"] for state in ([row["sent"]], [])]
    if emitted != expected:
        raise ValueError("Transfer responses disagree with the device log")


def export(run, speed):
    target = run / "cinema"
    if target.exists():
        raise FileExistsError(target)
    meta = json.loads((run / "meta.json").read_text())
    if not meta.get("completed"):
        raise ValueError("Finish the recording first")
    source = run / "guest.mp4"
    rows = lines(run / "journal.jsonl", "decided")
    clock = lines(run / "clock.jsonl", "captured")
    actions = lines(run / "actions.jsonl", "t")
    if meta["clock"] != clock[0]["start"]:
        raise ValueError("Metadata and capture clock disagree")
    frames, fps = timeline(clock, rows, actions), clock[0]["fps"]
    captured = probe(source, len(frames), fps, SCREEN[2:])
    for name in ("clock.jsonl", "actions.jsonl", "journal.jsonl", "guest.mp4"):
        if meta["hashes"][name] != digest(run/name):
            raise ValueError(f"Changed recording file: {name}")
    if meta.get("noise"):
        restarts = [i for i in range(1, len(rows)) if rows[i-1]["pid"] != rows[i]["pid"]]
        if restarts != [meta["restart_at"]] or digest(run/"midway.nvm") != meta["checkpoint"]:
            raise ValueError("Inconsistent neural checkpoint or process change")
        for r in rows:
            if (r["phase"] == "practice") != ("noise" in r):
                raise ValueError("Missing or unexpected spontaneous choice")
    if meta.get("transfer") or meta.get("adapt"):
        adapt = meta.get("adapt", False)
        if digest(run/"trained.nvm") != meta["initial" if adapt else "checkpoint"]:
            raise ValueError("Changed transfer checkpoint")
        if adapt and digest(run/"adapted.nvm") != meta["checkpoint"]:
            raise ValueError("Changed adaptation checkpoint")
        validate_transfer(rows, actions, adapt)
    if meta.get("sequence") or meta.get("context") or meta.get("command"):
        context = meta.get("context", False)
        parent = run.parent.parent / ("02" if context else "04") / f"{meta['parent_seed']}-{meta['layout']}"
        initial = run/"initial.nvm" if context else parent/"adapted.nvm"
        boundary = cinema_sequence.CONTEXT_PRACTICE if context else cinema_sequence.PRACTICE
        if meta.get("command"):
            boundary = cinema_command.PRACTICE
            if (not context or meta["hidden"] != cinema_command.ADDED or meta["motor_tau"] != 300
                    or meta["ports"] != 27 or not meta["asymmetric"] or meta["wiring"] != 91 or meta.get("normalize")):
                raise ValueError("Unexpected editor practice parameters")
        elif context and (meta["hidden"] != cinema_sequence.EXTRA_CELLS or meta["motor_tau"] not in (300, 50)):
            raise ValueError("Unexpected circuit parameters")
        if (meta["threshold"] != 0.25 or meta["restart_at"] != boundary or
                digest(parent/"journal.jsonl") != meta["parent_journal"] or
                digest(initial) != meta["initial"] or digest(run/"learned.nvm") != meta["checkpoint"]):
            raise ValueError("Changed sequence checkpoint")
        if meta.get("command"):
            cinema_command.validate(rows, actions, meta["layout"])
        else:
            cinema_sequence.validate(rows, actions, meta["layout"], context)
    layout = Layout(meta["clock"], meta, rows, actions)
    with tempfile.TemporaryDirectory(prefix=".cinema-", dir=run) as temp:
        folder = Path(temp)
        write(folder / "Metadata.json", editions(folder, frames, rows, meta, fps, speed))
        write(folder / "Frames.json", [asdict(m) for m in frames])
        preview = thumbnail(source, folder, frames, layout)
        encode(source, folder, frames, fps, speed, layout)
        (folder / "Guide-overlay.srt").unlink()
        videos = {edition: probe(folder/(edition+".mp4"), len(frames), int(fps*factor), SIZE)
                  for edition, factor in (("Full", 1), ("Guide", speed))}
        for name, info in videos.items():
            info.update(similarity(source, folder / (name+".mp4"), len(frames)))
        extra = {}
        if layout.sequence:
            extra = dict(parent_seed=meta["parent_seed"], initial=meta["initial"],
                         parent_journal=meta["parent_journal"], threshold=meta["threshold"],
                         checkpoint=meta["checkpoint"], simulation_start_us=rows[0]["net"]["start"],
                         restart_after=meta["restart_at"], window_unit="microseconds",
                         scores="All six responses including silence. Only completed trials count.",
                         maps="Encoded visual inputs. Traces count spikes inside each window.")
            if layout.has_added:
                extra.update(context=True, hidden=meta["hidden"], wiring=meta["wiring"],
                             motor_tau_us=meta["motor_tau"], readout_us=20, previous_trials=208,
                             added_active="Distinct cells with spikes in this window, IDs 1204 to 17587.",
                             motor_scale="Square root of potential relative to the displayed maximum.")
                if layout.command:
                    extra.update(command=True, ports=meta["ports"], enter_port=26, asymmetric=meta["asymmetric"],
                                 snapshots=cinema_command.SNAPSHOTS,
                                 enter_feedback=cinema_command.enter_feedback(rows),
                                 added_active="Distinct cells with spikes in this window, IDs 1206 to 5301.",
                                 scores="All six choices including Enter and silence. Shell results are not scored.")
                else:
                    extra.update(scores="Forks require both correct three-key prefixes. Third counts only "
                                        "position three. Exact counts all six choices including silence.")
                if layout.normalize:
                    extra.update(normalize=True, test_gain=1/64,
                                 projection="Learned connections from added cells to motor cells, frozen tests only.")
            else:
                extra.update(sequence=True)
        elif layout.resumed:
            extra = dict(parent_seed=meta["parent_seed"], transfer=layout.transfer,
                         parent_journal=meta["parent_journal"], checkpoint=meta["checkpoint"],
                         simulation_start_us=rows[0]["net"]["start"], scores="Reset at each block.")
            if layout.adapt:
                extra.update(adapt=True, initial=meta["initial"], restart_after=208,
                             previous_trials=624, total_at_restart=832)
        elif layout.spontaneous:
            extra = dict(restart_after=meta["restart_at"], checkpoint=meta["checkpoint"],
                         proposal="Last spontaneous motor choice at host time proposed. "
                                  "The simulation time noise.at precedes the visual response.")
        write(folder / "Provenance.json", dict(
            **extra,
            input=captured, journal=meta["hashes"], binary=meta["binary"], iso=meta["iso"],
            recorder=meta["sources"], renderer={p.name: digest(p) for p in Path(__file__).parent.glob("cinema*.py")},
            guest_box_xywh=SCREEN, frames="Zero based. Sample and action are inclusive. -1 means none.",
            thumbnail=preview, files=videos, sha256={p.name: digest(p) for p in sorted(folder.iterdir())}))
        folder.rename(target)
    print(f"{target} • {len(frames)} frames • {len(rows)} pairs • {len(actions)} device events")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--speed", type=float, choices=[1.5, 2, 3], default=1.5)
    args = parser.parse_args()
    export(args.run.resolve(), args.speed)
