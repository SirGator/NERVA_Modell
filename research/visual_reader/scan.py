"""Read the intensity plane of a one-column image. No question or metadata is used."""

import argparse
from collections import Counter
from hashlib import sha256
import math
from pathlib import Path
import time
import numpy as np
from PIL import Image, ImageOps
import torch
from .image import HEIGHT, STRIDE, check, normal, strip, read, write, decode
from .native import bridge, model, projection


def grayscale(path):
    with Image.open(path) as source:
        w, h = source.size
        check(
            w > 0 and h > 0 and max(w, h) <= 32768 and w * h <= 48000000,
            "unsupported image dimensions",
        )
        if "A" in source.getbands() or "transparency" in source.info:
            rgba = source.convert("RGBA")
            page = Image.new("RGB", source.size, "white")
            page.paste(rgba, mask=rgba.getchannel("A"))
            return page.convert("L")
        return source.convert("L")


def foreground(gray):
    samples = np.asarray(gray)
    high = int(np.quantile(samples, 0.999))
    low = int(np.quantile(samples, 0.001))
    if high - low < 32:
        high = int(samples.max())
        low = int(samples.min())
    if high - low < 32:
        return Image.new("L", gray.size)
    inverted = int(np.median(samples)) > (low + high) / 2
    table = [max(0, min(255, round(255 * (v - low) / (high - low)))) for v in range(256)]
    dark = gray.point(table)
    return ImageOps.invert(dark) if inverted else dark


def segments(image):
    visible = np.asarray(image) >= 32
    active = np.flatnonzero(visible.any(axis=1))
    if not len(active):
        return []
    runs = np.split(active, np.flatnonzero(np.diff(active) > 1) + 1)
    sizes = [len(r) for r in runs]
    scale = float(np.percentile(sizes, 75))
    bridge = max(2, min(12, round(scale * 0.35)))
    grouped = np.split(active, np.flatnonzero(np.diff(active) > bridge + 1) + 1)
    result = []
    for group in grouped:
        a, b = int(group[0]), int(group[-1]) + 1
        cols = np.flatnonzero(visible[a:b].any(axis=0))
        left, right = int(cols[0]), int(cols[-1]) + 1
        if b - a >= 3 and right - left >= 2:
            result.append((left, a, right, b))
    return result


class Reader:
    def __init__(self, net, circuit, gamma=1.0):
        self.net = net
        self.circuit = circuit
        check(0.1 <= gamma <= 4, "invalid contrast")
        self.levels = np.rint(255 * (np.arange(256, dtype=np.float64) / 255) ** gamma).astype(
            np.uint8
        )

    @torch.inference_mode()
    def acquire(self, images):
        signals = []
        totals = []
        for image in images:
            signal, spikes = self.circuit.sense(self.levels[image])
            signals.append(signal)
            totals.append(spikes)
        sizes = [math.ceil(len(x) / STRIDE) for x in signals]
        batch = np.zeros((len(signals), max(map(len, signals)), 2 * HEIGHT), dtype=np.int8)
        for i, x in enumerate(signals):
            batch[i, : len(x)] = x
        values = self.net.states(torch.from_numpy(batch), torch.tensor(sizes)).numpy()
        results = []
        for h, n, x, spikes in zip(values, sizes, signals, totals, strict=True):
            state = h[:n]
            top, gap, pulses, clipped = self.circuit.emit(state)
            emitted = pulses != 0
            text = normal(decode(pulses))
            floats = self.net.motor(torch.from_numpy(state)).numpy()
            changed = int((top != floats.argmax(axis=1)).sum())
            selected = gap[emitted]
            results.append(
                dict(
                    text=text,
                    columns=len(x),
                    spikes=spikes,
                    ticks=n,
                    pulses=int(emitted.sum()),
                    clipped=clipped,
                    changed=changed,
                    ties=int((gap == 0).sum()),
                    weakest=int(selected.min()) if len(selected) else None,
                )
            )
        return results

    def scan(self, page):
        ink = foreground(page)
        rects = segments(ink)
        check(len(rects) <= 2048, "too many text rows")
        lines = []
        counts = Counter()
        text = ""
        for pos in range(0, len(rects), 12):
            boxes = rects[pos : pos + 12]
            images = [strip(ink.crop(box)) for box in boxes]
            for box, row in zip(boxes, self.acquire(images), strict=True):
                value = row.pop("text")
                weak = row.pop("weakest")
                counts.update(row)
                if value:
                    text += " " if text else ""
                    lines.append(
                        dict(
                            box=list(box), start=len(text), end=len(text) + len(value), weakest=weak
                        )
                    )
                    text += value
        return dict(text=text, lines=lines, detected=len(rects), metrics=dict(counts))


def pages(binary, folder, rule, images, out, threads=2, gamma=1.0):
    torch.set_num_threads(threads)
    net = model(folder)
    check(read(rule) == projection(net)[0], "wrong motor parameters")
    source = sorted(images.glob("*.png"))
    check(source, "no images")
    results = {}
    clock = time.monotonic()
    with bridge(binary, rule) as native:
        reader = Reader(net, native, gamma)
        for i, path in enumerate(source, 1):
            item = reader.scan(grayscale(path))
            item["sha"] = sha256(path.read_bytes()).hexdigest()
            results[path.stem] = item
            if i % 50 == 0 or i == len(source):
                print(images.name, i, len(source), round(time.monotonic() - clock, 2), flush=True)
    write(out, results)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "folder", "rule", "images", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--gamma", type=float, default=1.0)
    pages(**vars(p.parse_args()))
