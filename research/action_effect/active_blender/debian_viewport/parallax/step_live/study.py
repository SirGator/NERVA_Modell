"""Check native forecasts on live RGB before actual Blender keyboard events."""

import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from os import fsync
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from time import monotonic_ns
from unittest.mock import patch

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from .. import export as optics, forecast, forecast_restart, readout
from ..step_confirmation import capture as independent
from ..step_transfer import capture as step

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE / "results/evidence.json.gz"
BINARY = "b846c25c35a49475d0fc5afa3625fab89e1d21656a169357c748afa2deb90a8d"
CHECKPOINT = "614d2d9c345b53cd5a8ae56e42c0c5798aa6e84c00c3f9d70abf594340562677"
CHECKPOINT_FNV = "1062a24319fd79ee"
FIXTURE = "5549113bf2539f918c796fb0cea913ed67050532c7eacdf37e061b253016f9f0"
PAIRS = ((4, 18), (11, 25))
PORTS_BY_STEP = {4: (0, 3), 18: (0, 3), 11: (2, 1), 25: (2, 1)}
SCHEDULE = step.schedule()[:25]
FINE = optics.optics.prior.SENSOR
INVENTORY = {"cells": 166892, "contacts": 513732, "regions": 40}
VIEWPORT = step.base.viewport
ACTION = step.base.physical.action
DESKTOP = VIEWPORT.display.lab.room.desktop
IMAGE = ACTION.live.IMAGE


def protocol(scene, fine, binary, checkpoint):
    require(fingerprint(independent.ARCHIVE) == FIXTURE, "changed appearance source archive")
    fixture = runner.load(independent.ARCHIVE)
    assets = {name: fingerprint(scene / name) for name in VIEWPORT.ASSET_FILES}
    require(assets == fixture["assets"] | {"camera.blend": fixture["scenes"]["confirmation/near_left"]},
            "changed guest media")
    require(fingerprint(fine) == FINE and fingerprint(binary) == BINARY and fingerprint(checkpoint) == CHECKPOINT,
            "changed native inputs")
    require("-nic none" in VIEWPORT.boot_script(), "guest networking changed")
    source = (HERE / "PLAN.md", Path(__file__), Path(step.__file__),
              Path(forecast_restart.__file__), Path(optics.__file__))
    return {"sources": {str(path.relative_to(VIEWPORT.LAB)): fingerprint(path) for path in source},
            "checkpoint": {"sha256": CHECKPOINT, "fnv": CHECKPOINT_FNV, "completed": 96},
            "binary": BINARY, "fine": FINE, "assets": assets, "fixture": FIXTURE,
            "schedule": SCHEDULE, "inventory": INVENTORY}


def append(journal, value):
    print(json.dumps(value, separators=(",", ":"), sort_keys=True), file=journal, flush=True)
    fsync(journal.fileno())


def tonic(fine, images, folder):
    batch = {}
    for image in images:
        path = folder / f"{image.key}.rgb"
        require(sha256(image.content).hexdigest() == image.key, "changed RGB content")
        if not path.exists():
            path.write_bytes(image.content)
        else:
            require(path.read_bytes() == image.content, "changed temporary RGB")
        batch[image.key] = {"path": path}
    return optics.optics.prior.optics.encode(fine, batch)


def request(image_a, image_b, ports):
    return [{"a": image_a, "b": image_b, "c": None, "motor": port} for port in ports]


def native(binary, checkpoint, probes):
    response = forecast_restart.native(binary, [], probes, "--resume", checkpoint,
                                       "--expect-completed", "96", "--expect-hash", CHECKPOINT_FNV)
    require(not response["training"] and all(response[key] == count for key, count in INVENTORY.items()),
            "unexpected native state")
    require(len(response["probes"]) == len(probes), "incomplete native prediction")
    for result in response["probes"]:
        require(not result["outcome"] and not any(result["late"].values()) and result["receipt_count"] == 0
                and result["weight_changes"] == 0, "prediction had feedback or learning")
        require(all(cell["time_us"] <= forecast.EARLY_US for field in result["early"].values() for cell in field),
                "prediction outside blind window")
    return response


def predict(response, panels, ports):
    results = []
    for port, probe in zip(ports, response["probes"], strict=True):
        direction = -1 if step.DELTA[step.PORTS[port]] > 0 else 1
        counts = readout.native_fields(probe["early"], panels, panels, direction)
        signed = Counter(cell["direction"] for field in probe["early"].values() for cell in field)
        score = None
        if signed[direction] > signed[-direction] and all(sum(v) for v in counts.values()):
            fraction = sum((Fraction(v[1], sum(v)) for v in counts.values()), Fraction())
            score = [fraction.numerator, fraction.denominator]
        results.append({"port": port, "counts": counts, "signed_spikes": [signed[direction], signed[-direction]],
                        "score": score})
    return results


