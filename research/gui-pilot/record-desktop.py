#!/usr/bin/env python3
"""Record the running QEMU desktop continuously on its recording QMP socket."""

import argparse
from pathlib import Path
import subprocess
import tempfile
import time

from pilot_qmp import request, session


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("socket", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seconds", type=int, default=90)
    parser.add_argument("--fps", type=int, default=10)
    parser.add_argument("--stop-file", type=Path,
                        help="After --seconds, keep recording until this path exists.")
    args = parser.parse_args()
    if args.seconds < 1 or args.fps < 1:
        parser.error("Duration and frame rate must be positive.")
    args.output.parent.mkdir(exist_ok=True, parents=True)

    command = [
        "ffmpeg", "-nostdin", "-loglevel", "error", "-n",
        "-f", "image2pipe", "-framerate", str(args.fps), "-vcodec", "ppm", "-i", "pipe:0",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", args.output,
    ]
    with tempfile.TemporaryDirectory(prefix="nerva-screen-") as directory:
        frame_path = Path(directory) / "screen.ppm"
        with session(args.socket) as stream, subprocess.Popen(
            command, stdin=subprocess.PIPE
        ) as encoder:
            assert encoder.stdin is not None
            try:
                request(stream, "screendump", filename=str(frame_path))
                previous = frame_path.read_bytes()
                start = time.monotonic()
                frame_index = 0
                while True:
                    deadline = start + frame_index / args.fps
                    if frame_index >= args.seconds * args.fps and (
                        args.stop_file is None or args.stop_file.exists()
                    ):
                        break
                    time.sleep(max(0, deadline - time.monotonic()))
                    request(stream, "screendump", filename=str(frame_path))
                    now = time.monotonic()
                    captured_index = max(frame_index, int((now - start) * args.fps))
                    # Preserve elapsed time when a screen capture misses a deadline.
                    for _ in range(frame_index, captured_index):
                        encoder.stdin.write(previous)
                    previous = frame_path.read_bytes()
                    encoder.stdin.write(previous)
                    frame_index = captured_index + 1
            finally:
                encoder.stdin.close()
            if encoder.wait() != 0:
                raise RuntimeError("FFmpeg could not write the recording.")


if __name__ == "__main__":
    main()
