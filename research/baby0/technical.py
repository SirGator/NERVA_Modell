"""Small public diagnostics of the development runs, without private VM or model state."""

import argparse
import gzip
import json
from pathlib import Path

from ndm_desktop.model import digest

from .audit import audit
from .state import load
from .vm import HERE, require

OUT = HERE / "technical"
RUNS = ("live", "live2", "operator")


def collect(base):
    OUT.mkdir()
    manifest = load(base / "live2/manifest.json")
    record = {"manifest": manifest, "trials": {}}
    for name in RUNS:
        path = base / name
        require(load(path / "manifest.json") == manifest, "development binary mismatch")
        raw = (path / "journal.jsonl").read_bytes()
        (OUT / (name + ".jsonl.gz")).write_bytes(gzip.compress(raw, mtime=0))
        data = {"sha256": digest(raw), "status": load(path / "status.json")}
        if name != "live":
            data["audit"] = audit(path)
        record["trials"][name] = data
    (OUT / "evidence.json").write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")


def verify():
    report = load(OUT / "evidence.json")
    for name in RUNS:
        meta = report["trials"][name]
        raw = gzip.decompress((OUT / (name + ".jsonl.gz")).read_bytes())
        require(digest(raw) == meta["sha256"], "journal digest")
        rows = [json.loads(line) for line in raw.splitlines()]
        steps = [r for r in rows if r["kind"] == "live"]
        require([r["step"] for r in steps] == list(range(1, len(steps) + 1)), "steps")
        if name == "live":
            require(not meta["status"]["ok"] and len(steps) == 70, "preliminary failure")
            continue
        result = meta["audit"]
        require(meta["sha256"] == result["journal"] and result["steps"] == len(steps), "prefix")
        require(all(r["result"]["action"] == r["applied"] for r in steps), "unsent output")
        require(result["counts"]["changed"] == sum(r["changed"] for r in steps), "images")
        require(result["first"] == {r["new"]: r["step"] for r in steps if r["new"]}, "features")
        if name == "live2":
            checks = [r for r in rows if r["kind"] == "checkpoint"]
            require([r["slot"] for r in checks] == ["a", "b", "a"], "slot reuse")
            resumed, = [r for r in rows if r["kind"] == "start" and r["resume"]]
            require(resumed["step"] == 140 and checks[1]["after"] == resumed["rgb"], "resume")
            require(len(steps) == 180 and result["counts"].get("manual", 0) == 0, "test length")
        else:
            manual = [r for r in rows if r["kind"] == "manual"]
            require(len(manual) == 2 and all(r["step"] == 47 and r["detached"] for r in manual),
                    "takeover boundary")
            require(steps[46]["applied"] == "right" and steps[47]["rgb"] == manual[-1]["after"],
                    "stale image")
            require(steps[47]["result"]["pixels"] == 2706 and
                    all(v == 0 for v in steps[47]["result"]["response"].values()), "copy pending")
        print(name, len(steps), result["counts"]["changed"], "changed")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--collect", type=Path, help="first export of private development data only")
    args = p.parse_args()
    if args.collect:
        collect(args.collect)
    verify()
