"""Read-only replay of 44 recorded observation windows around a natural four-contact loss.

The first 22 windows end on the pruning step. Later single-window cuts start
from the branch retaining those contacts, not from a reset or trained copy.
Pass the private child folder (segment-0002) and the original --observer.
"""

import gzip
import json
import subprocess
import tempfile
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import islice
from pathlib import Path

from . import journal, partitions
from .live import physical_channels
from .open_forks import difference

ROOT = Path(__file__).resolve().parents[1] / "target/contact-lesion"
BINARY = ROOT / "release/examples/observe"
IDS = [1044, 1045, 1046, 1047]
BOUNDARY = 22
N = 2 * BOUNDARY
CUTS = ("local", "bridge", "both")
PAIRS = (("paused", "live"), ("keep", "sham"), ("sham", "live"), ("keep", "paused"))


def interaction(intact, local, bridge, both):
    """L1 norm of the second difference of counts across channels, before pooling windows."""
    return sum(abs(a - b - c + d) for a, b, c, d in zip(intact, local, bridge, both, strict=True))


def contrast(a, b):
    return difference(a, b) | {
        "core_times_changed": a["events"] != b["events"],
        "kp4_changed": ("kp_4" in a["sent"]) != ("kp_4" in b["sent"]),
        "core_l1": sum(abs(x - y) for x, y in zip(a["core"], b["core"], strict=True)),
        "different_homeostasis_counts": a["homeostasis"] != b["homeostasis"],
    }


