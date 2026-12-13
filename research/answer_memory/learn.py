"""Train the same writer with both traces or the fast trace alone."""

import argparse
import math
from pathlib import Path
import random
import time
from statistics import mean

from safetensors.torch import save_file, load_file
import torch
from torch.nn import functional as F
from binding_reader import data
from . import writer, encode, decode, measure

EPOCHS = 24
BATCH = 96
RATE = 0.0012


def restore(folder, device="cpu"):
    fit = data.read(folder / "fit.json")
    file = folder / "writer.safetensors"
    data.check(
        data.digest(file) == fit["weights"] and fit["encoder"] == data.BASE, "changed writer"
    )
    net = writer.Writer(fit["lex"], fit["vocab"])
    net.load_state_dict(load_file(file))
    return net.to(device).eval(), fit


def train(raw, base, folder, out, mode, seed, device="cpu"):
    start = time.monotonic()
    encode.prepare(device)
    torch.manual_seed(seed)
    data.check(mode in ("both", "short") and seed in writer.SEEDS, "unknown protocol")
    rows, lex, counts, features = encode.restore(raw, base, folder)
    n = counts["real"] + counts["synthetic"]
    stop = n + counts["dev"]
    train = rows[:n]
    dev = rows[n:stop]
    vocab = writer.identities(train)
    net = writer.Writer(lex, vocab).to(device)
    params = sum(v.numel() for v in net.parameters())
    initial = data.digest(folder / "material.json")
    print("init", mode, seed, params, len(lex), len(vocab), len(train), len(dev), flush=True)
    inputs, teacher = writer.pack(train, features[:n], lex, vocab, device, train=True)
    held, _ = writer.pack(dev, features[n:stop], lex, vocab, device)
    opt = torch.optim.AdamW(net.parameters(), lr=RATE, weight_decay=0.01, fused=device == "cuda")
    hist = []
    best = -1
    order = list(range(n)) + list(range(counts["real"])) * 2
    batches = math.ceil(len(order) / BATCH)
    for epoch in range(1, EPOCHS + 1):
        ids = order.copy()
        random.Random(seed + epoch).shuffle(ids)
        net.train()
        losses = []
        for j, pos in enumerate(range(0, len(ids), BATCH)):
            frac = epoch - 1 + (j + 1) / batches
            lr = RATE * (
                frac if frac <= 1 else 0.55 + 0.45 * math.cos(math.pi * (frac - 1) / (EPOCHS - 1))
            )
            for group in opt.param_groups:
                group["lr"] = lr
            idx = torch.tensor(ids[pos : pos + BATCH], device=device)
            batch = tuple(x.index_select(0, idx) for x in inputs)
            y = teacher.index_select(0, idx)
            opt.zero_grad(set_to_none=True)
            logits = net(batch, y, mode)
            loss = F.cross_entropy(logits.flatten(0, 1), y.flatten())
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0, error_if_nonfinite=True)
            opt.step()
            losses.append(loss.detach())
        net.eval()
        actions, raws = decode.generate(net, held, mode)
        guesses = [
            decode.present(r, lex, a, p, True) for r, a, p in zip(dev, actions, raws, strict=True)
        ]
        values = [measure.score(v["sentence"], r.target) for v, r in zip(guesses, dev, strict=True)]
        stats = {k: mean(x[k] for x in values) for k in ("chrf", "ordered", "exact")}
        stats.update(
            epoch=epoch,
            loss=float(torch.stack(losses).mean()),
            ended=sum(x["ended"] for x in guesses),
        )
        hist.append(stats)
        if stats["chrf"] > best:
            best = stats["chrf"]
            file = out / "writer.part"
            save_file(net.state_dict(), file)
            file.replace(out / "writer.safetensors")
        print(
            "epoch",
            mode,
            seed,
            epoch,
            round(stats["loss"], 4),
            round(100 * stats["chrf"], 2),
            round(100 * stats["ordered"], 2),
            stats["ended"],
            round(time.monotonic() - start, 1),
            flush=True,
        )
    chosen = max(hist, key=lambda x: x["chrf"])
    data.write(
        out / "fit.json",
        dict(
            version=1,
            encoder=data.BASE,
            mode=mode,
            seed=seed,
            params=params,
            lex=lex,
            vocab=vocab,
            history=hist,
            chosen=chosen["epoch"],
            material=initial,
            weights=data.digest(out / "writer.safetensors"),
        ),
    )
    print("chosen", mode, seed, chosen, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("raw", "base", "folder", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("mode", choices=("both", "short"))
    p.add_argument("seed", type=int)
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    train(**vars(p.parse_args()))
