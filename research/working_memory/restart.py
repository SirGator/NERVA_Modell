"""Cross process boundaries while waiting and during serial output."""

import argparse
from pathlib import Path
from .capture import process, canonical
from .stimuli import Display, read, require, write, digest
from .model import signals, simulate, traces


def run(binary, dev, policy, out):
    spec = read(dev / "plan.json")
    display = Display(spec["font"])
    path = dev / "observed.jsonl"
    original = list(traces(path))
    active = simulate(signals(path), spec["n"], read(policy))["population"]
    chosen = next(
        t
        for t in spec["tasks"]
        if active[t["cue"] + 1]["output"] is not None and active[t["cue"] + 1]["stored"] > 0
    )
    cuts = [0, chosen["cue"] - 1, chosen["cue"] + 2, chosen["end"]]

    def segment(lo, hi, load, save):
        rows = []
        with process(binary, spec["n"], spec["core"], policy, load, save) as step:
            for i in range(lo, hi):
                ppm = display.render(*spec["frames"][i])
                row = step(ppm)
                require(row["response"] == active[i], f"independent replay at {i}")
                initial = original[i]
                require(digest(ppm) == initial["image"], "changed stimulus")
                for a, b in zip(row["bins"], initial["bins"], strict=True):
                    for key in ("receptors", "population"):
                        require(a[key] == b[key], "changed projection")
                row["image"] = initial["image"]
                rows.append(canonical(row))
                require(
                    rows[-1].pop("response") == active[i] and rows[-1] == canonical(initial),
                    "core mismatch",
                )
        return rows

    path1 = out / "whole.state"
    baseline = segment(0, cuts[-1], None, path1)
    prior = None
    resumed = []
    for lo, hi in zip(cuts[:-1], cuts[1:], strict=True):
        dest = out / (str(hi) + ".state")
        resumed.extend(segment(lo, hi, prior, dest))
        prior = dest
    require(resumed == baseline, "unequal transitions")
    for suffix in ("", ".working"):
        require(
            Path(str(path1) + suffix).read_bytes() == Path(str(prior) + suffix).read_bytes(),
            "different endpoint",
        )
    # Refuse to pair a valid saved memory with another clock or a corrupted payload.
    import subprocess

    for name, payload in [
        ("wrong", Path(str(out / (str(cuts[1]) + ".state")) + ".working").read_bytes()),
        ("damaged", Path(str(path1) + ".working").read_bytes()[:-1]),
    ]:
        path = out / (name + ".state")
        path.hardlink_to(path1)
        Path(str(path) + ".working").write_bytes(payload)
        proc = subprocess.run(
            [binary, str(spec["n"]), str(spec["core"]), path, "-", policy],
            capture_output=True,
            text=True,
            input="",
        )
        require(proc.returncode != 0 and "working memory" in proc.stderr, "accepted mismatch")
    write(
        out / "restart.json",
        dict(
            cuts=cuts,
            endpoint=digest(path1.read_bytes()),
            trace=digest(Path(str(path1) + ".working").read_bytes()),
            interrupted=[active[i - 1] for i in cuts[1:-1]],
        ),
    )
    print("verified cuts", cuts, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "dev", "policy", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
