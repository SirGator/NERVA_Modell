"""Make one authoritative native proposal act in each isolated Blender guest."""

import argparse
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from time import monotonic_ns
import traceback
from unittest.mock import patch

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from .. import forecast, prospective_choice as assay
from ..step_live import study as live

HERE = Path(__file__).resolve().parent
RESULT = HERE / "results/summary.json"
ARMS = ("learned", "swapped")
KEY = {0: "up", 1: "down", "wait": "wait"}
PREFIX = live.step.schedule()[:47]
SOURCE = live.step.ARCHIVE
CONFIRMATION = live.independent.ARCHIVE


def protocol(args):
    require(fingerprint(args.binary) == args.binary_sha256 and len(args.binary_sha256) == 64,
            "changed motor host")
    require(fingerprint(args.sensor) == live.FINE and fingerprint(SOURCE) == assay.SOURCE_SHA
            and fingerprint(CONFIRMATION) == assay.CONFIRMATION_SHA, "changed source or fine sensor")
    reference = runner.load(CONFIRMATION)
    assets = {name: fingerprint(args.scene / name) for name in live.VIEWPORT.ASSET_FILES}
    require(assets == reference["assets"] | {"camera.blend": reference["scenes"]["confirmation/near_left"]},
            "changed matched scene media")
    require("-nic none" in live.VIEWPORT.boot_script(), "guest networking changed")
    source = (HERE / "PLAN.md", Path(__file__), Path(assay.__file__), Path(live.__file__))
    return {"sources": {str(p.relative_to(live.VIEWPORT.LAB)): fingerprint(p) for p in source},
            "binary": args.binary_sha256, "fine": live.FINE, "source": assay.SOURCE_SHA,
            "confirmation": assay.CONFIRMATION_SHA, "assets": assets, "execution": "balanced",
            "expected": {"learned": 1, "swapped": 0}, "prefix": PREFIX}


def curriculum():
    source = runner.load(SOURCE)
    lessons, _, _, _ = assay.prepare(source, runner.load(CONFIRMATION))
    require(all(len(learned) == 24 for learned in lessons.values()), "changed source curriculum")
    return lessons


def setup(request, training):
    cfg = {"op": "init", "ports": [0, 1], "control": "intact", "motor_readout": "balanced", "training": training}
    info = request(cfg)
    require(info["completed"] == 24, "changed acquisition count")
    return info


def proposals(request, a, b):
    inputs = {"a": a, "b": b}
    intact = request({"op": "probe", **inputs})["proposal"]
    cut = request({"op": "probe", "cut": True, **inputs})["proposal"]
    answer = request({"op": "propose", **inputs})["proposal"]
    require(answer == intact, "diagnostic probe changed authoritative proposal")
    action = answer["action"]
    require(action == "wait" or (type(action) is int and action in (0, 1)), "invalid native motor output")
    return {"inputs": inputs, "intact": intact, "cut": cut, "proposal": answer, "selected": action}


def execute(vm, folder, observation, pose, key, begin):
    calls = []
    tap = vm.device.tap

    def timed(*args, **kwargs):
        calls.append(monotonic_ns() - begin)
        return tap(*args, **kwargs)

    started = monotonic_ns() - begin
    with patch.object(vm.device, "tap", timed):
        result, receipt = live.ACTION.execute(vm, folder, observation, pose, key)
    require(len(calls) == int(key != "wait"), "unexpected keyboard activity")
    return result, {"key": key, "before": observation.key, "after": result.key, **receipt,
                    "operation_ns": started, "hid_ns": calls[0] if calls else None, "capture_ns": monotonic_ns() - begin}


