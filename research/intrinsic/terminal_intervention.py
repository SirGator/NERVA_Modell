"""H105 paired text controls. Offline, stopping at the first changed key or pause."""
import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from observatory import journal
from .audit import require
from .hundred import budget, process, sizes
from .hundred_audit import lines
from .terminal_audit import ATTENUATE, BAND, N, manifest, pixels, read, setup


def probe(root, out):
    info, tasks, _ = setup(root)
    blank = pixels(root/"setup", info["entries"][0]["before"])[BAND]
    folder = root/"tests"
    study = read(root/"study.json")
    meta = manifest(folder, "tests")
    binary = root/"fixed"
    require(journal.fingerprint(binary) == study["artifacts"]["fixed"] and
            meta["study"] == journal.fingerprint(root/"study.json") and
            meta["setup"] == journal.fingerprint(root/"setup/meta.json"), "provenance")
    rows = lines(folder/"journal.jsonl")
    details = []
    peak = 0
    with TemporaryDirectory() as work:
        path = Path(work)/"sensor.ppm"
        for run in meta["runs"]:
            start = root/run["old"]
            require(journal.fingerprint(start) == run["before"] and run["binary"] == "fixed", "wrong parent")
            i = run["first"]
            trial = rows[i:i+8]
            target = trial[0]["task"]
            for method, content in (("blank", blank), ("swap", tasks[target ^ 1])):
                result = dict(arm=run["arm"], task=target, method=method, windows=0, choice=None,
                              first={}, altered=None, original=None)
                budget(folder, N, sizes(binary), peak)
                with process(binary, N, start, expected_tick=run["tick"]) as (proc, query):
                    for step, row in enumerate(trial):
                        data = pixels(folder, row["image"])
                        require(data[BAND] == tasks[target] and row["task"] == target, "recorded instruction")
                        edited = (data[:BAND.start]+content+data[BAND.stop:]).translate(ATTENUATE)
                        Image.frombytes("RGB", (1280, 800), edited).save(path, format="PPM")
                        net = query(path, row["executed"])
                        result["windows"] += 1
                        for j, (original, modified) in enumerate(zip(row["net"]["bins"], net["bins"], strict=True)):
                            for field in ("visual", "visual_arrivals", "core", "motor_arrivals", "motor"):
                                if original[field] != modified[field]:
                                    result["first"].setdefault(field, step*32+j+1)
                        if net["keys"] != row["sent"]:
                            result.update(choice=step+1, original=row["sent"], altered=net["keys"])
                            break
                peak = max(peak, proc["peak"])
                details.append(result)
            print(run["arm"], target, [d["choice"] for d in details[-2:]], flush=True)
    require(len(details) == 32, "incomplete controls")
    journal.store(out, dict(tests=journal.fingerprint(folder/"meta.json"), details=details, peak=peak))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    probe(args.root.resolve(), args.out.resolve())
