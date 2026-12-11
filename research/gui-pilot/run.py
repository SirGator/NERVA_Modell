#!/usr/bin/env python3
"""Boot an isolated Linux graphical guest and record one NERVA episode."""

import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import time


def wait_ready(vm, log):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        status = log.read_text(errors="replace") if log.exists() else ""
        if "PILOT_ERROR" in status or vm.poll() is not None:
            raise RuntimeError(f"Guest startup failed. See {log} and qemu.log.")
        if "PILOT_READY" in status:
            return
        time.sleep(0.1)
    raise RuntimeError(f"Guest startup timed out. See {log} and qemu.log.")


def main():
    source = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", type=Path, required=True)
    parser.add_argument("--model", type=Path, default=source.parents[1] / "Modell/target/release/nerva-vm")
    parser.add_argument("--qemu", default="qemu-system-x86_64")
    parser.add_argument("--firmware", type=Path)
    parser.add_argument("--accel", choices=("kvm", "tcg"), default="kvm")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--start", type=int, choices=range(7), default=3)
    parser.add_argument("--target", type=int, choices=range(7), default=5)
    parser.add_argument("--sensor-resolution", type=int, choices=(8, 16, 64), default=64)
    parser.add_argument("--keyboard", choices=("ad", "wasd", "full"), default="ad")
    parser.add_argument("--steps", type=int, default=40)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--processing", type=int, default=256)
    args = parser.parse_args()
    if args.start == args.target or min(args.steps, args.processing) < 1:
        parser.error("Use distinct start and target cells and positive step and neuron counts.")
    for path in (args.kernel, args.model):
        if not path.is_file():
            parser.error(f"Missing file: {path}")

    output = args.output.resolve()
    output.mkdir(parents=True)
    guest_log = output / "guest.log"
    agent = output / "agent"
    with tempfile.TemporaryDirectory(prefix="nerva-gui-") as directory:
        work = Path(directory)
        root = work / "root"
        (root / "dev").mkdir(parents=True)
        subprocess.run(["cc", "-Wall", "-Wextra", "-Werror", "-O2", "-static",
                        source / "guest.c", "-o", root / "init"], check=True)
        initrd = work / "guest.cpio"
        with initrd.open("wb") as archive:
            subprocess.run(["cpio", "--quiet", "-o", "-H", "newc"], cwd=root,
                           input=b"dev\ninit\n", stdout=archive, check=True)

        socket = work / "qmp.sock"
        command = [
            args.qemu, "-accel", args.accel, "-m", "256", "-nic", "none",
            "-display", "none", "-qmp", f"unix:{socket},server=on,wait=off",
            "-serial", f"file:{guest_log}", "-kernel", args.kernel.resolve(),
            "-initrd", initrd, "-append",
            f"console=ttyS0 quiet rdinit=/init vga=0x317 -- start={args.start} target={args.target}",
        ]
        if args.firmware is not None:
            command.extend(["-L", args.firmware.resolve()])
        with (output / "qemu.log").open("wb") as log, subprocess.Popen(
            command, stdout=log, stderr=subprocess.STDOUT
        ) as vm:
            try:
                wait_ready(vm, guest_log)
                subprocess.run([
                    args.model.resolve(), "attach", socket, "--keyboard", args.keyboard,
                    "--sensor-resolution", str(args.sensor_resolution),
                    "--pulse-keys", "--record-frames", "--steps", str(args.steps),
                    "--processing", str(args.processing), "--seed", str(args.seed),
                    "--output", agent,
                ], check=True)
            finally:
                if vm.poll() is None:
                    vm.terminate()
                    try:
                        vm.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        vm.kill()
                        vm.wait()

    _, _, _, pixels = (agent / "first.ppm").read_bytes().split(b"\n", 3)
    if not pixels or pixels == pixels[:3] * (len(pixels) // 3):
        raise RuntimeError(f"Uniform initial frame. Check the guest display in {output}.")

    events = guest_log.read_text(errors="replace").splitlines()
    actions = [line for line in events if line.startswith("PILOT_ACTION ")]
    guest_error = any(line.startswith("PILOT_ERROR") for line in events)
    summary = {
        "start": args.start, "target": args.target, "seed": args.seed,
        "decision_budget": args.steps, "processing_neurons": args.processing,
        "sensor_resolution": args.sensor_resolution, "keyboard": args.keyboard,
        "guest_actions": len(actions),
        "success": "PILOT_SUCCESS" in events if not guest_error else None,
    }
    (output / "episode.json").write_text(json.dumps(summary, indent=2) + "\n")
    subprocess.run([
        "ffmpeg", "-nostdin", "-loglevel", "error", "-framerate", "20",
        "-i", agent / "frames/%06d.ppm", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", output / "episode.mp4",
    ], check=True)
    print(json.dumps(summary))
    if guest_error:
        raise RuntimeError(f"Guest reported an error. See {guest_log}.")


if __name__ == "__main__":
    main()
