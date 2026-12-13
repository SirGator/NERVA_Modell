"""Blind inference. Addressed characters always come from the supplied paragraph."""

import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import struct
import subprocess
import time

import numpy as np
from safetensors.torch import load_file
import torch

from passage_memory import corpus
from . import data, network
from .data import check

SCALE = 4 * (1 << 40)
HEADER = struct.Struct("<BI")


def restore(folder, device, *, trained_held=False):
    meta = data.read(folder / "fit.json")
    file = folder / "reader.safetensors"
    check(
        meta["weights"] == data.digest(file) and meta["base"] == data.BASE, "changed input weights"
    )
    modes = ("held",) if trained_held else ("additive", "paired")
    check(meta["times"] == list(network.TIMES) and meta["mode"] in modes, "protocol")
    reader = network.Reader()
    reader.load_state_dict(load_file(file))
    return reader.eval().to(device), meta["mode"] != "additive"


def order(windows):
    return sorted(
        ((i, k) for i, ws in enumerate(windows) for k in range(len(ws))),
        key=lambda p: len(windows[p[0]][p[1]].ids),
    )


def encode_frame(value, paired):
    check(
        value.dtype == np.float32
        and value.ndim == 2
        and value.shape[1] == 34
        and 2 <= len(value) <= 513
        and np.isfinite(value).all(),
        "invalid currents",
    )
    return HEADER.pack(int(paired), len(value)) + value.astype("<f4", copy=False).tobytes()


def next_frame(file, paired, size):
    header = file.read(HEADER.size)
    check(header == HEADER.pack(int(paired), size + 1), "frame order")
    block = file.read(34 * (size + 1) * 4)
    check(len(block) == 34 * (size + 1) * 4, "truncated frame")
    return header + block


@contextmanager
def process(binary):
    with subprocess.Popen(
        [str(binary.resolve())], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as p:

        def choose(raw):
            p.stdin.write(raw)
            p.stdin.flush()
            return json.loads(p.stdout.readline())

        try:
            yield choose
            p.stdin.close()
            check(p.stdout.read() == b"" and p.wait() == 0, "native process did not finish")
        finally:
            if p.poll() is None:
                p.terminate()
                p.wait()


@torch.inference_mode()
def frames(net, windows, device, batch, paired):
    todo = order(windows)
    for pos in range(0, len(todo), batch):
        part = todo[pos : pos + batch]
        items = [windows[i][k] for i, k in part]
        inputs, _ = network.pack(items, device)
        raw = net(*inputs).cpu().numpy()
        for (i, k), w, line in zip(part, items, raw, strict=True):
            block = np.concatenate([line[:1], line[w.begin : w.begin + w.size]])
            yield i, k, encode_frame(block, paired)


def present(prompt, w, choice, k):
    a = choice["left"]
    b = choice["right"]
    check(0 <= a <= b < w.size, "invalid endpoint")
    start = w.offsets[a][0]
    end = w.offsets[b][1]
    check(0 <= start < end <= len(prompt.context), "invalid text span")
    return dict(
        start=start,
        end=end,
        answer=prompt.context[start:end],
        window=k,
        margin=choice["value"] - choice["null"],
        gap=choice["gap"],
    )


def select(row, ws, signals, paired):
    check(len(ws) == len(signals) > 0, "incomplete windows")
    answers = {}
    for mode in ("paired", "held", "additive") if paired else ("additive",):
        k = max(range(len(ws)), key=lambda i: signals[i][mode]["value"] - signals[i][mode]["null"])
        answers[mode] = present(row.prompt, ws[k], signals[k][mode], k)
    return dict(
        key=row.key,
        digest=corpus.digest(row.prompt.context),
        question=corpus.digest(row.prompt.question),
        answers=answers,
        records=signals,
    )


def run(rows, windows, paired, binary, stream, file=None, progress=False):
    results = [[None] * len(ws) for ws in windows]
    start = time.monotonic()
    with process(binary) as choose:
        for index, (i, k, raw) in enumerate(stream, 1):
            check(results[i][k] is None, "duplicate response")
            if file is not None:
                file.write(raw)
            info = choose(raw)
            results[i][k] = info
            if progress and index % 200 == 0:
                print(index, round(time.monotonic() - start, 1), flush=True)
    check(all(all(ws) for ws in results), "incomplete responses")
    return [
        select(row, ws, items, paired)
        for row, ws, items in zip(rows, windows, results, strict=True)
    ]


class Engine:
    def __init__(self, model, folder, binary, device="cpu", *, trained_held=False):
        self.tokenizer = data.Tokenizer(model)
        self.net, self.paired = restore(folder, device, trained_held=trained_held)
        self.device = device
        self.binary = binary

    def predict(self, rows, file=None, batch=4, progress=False):
        windows = [self.tokenizer.windows(r.prompt) for r in rows]
        return run(
            rows,
            windows,
            self.paired,
            self.binary,
            frames(self.net, windows, self.device, batch, self.paired),
            file,
            progress,
        )


def infer(
    model,
    folder,
    binary,
    path,
    kind,
    out,
    documents=None,
    device="cpu",
    batch=8,
    trained_held=False,
):
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    if device == "cuda":
        torch.cuda.set_per_process_memory_fraction(0.40)
        torch.backends.cuda.matmul.allow_tf32 = False
    rows = data.examples(path, kind, documents=documents)
    check(all(not x.targets for x in rows), "unexpected labels")
    net = Engine(model, folder, binary, device, trained_held=trained_held)
    transient = out / "currents.part"
    with transient.open("xb") as file:
        results = net.predict(rows, file, batch, True)
    transient.rename(out / "currents.bin")
    payload = dict(kind=kind, paired=net.paired, items=results)
    if trained_held:
        payload["training"] = "held"
    data.write(out / "answers.json", payload)
    print("answered", kind, len(results), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("model", "folder", "binary", "path"):
        p.add_argument(name, type=Path)
    p.add_argument("kind", choices=("dev", "test", "mlqa", "xquad", "image", "extra"))
    p.add_argument("out", type=Path)
    p.add_argument("--documents", type=Path)
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    p.add_argument("--batch", type=int, default=8)
    p.add_argument("--trained-held", action="store_true")
    infer(**vars(p.parse_args()))
