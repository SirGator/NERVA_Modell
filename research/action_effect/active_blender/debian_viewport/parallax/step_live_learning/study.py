"""Feed acknowledged live camera outcomes into an immutable checkpoint chain."""

import argparse
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from time import monotonic_ns
from unittest.mock import patch

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from .. import forecast_restart
from ..step_live import study as live

HERE = Path(__file__).resolve().parent
RESULT = HERE / "results/summary.json"
LESSONS = (3, 0, 0, 3, 3, 0, 0, 3)
KEYS = {0: "up", 3: "right", 2: "left", 1: "down"}
RIGHT = (0, 3)
LEFT = (2, 1)


def protocol(args):
    prior = live.protocol(args.scene, args.sensor, args.binary, args.checkpoint)
    return {k: v for k, v in prior.items() if k != "schedule"} | {
        "live_learning": {name: fingerprint(HERE / name) for name in ("PLAN.md", "study.py")},
        "ports": {str(port): key for port, key in KEYS.items()}, "lesson_order": list(LESSONS),
    }


def call(binary, path, state, probes, experience=None, target=None):
    flags = ["--resume", path, "--expect-completed", str(state["completed"]), "--expect-hash", state["fnv"]]
    require((experience is None) == (target is None), "save requires exactly one real receipt")
    training = [] if experience is None else [experience]
    if target is not None:
        require(not target.exists(), "preserve immutable checkpoints")
        flags.extend(("--checkpoint-out", target))
    result = forecast_restart.native(binary, training, probes, *flags)
    require(all(result[name] == value for name, value in live.INVENTORY.items())
            and len(result["training"]) == len(training) and len(result["probes"]) == len(probes),
            "unexpected checkpoint/fork inventory")
    for probe in result["probes"]:
        require(not probe["outcome"] and not any(probe["late"].values()) and probe["receipt_count"] == 0
                and probe["weight_changes"] == 0, "blind fork received feedback")
        require(all(spike["time_us"] <= live.forecast.EARLY_US for field in probe["early"].values()
                    for spike in field), "blind forecast outside the declared window")
    if target is None:
        return result, state
    meta = result["checkpoint"]
    require(meta["completed"] == state["completed"] + 1 and meta["hash"] != state["fnv"]
            and meta["bytes"] == target.stat().st_size, "checkpoint did not advance one experience")
    return result, {"completed": meta["completed"], "fnv": meta["hash"], "sha256": fingerprint(target),
                    "last_batch_us": meta["last_batch_us"]}


class Camera:
    def __init__(self, vm, private, journal):
        self.vm = vm
        self.journal = journal
        self.folder = private / "frames"
        self.folder.mkdir(mode=0o700)
        self.position = 0
        self.begin = monotonic_ns()
        self.current = live.IMAGE.save(self.folder, live.VIEWPORT.stable(vm))

    def now(self):
        return monotonic_ns() - self.begin

    def act(self, port, phase):
        start_rgb = self.current.key
        issued = self.now()
        key = KEYS[port]
        tap = self.vm.device.tap
        send = []

        def stamp(*args, **kwargs):
            send.append(self.now())
            return tap(*args, **kwargs)

        with patch.object(self.vm.device, "tap", stamp):
            self.current, receipt = live.ACTION.execute(self.vm, self.folder, self.current, self.position, key)
        self.position = receipt["after_pose"]
        require(len(send) == 1 and issued <= send[0], "missing timed keyboard emission")
        value = {"kind": "hid", "phase": phase, "logical_port": port, "issued_ns": issued,
                 "hid_ns": send[0], "capture_ns": self.now(), "key": key,
                 "before": start_rgb, "after": self.current.key, **receipt}
        live.append(self.journal, value)
        return self.current, value

    def prefix(self, right, phase):
        require(self.position == 0, "prefix must begin at center")
        a, _ = self.act(2 if right else 3, phase)
        b, _ = self.act(3 if right else 2, phase)
        require(self.position == 0, "prefix did not return to center")
        return a, b


def probe(args, camera, inputs, path, state, ports, frames, phase, scheduled=None):
    a, b = frames
    stimuli = live.tonic(args.sensor, frames, inputs)
    probes = live.request(stimuli[a.key], stimuli[b.key], ports)
    response, _ = call(args.binary, path, state, probes)
    value = {"kind": "probe", "phase": phase, "state": state, "rgb": [a.key, b.key],
             "ports": list(ports), "scheduled": scheduled, "probes": probes, "native": response,
             "rates": live.predict(response, live.optics.panels(b.content), ports), "response_ns": camera.now()}
    live.append(camera.journal, value)
    return value


