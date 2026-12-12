"""H166. Replay complete variable-length trials and check each recorded pathway."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import time

from observatory import journal
from . import clause_study as lab, terminal_audit as k
from .audit import require
from .lag_replay import check, identity as lag_identity
from .duration_replay import validate, report


MODES = ("replay", "independent")


def schedule():
    cases = list(lab.schedule())
    counts = Counter((c.arm,c.task,c.cue) for c in cases)
    require(counts==Counter((arm,t,b) for arm in lab.ARMS for t in lab.desk.INDICES for b in "wx")
            and len(cases)==96 and all(c.preview==c.visible==1 for c in cases),"clause coverage")
    return cases


def identity(run, batch, mode):
    return dict(**lag_identity(run, batch, mode), clause=journal.fingerprint(Path(__file__)),
                study=journal.fingerprint(Path(lab.__file__)))


def collect(root, dest, mode, follow):
    require(mode in MODES and not dest.resolve().is_relative_to(root.resolve()), "private receipt target")
    cases = schedule()
    study = lab.verify(root)
    digest = journal.fingerprint(root/"study.json")
    folder = root/"tests"
    path = folder/"journal.jsonl"
    dest.mkdir(exist_ok=True, parents=True)

    def manifest(trial):
        while True:
            if (folder/"meta.json").is_file():
                meta = k.read(folder/"meta.json")
                require((meta["study"], meta["protocol"], meta["role"]) == (digest, "H166", "tests")
                        and len(meta["runs"]) <= len(cases), "manifest")
                if trial < len(meta["runs"]) or meta.get("completed"):
                    require(trial < len(meta["runs"]) or trial == len(cases), "missing trial")
                    return meta
            require(follow, "recording incomplete")
            time.sleep(2)

    manifest(0)
    recorded, first, checksum = [], 0, sha256()
    with path.open("rb") as stream:
        for i, case in enumerate(cases):
            run = manifest(i)["runs"][i]
            batch = []
            for _ in range(case.count):
                line = stream.readline()
                checksum.update(line)
                batch.append(json.loads(line))
            validate(case, i, first, run, batch)
            out = dest/f"{i}.json"
            info = identity(run, batch, mode)
            if not out.exists():
                if mode == "replay":
                    peak = k.replay(root, "tests", study, dict(runs=[run]), [None]*first+batch)
                    result = dict(peak=peak)
                else:
                    result = check(root, "tests", run, batch)
                journal.store(out, dict(identity=info, **result))
            report(out, info, case.count)
            recorded.append(run)
            first += case.count
            print("tests", mode, i, first, flush=True)
        final = manifest(len(cases))
        require(final["runs"] == recorded and not stream.read(1) and journal.fingerprint(root/"study.json") == digest
                and checksum.hexdigest() == final["hashes"]["journal.jsonl"] == journal.fingerprint(path),
                "changed or incomplete recording")
    print("passed", flush=True)


def receipts(dest, runs, rows, mode):
    cases = schedule()
    require(mode in MODES and len(runs) == len(cases) and len(rows) == sum(c.count for c in cases),
            "receipt coverage")
    data, first = [], 0
    for i, (case, run) in enumerate(zip(cases, runs, strict=True)):
        batch = rows[first:first+case.count]
        validate(case, i, first, run, batch)
        data.append(report(dest/f"{i}.json", identity(run, batch, mode), case.count))
        first += case.count
    return data


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("dest", type=Path)
    cli.add_argument("mode", choices=MODES)
    cli.add_argument("--follow", action="store_true")
    args = cli.parse_args()
    collect(args.archive.resolve(), args.dest.resolve(), args.mode, args.follow)
