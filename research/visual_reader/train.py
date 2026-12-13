"""Offline CTC fit. Only synthetic strips and their labels are used."""

import argparse
from pathlib import Path
import math
import time
import numpy as np
from rapidfuzz.distance import Levenshtein
import torch
import torch.nn.functional as F
from .image import STRIDE, ALPHABET, check, decode, read, write
from .temporal import SIGNALS, Temporal, events, collapse


def load(root, part):
    check(read(root / "set.json")["alphabet"] == ALPHABET, "changed label set")
    files = sorted(root.glob(part + "-*.npz"))
    x, y, lens = [], [], []
    for file in files:
        with np.load(file, allow_pickle=False) as p:
            x.append(p["x"])
            y.append(p["y"])
            lens.append(p["lens"])
    return np.concatenate(x), np.concatenate(y), np.concatenate(lens)


def batches(data, batch, rng):
    x, y, lens = data
    size = lens[:, 0]
    groups = np.argsort(size if rng is None else size + rng.integers(-15, 16, len(x)))
    rows = [groups[j : j + batch] for j in range(0, len(groups), batch)]
    if rng is not None:
        rng.shuffle(rows)
    for indices in rows:
        t, label_lengths = lens[indices].T
        steps = (t + STRIDE - 1) // STRIDE
        inp = events(x[indices, : t.max()])
        yield (
            torch.from_numpy(inp),
            torch.tensor(steps, dtype=torch.long),
            torch.tensor(y[indices], dtype=torch.long),
            torch.tensor(label_lengths, dtype=torch.long),
        )


@torch.inference_mode()
def validate(net, development, batch):
    net.eval()
    dist = 0
    letters = 0
    exact = 0
    for x, t, y, label_lengths in batches(development, batch, None):
        predicted = net(x, t).argmax(-1).numpy()
        for row, size, target, count in zip(
            predicted, t.tolist(), y.numpy(), label_lengths.tolist(), strict=True
        ):
            text = collapse(row[:size])
            expected = decode(target[:count])
            dist += Levenshtein.distance(text, expected)
            letters += len(expected)
            exact += int(text == expected)
    return dict(
        cer=dist / letters, edits=dist, total=letters, exact=exact, lines=len(development[0])
    )


def fit(root, out, epochs=8, batch=64, seed=10103, threads=5, signals="both"):
    torch.set_num_threads(threads)
    torch.set_num_interop_threads(1)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True)
    rng = np.random.default_rng(seed)
    start = time.monotonic()
    training = load(root, "fit")
    dev = load(root, "dev")
    net = Temporal(signals)
    print(
        "counts",
        sum(p.numel() for p in net.parameters()),
        len(training[0]),
        len(dev[0]),
        flush=True,
    )
    opt = torch.optim.AdamW(net.parameters(), lr=0.002, weight_decay=0.002)
    iters = math.ceil(len(training[0]) / batch) * epochs
    schedule = torch.optim.lr_scheduler.OneCycleLR(
        opt, max_lr=0.003, div_factor=8.0, final_div_factor=8.0, total_steps=iters, pct_start=0.1
    )
    history = []
    step = 0
    elapsed = 0.0
    best = float("inf")
    for ep in range(epochs):
        net.train()
        losses = []
        for x, t, y, label_lengths in batches(training, batch, rng):
            opt.zero_grad(set_to_none=True)
            probs = net(x, t).log_softmax(-1)
            loss = F.ctc_loss(probs.transpose(0, 1), y, t, label_lengths)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 5.0, error_if_nonfinite=True)
            opt.step()
            schedule.step()
            step += 1
            losses.append(loss.item())
            if step in (1, 10, 50) or step % 200 == 0:
                now = time.monotonic() - start
                print(
                    step,
                    iters,
                    round(float(np.mean(losses[-50:])), 5),
                    round(now, 2),
                    round(now - elapsed, 2),
                    flush=True,
                )
                elapsed = now
        result = validate(net, dev, batch)
        result["epoch"] = ep + 1
        print("dev", result, flush=True)
        history.append(result)
        if result["edits"] < best:
            best = result["edits"]
            tmp = out / "best.part"
            with tmp.open("xb") as f:
                torch.save(net.state_dict(), f)
            tmp.replace(out / "best.pt")
            chosen = ep + 1
    write(
        out / "fit.json",
        dict(
            history=history,
            chosen=chosen,
            seed=seed,
            params=sum(p.numel() for p in net.parameters()),
            alphabet=ALPHABET,
            signals=signals,
        ),
    )
    print("complete", chosen, round(time.monotonic() - start, 2), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--epochs", type=int, default=8)
    p.add_argument("--threads", type=int, default=5)
    p.add_argument("--signals", choices=SIGNALS, default="both")
    fit(**vars(p.parse_args()))
