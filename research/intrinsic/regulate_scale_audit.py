"""H126. Audit the live protocol and replay the recorded network without a guest."""
import argparse
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import regulate_scale as controller, scale_audit as ref
from .scale_audit import SIZES, SLOTS
from .terminal_audit import read, Events, images, camera, DEVICES


def build(root):
    previous = root.parent/"H106"
    original = ref.build(previous)
    study = read(root/"study.json")
    require(study["study"] == "H126" and study["rate"] == 1 and study["magic"] == "NV126K01"
            and study["prior"] == journal.fingerprint(previous/"study.json")
            and study["controller"] == journal.fingerprint(Path(controller.__file__))
            and study["plan"] == journal.fingerprint(Path(__file__).with_name("H126.md"))
            and study["sources"] == ref.digests(controller.generate(root))
            and study["binary"] == journal.fingerprint(root/"ports")
            and all(study[k] == original[k] for k in ("dims", "setup", "h103", "reference")), "H126 build")
    parent = read(previous/"live/audit.json")
    comparisons = study["checks"]["checks"]
    require(parent["replayed"] and parent["state_hashes_checked"] and len(comparisons) == 4, "reference")
    for j, check in enumerate(comparisons):
        require((check["trial"], check["cells"], check["original"]) ==
                (j, SIZES[j//2], parent["endpoints"][f"live/states/{j}.nvm"]), "H106 control")
    return study


def currents(rows):
    prev, events = [0]*29, []
    for t, b in enumerate((b for r in rows for b in r["net"]["bins"]), 1):
        values = b["current"]
        require(len(values) == 29 and all(-25 <= x <= 25 for x in values), "motor current range")
        if values != prev:
            events.append(48+t)
        prev = values
    require(events == list(range(58, 177, 10)), "clock or inactive regulation")
    return dict(updates=events, end_mean=sum(prev)/29, low=min(prev), high=max(prev))


def verify(root):
    folder = root/"live"
    study = build(root)
    setup, bands, setup_camera, refs = ref.references(root, study)
    history = ref.parents(root, setup["iso"])
    meta = read(folder/"meta.json")
    files = ("actions.jsonl", "journal.jsonl", "clock.jsonl", "guest.mp4")
    require(meta["protocol"] == "H126" and meta["role"] == "live" and meta["created"] <= meta["completed"]
            and meta["iso"] == setup["iso"] and sorted(meta["devices"]) == DEVICES
            and all(meta[k] == study[k] for k in ("setup", "controller", "plan"))
            and meta["study"] == journal.fingerprint(root/"study.json")
            and meta["hashes"] == {k: journal.fingerprint(folder/k) for k in files}, "live manifest")
    rows = ref.h.lines(folder/"journal.jsonl")
    count = 2*len(SIZES)
    require(len(meta["runs"]) == count and len(rows) == count*SLOTS and
            {p.name for p in (folder/"states").iterdir()} == {f"{i}.nvm" for i in range(count)}, "incomplete")
    events = Events(folder, meta["clock"])
    last, peak = meta["clock"], 0
    trace = []
    for i, run in enumerate(meta["runs"]):
        batch = rows[i*SLOTS:(i+1)*SLOTS]
        last, peak = ref.check_run(root, i, run, batch, history[SIZES[i//2]], events, last, peak)
        trace.append(currents(batch))
    events.finish()
    screens = images(folder, rows, bands)
    require(screens["matching_task_band"] == len(rows), "wrong instruction")
    video = camera(folder, meta["clock"], rows[0]["t"], rows[-1]["captured"], (r["decided"] for r in rows))
    out = ref.report(folder, rows, refs)
    out.update(protocol="H126", role="live", study_sha256=meta["study"], setup_sha256=meta["setup"],
               manifest_sha256=journal.fingerprint(folder/"meta.json"), camera=video, screens=screens,
               setup_camera=setup_camera, demo_line_hashes=[sorted(v) for v in refs], currents=trace,
               peak_acquisition=peak, replayed=False, state_hashes_checked=False)
    return study, meta, rows, out


def audit(root, quick=False):
    study, meta, rows, out = verify(root)
    print("verified", out["windows"], "windows,", out["primary"], "hits", flush=True)
    if not quick:
        out.update(ref.replay(root, study, meta, rows))
    target = root/"live"/("audit-quick.json" if quick else "audit.json")
    journal.store(target, out)
    print(target, flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--quick", action="store_true")
    args = cli.parse_args()
    audit(args.root.resolve(), args.quick)