def run_guest(args, info, vm):
    disks = [entry["inserted"]["ro"] for entry in vm.request("query-block")]
    require(disks == [True, True], "unexpected media")
    inputs = args.private / "sensor-input"
    inputs.mkdir(mode=0o700)
    path, state = args.checkpoint, info["checkpoint"]
    lessons = []
    with (args.private / "journal.jsonl").open("x") as journal:
        camera = Camera(vm, args.private, journal)
        left = camera.prefix(False, "left-start")
        left_start = probe(args, camera, inputs, path, state, LEFT, left, "left-start")
        for index, port in enumerate(LESSONS, 1):
            phase = f"lesson-{index:02}"
            a, b = camera.prefix(True, phase + "-prefix")
            if index == 1:
                right = (a, b)
            before = probe(args, camera, inputs, path, state, RIGHT, (a, b), phase, port)
            durable = camera.now()
            c, receipt = camera.act(port, phase)
            require(before["response_ns"] < durable < receipt["hid_ns"] < receipt["capture_ns"]
                    and receipt["logical_port"] == before["scheduled"] and receipt["before"] == b.key,
                    "teaching receipt was not withheld from prediction")
            c_pulses = live.tonic(args.sensor, (c,), inputs)[c.key]
            acquired = next(p for p in before["probes"] if p["motor"] == port) | {"c": c_pulses}
            target = args.private / f"after-{index:02}.nerva"
            started = camera.now()
            result, state = call(args.binary, path, state, before["probes"], acquired, target)
            value = {"kind": "lesson", "phase": phase, "before": before, "receipt": receipt,
                     "durable_ns": durable, "acquisition_ns": started, "acquired": acquired,
                     "native": result, "state": state}
            live.append(journal, value)
            lessons.append(value)
            path = target
            camera.act(1 if port == 0 else 2, phase + "-reset")
        checks = [left_start,
                  probe(args, camera, inputs, path, state, RIGHT, right, "right-exact-final"),
                  probe(args, camera, inputs, path, state, LEFT, left, "left-exact-final")]
        for direction, ports in (("right", RIGHT), ("left", LEFT)):
            current = camera.prefix(direction == "right", direction + "-live-final")
            checks.append(probe(args, camera, inputs, path, state, ports, current, direction + "-live-final"))
    return {"protocol": info, "readonly": disks, "lessons": lessons, "checks": checks}


def record(args, info):
    require(not args.private.is_relative_to(live.VIEWPORT.LAB.parent), "keep checkpoint and images private")
    args.private.mkdir(mode=0o700)
    with TemporaryDirectory(prefix="stage-", dir=args.private) as temp:
        stage = Path(temp)
        shutil.copyfile(live.VIEWPORT.HERE / "guest.py", stage / "guest.py")
        (stage / "viewport.py").write_text(live.step.operator())
        with patch.object(live.VIEWPORT, "HERE", stage), patch.object(live.ACTION, "endpoint", live.step.endpoint):
            with live.VIEWPORT.guest(args.scene, args.private) as vm:
                trace = run_guest(args, info, vm)
    runner.save(args.private / "trace.json.gz", trace)


def images(args, hashes):
    return [live.IMAGE(live.DESKTOP.read_rgb(args.private / "frames", digest), digest) for digest in hashes]


