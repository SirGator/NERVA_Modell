#!/usr/bin/env python3
"""Boot an isolated Linux graphical guest and record one NERVA episode."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from pilot_qmp import request, session


def visible_board(path):
    """Look for one green and one yellow marker on the two guest.c rows."""
    header, size, maximum, pixels = path.read_bytes().split(b"\n", 3)
    width, height = map(int, size.split())
    if (header != b"P6" or maximum != b"255" or width < 70 or height < 50
            or len(pixels) != width * height * 3):
        raise RuntimeError("Invalid QMP image")
    cell, band = width // 7, height // 5
    green = yellow = 0
    for col in range(7):
        x = col * cell + cell // 2
        top = 3 * ((2 * band + band // 6) * width + x)
        bottom = top + 3 * (band // 2) * width
        r, g, b = pixels[top:top + 3]
        green += g > 160 and r < 130 and b < 160
        r, g, b = pixels[bottom:bottom + 3]
        yellow += r > 200 and g > 160 and b < 120
    return green == yellow == 1


def wait_visible(socket, path):
    # The serial ready message can precede simpledrm's first scanout.
    deadline = time.monotonic() + 5
    with session(socket) as stream:
        while time.monotonic() < deadline:
            request(stream, "screendump", filename=str(path))
            if visible_board(path):
                return
            time.sleep(0.05)
    raise RuntimeError("Guest is ready but the A/D board never became visible")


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
    parser.add_argument("--qemu", default=os.environ.get("QEMU_SYSTEM_X86_64"))
    parser.add_argument("--firmware", type=Path, default=os.environ.get("QEMU_FIRMWARE_DIR"))
    parser.add_argument("--accel", choices=("kvm", "tcg"), default="kvm")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--start", type=int, choices=range(7), default=3)
    parser.add_argument("--target", type=int, choices=range(7), default=5)
    parser.add_argument("--sensor-resolution", type=int, choices=(8, 16, 64), default=64)
    parser.add_argument("--keyboard", choices=("ad", "wasd", "full"), default="ad")
    parser.add_argument("--projection", choices=("local", "distributed"),
                        help="Default for recurrent A/D with at least four cells is distributed.")
    parser.add_argument("--homeostasis-scope", choices=("all", "core", "core_sensor", "sensor"),
                        help="Default for A/D is core, other layouts use all.")
    parser.add_argument("--steps", type=int, default=40)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--processing", type=int, default=256)
    args = parser.parse_args()
    if args.homeostasis_scope is None:
        args.homeostasis_scope = "core" if args.keyboard == "ad" else "all"
    supports_distributed = args.keyboard == "ad" and args.processing >= 4
    if args.projection is None:
        args.projection = "distributed" if supports_distributed else "local"
    if args.projection == "distributed" and not supports_distributed:
        parser.error("Distributed projection requires A/D and at least four processing cells.")
    qemu_env = os.environ.copy()
    if not args.qemu:
        args.qemu = shutil.which("qemu-system-x86_64")
    if not args.qemu:
        runtime = source.parents[2] / "VM/debian13/tools/usr"
        args.qemu = runtime / "bin/qemu-system-x86_64"
        if not args.qemu.is_file():
            parser.error("QEMU unavailable. Supply --qemu or install qemu-system-x86_64.")
        args.firmware = args.firmware or runtime / "share/qemu"
        qemu_env["QEMU_MODULE_DIR"] = str(runtime / "lib/qemu")
        qemu_env["LD_LIBRARY_PATH"] = os.pathsep.join(
            filter(None, (str(runtime / "lib"), qemu_env.get("LD_LIBRARY_PATH"))))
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
        ready_socket = work / "ready.sock"
        command = [
            args.qemu, "-accel", args.accel, "-m", "256", "-nic", "none",
            "-display", "none", "-qmp", f"unix:{socket},server=on,wait=off",
            "-qmp", f"unix:{ready_socket},server=on,wait=off",
            "-serial", f"file:{guest_log}", "-kernel", args.kernel.resolve(),
            "-initrd", initrd, "-append",
            f"console=ttyS0 quiet rdinit=/init vga=0x317 -- start={args.start} target={args.target}",
        ]
        if args.firmware is not None:
            command.extend(["-L", args.firmware.resolve()])
        with (output / "qemu.log").open("wb") as log, subprocess.Popen(
            command, stdout=log, stderr=subprocess.STDOUT, env=qemu_env
        ) as vm:
            try:
                wait_ready(vm, guest_log)
                wait_visible(ready_socket, work / "ready.ppm")
                subprocess.run([
                    args.model.resolve(), "attach", socket, "--keyboard", args.keyboard,
                    "--sensor-resolution", str(args.sensor_resolution),
                    "--homeostasis-scope", args.homeostasis_scope,
                    *(["--distributed-io"] if args.projection == "distributed" else []),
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

    if not visible_board(agent / "first.ppm"):
        raise RuntimeError(f"Missing board in first model frame. Check the guest display in {output}.")

    events = guest_log.read_text(errors="replace").splitlines()
    actions = [line for line in events if line.startswith("PILOT_ACTION ")]
    guest_error = any(line.startswith("PILOT_ERROR") for line in events)
    summary = {
        "start": args.start, "target": args.target, "seed": args.seed,
        "decision_budget": args.steps, "processing_neurons": args.processing,
        "sensor_resolution": args.sensor_resolution, "keyboard": args.keyboard,
        "homeostasis_scope": args.homeostasis_scope,
        "projection": args.projection,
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