def disposition(short, long):
    if short is None or long is None:
        return "silent_or_wrong_direction"
    s, l = Fraction(*short), Fraction(*long)
    return "larger" if l > s else "tie" if l == s else "reversed"


def lap(vm, folder, fine, binary, checkpoint):
    disks = [device["inserted"]["ro"] for device in vm.request("query-block")]
    require(disks == [True, True], "unexpected media")
    frames, sensor = folder / "frames", folder / "sensor-input"
    frames.mkdir(mode=0o700)
    sensor.mkdir(mode=0o700)
    current = IMAGE.save(frames, VIEWPORT.stable(vm))
    previous, position = current, 0
    rows = []
    begin = monotonic_ns()
    with (folder / "journal.jsonl").open("x") as journal:
        for index, key in enumerate(SCHEDULE, 1):
            durable_ns = None
            if index in PORTS_BY_STEP:
                captured = monotonic_ns()
                ports = PORTS_BY_STEP[index]
                codes = tonic(fine, (previous, current), sensor)
                probes = request(codes[previous.key], codes[current.key], ports)
                dispatched = monotonic_ns()
                response = native(binary, checkpoint, probes)
                answered = monotonic_ns()
                pre = {"kind": "prediction", "step": index, "scheduled_port": step.PORTS.index(key),
                       "a": previous.key, "b": current.key,
                       "a_known_ns": captured - begin, "query_ns": dispatched - begin,
                       "response_ns": answered - begin, "request": probes, "native": response,
                       "rates": predict(response, optics.panels(current.content), ports)}
                append(journal, pre)
                durable_ns = monotonic_ns()
                rows.append(pre)
            calls = []
            tap = vm.device.tap

            def timed_tap(*args, **kwargs):
                calls.append(monotonic_ns())
                return tap(*args, **kwargs)

            with patch.object(vm.device, "tap", timed_tap):
                after, hardware = ACTION.execute(vm, frames, current, position, key)
            require(len(calls) == int(key != "wait"), "unexpected keyboard activity")
            require(durable_ns is None or durable_ns < calls[0], "key sent before durable prediction")
            receipt = {"kind": "receipt", "step": index, "key": key, "before": current.key, "after": after.key,
                       **hardware, "capture_ns": monotonic_ns() - begin,
                       "prediction_durable_ns": None if durable_ns is None else durable_ns - begin,
                       "hid_ns": None if not calls else calls[0] - begin}
            append(journal, receipt)
            rows.append(receipt)
            previous, current, position = current, after, hardware["after_pose"]
    return {"readonly": disks, "rows": rows}


def capture(args, info):
    require(not args.private.is_relative_to(VIEWPORT.LAB.parent), "store physical raw images outside git")
    args.private.mkdir(mode=0o700)
    with TemporaryDirectory(prefix="stage-", dir=args.private) as work:
        stage = Path(work)
        shutil.copyfile(VIEWPORT.HERE / "guest.py", stage / "guest.py")
        (stage / "viewport.py").write_text(step.operator())
        with patch.object(VIEWPORT, "HERE", stage), patch.object(ACTION, "endpoint", step.endpoint):
            with VIEWPORT.guest(args.scene, args.private) as vm:
                trace = lap(vm, args.private, args.sensor, args.binary, args.checkpoint)
    runner.save(args.private / "trace.json.gz", info | trace)


def private_check(args, info):
    trace = runner.load(args.private / "trace.json.gz")
    require(all(trace[key] == value for key, value in info.items()), "private trace provenance changed")
    require(trace["readonly"] == [True, True], "unexpected media")
    rows = [json.loads(row) for row in (args.private / "journal.jsonl").read_text().splitlines()]
    require(rows == trace["rows"], "private fsynced journal differs")
    receipts, predictions = {}, {}
    for row in rows:
        number = row["step"]
        slots = receipts if row["kind"] == "receipt" else predictions
        require(number not in slots and (slots is receipts or number not in receipts), "out-of-order journal")
        slots[number] = row
    require(list(receipts) == list(range(1, len(SCHEDULE) + 1)) and set(predictions) == set(PORTS_BY_STEP),
            "missing scheduled events")
    position = 0
    for i, key in enumerate(SCHEDULE, 1):
        row = receipts[i]
        target = step.endpoint(position, key)
        expected = None if key == "wait" else {"event": key.upper() + "_ARROW", "pose": target}
        require(row["before_pose"] == position and row["after_pose"] == target and row["key"] == key
                and row["event"] == expected and row["reports"] == ([] if key == "wait" else [[key], []])
                and (i == 1 or row["before"] == receipts[i - 1]["after"]), "changed physical history")
        position = target
    return receipts, predictions


