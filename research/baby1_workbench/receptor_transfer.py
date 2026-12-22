"""Verify a primed receptor trace in a closed loop from matching guest starts."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess

from baby0.state import atomic, binary, environment, fingerprint, load, organism
from baby0.vm import guest, require
from context_desktop_loop.study import keep_rgb, read_rgb
from ndm_desktop.model import digest
from ndm_desktop.vm import HEIGHT, WIDTH
from sensor_adaptation.capture import place

from . import layout
from .study import queue_motor_feedback


def replay_rows(model, frames, rows):
    image = None
    for row in rows:
        if image is None:
            image = row["input"]
            frame = read_rgb(frames, image)
        require(row["input"] == image, "replay frames are not consecutive")
        require(model.step(frame) == row["decision"], "native closed-loop replay diverged")
        if row["after"] != image:
            image = row["after"]
            frame = read_rgb(frames, image)
        if row["feedback"]:
            queue_motor_feedback(model, row["feedback"])


def trial(snapshot, pair, config, source, start, xy, expected, windows, output, adapted):
    output.mkdir()
    frames = output / "frames"
    frames.mkdir()
    rows = []
    with (guest(output, snapshot / "vm.bin", tuple(pair["xy"]), guest_source=source) as vm,
          organism(output, config, start) as model,
          (output / "journal.jsonl").open("x") as log):
        vm.verify_rendered_cursor = config.get("verify_rendered_cursor", False)
        frame, _ = vm.settled_frame()
        require(digest(frame) == pair["after"], "guest image differs after restore")
        if tuple(vm.xy) != xy:
            place(vm, xy)
            frame, _ = vm.settled_frame()
        image = keep_rgb(frames, frame)
        require(image == expected["digest"], "closed-loop handover differs from the layout probe")
        for i in range(windows):
            decision = model.step(frame)
            require(decision["step"] == pair["step"] + i + 1 and
                    decision["topology"] == expected["topology"], "unexpected native state")
            if not adapted and i == 0:
                require(all(expected[k] == v for k, v in decision.items()), "control response differs")
            before = tuple(vm.xy)
            action = decision["action"]
            impact = vm.act(action, "model")
            frame, _ = vm.settled_frame()
            feedback = action if impact["blocked"] and config.get("motor_feedback") else None
            if feedback:
                queue_motor_feedback(model, feedback)
            after = keep_rgb(frames, frame)
            entry = dict(input=image, after=after, decision=decision, feedback=feedback,
                         moved=before != tuple(vm.xy), impact=impact)
            rows.append(entry)
            print(json.dumps(entry, separators=(",", ":"), allow_nan=False), file=log, flush=True)
            image = after
            if (i + 1) % 250 == 0:
                print(output.name, i + 1, "windows", flush=True)
        end = model.save(output / "end.ndm")
    replay = output / "replay"
    replay.mkdir()
    with organism(replay, config, start) as model, (output / "journal.jsonl").open() as log:
        replay_rows(model, frames, map(json.loads, log))
        require(model.save(replay / "end.ndm") == end, "replayed end model differs")
    return dict(actions=dict(Counter(r["decision"]["action"] for r in rows)),
                multiple_quorums=sum(sum(q is not None for q in r["decision"]["quorum_us"]) > 1
                                     for r in rows),
                moves=sum(r["moved"] for r in rows),
                changed_frames=sum(r["input"] != r["after"] for r in rows),
                function_uses=dict(Counter(r["impact"]["event"]["click"] for r in rows
                                           if r["impact"]["event"].get("used"))),
                end=end, replayed=len(rows))


def compare(snapshot, context, output, windows, cursor, include_same_frame=False):
    os.umask(0o077)
    require(windows > 0, "use a positive window count")
    snapshot, context, output = (p.resolve() for p in (snapshot, context, output))
    pair = load(snapshot / "pair.json")
    config = load(snapshot / "manifest.json")
    capture = load(context / "report.json")
    require(config.get("relocated_layout") and len(capture["results"]) == 4,
            "expected the paired relocated workbench capture")
    require(pair["step"] == capture["checkpoint"] and
            pair["files"]["model.ndm"] == capture["model"] and
            pair["files"]["vm.bin"] == capture["guest"], "capture from a different checkpoint")
    require(fingerprint(snapshot / "manifest.json") == pair["manifest"], "changed manifest")
    for name in ("model.ndm", "vm.bin"):
        require(fingerprint(snapshot / name) == pair["files"][name], "changed checkpoint " + name)
    source = layout.guest_source(config.get("painted_cursor_only", False), True)
    env = environment(guest_source=source)
    require(all(env[k] == config["environment"][k] for k in env if k != "binary"),
            "different guest environment")
    captured = capture["results"]
    target, prior = (captured[i] for i in ((0, 2) if cursor == "current" else (1, 3)))
    xy = tuple(target["xy"])
    require(prior["xy"] == target["xy"] and prior["layout"] != target["layout"],
            "expected different layouts at the same cursor")
    primer = context / f"layout-{prior['layout']}" / cursor / "probe.rgb"
    require(digest(primer.read_bytes()) == prior["digest"], "changed primer")
    output.mkdir(mode=0o700, parents=True)
    start = snapshot / "model.ndm"
    arm_frames = [("receptor", primer)]
    if include_same_frame:
        same = context / f"layout-{target['layout']}" / cursor / "probe.rgb"
        require(digest(same.read_bytes()) == target["digest"], "changed current frame")
        arm_frames.append(("same-frame", same))
    reports = {}
    arms = [("contrast", start)]
    for label, frame in arm_frames:
        transferred = output / f"{label}-start.ndm"
        plan = dict(checkpoint=str(start), prior=str(frame), output=str(transferred),
                    width=WIDTH, height=HEIGHT)
        subprocess.run([binary(), "--prepare-receptor-transfer"], input=json.dumps(plan),
                       text=True, check=True)
        arms.append((label, transferred))
    if cursor == "previous":
        arms.reverse()
    for label, initial in arms:
        is_adapted = label != "contrast"
        settings = config | {"arm": "joint-sensory-adaptation"} if is_adapted else config
        reports[label] = trial(snapshot, pair, settings, source, initial, xy, target, windows,
                               output / label, is_adapted)
        print(label, reports[label], flush=True)
    atomic(output / "report.json", dict(checkpoint=pair["step"], model=capture["model"],
                                        guest=capture["guest"], binary=env["binary"],
                                        target=target["digest"], prior=prior["digest"], xy=xy,
                                        windows=windows, arms=reports))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("context", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--windows", type=int, default=128)
    parser.add_argument("--cursor", choices=("current", "previous"), default="current")
    parser.add_argument("--include-same-frame", action="store_true")
    compare(**vars(parser.parse_args()))