def check_groups(groups, header):
    parts = header["hemispheres"]["parts"]
    part = {cell: (p, i // 16) for p, cells in enumerate(parts) for i, cell in enumerate(cells)}
    excitatory = {c[0] for c in header["cells"] if not c[5]}
    if len(groups) != 3 or len({g["source"] for g in groups}) != 3 or groups[0]["ids"] != IDS:
        raise ValueError("missing target or repeated control")
    p, cluster = part[261]
    roles = [(p, cluster)] * 2 + [(p, (cluster + 1) % 4)]
    for g in groups:
        source = g["source"]
        first = 1024 + 4 * (source - 256)
        if (
            source not in excitatory
            or part[source] != (p, cluster)
            or g["ids"] != list(range(first, first + 4))
            or len(set(g["targets"])) != 4
            or [part[n] for n in g["targets"][:3]] != roles
            or part[g["targets"][3]][0] != (p + 1) % 4
        ):
            raise ValueError("unmatched source, sign or projections")


def check_live(row, detail, live):
    expected = IDS if row["i"] == BOUNDARY - 1 else []
    events = [[n, t] for t, n in detail["events"] if 256 <= n < 512]
    if (
        detail["omitted"]
        or row["identical"] is not True
        or detail["pruned"] != expected
        or live["pruned"] != expected
        or live["events"] != events
        or row["removed"] != len(expected)
        or live["homeostasis"] != sum(r[3] for r in row["regions"][1:9])
        or any(
            live[k] != row[k]
            for k in ("start", "end", "motor", "keys", "sent", "formed", "feedback", "copies")
        )
    ):
        raise ValueError(f"unverified live replay at index {row['i']}")


def record_panel(summary, sample, groups):
    reference = sample["intact"]
    for i, group in enumerate(groups):
        arm = summary.setdefault(
            str(group["source"]),
            {"intact": Counter(), **{c: Counter() for c in CUTS}, "interaction": Counter()},
        )
        arrivals = reference["arrivals"][i]
        arm["intact"].update(
            source_spikes=reference["core"][group["source"] - 256],
            arrival_windows=bool(sum(arrivals)),
            arrivals=sum(arrivals),
            amplitude=sum(reference["amplitude"][i]),
        )
        cuts = [sample[f"{i}_{name}"] for name in CUTS]
        for c, branch in zip(CUTS, cuts, strict=True):
            blocked = branch["arrivals"][i]
            if any(blocked[:3] if c == "local" else blocked[3:] if c == "bridge" else blocked):
                raise ValueError("blocked contact still delivered an impulse")
            arm[c].update(contrast(branch, reference), cancelled=branch["cancelled"])
        local, bridge, both = cuts
        for key in ("motor", "core"):
            norm = interaction(reference[key], local[key], bridge[key], both[key])
            arm["interaction"][key + "_l1"] += norm
            arm["interaction"][key + "_nonzero"] += norm > 0
        arm["interaction"]["only_combined_changed_output"] += (
            reference["sent"] == local["sent"] == bridge["sent"] != both["sent"]
        )


def record_dynamic(summary, values, index):
    live = values["live"]
    if index == BOUNDARY - 1:
        summary["sham_equal_before"] = values["sham_initial_equal"]
        summary["source_contacts"] = [values["outgoing_before"], values["outgoing_after"]]
        if any(
            values["outgoing_before"][key] - values["outgoing_after"][key] != 4
            for key in ("all", "core")
        ):
            raise ValueError("unexpected number of remaining contacts")
        if any(c["motor"] != [[2720, 608, "kp_4"]] for c in summary["source_contacts"]):
            raise ValueError("the direct motor contact was not preserved")
        if values["sham"]["pruned"] != IDS or sum(live["arrivals"][0]):
            raise ValueError("sham did not reproduce the pruning")
    for name in ("paused", "keep", "sham"):
        arm = values[name]
        if arm["formed"] or (arm["pruned"] and (name != "sham" or index != BOUNDARY - 1)):
            raise ValueError("another graph edit invalidates the intervention")
    if index < BOUNDARY:
        if any(
            contrast(values[k], live)["core_times_changed"] or values[k]["motor"] != live["motor"]
            for k in ("paused", "keep", "sham")
        ):
            raise ValueError("branches diverged before contact loss")
        return
    if any(sum(values[name]["arrivals"][0]) for name in ("live", "sham")):
        raise ValueError("transmission despite natural loss")
    summary["sham_state_matches"] += values["sham_equal"]
    for name in ("live", "paused", "keep", "sham"):
        arm = values[name]
        summary["totals"].setdefault(name, Counter()).update(
            source_spikes=arm["core"][5],
            arrivals=sum(arm["arrivals"][0]),
            amplitude=sum(arm["amplitude"][0]),
            active=bool(arm["sent"]),
            kp4_windows="kp_4" in arm["sent"],
            kp4_spikes=arm["motor"][608 - 512],
            motor_spikes=sum(arm["motor"]),
            core_spikes=sum(arm["core"]),
            core_homeostasis=arm["homeostasis"],
            weight_updates=arm["changes"],
        )
    for a, b in PAIRS:
        effects = contrast(values[a], values[b])
        name = f"{a}_vs_{b}"
        summary["comparisons"].setdefault(name, Counter()).update(effects)
        if effects["motor_changed"]:
            summary["first_changed_motor"].setdefault(name, index)
        if effects["sent_changed"]:
            summary["first_changed_output"].setdefault(name, index)


def prefix(folder):
    h = sha256()
    with (folder / "journal.jsonl").open("rb") as stream:
        for i in range(N):
            line = stream.readline()
            if not line.endswith(b"\n") or json.loads(line)["i"] != i:
                raise ValueError("need 44 complete consecutive observations")
            h.update(line)
    return h.hexdigest()


def run(folder, observer, binary=BINARY):
    meta = json.loads((folder / "meta.json").read_text())
    parent = Path(meta["parent"])
    old = journal.validated(parent)
    source = journal.native_input(parent, old, observer=observer)
    if (
        meta["parent_hash"] != journal.fingerprint(parent / "meta.json")
        or old["native"]["offset"] != 1100
        or meta["binary"] != old["binary"]
        or meta["config"] != old["config"]
        or meta["mode"] != old["mode"]
        or meta["mode"] != "desktop-peak"
        or meta.get("new_environment")
    ):
        raise ValueError("unmatched source or observer")
    with gzip.open(folder / "header.json.gz") as stream:
        header = json.load(stream)
    partitions.check_header(meta["config"], header)
    if header["keys"][608 - 512] != "kp_4":
        raise ValueError("unexpected physical keyboard mapping")
    pending = journal.native_feedback(old, header)
    blocked = old["native"].get("last_blocked_motion")
    summary = {
        "checkpoint": old["native"]["sha256"],
        "prefix_sha256": prefix(folder),
        "recorded_binary": old["binary"],
        "offline_binary": journal.fingerprint(binary),
        "framework": header["framework_revision"],
        "window_us": 50000,
        "start_us": 55000001,
        "pruned_after_windows": BOUNDARY,
        "windows": N,
        "before": {},
        "after": {},
        "dynamic": {
            "sham_state_matches": 0,
            "totals": {},
            "comparisons": {},
            "first_changed_output": {},
            "first_changed_motor": {},
        },
    }
    with (
        tempfile.TemporaryDirectory() as work,
        subprocess.Popen(
            [binary, "--contact-lesion"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
        ) as proc,
    ):

        def query(request):
            print(journal.compact(request), file=proc.stdin, flush=True)
            data = proc.stdout.readline()
            if not data:
                raise RuntimeError("offline observer stopped")
            return json.loads(data)

        try:
            setup = query({"source": str(source), "settings": meta["config"]})
            if setup["framework"] != summary["framework"]:
                raise ValueError("mismatched framework")
            check_groups(setup["groups"], header)
            summary.update(setup)
            path = Path(work) / "input.ppm"
            for row in islice(journal.entries(folder), N):
                i = row["i"]
                if row["executed"] != pending or row.get("blocked_feedback") != blocked:
                    raise ValueError("physical history changed")
                journal.restore_frame(folder, row["image"], path)
                values = query(journal.observation(path, pending, blocked))
                with gzip.open(folder / "windows" / f"{i}.json.gz") as stream:
                    detail = json.load(stream)
                panels = values["probe"]
                outputs = [*panels.values(), values["live"]]
                if i >= BOUNDARY - 1:
                    outputs.extend(values[k] for k in ("sham", "keep", "paused"))
                for arm in outputs:
                    if (
                        arm["start"] != row["start"]
                        or arm["end"] != row["end"]
                        or arm["copies"] != row["copies"]
                    ):
                        raise ValueError("timing or action copy mismatch")
                    arm["sent"] = physical_channels(meta["mode"], header["keys"], arm)
                check_live(row, detail, values["live"])
                if any(
                    a["changes"] or a["formed"] or a["pruned"] or a["homeostasis"]
                    for a in panels.values()
                ):
                    raise ValueError("plasticity during a single-window cut")
                record_panel(
                    summary["before" if i < BOUNDARY else "after"], panels, setup["groups"]
                )
                if i >= BOUNDARY - 1:
                    record_dynamic(summary["dynamic"], values, i)
                pending, blocked = row["sent"], row.get("blocked_motion")
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("offline comparison failed")
        finally:
            if proc.poll() is None:
                proc.terminate()
    if (
        prefix(folder) != summary["prefix_sha256"]
        or journal.fingerprint(binary) != summary["offline_binary"]
    ):
        raise ValueError("replay inputs changed during measurement")
    return summary


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--observer", type=Path, required=True)
    parser.add_argument("--binary", type=Path, default=BINARY)
    parser.add_argument("--report", type=Path, default=ROOT / "report.json")
    args = parser.parse_args()
    result = run(args.folder, args.observer, args.binary)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    journal.store(args.report, result)
    print(args.report)