def observe(args, info, replay):
    trace = runner.load(args.private / "trace.json.gz")
    require(trace["protocol"] == info and trace["readonly"] == [True, True], "changed trace provenance")
    journal = [json.loads(line) for line in (args.private / "journal.jsonl").read_text().splitlines()]
    require(len([row for row in journal if row["kind"] == "hid"]) == 38, "incomplete physical schedule")
    require([row for row in journal if row["kind"] == "lesson"] == trace["lessons"]
            and tuple(row["acquired"]["motor"] for row in trace["lessons"]) == LESSONS, "changed lesson schedule")
    checks = trace["checks"]
    path, state = args.checkpoint, info["checkpoint"]
    summary = []
    with TemporaryDirectory(prefix="verify-", dir=args.private) as work:
        scratch = Path(work)
        for index, item in enumerate(trace["lessons"], 1):
            before, receipt = item["before"], item["receipt"]
            port = LESSONS[index - 1]
            require(before["state"] == state and before["scheduled"] == receipt["logical_port"] == port
                    and before["response_ns"] < item["durable_ns"] < receipt["hid_ns"] < receipt["capture_ns"]
                    < item["acquisition_ns"] and receipt in journal and before in journal,
                    "changed live receipt chronology")
            keys = (*before["rgb"], receipt["after"])
            a, b, c = images(args, keys)
            codes = live.tonic(args.sensor, (a, b, c), scratch)
            probes = live.request(codes[a.key], codes[b.key], RIGHT)
            acquired = next(p for p in probes if p["motor"] == port) | {"c": codes[c.key]}
            require(probes == before["probes"] and acquired == item["acquired"] and b.key == receipt["before"]
                    and receipt["event"] == {"event": KEYS[port].upper() + "_ARROW",
                                             "pose": live.step.DELTA[KEYS[port]]}, "nonphysical acquisition")
            if replay:
                actual, _ = call(args.binary, path, state, probes)
                require(actual == before["native"], "changed prospective prediction")
                saved, new = call(args.binary, path, state, probes, acquired, scratch / f"after-{index:02}.nerva")
                require(saved == item["native"] and new == item["state"], "different checkpoint replay")
            path = args.private / f"after-{index:02}.nerva"
            state = item["state"]
            require(fingerprint(path) == state["sha256"] and state["completed"] == 96 + index,
                    "changed stored checkpoint")
            panel_b, panel_c = (live.optics.panels(image.content) for image in (b, c))
            shift = {name: [round(panel_c[name][axis] - panel_b[name][axis], 6) for axis in ("x", "y")]
                     for name in live.readout.PANELS}
            requested = live.step.DELTA[receipt["key"]] * live.step.UNIT
            require(all(abs(shift[name][0] + requested * 882.619817 / z) <= 1.5 and abs(shift[name][1]) < 2
                        for name, z in (("cyan", 4), ("amber", 8))), "unexpected live vertical/horizontal geometry")
            training, = item["native"]["training"]
            summary.append({"episode": state["completed"], "motor": port, "key": receipt["key"],
                            "before_episode": before["state"]["completed"], "state": state,
                            "rgb": list(keys), "tonic": [runner.digest(codes[key]) for key in keys], "shift_px": shift,
                            "causal_gap_us": (receipt["hid_ns"] - item["durable_ns"]) // 1000,
                            "weights_changed": training["weight_changes"], "confirmation_receipts": training["receipt_count"],
                            "pre_native_sha256": runner.digest(before["native"]), "pre_rates": before["rates"]})
        public_checks = {}
        for check in [trace["lessons"][0]["before"] | {"phase": "right-start"}, *checks]:
            a, b = images(args, check["rgb"])
            codes = live.tonic(args.sensor, (a, b), scratch)
            probes = live.request(codes[a.key], codes[b.key], check["ports"])
            require(probes == check["probes"], "changed control inputs")
            if replay:
                base = check["state"]["completed"] == 96
                response, _ = call(args.binary, args.checkpoint if base else path, check["state"], probes)
                require(response == check["native"], "changed control prediction")
            scores = [row["score"] for row in check["rates"]]
            public_checks[check["phase"]] = {"ports": check["ports"], "rates": check["rates"],
                                            "native_sha256": runner.digest(check["native"]),
                                            "tonic": [runner.digest(codes[im.key]) for im in (a, b)],
                                            "order": live.disposition(*scores)}
    return {"protocol": info, "episodes": summary, "checks": public_checks,
            "unique_training_prefixes": len({tuple(row["tonic"][:2]) for row in summary}),
            "total_weight_changes": sum(row["weights_changed"] for row in summary)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("capture", "verify"))
    for name in ("private", "scene", "sensor", "binary", "checkpoint"):
        parser.add_argument("--" + name, type=lambda s: Path(s).resolve(), required=True)
    parser.add_argument("--output", type=lambda s: Path(s).resolve(), default=RESULT)
    args = parser.parse_args()
    info = protocol(args)
    if args.command == "capture":
        require(not args.output.exists(), "preserve prior observation")
        record(args, info)
    result = observe(args, info, replay=args.command == "verify")
    require(protocol(args) == info, "original inputs changed")
    if args.command == "capture":
        args.output.parent.mkdir(exist_ok=True, parents=True)
        runner.save(args.output, result)
    require(runner.load(args.output) == result, "live experience replay changed")
    print({name: row["order"] for name, row in result["checks"].items()},
          result["total_weight_changes"], result["unique_training_prefixes"], flush=True)
