"""Cross wiring and timing in two side regions. Hold core, eyes and motor connections fixed."""

import json
from argparse import ArgumentParser
from pathlib import Path

from .graph_audit import audit, inspect
from .measures import describe
from .recruitment import ordered
from .regional_learning import REVISION, circuit
from .relay import layout, variant
from .survey import SHAPES
from .trials import assemble, collect, read, verify, write

SEEDS = list(range(29054, 29062))
DELAY = ("uniform", "split", "reverse", "interleaved")
FIRM = (0.510, 0.09, 0.035, 0.005)
WEAK = (0.390, 0.03, 0.016, 0.002)


def combination(
    route="via",
    timing="uniform",
    left="mixed",
    right="mixed",
    all_paths=False,
    ports="relay",
    **changes,
):
    shape = ["mixed", "mixed", left, right]
    options = {"route": route, "timing": timing, "tissue": shape, "ports": ports}
    design = (
        layout(**options) if all_paths else circuit("core", "side", "inward", "peer", **options)
    )
    return variant(*(WEAK if all_paths else FIRM), circuit=design, **changes)


def designs():
    result = {}
    for unrestricted in (False, True):
        group = "weak" if unrestricted else "firm"
        for timing in DELAY:
            result[f"{group}-{timing}"] = combination(timing=timing, all_paths=unrestricted)
        for route in ("separate", "cycle", "pairs"):
            result[f"{group}-{route}"] = combination(route, all_paths=unrestricted)
        result[f"{group}-direct"] = combination(ports="core", all_paths=unrestricted)
        result[f"{group}-frozen"] = combination(all_paths=unrestricted, frozen=True)
        for shape in ("loop", "center"):
            result[f"{group}-{shape}-split"] = combination(
                timing="split", right=shape, all_paths=unrestricted
            )
    for shape in SHAPES:
        result[f"firm-{shape}"] = combination(right=shape)
        result[f"firm-first-{shape}"] = combination(left=shape)
    for timing in DELAY:
        result["joint-" + timing] = combination(left="center", right="loop", timing=timing)
    return result


def graph_check(binary, seed, variants, reference="firm-uniform"):
    data = {}
    for k, spec in variants.items():
        x = inspect(binary, seed, spec["layout"])
        if x["seed"] != seed or any(x["layout"][q] != v for q, v in spec["layout"].items()):
            raise ValueError("different layout requested")
        data[k] = audit(x)
    for k, row in data.items():
        config = variants[k]["layout"]
        base = data[reference]
        for field in ("sensory", "signs"):
            if row[field] != base[field]:
                raise ValueError("changed contact signs or retinal input")
        if config["ports"] == "relay" and row["motor"] != base["motor"]:
            raise ValueError("changed outgoing contacts")
        if config["route"] == "via" and row["bridges"] != base["bridges"]:
            raise ValueError("changed bridges")
        if set(config["tissue"]) == {"mixed"} and row["local"] != base["local"]:
            raise ValueError("changed local graph")
        expected = {"pairs": 0, "separate": 2}.get(config["route"], 4)
        if row["output_paths"] != expected:
            raise ValueError("unintended alternative route")
        if config["timing"] != "uniform" and row["delay_counts"] != {
            "240": 720,
            "600": 4320,
            "960": 720,
        }:
            raise ValueError("changed delay histogram")
    return data


def check(data):
    variants = ordered(designs())
    verify(data, SEEDS, variants, revision=REVISION)
    for row in data:
        if "-pairs-" in row["description"]["name"]:
            for r in row["records"]:
                if any(
                    any(p["motor"]) or any(p["spikes"][2:])
                    for m in r["response"]["series"]
                    for p in m["responses"]
                ):
                    raise ValueError("unexpected path from the sensor to the disconnected readout")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--binary", type=Path)
    p.add_argument("--folder", type=Path)
    p.add_argument("--jobs", type=int, default=5)
    args = p.parse_args()
    if bool(args.binary) != bool(args.folder):
        p.error("supply both binary and cache directory")
    if args.binary:
        graphs = {str(s): graph_check(args.binary, s, designs()) for s in SEEDS}
        write(args.archive.with_name("regional-graphs.json.gz"), graphs)
        variants = ordered(designs())
        print(
            json.dumps(
                collect(args.binary, args.folder, SEEDS, variants, args.jobs, revision=REVISION)
            ),
            flush=True,
        )
        write(args.archive, assemble(args.folder, SEEDS, variants, revision=REVISION))
    data = read(args.archive)
    check(data)
    for result in describe(data):
        print(json.dumps(result), flush=True)