def lap(args, scene_root, training, vm):
    disks = [row["inserted"]["ro"] for row in vm.request("query-block")]
    require(disks == [True, True], "unexpected media")
    frames, sensor = scene_root / "frames", scene_root / "sensor-input"
    frames.mkdir(mode=0o700)
    sensor.mkdir(mode=0o700)
    current = live.IMAGE.save(frames, live.VIEWPORT.stable(vm))
    previous, position = current, 0
    prefix = []
    begin = monotonic_ns()
    with assay.host(args.binary) as request, (scene_root / "journal.jsonl").open("x") as journal:
        initial = setup(request, training)
        for index, key in enumerate(PREFIX, 1):
            after, row = execute(vm, frames, current, position, key, begin)
            row |= {"step": index, "kind": "prefix"}
            live.append(journal, row)
            prefix.append(row)
            previous, current, position = current, after, row["after_pose"]
        require(prefix[-1]["before_pose"] == 3 and position == 6, "registered endpoint not reached")
        tonic = live.tonic(args.sensor, (previous, current), sensor)
        prediction = proposals(request, tonic[previous.key], tonic[current.key])
        prediction |= {"kind": "proposal", "a": previous.key, "b": current.key,
                       "response_ns": monotonic_ns() - begin}
        live.append(journal, prediction)
        durable = monotonic_ns() - begin
        selected = prediction["selected"]
        after, physical = execute(vm, frames, current, position, KEY[selected], begin)
        physical |= {"kind": "selected", "durable_ns": durable}
        live.append(journal, physical)
        outcome = live.tonic(args.sensor, (after,), sensor)[after.key]
        sent = monotonic_ns() - begin
        acknowledged = request({"op": "feedback", "motor": selected, "c": outcome})
        require(acknowledged["motor"] == selected and acknowledged["completed"] == initial["completed"] + 1,
                "feedback did not advance one acknowledged action")
        feedback = {"kind": "feedback", "c": outcome, "sent_ns": sent, "ack": acknowledged}
        live.append(journal, feedback)
    return {"readonly": disks, "initial": initial, "training_sha256": runner.digest(training),
            "prefix": prefix, "prediction": prediction, "physical": physical, "feedback": feedback}


def capture(args, info, training):
    require(not args.private.is_relative_to(live.VIEWPORT.LAB.parent), "keep raw images outside git")
    args.private.mkdir(mode=0o700)
    records = {}
    with TemporaryDirectory(prefix="stage-", dir=args.private) as path:
        stage = Path(path)
        shutil.copyfile(live.VIEWPORT.HERE / "guest.py", stage / "guest.py")
        (stage / "viewport.py").write_text(live.step.operator())
        with patch.object(live.VIEWPORT, "HERE", stage), patch.object(live.ACTION, "endpoint", live.step.endpoint):
            for arm in ARMS:
                folder = args.private / arm
                folder.mkdir(mode=0o700)
                try:
                    with live.VIEWPORT.guest(args.scene, folder) as vm:
                        records[arm] = lap(args, folder, training[arm], vm)
                except Exception as error:
                    (folder / "error.log").write_text(traceback.format_exc())
                    records[arm] = {"error": type(error).__name__}
                runner.save(folder / "completed.json.gz", records[arm])
    runner.save(args.private / "trace.json.gz", {"protocol": info, "records": records})
    require(all("error" not in result for result in records.values()), "incomplete guest journals retained")


def physical_chain(row, key, pose, before):
    target = live.step.endpoint(pose, key)
    event = None if key == "wait" else {"event": key.upper() + "_ARROW", "pose": target}
    require(row["key"] == key and row["before_pose"] == pose and row["after_pose"] == target
            and row["before"] == before and row["event"] == event
            and row["reports"] == ([] if key == "wait" else [[key], []])
            and (row["hid_ns"] is None if key == "wait" else
                 row["operation_ns"] <= row["hid_ns"] < row["capture_ns"]), "wrong physical receipt")
    return target, row["after"]


