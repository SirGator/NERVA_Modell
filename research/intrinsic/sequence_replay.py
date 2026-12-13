"""H192. Verify each closed guest trial from the initial network and sensor frames."""
import argparse
import json
from pathlib import Path
import time
from observatory import journal
from .audit import require
from . import sequence_study as lab, spacing_replay as check, terminal_audit as k, tail_motor


def identity(study,run,rows):
    return dict(check.identity(study,run,rows),collector=journal.fingerprint(Path(__file__)))


def collect(root,dest,follow):
    require(not dest.resolve().is_relative_to(root.resolve()), "private receipt directory")
    folder = root/"tests"
    study = lab.verify(root)
    exe = tail_motor.verified(root.parent/"setup-H144")
    dest.mkdir(exist_ok=True)
    for i,c in enumerate(lab.schedule()):
        while True:
            meta = k.read(folder/"meta.json")
            if len(meta["runs"]) > i:
                break
            require(follow and not meta.get("completed"), "missing completed run")
            time.sleep(2)
        run = meta["runs"][i]
        arm,part = c["arm"],c["part"]
        require(meta["study"] == journal.fingerprint(root/"study.json") and meta["role"] == "tests"
                and (run["arm"],run["part"],run["first"],run["count"]) == (arm,part,i*lab.SLOTS,lab.SLOTS)
                and (run["old"],run["before"],run["tick"],run["binary"]) == lab.origin(study,arm)
                and run["save"] == f"tests/states/{arm}-{part}.nvm", "unexpected replay origin")
        with (folder/"journal.jsonl").open() as stream:
            for _ in range(run["first"]):
                next(stream)
            seq = [json.loads(next(stream)) for _ in range(lab.SLOTS)]
        key = identity(study,run,seq)
        receipt = dest/f"{i}.json"
        if receipt.exists():
            require(k.read(receipt)["identity"] == key, "changed run or verifier")
            continue
        peak = k.replay(root,"tests",study,dict(runs=[dict(run,first=0)]),seq)
        verified = check.independent(root,"tests",run,seq,exe)
        journal.store(receipt,dict(identity=key,peak=peak,verified=verified))
        print("checked",i,run["save"],flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("receipts",type=Path)
    cli.add_argument("--follow",action="store_true")
    args = cli.parse_args()
    collect(args.archive.resolve(),args.receipts,args.follow)
