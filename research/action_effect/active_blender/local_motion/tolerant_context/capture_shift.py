#!/usr/bin/env python3
"""Collect one unmodified HID camera schedule with a shifted Blender viewport."""

import argparse
import gzip
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from action_effect.active_blender.debian_viewport import capture, verify

OFFSET = (-0.03125, 0.015625)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--private", required=True, type=Path)
    parser.add_argument("--physical", required=True, type=Path)
    parser.add_argument("--reference-private", required=True, type=Path)
    parser.add_argument("--sensor", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--export-existing", action="store_true")
    args = parser.parse_args()
    original = capture.HERE
    assets = args.assets.resolve(strict=True)
    folder = args.private.resolve()
    if args.output.exists() or folder.is_relative_to(capture.LAB.parent):
        parser.error("requires fresh output and a capture directory outside the source checkout")
    with gzip.open(args.physical, "rt") as source:
        original_capture = json.load(source)
    baseline = original_capture["sessions"][:1]
    reference, _ = verify.export_frames([args.reference_private], baseline, args.sensor.resolve(strict=True))
    if reference != {key: original_capture["stimuli"][key] for key in reference}:
        parser.error("the receptor build changed the original physical pulses")
    exposure = {name: fingerprint(assets / name) for name in capture.ASSET_FILES}
    metadata = folder / "complete.json"
    if not args.export_existing:
        folder.mkdir(mode=0o700, parents=True)
        original_viewport = (original / "viewport.py").read_text()
        marker = "                space.region_3d.view_camera_zoom = 16.0\n"
        if original_viewport.count(marker) != 1:
            raise ValueError("published viewport setup changed")
        shifted = original_viewport.replace(
            marker, marker + f"                space.region_3d.view_camera_offset = {OFFSET!r}\n",
        )
        compile(shifted, "shifted viewport.py", "exec")
        with TemporaryDirectory(prefix="nerva-optics-source-") as stage:
            capture.HERE = Path(stage)
            shutil.copyfile(original / "guest.py", capture.HERE / "guest.py")
            (capture.HERE / "viewport.py").write_text(shifted)
            try:
                with capture.guest(assets, folder) as vm:
                    result = capture.collect(vm, folder)
            finally:
                capture.HERE = original
        result.update(assets=exposure)
        metadata.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    result = json.loads(metadata.read_text())
    if exposure != result["assets"]:
        parser.error("the Blender assets used for the physical capture changed")
    verify.receipts(result)
    stimuli, pixels = verify.export_frames([folder], [result], args.sensor.resolve(strict=True))
    artifact = {"offset": OFFSET, "sessions": [result], "pixels": pixels, "stimuli": stimuli,
                "sensor": fingerprint(args.sensor)}
    data = (json.dumps(artifact, sort_keys=True, separators=(",", ":")) + "\n").encode()
    with args.output.open("xb") as target:
        target.write(gzip.compress(data, mtime=0))


if __name__ == "__main__":
    main()
