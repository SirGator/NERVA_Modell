"""H140. Hold the full second sensor frame for one more window, without feedback.

The original response is gated only in this offline replay. The model receives
neither the gate status nor any task or key label from the evaluator.
"""
import argparse
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import drive_build as build, drive_replay, drive_study as lab, terminal_audit as k
from .audit import require
from .cue_audit import verify_trial
from .cue_score import visible_copy
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .letter_optics import sensor
from .local_check import history
from .local_pattern import observe
from .long_audit import checked_lines


def measure(net):
    spikes = sum(net["motor"])
    choice = (net["keys"] or [None])[0]
    return dict(choice=choice, silent=spikes == 0, tie=choice is None and spikes > 0, motor=spikes,
                active=len(net["local"]["active"]), fired=[k.PORTS[i] for i in net["local"]["fired"]],
                relay=sum(sum(b["relay"]) for b in net["bins"]),
                core=sum(sum(b["core"]) for b in net["bins"]),
                planes=[sum(b["planes"][p] for b in net["bins"]) for p in range(3)])


def summarize(rows):
    letters, empty = rows[:-1], rows[-1]
    require([r["cue"] for r in rows] == [*k.PORTS[:26], None], "cue order")
    report = dict(empty=empty, third_verified=sum(r["third_verified"] for r in rows))
    for when in ("first", "delayed"):
        samples = [r[when] for r in letters]
        report[when] = {key: sum(s[key] for s in samples)
                        for key in ("motor", "silent", "tie", "active", "relay", "core")}
        report[when].update(firing=sum(bool(s["fired"]) for s in samples),
                            choices=sum(s["choice"] is not None for s in samples),
                            planes=[sum(s["planes"][p] for s in samples) for p in range(3)])
    for name, pair in (("retained", (True, True)), ("lost", (True, False)), ("gained", (False, True))):
        report[name] = [r["cue"] for r in letters if
                        tuple(r[k]["choice"] == r["cue"] for k in ("first", "delayed")) == pair]
    return report


def case(folder, rows, model, ppm, query):
    preview, first, third = rows[:3]
    cue = (preview["cue"] or [None])[0]
    require(preview["after"] == first["image"] and not first["executed"], "missing cue")
    if cue:
        visible = visible_copy(*(k.pixels(folder, first[p]) for p in ("image", "after")))
        require(visible == (first["sent"] == [cue]), "visible copy")
    for row in (preview, first):
        frame = sensor(folder, row)
        ppm.write_bytes(b"P6\n1280 800\n255\n"+frame.tobytes())
        require(exact(query(ppm, row["executed"]), row["net"]), f"original mismatch at {row['i']}")

    # Do not reload or regenerate the screen. Keep the entire process alive.
    require(sha256(b"1280,800:"+ppm.read_bytes().split(b"\n", 3)[3]).hexdigest() == first["sensor"],
            "changed frame")
    delayed = query(ppm, [])
    require(delayed["start"] == first["net"]["end"]+1 and delayed["end"] == first["net"]["end"]+320000 and
            len(delayed["bins"]) == 32 and not any(any(t["copy"]) for t in delayed["bins"]),
            "delay or feedback")
    require(delayed["local"] == dict(observe(model, [], None, False), coupled=True)
            and not any(any(t["relay"]) for t in delayed["bins"]), "unexpected local change")
    same = first["sensor"] == third["sensor"] and not third["executed"]
    require(same == (not first["sent"]), "unexpected intervening action")
    if same:
        require(first["image"] == third["image"] and exact(delayed, third["net"]),
                "third window differs despite identical input history")
    return dict(trial=first["trial"], cue=cue, sensor=first["sensor"], third_verified=same,
                preview=measure(preview["net"]), first=measure(first["net"]), delayed=measure(delayed))


def replay(root, tmp):
    folder = root/"tests"
    study = build.verify(root)
    meta = k.read(folder/"meta.json")
    require(meta.get("completed") and (meta["protocol"], meta["role"]) == ("H139", "tests")
            and meta["study"] == journal.fingerprint(root/"study.json")
            and meta["setup"] == journal.fingerprint(root.parent/"H136/setup/meta.json")
            and meta["hashes"] == {p: journal.fingerprint(folder/p) for p in
                                   ("clock.jsonl", "actions.jsonl", "journal.jsonl", "guest.mp4")},
            "unverified archive")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == 405, "missing windows")
    events = k.Events(folder, meta["clock"])
    last, acquired, peak = meta["clock"], 0, 0
    origin, binary = root/"start.nvm", root/"damped/hold"
    model, _, _ = history(origin, build.START)
    dims = sizes(binary)
    results = {"damped": [], "quiet": []}
    for run, condition in zip(meta["runs"], lab.schedule(), strict=True):
        arm, _, trial, task, cue = condition
        batch = rows[trial*5:trial*5+5]
        drive_replay.validate(study, run, batch, condition)
        last, acquired, _ = verify_trial(folder, run, batch, study, task, cue, events, last, acquired)
        if arm == "muted":
            continue
        require(root/run["binary"] == binary, "unexpected profile")
        guard = budget(tmp, k.N, dims, peak)
        with process(binary, k.N, origin, expected_tick=build.START) as (info, query):
            item = case(folder, batch, model, tmp/"screen.ppm", query)
        require(info["peak"] < guard["reserve"], "resources")
        peak = max(peak, info["peak"])
        results[arm].append(item)
        print(trial, arm, cue, item["first"]["choice"], item["delayed"]["choice"],
              item["third_verified"], flush=True)
    events.finish()
    return dict(protocol="H140", source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H140.md")),
                manifest=journal.fingerprint(folder/"meta.json"), artifacts=study["artifacts"],
                peak=peak, rows=results, summary={arm: summarize(series) for arm, series in results.items()})


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    memory_limit(100_000_000)
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "private output")
    with TemporaryDirectory(dir=args.output.parent) as tmp:
        result = replay(args.archive.resolve(), Path(tmp))
    journal.store(args.output, result)
    print(result["summary"])
