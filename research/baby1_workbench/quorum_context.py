"""Vary layout and cursor on copies of one Baby-1 checkpoint."""

import argparse
import os
from pathlib import Path

from baby0.state import atomic, environment, fingerprint, load, organism
from baby0.vm import guest, require
from ndm_desktop.model import digest
from sensor_adaptation.capture import place

from . import layout


def compare(snapshot, output, current_layout, previous_layout, previous_position):
    os.umask(0o077)
    pair = load(snapshot / "pair.json")
    config = load(snapshot / "manifest.json")
    require(config.get("relocated_layout") and current_layout != previous_layout,
            "expected two distinct layouts of a relocated workbench")
    require(fingerprint(snapshot / "manifest.json") == pair["manifest"], "changed manifest")
    for name in ("model.ndm", "vm.bin", "screen.rgb.gz"):
        require(fingerprint(snapshot / name) == pair["files"][name], "changed checkpoint " + name)
    current_position = tuple(pair["xy"])
    previous_position = tuple(previous_position)
    require(current_position != previous_position, "use distinct cursor positions")
    source = layout.guest_source(config.get("painted_cursor_only", False), True)
    require(environment(guest_source=source) == config["environment"], "different checkpoint environment")
    output.mkdir(mode=0o700, parents=True)
    results = []
    for index in (current_layout, previous_layout):
        area = output / f"layout-{index}"
        area.mkdir()
        with guest(area, snapshot / "vm.bin", current_position, guest_source=source) as vm:
            vm.verify_rendered_cursor = config.get("verify_rendered_cursor", False)
            initial, _ = vm.settled_frame()
            require(digest(initial) == pair["after"], "guest image differs after restore")
            if index != current_layout:
                layout.move_layout(vm, index)
            for label, xy in (("current", current_position), ("previous", previous_position)):
                if tuple(vm.xy) != xy:
                    place(vm, xy)
                screen, _ = vm.settled_frame()
                branch = area / label
                branch.mkdir()
                (branch / "probe.rgb").write_bytes(screen)
                with organism(branch, config, snapshot / "model.ndm") as model:
                    result = model.step(screen)
                require(result["step"] == pair["step"] + 1 and result["mode"] == config["arm"],
                        "restored model does not match the probe")
                results.append(dict(result, layout=index, xy=xy, digest=digest(screen)))
    atomic(output / "report.json", dict(checkpoint=pair["step"], model=pair["files"]["model.ndm"],
                                        guest=pair["files"]["vm.bin"], results=results))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--current-layout", required=True, choices=range(len(layout.LAYOUTS)), type=int)
    parser.add_argument("--previous-layout", required=True, choices=range(len(layout.LAYOUTS)), type=int)
    parser.add_argument("--previous-position", required=True, nargs=2, type=int, metavar=("X", "Y"))
    compare(**vars(parser.parse_args()))