def observe(args, info, replay):
    receipts, predictions = private_check(args, info)
    cases = {}
    for index, entry in predictions.items():
        first, second = receipts[index - 1], receipts[index]
        require(first["before"] == entry["a"] and first["after"] == entry["b"] == second["before"]
                and first["capture_ns"] <= entry["a_known_ns"] < entry["query_ns"] <= entry["response_ns"]
                < second["prediction_durable_ns"] < second["hid_ns"] < second["capture_ns"],
                "feedback was not held out in real time")
        ports = PORTS_BY_STEP[index]
        require(entry["scheduled_port"] == step.PORTS.index(second["key"])
                and entry["scheduled_port"] in ports, "actual motor differs")
        digests = (entry["a"], entry["b"], second["after"])
        images = [IMAGE(DESKTOP.read_rgb(args.private / "frames", digest), digest) for digest in digests]
        center = optics.panels(images[1].content)
        with TemporaryDirectory(prefix="encode-", dir=args.private) as folder:
            codes = tonic(args.sensor, images, Path(folder))
        reconstructed = request(codes[digests[0]], codes[digests[1]], ports)
        require(reconstructed == entry["request"] and (not replay or
                native(args.binary, args.checkpoint, reconstructed) == entry["native"]),
                "recorded prediction differs from exact replay")
        rates = predict(entry["native"], center, ports)
        require(rates == entry["rates"], "pre-action rates changed")
        final = optics.panels(images[2].content)
        shift = step.DELTA[second["key"]] * step.UNIT
        delta = {name: [round(final[name][k] - center[name][k], 6) for k in ("x", "y")]
                 for name in readout.PANELS}
        optical = all(abs(delta[name][0] + shift * 882.619817 / depth) <= 1.5 and abs(delta[name][1]) < 2
                      for name, depth in (("cyan", 4), ("amber", 8)))
        cases[index] = {"step": index, "actual_port": entry["scheduled_port"], "modeled_ports": list(ports),
                        "rgb": list(digests), "tonic": [runner.digest(codes[digest]) for digest in digests],
                        "request": reconstructed, "native_sha256": runner.digest(entry["native"]), "rates": rates,
                        "same_live_input_port_order": disposition(rates[0]["score"], rates[1]["score"]),
                        "pred_before_hid_us": (second["hid_ns"] - entry["response_ns"]) // 1000,
                        "durable_before_hid_us": (second["hid_ns"] - second["prediction_durable_ns"]) // 1000,
                        "actual_shift_px": delta, "optical": optical, "receipt": second}
    pairs = []
    for short, long in PAIRS:
        a, b = cases[short], cases[long]
        same = a["tonic"][:2] == b["tonic"][:2]
        order = disposition(a["rates"][0]["score"], b["rates"][1]["score"])
        larger = all(abs(a["actual_shift_px"][name][0]) < abs(b["actual_shift_px"][name][0])
                     for name in readout.PANELS)
        pairs.append({"short_step": short, "long_step": long, "same_rgb_prefix": a["rgb"][:2] == b["rgb"][:2],
                      "same_tonic_prefix": same, "c_tonic_distinct": a["tonic"][2] != b["tonic"][2],
                      "optically_larger": larger and a["optical"] and b["optical"], "native_order": order})
    return info | {"cases": list(cases.values()), "pairs": pairs, "receipts": list(receipts.values())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("capture", "verify"))
    for name in ("private", "scene", "sensor", "binary", "checkpoint"):
        parser.add_argument("--" + name, type=lambda s: Path(s).resolve(), required=True)
    parser.add_argument("--archive", type=lambda s: Path(s).resolve(), default=ARCHIVE)
    args = parser.parse_args()
    info = protocol(args.scene, args.sensor, args.binary, args.checkpoint)
    if args.command == "capture":
        require(not args.archive.exists(), "preserve previous live measurement")
        capture(args, info)
    observed = observe(args, info, replay=args.command == "verify")
    require(protocol(args.scene, args.sensor, args.binary, args.checkpoint) == info, "changed read-only inputs")
    if args.command == "capture":
        args.archive.parent.mkdir(exist_ok=True, parents=True)
        runner.save(args.archive, observed)
    require(runner.load(args.archive) == observed, "changed live replay")
    print(observed["pairs"], flush=True)
