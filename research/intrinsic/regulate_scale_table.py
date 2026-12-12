"""Recompute H126 report rows from checked acquisitions and the H123 replay."""
import argparse
from pathlib import Path
from statistics import mean

from observatory import journal
from .audit import require
from .regulate_scale_motors import recording, SIZES
from .terminal_audit import read, totals


def report(root, motor_file):
    _, _, old_id, control = recording(root.parent/"H106", "H106")
    _, meta, new_id, live = recording(root, "H126")
    audit = read(root/"live/audit.json")
    motor = read(motor_file)
    require(audit["replayed"] and audit["state_hashes_checked"] and new_id == audit["manifest_sha256"]
            and motor["manifest"] == new_id and motor["h106_manifest"] == old_id
            and motor["source"] == journal.fingerprint(Path(__file__).with_name("regulate_scale_motors.py")),
            "unverified report inputs")
    windows = after = differences = 0
    for i, n in enumerate(SIZES):
        ix = slice(8*i, 8*i+8)
        pair = motor["trials"][2*i:2*i+2]
        runs = meta["runs"][2*i:2*i+2]
        before, now = totals(control[ix]), totals(live[ix])
        changed = sum(a["sent"] != b["sent"] for a, b in zip(control[ix], live[ix], strict=True))
        for t, run in zip(pair, runs, strict=True):
            j = run["first"]
            p = t["prefix"]
            stop = p["through"]
            require(1 <= stop <= 4 and t["cells"] == n and t["end"] == run["after"] and
                    audit["endpoints"][run["save"]] == t["end"] and
                    p["h123"] == p["h126"] and p["first_h126_vs_h106"] == stop and
                    not any(p["first_input"].values()) and not any(p["first_tick"].values()), "prefix mismatch")
            for x, y in zip(control[j:j+stop], live[j:j+stop], strict=True):
                require(x["executed"] == y["executed"] and x["sensor"] == y["sensor"], "unequal prefix input")
                for a, b in zip(x["net"]["bins"], y["net"]["bins"], strict=True):
                    require(all(a[k] == b[k] for k in a if k not in ("us", "motor")), "unequal upstream activity")
            tail = t["after_split"]
            require(t["live_keys"] == p["h126"]+tail["h126_live"] ==
                    [next(iter(r["sent"]), None) for r in live[j:j+4]], "live choices")
            windows += stop
            after += 4-stop
            differences += sum(a != b for a, b in zip(tail["h123_forced_arrivals"], tail["h126_live"], strict=True))
        print(n, [t["live_keys"] for t in pair], before["motor_spikes"], now["motor_spikes"], changed,
              round(mean(c for t in pair for c in t["end_current"]), 2),
              max(r["info"]["peak"] for r in runs), max(r["info"]["bytes"] for r in runs),
              round(now["kernel_s"]/8, 6))
    require(windows+after == len(live), "window coverage")
    print("shared through first change", windows, "after", after, "later mismatches", differences)
    print("H126 totals", totals(live))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("motor_file", type=Path)
    args = cli.parse_args()
    report(args.archive.resolve(), args.motor_file.resolve())
