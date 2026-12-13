"""Recheck the comparison with the same legal sequence search on the two frozen encoders."""

import argparse
from hashlib import file_digest
from pathlib import Path
import numpy as np
import torch
from tokenizers import BertWordPieceTokenizer
from safetensors.torch import load_file
from capability_lab.experiment import read, save, check, signature
from corroboration.evaluate import read as load, write
from .reference import Joint, REVISION, tokens, batch_tensor
from .corpus import block, complete
from .signals import extract
from .integration import priority


@torch.inference_mode()
def values(base, folder, pair, lines, names, device):
    net = Joint(base, 1 + 2 * len(names))
    net.load_state_dict(load_file(folder / "joint.safetensors"), strict=True)
    net.to(device).eval()
    intents, words = [], []
    for i in range(0, len(lines), 32):
        batch = list(range(i, min(i + 32, len(lines))))
        a, b = net(*batch_tensor(pair, batch, device))
        check(bool(torch.isfinite(a).all() and torch.isfinite(b).all()), "nonfinite output")
        intents.extend(a.argmax(-1).tolist())
        words.extend(
            row[: len(lines[k].terms)] for k, row in zip(batch, b.cpu().numpy(), strict=True)
        )
    return intents, np.concatenate(words).astype(np.float64)


def normalize(m):
    pair = np.partition(m, -2, axis=1)[:, -2:]
    scale = float(np.median(pair[:, 1] - pair[:, 0]))
    check(scale > 0 and np.isfinite(scale), "invalid scale")
    return scale


def decoded(lines, results, names, scales, setting):
    (c, a), (_, b) = results
    p = setting["mix"]
    scores = (1 - p) * (a / scales[0]) + p * (b / scales[1])
    scores[:, 0] += setting["offset"]
    n = scores.shape[1]
    return extract(lines, c, names, scores, np.zeros((n + 1, n)))


def run(data, base, first, second, mixed, out, device, calibration):
    torch.manual_seed(14003)
    torch.set_num_threads(3)
    torch.use_deterministic_algorithms(True)
    if device == "cuda":
        torch.cuda.set_per_process_memory_fraction(0.42)
    check((base / "revision").read_text().strip() == REVISION, "wrong encoder")
    tok = BertWordPieceTokenizer(str(base / "vocab.txt"), lowercase=False, strip_accents=False)
    dev = calibration is None
    lines, intents, truth = block(data, "validation" if dev else "test", dev)
    source = signature([(q.key, q.text) for q in lines])
    pair = tokens(tok, lines)
    results, local, digests = [], [], []
    names = None
    for folder in (second, first):
        meta = load(folder / "development.json")
        if names is None:
            names = meta["roles"]
        check(
            meta["roles"] == names and meta["intents"] == intents and meta["base"] == REVISION,
            "different labels",
        )
        with (folder / "joint.safetensors").open("rb") as f:
            digest = file_digest(f, "sha256").hexdigest()
        digests.append(digest)
        c, m = values(base, folder, pair, lines, names, device)
        results.append((c, m))
        answers = extract(lines, c, names, m, [])
        local.append(answers)
        if dev:
            check(
                complete(lines, answers, truth) == meta["chosen"]["complete"],
                "changed validation output",
            )
        else:
            saved = read(folder / "reference.json.gz")
            check(
                saved["inputs"] == source
                and saved["answers"] == answers
                and saved["model"] == digest,
                "changed test output",
            )
    if dev:
        baseline = complete(lines, local[0], truth)
        check(baseline > complete(lines, local[1], truth), "different baseline")
        scales = [normalize(m) for _, m in results]
        grid = []
        for mix in (0, 0.25, 0.5, 0.75, 1):
            for offset in (-0.25, -0.125, 0, 0.125, 0.25):
                setting = dict(mix=mix, offset=offset)
                answers = decoded(lines, results, names, scales, setting)
                grid.append(dict(**setting, complete=complete(lines, answers, truth)))
        best = min(grid, key=priority)
        chosen = best if best["complete"] > baseline else dict(complete=baseline)
        config = dict(
            roles=names,
            models=digests,
            scales=scales,
            grid=grid,
            one=min((r for r in grid if not r["mix"]), key=priority),
            both=best,
            chosen=chosen,
        )
        write(out / "development.json", config)
        print("chosen", chosen, "one", config["one"], "scales", scales)
        return
    config = load(calibration / "development.json")
    check(config["models"] == digests and config["roles"] == names, "changed calibration")
    variants = {
        "grammar": dict(mix=0, offset=0),
        "single_bias": config["one"],
        "dual_bias": config["both"],
    }
    extra = {k: decoded(lines, results, names, config["scales"], v) for k, v in variants.items()}
    chosen = extra["dual_bias"] if "mix" in config["chosen"] else local[0]
    doc = read(mixed / "transfer.json.gz")
    check(doc["inputs"] == source, "changed inputs")
    doc["answers"].update(extra)
    save(out / "transfer.json.gz", doc)
    save(out / "reference.json.gz", dict(inputs=source, answers=chosen, model=signature(config)))
    write(out / "development.json", config)
    print("sealed", len(lines))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("data", "base", "first", "second", "mixed", "out"):
        p.add_argument(key, type=Path)
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    p.add_argument("--calibration", type=Path)
    run(**vars(p.parse_args()))
