"""First visual threshold crossing on a frozen copy of recipient A, held-out pair index 24."""

import argparse
import json
import os
import subprocess
import tarfile
from collections import defaultdict
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from sensory_model.build import RESEARCH, REVISION

from . import intrinsic_information as pilot
from . import intrinsic_peer as peer
from . import journal
from . import rate_information as rate
from .line_history import read

TARGET = RESEARCH / "target/intrinsic-threshold"
BINARY = TARGET / "release/examples/line_information"
RESULT = Path(__file__).with_name("intrinsic-threshold.json.gz")
MODES = ("visual", "per_target", "global")
INDEX = rate.SIZE


def build():
    TARGET.mkdir(parents=True, exist_ok=True)
    raw = subprocess.check_output(
        ["git", "-C", RESEARCH.parents[1] / "NERVA", "archive", REVISION, "Cargo.toml", "src"]
    )
    with TemporaryDirectory(dir=TARGET, prefix="framework-") as src:
        with tarfile.open(fileobj=BytesIO(raw)) as archive:
            archive.extractall(src, filter="data")
        for action in ("build", "test"):
            subprocess.run(
                [
                    "cargo",
                    "--config",
                    "paths=" + json.dumps([src]),
                    action,
                    "--locked",
                    "--release",
                    "--offline",
                    "--example",
                    "line_information",
                    "--target-dir",
                    TARGET,
                ],
                cwd=RESEARCH,
                env=os.environ | {"NERVA_OBSERVER_FRAMEWORK": REVISION},
                check=True,
            )


def measure(root, pilot_dir):
    directory = pilot_dir.resolve() / str(peer.OFFSET)
    profiles = peer.TARGET / "profiles"
    expected = read(profiles / "panel.json")
    with TemporaryDirectory() as tmp:
        panel, meta, background, images = rate.prepare(root.resolve(), Path(tmp), BINARY)
        manifest = pilot.verify_models(directory, *meta[2:], peer.OFFSET)
        if (
            any(panel[k] != expected[k] for k in panel if k != "binary")
            or expected["source_summary"] != journal.fingerprint(directory / "summary.json")
            or expected["models"] != {k: manifest["hashes"][k] for k in "AB"}
        ):
            raise ValueError("unmatched profiles")
        native = meta[3]["native"]
        request = {
            "checkpoint": str(directory / "A/model.nvm"),
            "donor": str(directory / "B/model.nvm"),
            "offset": peer.OFFSET,
            "feedback": native["last_sent"],
            "blocked": native.get("last_blocked_motion"),
            "background": background,
            "images": images,
            "matched_peer": True,
            "freeze_background": True,
            "visual_controls": True,
            "threshold_pair": INDEX,
        }
        raw = json.loads(subprocess.check_output([BINARY], input=journal.compact(request).encode()))
    ref = read(profiles / "A.json.gz")
    if (
        raw["framework"] != REVISION
        or raw["layout"] != ref["layout"]
        or manifest != pilot.verify_models(directory, *meta[2:], peer.OFFSET)
        or panel["binary"] != journal.fingerprint(BINARY)
    ):
        raise ValueError("changed model or observer")
    (pair,) = raw["pairs"]
    stored = ref["pairs"][INDEX]
    if pair["history"] != stored["history"] or pair["history"] != [0, 0]:
        raise ValueError("background mismatch")
    responses = []
    for side, baseline in zip(pair["responses"], stored["responses"], strict=True):
        audits = {}
        for mode in MODES:
            (row,) = side[mode]["windows"]
            audits[mode] = row.pop("audit")
            if (
                row != baseline[mode]["windows"][0]
                or side[mode]["transfer"] != baseline[mode]["transfer"]
            ):
                raise ValueError("audit changed original observation")
        responses.append(audits)
    journal.store(TARGET / "observations.json.gz", responses)
    return responses


def require(condition):
    if not condition:
        raise ValueError("inconsistent threshold measurement")


