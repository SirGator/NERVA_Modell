"""Re-encode the new guest RGB through the original 8×8, 32×20 and phasic paths."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import capture as c
from ..transition_bank import export as original


def sources():
    base = runner.load(c.bank.ARCHIVE)
    require(fingerprint(Path(original.__file__)) == base["export"] and
            c.bank.optics.encoding_sources() == base["encoding"] and c.bank.optics.known.SENSOR == base["fine"],
            "different optic implementation")
    return {"export": fingerprint(Path(__file__)), "encoding": base["encoding"], "fine": base["fine"]}


def encode(root, assets, binary):
    capture = runner.load(root / "capture.json.gz")
    info = c.metadata(assets)
    require(info == runner.load(root / "sources.json") and
            capture == info | {"sessions": capture["sessions"]}, "different media, host or study plan")
    sensors = sources()
    require(fingerprint(binary) == sensors["fine"], "changed sensor binary")
    sessions = [original.split(s) for s in capture["sessions"]]
    require(tuple(s["order"] for s in sessions) == c.bank.ORDERS, "changed acquisition order")
    coarse, fine, effects, pixels = {}, {}, {}, []
    with ThreadPoolExecutor(max_workers=2) as pool:
        streams = [pool.submit(original.encode_session, root / s["order"], s, binary) for s in sessions]
        for stream in streams:
            low, high, metrics = stream.result()
            pixels.append(metrics)
            for measured, records in ((low["tonic"], coarse), (high, fine)):
                for key, code in measured.items():
                    require(records.setdefault(key, code) == code, "different output for identical RGB")
            for edge in low["effects"]:
                require(effects.setdefault(tuple(edge["pair"]), edge) == edge, "inconsistent difference pulses")
    require(info == c.metadata(assets) and sensors == sources() and fingerprint(binary) == sensors["fine"],
            "physical inputs or software changed during replay")
    return info | sensors | {"sessions": sessions, "pixels": pixels, "coarse": coarse, "stimuli": fine,
                             "phasic": list(effects.values())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "verify"))
    for name in ("private", "assets", "sensor"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--archive", type=Path, default=c.ARCHIVE)
    args = parser.parse_args()
    measured = encode(args.private, args.assets, args.sensor)
    if args.command == "record":
        require(not args.archive.exists(), "preserve previous archive")
        args.archive.parent.mkdir(exist_ok=True)
        runner.save(args.archive, measured)
    require(runner.load(args.archive) == measured, "different sensor or hardware replay")
    print("verified", len(measured["sessions"]), "guests", len(measured["coarse"]), "images",
          len(measured["phasic"]), "pairs")
