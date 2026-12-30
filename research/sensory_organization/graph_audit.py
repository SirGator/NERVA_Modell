"""Independently count exported contacts, signs and routes before a partition study."""

import json
import subprocess
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from .survey import SEEDS, topologies
from .trials import digest, encode, read, write


def inspect(binary, seed, layout):
    job = {"seed": seed, "layout": layout, "inspect": True}
    return json.loads(subprocess.check_output([binary], input=encode(job) + b"\n"))


def audit(x):
    h = x["layout"]["parts"]
    if h not in (1, 2, 3, 4, 6, 8, 16):
        raise ValueError("unrecognized partition")
    width = 480 // h
    rows = x["internal"]
    retina = x["afferents"]
    motors = x["motor_inputs"]

    def require(ok, message):
        if not ok:
            raise ValueError(message)

    require(
        480 % h == 0 and len(rows) == len(retina) == 480 and len(motors) == 32,
        "wrong compartment sizes",
    )
    require((x["cells"], x["contacts"]) == (640, 11520), "wrong total budget")
    ports = x["layout"].get("ports", "distributed")
    require(ports in ("distributed", "core", "relay"), "unknown ports")
    compact = ports != "distributed"
    if compact:
        require(h == 4, "concentrated ports require four parts")
    inputs = [16] * 240 + [0] * 240 if compact else [8] * 480
    require(
        all(len(r) == len(set(r)) == n for r, n in zip(retina, inputs, strict=True))
        and Counter(i for r in retina for i in r) == {i: 30 for i in range(128)},
        "wrong sensory contacts",
    )
    source = 240 if ports == "relay" else 0
    expected_pool = (
        {i: 2 for i in range(source, source + 240)} if compact else {i: 1 for i in range(480)}
    )
    for start in range(0, 32, 8):
        pool = motors[start : start + 8]
        require(
            all(len(r) == len(set(r)) == 60 and sum(i % 5 == 4 for i in r) == 12 for r in pool)
            and Counter(i for r in pool for i in r) == expected_pool,
            "wrong action contacts",
        )
    require(Counter(i for r in rows for i in r) == {i: 12 for i in range(480)}, "output degree")
    links = [[0] * h for _ in range(h)]
    reciprocal = 0
    reach = [set() for _ in range(h)]
    signs = []
    external = []
    split = x["layout"].get("split_at", 0)
    outbound = Counter()
    inhibitory = Counter()

    def part(i):
        return int(i >= split) if split else i // width

    for t, src in enumerate(rows):
        require(
            len(src) == len(set(src)) == 12 and t not in src, "duplicate, self or missing contact"
        )
        dst = part(t)
        signs.append([i % 5 == 4 for i in src])
        require(signs[-1] == [(t + j) % 5 == 4 for j in range(12)], "misplaced inhibition")
        for i in src:
            origin = part(i)
            if origin != dst:
                outbound[i] += 1
                inhibitory[dst] += int(i % 5 == 4)
            links[origin][dst] += 1
            reach[origin].add(dst)
            reciprocal += int(t in rows[i])
        external.append(sum(part(i) != dst for i in src))
    b = x["layout"]["bridges"]
    timing = x["layout"].get("timing", "uniform")
    require(timing in ("uniform", "split", "reverse", "interleaved", "inverted"), "wrong timing")
    if timing != "uniform" or "delays" in x:
        delays = x.get("delays", [])
        require(len(delays) == 480, "missing delays")
        for t, slots in enumerate(delays):
            arrival = 600
            if t >= 240 and timing != "uniform":
                quick = {
                    "split": t < 360,
                    "reverse": t >= 360,
                    "interleaved": t % 10 < 5,
                    "inverted": t % 10 >= 5,
                }
                arrival = 240 if quick[timing] else 960
            require(slots == [600] * (12 - b) + [arrival] * b, "wrong delay")
    if split:
        require(
            h == 2 and 60 <= split <= 420 and split % 5 == 0 and 0 <= b <= 3, "invalid size ratio"
        )
        for i, group in enumerate((range(split), range(split, 480))):
            quota = 240 * b
            size = len(group)
            require(
                links[i][1 - i] == quota and links[i][i] == 12 * size - quota,
                "different bridge budget",
            )
            require(inhibitory[i] == quota // 5, "incorrect sign among bridges")
            for counts in (outbound, external):
                require(
                    all(quota // size <= counts[j] <= (quota + size - 1) // size for j in group),
                    "unbalanced per-cell exchange",
                )
    elif not x["layout"].get("labels_only"):
        require(external == [b] * 480, "contact quota")
        route = x["layout"]["route"]
        for dst in range(h):
            expected = [0] * h
            expected[dst] = (12 - b) * width
            for j in range(b):
                if route == "pairs":
                    previous = dst ^ 1
                elif route == "via":
                    previous = (dst + 2) % 4 if j % 2 == 0 else 3 - dst
                elif route == "separate":
                    previous = (dst + 2) % 4
                elif route == "cycle":
                    previous = [3, 2, 0, 1][dst]
                elif route == "reciprocal":
                    previous = (dst - (-1) ** j) % h
                elif route == "spread":
                    previous = (dst - 1 - j % (h - 1)) % h
                elif route == "ring":
                    previous = (dst - 1) % h
                else:
                    raise ValueError("unrecognized route")
                expected[previous] += width
            require([r[dst] for r in links] == expected, "wrong direction")
    for middle in range(h):
        for sources in reach:
            if middle in sources:
                sources.update(reach[middle])
    result = {
        "graph": digest(rows),
        "signs": digest(signs),
        "sensory": digest(retina),
        "motor": digest(motors),
        "links": links,
        "cross": sum(external),
        "reachable": sum(map(len, reach)),
        "reciprocal": reciprocal,
        "proposals": x["trades"]["proposed"],
        "accepted": x["trades"]["accepted"],
    }
    if compact:
        result["delays"] = digest(x["delays"])
        result["delay_counts"] = dict(
            sorted(
                (str(k), v) for k, v in Counter(time for row in x["delays"] for time in row).items()
            )
        )
        result["bridges"] = digest([row[12 - b :] for row in rows])
        result["local"] = digest([row[: 12 - b] for row in rows])
        result["output_paths"] = sum(
            i in reach[j] for j in (0, 1) for i in ((2, 3) if ports == "relay" else (0, 1))
        )
    return result


def panel(binary, seed, layouts):
    out = {}
    for name, layout in layouts.items():
        x = inspect(binary, seed, layout)
        if x["seed"] != seed or any(x["layout"][k] != v for k, v in layout.items()):
            raise ValueError("different layout requested")
        out[name] = audit(x)
    for k in ("sensory", "motor", "signs"):
        if len({v[k] for v in out.values()}) != 1:
            raise ValueError(f"{k} changed across internal designs")
    for name, layout in layouts.items():
        if layout.get("labels_only") and out[name]["graph"] != out["h1b0"]["graph"]:
            raise ValueError("nominal partitions changed the reference")
    return out


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--binary", type=Path, required=True)
    args = p.parse_args()
    data = {str(s): panel(args.binary, s, topologies()) for s in SEEDS}
    write(args.archive, data)
    print("verified exported designs", sum(map(len, read(args.archive).values())))
