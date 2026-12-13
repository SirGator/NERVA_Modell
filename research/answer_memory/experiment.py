"""Generate all sentences with native feedback. No full-sentence labels enter the decoder."""

import argparse
from pathlib import Path
import time

from binding_reader import data
from . import decode, encode, learn, sources, writer


def protocols(name):
    for seed in writer.SEEDS if name == "real" else writer.SEEDS[:1]:
        for trained in ("both", "short"):
            yield f"{trained}-{seed}", trained, seed, trained, True
    if name in ("real", "known", "novel", "xquad"):
        for trial in ("short", "slow", "clear", "unguarded"):
            guard = trial != "unguarded"
            yield trial, "both", writer.SEEDS[0], trial if guard else "both", guard


def infer(raw, base, path, prior, folder, model, trained, binary, out, device="cpu"):
    start = time.monotonic()
    encode.prepare(device)
    enc = encode.Encoder(model, device)
    groups = sources.groups(raw, base, path, prior, folder)
    banks = {}
    with decode.bridge(binary) as proc:
        for name, rows in groups.items():
            dest = out / name
            dest.mkdir()
            data.check(
                all(not r.target and not r.plan and not r.contexts for r in rows), "unblinded"
            )
            features = enc.features([r.prompt for r in rows])
            for label, mode, seed, condition, guard in protocols(name):
                slot = f"{mode}-{seed}"
                if slot not in banks:
                    banks[slot] = learn.restore(trained / slot, device)
                net, fit = banks[slot]
                data.check(fit["seed"] == seed and fit["mode"] == mode, "wrong weights")
                result = decode.write_batch(
                    net,
                    rows,
                    features,
                    fit["lex"],
                    fit["vocab"],
                    condition,
                    proc,
                    guard=guard,
                    device=device,
                )
                data.write(
                    dest / (label + ".json"),
                    dict(
                        inputs=encode.fingerprint(rows),
                        trace=data.digest(binary),
                        weights=fit["weights"],
                        mode=condition,
                        guard=guard,
                        items=result,
                    ),
                )
                print(name, label, len(result), round(time.monotonic() - start, 1), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("raw", "base", "path", "prior", "folder", "model", "trained", "binary", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    infer(**vars(p.parse_args()))
