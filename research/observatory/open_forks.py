"""Read-only causal replays of a saved desktop continuation. No guest or live interventions.

Set NERVA_OBSERVER_BINARY to the archived recording executable. Run
python3 -B -m observatory.open_forks CHILD --binary PATH_TO_OFFLINE_OBSERVE
against a completed parent/child pair. All branches receive the recorded
physical feedback, including travel limits. A branch never drives later inputs.
"""

import gzip
import json
import subprocess
import tempfile
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from . import journal, partitions
from .live import DESKTOP_BUTTONS, DESKTOP_MOVES, DESKTOP_POINTER, physical_channels

BINARY = Path(__file__).resolve().parents[1] / "target/open-forks/release/examples/observe"
STRIDE = 10
CUTS = ("frozen", "between", "local")
ARMS = ("intact", "no_learning", "pair_only", "swapped", *CUTS, *(a + "_no_copy" for a in CUTS))
PAIRS = (
    ("no_learning", "intact"),
    ("pair_only", "frozen"),
    ("frozen", "intact"),
    ("swapped", "frozen"),
    *((a + "_no_copy", a) for a in CUTS),
    *((a + suffix, "frozen" + suffix) for suffix in ("", "_no_copy") for a in CUTS[1:]),
    ("between", "local"),
    ("between_no_copy", "local_no_copy"),
)


def check_cuts(cuts, parts):
    """Independently verify per-target matching and the incoming/outgoing classification."""
    group = {n: i for i, p in enumerate(parts) for n in p}
    local, between, copies = (cuts[k] for k in ("local", "between", "copies"))
    edges = local + between + copies
    if not local or len({e[0] for e in edges}) != len(edges):
        raise ValueError("empty or duplicated cuts")
    for a, b in zip(local, between, strict=True):
        if a[2:4] != b[2:4] or group[a[1]] != group[a[2]] or group[b[1]] == group[b[2]]:
            raise ValueError("not a matched source polarity and target")
    first = max(group) + 1 + 105
    if Counter(e[1] for e in copies) != Counter({i: 3 for i in range(first, first + 105)}) or any(
        e[2] not in group or e[3] for e in copies
    ):
        raise ValueError("unexpected copy projection")
    swaps = cuts["swaps"]
    if len({s[0] for s in swaps}) != len(swaps):
        raise ValueError("duplicate swapped contact")
    for a, b in zip(swaps[::2], swaps[1::2], strict=True):
        if group[a[1]] == group[a[2]] or (group[a[1]], group[a[2]], a[3]) != (
            group[b[1]],
            group[b[2]],
            b[3],
        ):
            raise ValueError("swap across different projections")
    return {
        "swaps": {
            "pairs": len(swaps) // 2,
            "changed": sum(a[4] != b[4] for a, b in zip(swaps[::2], swaps[1::2], strict=True)),
            "moved": sum(abs(a[4] - b[4]) for a, b in zip(swaps[::2], swaps[1::2], strict=True)),
        },
        **{
            name: {
                "count": len(edges),
                "inhibitory": sum(e[3] for e in edges),
                "weight": sum(e[4] for e in edges),
                "mean_delay_us": sum(e[5] for e in edges) / len(edges),
            }
            for name, edges in (("local", local), ("between", between), ("copies", copies))
        },
    }


def check_window(row, results, mode, keys, cells):
    if set(results) != set(ARMS):
        raise ValueError("incomplete branches")
    base = results["intact"]
    for name, arm in results.items():
        if (
            arm["start"] != row["start"]
            or arm["end"] != row["end"]
            or arm["sensory"] != base["sensory"]
            or len(arm["core"]) != cells
            or len(arm["motor"]) != len(keys)
        ):
            raise ValueError("mismatched input or time")
        if name not in ("intact", "no_learning") and (
            arm["core_homeostasis"] or arm["formed"] or arm["removed"]
        ):
            raise ValueError("maintenance on fixed branch")
        if name not in ("intact", "pair_only") and arm["changes"]:
            raise ValueError("weight update without learning")
        if arm["copies"] != (0 if name.endswith("_no_copy") else base["copies"]):
            raise ValueError("wrong action-copy arrivals")
        arm["sent"] = physical_channels(mode, keys, arm)
    if (
        any(
            base[k] != row[k]
            for k in ("motor", "keys", "sent", "feedback", "copies", "formed", "removed")
        )
        or base["core_homeostasis"] != sum(region[3] for region in row["regions"][1:9])
        or sum(base["core"]) != sum(region[0] for region in row["regions"][1:9])
        or row["identical"] is not True
    ):
        raise ValueError(f"unmodified replay diverged at {row['i']}")


def difference(a, b):
    changed = set(a["sent"]) ^ set(b["sent"])
    return {
        "keyboard_changed": bool(changed - DESKTOP_POINTER),
        "movement_changed": bool(changed & DESKTOP_MOVES.keys()),
        "button_changed": bool(changed & DESKTOP_BUTTONS.keys()),
        "core_changed": a["core"] != b["core"],
        "motor_changed": a["motor"] != b["motor"],
        "motor_l1": sum(abs(x - y) for x, y in zip(a["motor"], b["motor"], strict=True)),
        "sent_changed": a["sent"] != b["sent"],
        "lost": bool(b["sent"]) and not a["sent"],
        "gained": bool(a["sent"]) and not b["sent"],
        "replaced": bool(a["sent"] and b["sent"]) and a["sent"] != b["sent"],
    }