def observe(args, info, training, replay):
    trace = runner.load(args.private / "trace.json.gz")
    require(trace["protocol"] == info and set(trace["records"]) == set(ARMS), "changed live experiment")
    result, known_inputs = {}, {}
    for arm in ARMS:
        row = trace["records"][arm]
        folder = args.private / arm
        require(runner.load(folder / "completed.json.gz") == row and row["readonly"] == [True, True]
                and row["training_sha256"] == runner.digest(training[arm]), "changed guest record")
        prediction, physical, feedback = (row[k] for k in ("prediction", "physical", "feedback"))
        journal = [json.loads(line) for line in (folder / "journal.jsonl").read_text().splitlines()]
        require(journal == [*row["prefix"], prediction, physical, feedback], "journal differs from trace")
        pose, before = 0, row["prefix"][0]["before"]
        for index, (entry, key) in enumerate(zip(row["prefix"], PREFIX, strict=True), 1):
            require(entry["step"] == index, "changed prefix order")
            pose, before = physical_chain(entry, key, pose, before)
        selected = prediction["proposal"]["action"]
        target, after = physical_chain(physical, KEY[selected], pose, before)
        require(prediction["selected"] == selected and pose == 6
                and row["prefix"][-1]["capture_ns"] < prediction["response_ns"] < physical["durable_ns"]
                < physical["operation_ns"] < physical["capture_ns"] < feedback["sent_ns"]
                and prediction["a"] == row["prefix"][-1]["before"]
                and prediction["b"] == before and feedback["ack"]["motor"] == selected
                and feedback["ack"]["completed"] == 25, "C was not withheld through the authoritative choice")
        keys = (prediction["a"], before, after)
        a, b, c = (live.IMAGE(live.DESKTOP.read_rgb(folder / "frames", key), key) for key in keys)
        with TemporaryDirectory(prefix="encode-", dir=args.private) as temp:
            codes = live.tonic(args.sensor, (a, b, c), Path(temp))
        inputs = {"a": codes[a.key], "b": codes[b.key]}
        require(inputs == prediction["inputs"] and feedback["c"] == codes[c.key], "fine sensor replay changed")
        if replay:
            with assay.host(args.binary) as request:
                reconstructed = setup(request, training[arm])
                rerun = proposals(request, **inputs)
                ack = request({"op": "feedback", "motor": selected, "c": codes[c.key]})
            require(reconstructed == row["initial"] and ack == feedback["ack"]
                    and all(prediction[key] == value for key, value in rerun.items()), "native replay changed")
        from_rgb, to_rgb = (live.optics.panels(image.content) for image in (b, c))
        shift = {name: [round(to_rgb[name][axis] - from_rgb[name][axis], 6) for axis in ("x", "y")]
                 for name in live.readout.PANELS}
        distance = (target - pose) * live.step.UNIT
        optical = all(abs(shift[name][0] + distance * 882.619817 / z) <= 1.5 and abs(shift[name][1]) < 2
                      for name, z in (("cyan", 4), ("amber", 8)))
        exact = prediction["intact"]
        cut = prediction["cut"]
        known_inputs[arm] = inputs
        result[arm] = {"initial": row["initial"], "picked": selected, "key": physical["key"], "rgb": list(keys),
                       "tonic": [runner.digest(codes[key]) for key in keys], "native": prediction["proposal"],
                       "cut": cut, "cut_route_equal": all(exact[key] == cut[key]
                                                        for key in ("prepared_us", "route_spikes")),
                       "presentation_optical": optical, "shift_px": shift, "moved": target != pose,
                       "changed_tonic": codes[b.key] != codes[c.key], "feedback": feedback["ack"],
                       "lead_us": ((physical["hid_ns"] or physical["operation_ns"]) - prediction["response_ns"]) // 1000,
                       "durable_lead_us": ((physical["hid_ns"] or physical["operation_ns"])
                                           - physical["durable_ns"]) // 1000}
    learned, swapped = (result[k] for k in ARMS)
    require(all(learned["initial"][key] == swapped["initial"][key] for key in ("cells", "contacts")),
            "unmatched native cell or contact budget")
    paired = known_inputs["learned"] == known_inputs["swapped"]
    measures = [value for arm in ARMS for value in known_inputs[arm].values()]
    source_inputs = (item[key] for item in training["learned"] for key in "abc")
    overlaps = [len(a & b) for a, b in zip(forecast.picture_sets(measures), forecast.picture_sets(source_inputs), strict=True)]
    return info | {"arms": result, "same_rgb_prefix": learned["rgb"][:2] == swapped["rgb"][:2],
                   "exact_training_overlap": {"tonic": overlaps[0], "support": overlaps[1]},
                   "same_exact_tonic_prefix": paired, "paired_physical_choice": paired
                   and all(result[arm]["picked"] == info["expected"][arm] for arm in ARMS)
                   and learned["moved"] and learned["changed_tonic"] and not swapped["moved"]
                   and not swapped["changed_tonic"] and all(r["presentation_optical"] for r in result.values())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("capture", "verify"))
    parser.add_argument("--binary-sha256", required=True)
    for name in ("private", "scene", "sensor", "binary"):
        parser.add_argument("--" + name, type=lambda s: Path(s).resolve(), required=True)
    parser.add_argument("--output", type=lambda s: Path(s).resolve(), default=RESULT)
    args = parser.parse_args()
    info, training = protocol(args), curriculum()
    if args.command == "capture":
        require(not args.output.exists(), "preserve prior observations")
        capture(args, info, training)
    measured = observe(args, info, training, args.command == "verify")
    require(protocol(args) == info, "changed media or executable")
    if args.command == "capture":
        args.output.parent.mkdir(exist_ok=True, parents=True)
        runner.save(args.output, measured)
    require(runner.load(args.output) == measured, "replay differed")
    print({arm: row["picked"] for arm, row in measured["arms"].items()},
          measured["same_exact_tonic_prefix"], measured["paired_physical_choice"], flush=True)
