"""Fit and independently evaluate a fixed modulation of the answer readout."""

import argparse
from pathlib import Path
from capability_lab.experiment import read, save, signature, check
from .pairs import inputs, labels
from .network import fit, batch, reply, save_net, load_net, predicted, WIDTH

MODES = ("blind", "wide", "hash", "bag", "small", "form", "grounded", "compact")
WIDTHS = {k: {"wide": 393216, "compact": 32768}.get(k, WIDTH) for k in MODES}


def codes(folder, part, x, mode):
    if mode in ("blind", "wide"):
        return [0] * len(x)
    doc = read(folder / (part + "_codes.json.gz"))
    check(doc["inputs"] == signature(x), "wrong groups")
    return doc["indices"]["grounded" if mode == "compact" else mode]


def train(binary, data, groups, mode, out):
    x = inputs(data, "train")
    y = labels(data, "train", "targets")
    p = labels(data, "train", "locations")
    c = codes(groups, "train", x, mode)
    net = fit(binary, batch(x, p, c), "read", WIDTHS[mode], y)
    net["mode"] = mode
    save_net(out, "answer", net)


def predict(binary, data, groups, loc, model, part, out):
    x = inputs(data, part)
    net = load_net(model, "answer")
    c = codes(groups, part, x, net["mode"])
    p = predicted(loc, part, x)
    positions = labels(data, part, "locations")
    pred = reply(binary, net, x, p, c)
    supplied = reply(binary, net, x, positions, c)
    save(
        out / (part + "_answers.json.gz"),
        dict(
            digest=signature(x),
            net=signature(net),
            mode=net["mode"],
            codes=signature(c),
            auto=pred,
            given=supplied,
        ),
    )
    print(net["mode"], part, len(x), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in (
        (train, "binary data groups mode out"),
        (predict, "binary data groups loc model part out"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for k in names.split():
            if k in ("mode", "part"):
                cmd.add_argument(k, choices=MODES if k == "mode" else ("dev", "test", "gs"))
            else:
                cmd.add_argument(k, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
