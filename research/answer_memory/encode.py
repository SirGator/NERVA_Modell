"""Frozen German word representations. The encoder never sees the output plan."""

import argparse
from pathlib import Path
import time
from safetensors.torch import save_file, load_file
import torch

from binding_reader import data, network
from passage_memory.corpus import digest as text_digest
from . import corpus, lessons

WIDTH = network.WIDTH
LAYERS = 8
check = data.check


def prepare(device):
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    if device == "cuda":
        torch.cuda.set_per_process_memory_fraction(0.39)
        torch.backends.cuda.matmul.allow_tf32 = False


class Encoder:
    def __init__(self, model, device):
        self.device = device
        self.tk = data.Tokenizer(model)
        net = network.Reader()
        net.initialize(model / "model.safetensors")
        net.layers = net.layers[:LAYERS]
        self.net = net.eval().to(device)

    def inputs(self, prompt):
        # The first wordpiece represents a question word. A block gets
        # the mean representation of its first 48 evidence wordpieces.
        t = self.tk
        ids = [t.cls]
        seg = [0]
        spans = [(0, 1), (0, 0), (0, 0)]
        budget = (data.LIMIT - 1) // len(prompt.questions) - 50
        for side, (q, a) in enumerate(zip(prompt.questions, prompt.evidence, strict=True)):
            text = q.rstrip().rstrip("?")
            tokens = t.encode(text)
            starts = [i for i in corpus.TOKEN.finditer(text)]
            check(starts, "question contains no words")
            # Long compounds beyond the representable prefix share an
            # unknown vector, with their original character spans intact.
            use = tokens.ids[:budget]
            offsets = tokens.offsets[: len(use)]
            base = len(ids)
            for w in starts:
                idx = next(
                    (k for k, (i, j) in enumerate(offsets) if i < w.end() and j > w.start()), None
                )
                spans.append((0, 0) if idx is None else (base + idx, base + idx + 1))
            ids.extend([*use, t.sep])
            seg.extend([0] * (len(use) + 1))
            block = t.encode(a).ids[:48]
            spans[1 + side] = (len(ids), len(ids) + len(block))
            ids.extend([*block, t.sep])
            seg.extend([1] * (len(block) + 1))
        check(len(ids) <= 512, "encoder length")
        return ids, seg, spans

    @torch.inference_mode()
    def features(self, prompts, batch=64):
        records = [self.inputs(p) for p in prompts]
        order = sorted(range(len(records)), key=lambda i: len(records[i][0]))
        values = [None] * len(records)
        for start in range(0, len(order), batch):
            part = order[start : start + batch]
            length = max(len(records[j][0]) for j in part)

            def tensor(col):
                return torch.tensor(
                    [r[col] + [0] * (length - len(r[col])) for r in (records[j] for j in part)],
                    device=self.device,
                )

            token = tensor(0)
            sizes = torch.tensor([len(records[j][0]) for j in part], device=self.device)
            visible = torch.arange(length, device=self.device)[None, :] < sizes[:, None]
            hidden = self.net.encode(token, tensor(1), visible).cpu()
            for row, i in enumerate(part):
                x = torch.stack(
                    [
                        hidden[row, a:b].mean(0) if a < b else torch.zeros(WIDTH)
                        for a, b in records[i][2]
                    ]
                )
                check(bool(x.isfinite().all()), "nonfinite feature")
                values[i] = x
        return values


def fingerprint(rows):
    return text_digest(repr([(r.key, r.prompt.questions, r.prompt.evidence) for r in rows]))


def material(raw, base):
    fit = corpus.german(raw, base, "fit", labels=True)
    dev = corpus.german(raw, base, "dev", labels=True)
    syn = lessons.samples("fit")
    lex = corpus.lexicon(fit + syn)
    train = [r for r in fit if corpus.actions(r, lex)]
    check(not ({r.group for r in fit} & {r.group for r in dev}), "article overlap")
    check(all(corpus.actions(r, lex) for r in syn), "undecodable lessons")
    rows = train + syn + dev + lessons.samples("dev")
    return (
        rows,
        lex,
        dict(real=len(train), synthetic=len(syn), dev=len(dev), total=len(rows), fit=len(fit)),
    )


def cache(raw, base, model, out, device="cpu"):
    start = time.monotonic()
    prepare(device)
    rows, lex, counts = material(raw, base)
    print("prepared", counts, len(lex), flush=True)
    enc = Encoder(model, device)
    values = enc.features([r.prompt for r in rows])
    features = out / "features.safetensors"
    save_file({"state": torch.cat(values), "sizes": torch.tensor(list(map(len, values)))}, features)
    meta = dict(
        inputs=fingerprint(rows),
        lex=lex,
        counts=counts,
        weights=data.BASE,
        layer=LAYERS,
        features=data.digest(features),
    )
    data.write(out / "material.json", meta)
    print("encoded", len(values), round(time.monotonic() - start, 2), flush=True)


def restore(raw, base, folder):
    rows, lex, counts = material(raw, base)
    meta = data.read(folder / "material.json")
    path = folder / "features.safetensors"
    check(
        meta
        == dict(
            inputs=fingerprint(rows),
            lex=lex,
            counts=counts,
            weights=data.BASE,
            layer=LAYERS,
            features=data.digest(path),
        ),
        "feature provenance",
    )
    values = load_file(path)
    return rows, lex, counts, list(values["state"].split(values["sizes"].tolist()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("raw", "base", "model", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    cache(**vars(p.parse_args()))
