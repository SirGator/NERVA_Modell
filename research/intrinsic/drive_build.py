"""H139. One constant on the motor projection of the native H136 model."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from . import cue_build as old
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .hundred_controls import change, memory_limit
from .long_audit import checked_lines
from .long_build import compile_models, hashes
from .terminal_audit import N, read

START = old.START
ARMS = ("muted", "damped", "quiet")
GAIN = "0.009375"


def program(arm):
    require(arm in ARMS, "unknown H139 condition")
    return old.program(arm)


def generate(src, profile):
    files = old.generate(src, "damped")
    require(hashes(files) == read(src/"study.json")["records"]["damped"]["sources"], "H136 sources")
    require(profile in ARMS[:2], "unknown model")
    text = change(files["hold.rs"], "at, arrivals[i] as f32 * 0.01875 +",
                  f"at, arrivals[i] as f32 * {GAIN} +")
    if profile == "muted":
        text = change(text, "const COUPLED: bool = true;", "const COUPLED: bool = false;")
    files["hold.rs"] = text
    return files


def origin(root):
    src = root.parent/"H136"
    study = old.verify(src)
    record = read(src/"tests/audit.json")
    require(record["replayed"] and record["manifest_sha256"] == journal.fingerprint(src/"tests/meta.json")
            and read(src/"tests/meta.json")["setup"] == journal.fingerprint(src/"setup/meta.json"),
            "prior recording")
    return src, study["parent"], record["manifest_sha256"]


def projection(net, reference, coupled):
    """The same forced input history must preserve every upstream measurement."""
    local = dict(reference["local"], coupled=coupled)
    bins = []
    for j, (b, r) in enumerate(zip(net["bins"], reference["bins"], strict=True)):
        relay = [int(coupled and p in local["fired"] and 1 <= j <= 8) for p in range(29)]
        bins.append(dict(r, motor=b["motor"], relay=relay))
    normalized = dict(reference, local=local, bins=bins, keys=net["keys"], motor=net["motor"])
    require(exact(net, normalized), "changed upstream state or relay")


def check(tmp, src, binary, group, profile):
    def execute(old, save, first, last):
        limit = budget(tmp, N, sizes(binary), 0)
        trace = []
        path = tmp/"screen.ppm"
        with process(binary, N, old, save, expected_tick=START+32*first) as (info, query):
            for r in group[first:last]:
                journal.restore_frame(src/"tests", r["sensor"], path)
                trace.append(query(path, r["executed"]))
        require(info["peak"] < limit["reserve"], "resources")
        return trace

    mid, end, restart = (tmp/k for k in ("mid", "end", "restart"))
    direct = execute(src/"start.nvm", end, 0, 5)
    split = execute(src/"start.nvm", mid, 0, 3) + execute(mid, restart, 3, 5)
    require(all(exact(x, y) for x, y in zip(direct, split, strict=True))
            and journal.fingerprint(end) == journal.fingerprint(restart), "restart")
    for x, r in zip(direct, group, strict=True):
        projection(x, r["net"], profile != "muted")
    require(any(x["motor"] != r["net"]["motor"] for x, r in zip(direct, group)), "no motor change")
    return journal.fingerprint(end)


def build(root):
    memory_limit(100_000_000)
    require(not (root/"study.json").exists(), "preserve study")
    src, parent, manifest = origin(root)
    group = checked_lines(src/"tests/journal.jsonl", read(src/"tests/meta.json")["hashes"]["journal.jsonl"],
                          keep=lambda i: i//5 == 76)
    require(len(group) == 5 and group[0]["arm"] == "damped" and group[0]["cue"] == ["w"]
            and group[0]["executed"] == parent["last_action"], "reference trial")
    artifacts, records = {}, {}
    with TemporaryDirectory(dir=root.parent) as work:
        for profile in ARMS[:2]:
            tmp = Path(work)/profile
            files = generate(src, profile)
            compile_models(tmp, files)
            digest = check(tmp, src, tmp/"hold", group, profile)
            records[profile] = dict(sources=hashes(files), restart=digest)
            artifacts[program(profile)] = journal.fingerprint(tmp/"hold")
            print("verified", profile, digest, flush=True)
        for file in artifacts:
            target = root/file
            target.parent.mkdir(exist_ok=True)
            require(not target.exists(), "preserve binary")
            shutil.copy2(Path(work)/file, target)
    shutil.copyfile(src/"start.nvm", root/"start.nvm")
    artifacts["start.nvm"] = parent["sha256"]
    journal.store(root/"study.json", dict(study="H139", parent=parent, artifacts=artifacts, records=records,
                  reference=manifest, gain=GAIN, dims=sizes(root/program("damped")),
                  builder=journal.fingerprint(Path(__file__)),
                  plan=journal.fingerprint(Path(__file__).with_name("H139.md"))))
    verify(root)


def verify(root):
    src, parent, manifest = origin(root)
    data = read(root/"study.json")
    require(data["study"] == "H139" and data["parent"] == parent and data["reference"] == manifest
            and data["artifacts"]["start.nvm"] == parent["sha256"] and data["gain"] == GAIN
            and data["plan"] == journal.fingerprint(Path(__file__).with_name("H139.md"))
            and data["builder"] == journal.fingerprint(Path(__file__))
            and set(data["artifacts"]) == {"start.nvm"} | {program(a) for a in ARMS}
            and all(journal.fingerprint(root/k) == v for k, v in data["artifacts"].items())
            and all(data["records"][p]["sources"] == hashes(generate(src, p)) for p in ARMS[:2]),
            "H139 source or archive")
    return data


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    build(cli.parse_args().archive.resolve())