def measure(row, values, meta, header, totals, contrasts, first):
    check_window(row, values, meta["mode"], header["keys"], meta["config"]["cells"])
    for name, arm in values.items():
        totals.setdefault(name, Counter()).update(
            {
                k: arm[k]
                for k in ("formed", "removed", "core_homeostasis", "changes", "copies", "feedback")
            }
        )
        totals[name].update(
            active=bool(arm["sent"]), core=sum(arm["core"]), motor=sum(arm["motor"])
        )
    for a, b in PAIRS:
        key = f"{a}_vs_{b}"
        effects = difference(values[a], values[b])
        contrasts.setdefault(key, Counter()).update(effects)
        if effects["sent_changed"]:
            first.setdefault(key, row["i"])


def replay(folder, binary=BINARY, observer=journal.BINARY):
    meta = journal.validated(folder)
    if (
        not meta["parent"]
        or meta.get("new_environment")
        or meta["mode"] not in ("desktop", "desktop-peak")
        or not meta["config"]["verify"]
        or not meta["observations"]
    ):
        raise ValueError("use a complete verified desktop continuation")
    parent = Path(meta["parent"])
    old = journal.validated(parent)
    if (
        journal.fingerprint(parent / "meta.json") != meta["parent_hash"]
        or old["config"] != meta["config"]
        or old["mode"] != meta["mode"]
        or old["native"]["offset"] + meta["observations"] != meta["native"]["offset"]
    ):
        raise ValueError("wrong source or recording configuration")
    source = journal.native_input(parent, old, observer=observer)
    expected = journal.native_input(folder, meta, observer=observer)
    with gzip.open(folder / "header.json.gz") as stream:
        header = json.load(stream)
    partitions.check_header(meta["config"], header)
    pending = journal.native_feedback(old, header)
    blocked = old["native"].get("last_blocked_motion")
    totals, contrasts, first = {}, {}, {}
    isolated = {"stride": STRIDE, "totals": {}, "contrasts": {}, "first": {}, "panels": []}
    with (
        tempfile.TemporaryDirectory() as work,
        subprocess.Popen(
            [binary, "--open-forks"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
        ) as proc,
    ):

        def query(request):
            print(journal.compact(request), file=proc.stdin, flush=True)
            data = proc.stdout.readline()
            if not data:
                raise RuntimeError("offline observer stopped")
            return json.loads(data)

        try:
            setup = query(
                {
                    "source": str(source),
                    "expected": str(expected),
                    "settings": meta["config"],
                    "stride": STRIDE,
                }
            )
            if (
                setup["start"] != old["native"]["offset"] * 50000 + 1
                or setup["framework"] != header["framework_revision"]
            ):
                raise ValueError("wrong clock or framework pin")
            cuts = check_cuts(setup["cuts"], header["hemispheres"]["parts"])
            frame = Path(work) / "recorded.ppm"
            previous = None
            for row in journal.entries(folder):
                if row["executed"] != pending or row.get("blocked_feedback") != blocked:
                    raise ValueError("invalid physical history")
                if previous != row["image"]:
                    journal.restore_frame(folder, row["image"], frame)
                    previous = row["image"]
                values = query(journal.observation(frame, pending, blocked))
                sample = values.pop("isolated", None)
                if (sample is not None) != (row["i"] % STRIDE == 0):
                    raise ValueError("unexpected sampling interval")
                measure(row, values, meta, header, totals, contrasts, first)
                if sample is not None:
                    verified = check_cuts(sample["cuts"], header["hemispheres"]["parts"])
                    measure(
                        row,
                        sample["arms"],
                        meta,
                        header,
                        isolated["totals"],
                        isolated["contrasts"],
                        isolated["first"],
                    )
                    isolated["panels"].append(
                        {
                            "i": row["i"],
                            "cuts": verified,
                            "available": sample["cuts"]["available"],
                            "cancelled": sample["cancelled"],
                        }
                    )
                pending, blocked = row["sent"], row.get("blocked_motion")
            proc.stdin.close()
            if proc.stdout.readline().strip() != '{"verified":true}' or proc.wait():
                raise RuntimeError("unverified intact final state")
        finally:
            if proc.poll() is None:
                proc.terminate()
    return {
        "windows": meta["observations"],
        "offset": old["native"]["offset"],
        "verified": True,
        "framework": setup["framework"],
        "source": old["native"]["sha256"],
        "expected": meta["native"]["sha256"],
        "recording_binary": meta["binary"],
        "offline_binary": journal.fingerprint(binary),
        "journal": meta["journal_sha256"],
        "cuts": cuts,
        "available": setup["cuts"]["available"],
        "cancelled": setup["cancelled"],
        "totals": totals,
        "contrasts": contrasts,
        "first": first,
        "isolated": isolated,
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--binary", type=Path, default=BINARY)
    parser.add_argument("--observer", type=Path, default=journal.BINARY)
    args = parser.parse_args()
    print(json.dumps(replay(**vars(args)), indent=2, allow_nan=False))
