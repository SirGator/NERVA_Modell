"""Only frozen parameters, candidate questions and the memory contents enter the reader."""

import argparse
from pathlib import Path

from passage_memory import corpus as c, encode
from document_memory import corpus as files
from . import native


MODES = ("exact", "always", "cos", "mixed", "learned")


def gate(path, binary):
    plan = files.read(path)
    c.check(
        plan["version"] == 1
        and plan["encoder"] == encode.FILES
        and plan["binary"] == native.digest(binary),
        "Falsche Schaltung oder anderer Sprachencoder.",
    )
    return plan["rules"]


def infer(binary, plan, bank):
    rules = gate(plan, binary)
    events = bank["events"]
    vals = native.score(binary, [e["x"] for e in events], rules["learned"]["weights"])
    out = []
    for item, s in zip(events, vals, strict=True):
        item = dict(item, learned=s)
        choices = {k: native.decide(item, k, rules.get(k, {}).get("cut")) for k in MODES}
        responses = {
            k: bank["responses"][idx] if idx is not None else None for k, idx in choices.items()
        }
        out.append(dict(potential=s, choices=choices, responses=responses))
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "plan", "bank", "out"):
        p.add_argument(name, type=Path)
    opt = p.parse_args()
    readings = infer(opt.binary, opt.plan, files.read(opt.bank))
    files.write(opt.out, readings)
    print("read", len(readings), flush=True)
