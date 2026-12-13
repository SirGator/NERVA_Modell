"""Fit matched answer readers. Only training and development examples enter."""

import argparse
import math
from pathlib import Path
import random
import time

import torch
from safetensors.torch import save_file
from passage_memory import measure
from . import data, network

SEED = 11301
BATCH = 24
EPOCHS = 3
RATE = 3e-5


def setup(device):
    torch.set_num_threads(2)
    torch.manual_seed(SEED)
    torch.use_deterministic_algorithms(True)
    if device == "cuda":
        data.check(
            torch.cuda.is_available() and torch.cuda.is_bf16_supported(), "BF16 GPU unavailable"
        )
        torch.cuda.set_per_process_memory_fraction(0.50)
        torch.backends.cuda.matmul.allow_tf32 = False


def blocks(fit, epoch):
    rng = random.Random(SEED + epoch)
    order = sorted(range(len(fit)), key=lambda i: len(fit[i][0].ids) + rng.uniform(-20, 20))
    batches = [order[i : i + BATCH] for i in range(0, len(order), BATCH)]
    rng.shuffle(batches)
    return batches


def rate(step, total):
    peak = math.ceil(total * 0.1)
    return RATE * min(step / peak, (total - step + 1) / (total - peak + 1))


@torch.inference_mode()
def development(net, rows, windows, device, paired, *, decay=True):
    net.eval()
    order = sorted(
        [(i, k, w) for i, ws in enumerate(windows) for k, w in enumerate(ws)],
        key=lambda p: len(p[2].ids),
    )
    best = [None for _ in rows]
    predictions = [None for _ in rows]
    for first in range(0, len(order), 8):
        batch = order[first : first + 8]
        inputs, valid = network.pack([w for _, _, w in batch], device)
        scores = network.scores(net(*inputs), valid, paired, decay=decay)
        null = scores[:, 0, 0].clone()
        scores[:, 0, 0] = -1e5
        size = scores.size(-1)
        value, where = scores.flatten(1).max(1)
        for (i, k, w), mark, score in zip(
            batch, where.tolist(), (value - null).tolist(), strict=True
        ):
            left, right = divmod(mark, size)
            a, b = left - w.begin, right - w.begin
            data.check(0 <= a <= b < w.size and math.isfinite(score), "invalid dev choice")
            rank = (-score, k, a, b)
            if best[i] is None or rank < best[i]:
                best[i] = rank
                text = rows[i].prompt.context[w.offsets[a][0] : w.offsets[b][1]]
                predictions[i] = measure.credit(text, rows[i].targets)
    return measure.mean(predictions)


def save_weights(net, out):
    dest = out / "reader.safetensors"
    temp = out / "reader.part"
    save_file(net.state_dict(), str(temp))
    temp.replace(dest)


def optimizer(net, device):
    decay, no_decay = [], []
    for p in net.parameters():
        (no_decay if p.ndim == 1 else decay).append(p)
    return torch.optim.AdamW(
        [dict(params=decay, weight_decay=0.01), dict(params=no_decay, weight_decay=0.0)],
        lr=RATE,
        eps=1e-8,
        fused=device == "cuda",
    )


def learning_pass(net, opt, fit, epoch, device, paired, micro, *, decay=True):
    net.train()
    batches = blocks(fit, epoch)
    start = time.monotonic()
    total = 0.0
    seen = 0
    for j, group in enumerate(batches, 1):
        lr = rate((epoch - 1) * len(batches) + j, len(batches) * EPOCHS)
        for params in opt.param_groups:
            params["lr"] = lr
        opt.zero_grad(set_to_none=True)
        for first in range(0, len(group), micro):
            subset = [fit[i] for i in group[first : first + micro]]
            windows, labels = zip(*subset, strict=True)
            inputs, valid = network.pack(windows, device)
            with torch.autocast(device_type=device, dtype=torch.bfloat16, enabled=device == "cuda"):
                x = net(*inputs)
            loss = network.objective(
                x, valid, torch.tensor(labels, device=device), paired, decay=decay
            )
            (loss * (len(subset) / len(group))).backward()
            total += float(loss.detach()) * len(subset)
            seen += len(subset)
        norm = torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0, error_if_nonfinite=True)
        opt.step()
        if j in (1, 5, 20, len(batches)) or j % 40 == 0:
            allocated = torch.cuda.max_memory_allocated() // (2**20) if device == "cuda" else 0
            print(
                "step",
                epoch,
                j,
                len(batches),
                round(time.monotonic() - start, 1),
                round(total / seen, 4),
                round(float(norm), 2),
                allocated,
                flush=True,
            )
    data.check(seen == len(fit), "missing windows")
    return total / seen


def learn(base, model, out, mode, device="cuda", micro=6):
    setup(device)
    data.check(0 < micro <= BATCH and BATCH % micro == 0, "microbatch")
    start = time.monotonic()
    fit, dev, windows = data.training(base, model)
    print("windows", len(fit), sum(map(len, windows)), len(dev), flush=True)
    net = network.Reader()
    net.initialize(model / "model.safetensors")
    params = sum(p.numel() for p in net.parameters())
    print("parameters", params, device, micro, flush=True)
    net.to(device)
    opt = optimizer(net, device)
    data.check(mode in ("additive", "paired", "held"), "unknown training condition")
    paired = mode != "additive"
    decay = mode != "held"
    history = []
    checkpoint = out / "resume.pt"
    control = dict(
        mode=mode,
        seed=SEED,
        batch=BATCH,
        micro=micro,
        device=device,
        epochs=EPOCHS,
        params=params,
        rate=RATE,
        base=data.BASE,
        times=network.TIMES,
    )
    if checkpoint.exists():
        state = torch.load(checkpoint, map_location="cpu", weights_only=True)
        data.check(
            state["control"] == control
            and data.digest(out / "reader.safetensors") == state["best"],
            "changed checkpoint",
        )
        net.load_state_dict(state["network"])
        opt.load_state_dict(state["optimizer"])
        history = state["history"]
        torch.set_rng_state(state["rng"])
        if device == "cuda":
            torch.cuda.set_rng_state(state["gpu"])
        del state
    for epoch in range(len(history) + 1, EPOCHS + 1):
        loss = learning_pass(net, opt, fit, epoch, device, paired, micro, decay=decay)
        metrics = development(net, dev, windows, device, paired, decay=decay)
        if not history or metrics["f1"] > max(x["dev"]["f1"] for x in history):
            save_weights(net, out)
        history.append(dict(epoch=epoch, loss=loss, dev=metrics))
        print("dev", history[-1], round(time.monotonic() - start, 2), flush=True)
        state = dict(
            control=control,
            network=net.state_dict(),
            optimizer=opt.state_dict(),
            history=history,
            best=data.digest(out / "reader.safetensors"),
            rng=torch.get_rng_state(),
            gpu=torch.cuda.get_rng_state() if device == "cuda" else None,
        )
        temp = out / "resume.part"
        torch.save(state, temp)
        temp.replace(checkpoint)
    chosen = max(history, key=lambda r: r["dev"]["f1"])
    data.write(
        out / "fit.json",
        dict(
            **control,
            history=history,
            chosen=chosen["epoch"],
            weights=data.digest(out / "reader.safetensors"),
        ),
    )
    print("selected", chosen, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "model", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("mode", choices=("paired", "additive", "held"))
    p.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    p.add_argument("--micro", type=int, default=6)
    learn(**vars(p.parse_args()))