def extract(responses):
    panel = read(peer.TARGET / "profiles/panel.json")
    result = {
        "framework": REVISION,
        "pair": INDEX,
        "segment": panel["test_segment"],
        "image": panel["images"][INDEX],
        "models": panel["models"],
        "sides": [],
    }
    for side in responses:
        # Keep every integration up to and including the first spike of each
        # active arm on its first cell, plus all matched events in the controls.
        first = {k: min(side[k]["spikes"], default=None) for k in MODES}
        require(first["global"] is None and all(first[k] for k in MODES[:2]))
        limits = {c: t for t, c in list(first.values())[:2]}
        require(len(limits) == 2)
        compact = {}
        for mode, a in side.items():
            events = a["integrated"]
            require(sorted(r[:2] for r in events if r[-1]) == sorted(a["spikes"]))
            edges = defaultdict(list)
            for edge in a["edges"]:
                edges[edge[2]].append(edge)
            require(set(edges) == set(range(256, 512)) and all(len(e) == 4 for e in edges.values()))
            total = sum(e[4] for e in a["edges"])
            groups = defaultdict(list)
            for t, c, pre, eid, amplitude in a["inputs"]:
                groups[t, c].append([pre, eid, amplitude])
            trace = []
            for t, c, v, current, threshold, refractory, after, hit in events:
                if t <= limits.get(c, -1):
                    trace.append(
                        {
                            "time": t,
                            "cell": c,
                            "before": v,
                            "current": current,
                            "threshold": threshold,
                            "refractory_until": refractory,
                            "after": after,
                            "hit": hit,
                            "inputs": groups[t, c],
                            "edges": edges[c],
                        }
                    )
            compact[mode] = {
                "start": a["start"],
                "first": first[mode],
                "spikes": len(a["spikes"]),
                "integrations": len(events),
                "budget": total,
                "trace": trace,
            }
            if mode == "global":
                require(all(r[0] >= r[5] and r[4] == 1 for r in events))
                compact[mode]["closest"] = max(events, key=lambda r: r[2] + r[3] - r[4])
        result["sides"].append(compact)
    return result


def verify(result):
    require(
        result["framework"] == REVISION and result["pair"] == INDEX and len(result["sides"]) == 2
    )
    boundary = (peer.OFFSET + 2 * (INDEX + 1)) * 50000
    for side in result["sides"]:
        original, target, uniform = (side[k] for k in MODES)
        require(uniform["first"] is None and uniform["spikes"] == 0)
        _, _, v, current, th, _, _, hit = uniform["closest"]
        require(not hit and v + current < th)
        for arm in side.values():
            require(arm["start"] == boundary + 1 and abs(arm["budget"] - original["budget"]) < 1e-5)
        for active in (original, target):
            t, cell = active["first"]
            rows = [[r for r in side[k]["trace"] if r["cell"] == cell] for k in MODES]
            require(len(rows[0]) == (1 if active is original else 2))
            require(len({series[0]["before"] for series in rows}) == 1)
            for batch in zip(*rows, strict=True):
                require(len({r["time"] for r in batch}) == 1)
                require(len({tuple(r["inputs"][0][:2]) for r in batch}) == 1)
                mean = sum(e[4] for e in batch[0]["edges"]) / 4
                gain = []
                for i, r in enumerate(batch):
                    require(t >= r["time"] >= r["refractory_until"] and r["threshold"] == 1)
                    ((pre, eid, amplitude),) = r["inputs"]
                    (edge,) = [e for e in r["edges"] if e[:3] == [eid, pre, cell]]
                    require(r["time"] - edge[3] > boundary and amplitude == r["current"])
                    gain.append(amplitude / edge[4])
                    if i:
                        require(
                            abs(edge[4] - (mean if i == 1 else uniform["budget"] / 1024)) < 1e-6
                        )
                    value = r["before"] + amplitude
                    require(
                        (value >= 1) == r["hit"]
                        and abs(r["after"] - (0 if r["hit"] else value)) < 1e-6
                    )
                require(max(gain) - min(gain) < 1e-6)
            a, b, g = (series[-1] for series in rows)
            require(a["time"] == t and a["hit"] and not g["hit"] and b["hit"] == (active is target))
            if active is target:
                require(b["before"] + g["current"] < 1 and g["before"] + b["current"] < 1)
            print(t - boundary, cell, [round(r["before"] + r["current"], 6) for r in (a, b, g)])
        print("global maximum", round(v + current, 6))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--collect", nargs=2, type=Path, metavar=("ROOT", "PILOT"))
    args = parser.parse_args()
    if args.build:
        build()
    if args.collect:
        data = extract(measure(*args.collect))
        verify(data)
        journal.store(RESULT, data)
    else:
        verify(read(RESULT))
