"""H159. Frozen H156 branches with a uniform lag in the context readout only."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import time

from observatory import classroom, file_choice as bench, journal
from observatory.rig import now
from .audit import require
from . import order_build as build, order_study as lab
from .hundred import sizes
from .hundred_controls import change, memory_limit
from .long_build import compile_models, hashes
from .terminal_audit import read

SOURCES = lab.SOURCES+("lag_study.py","H159.md")


def generate(root):
    source = root.parent/"H156"
    files = build.generate(source)
    require(hashes(files)==read(source/"study.json")["sources"],"reference source")
    code = files["hold.rs"]
    require("const OBSERVE: bool = false;" in code,"frozen program only")
    code = change(code,"let patterns = local.sample(&frame)?;",
                  """let previous_pairs = local.pairs()?;
        let patterns = local.sample(&frame)?;""")
    files["hold.rs"] = change(code,".sample(&local.pairs()?, local.excitation(&patterns), OBSERVE)?;",
                              ".sample(&previous_pairs, local.excitation(&patterns), OBSERVE)?;")
    return files


def origin(root):
    src = root.parent/"H156"
    original = build.verify(src)
    record = read(src/"train/audit.json")
    meta = read(src/"train/meta.json")
    require(record["replayed"] and record["manifest_sha256"]==journal.fingerprint(src/"train/meta.json")
            and meta["study"]==journal.fingerprint(src/"study.json") and
            [r["arm"] for r in meta["runs"]]==list(lab.ARMS), "reference lessons")
    return src,original,record,meta


def reference(study,training,meta):
    # This is an index of unchanged H156 files, never a new training session.
    return dict(reference_only=True,origin="H156",manifest=training["manifest_sha256"],
                study=study,completed=meta["completed"],runs=[
                    {key:r[key] for key in ("arm","count","save","pending","after")} for r in meta["runs"]])


def prepare(root):
    memory_limit(100_000_000)
    require(not any((root/k).exists() for k in ("study.json","hold","train")),"preserve variant")
    source,original,record,meta = origin(root)
    files = generate(root)
    with TemporaryDirectory(dir=root.parent) as work:
        tmp = Path(work)
        compile_models(tmp,files)
        require(sizes(tmp/"hold")==original["dims"],"model dimensions")
        shutil.copy2(tmp/"hold",root/"hold")
    (root/"train/states").mkdir(parents=True)
    for path in record["endpoints"]:
        shutil.copyfile(source/path,root/path)
    artifacts = {p:journal.fingerprint(root/p) for p in ("hold",*record["endpoints"])}
    journal.store(root/"study.json",dict(study="H159",parent=original["parent"],reference=meta["study"],
                  training=record["manifest_sha256"],sources=hashes(files),artifacts=artifacts,
                  dims=original["dims"],plan=journal.fingerprint(Path(__file__).with_name("H159.md")),
                  builder=journal.fingerprint(Path(__file__))))
    journal.store(root/"train/meta.json",reference(journal.fingerprint(root/"study.json"),record,meta))
    verify(root)


def verify(root):
    source,original,record,meta = origin(root)
    study = read(root/"study.json")
    require(study["study"]=="H159" and study["reference"]==meta["study"]
            and study["training"]==record["manifest_sha256"] and study["parent"]==original["parent"]
            and study["builder"]==journal.fingerprint(Path(__file__))
            and study["plan"]==journal.fingerprint(Path(__file__).with_name("H159.md"))
            and study["dims"]==original["dims"] and study["sources"]==hashes(generate(root))
            and set(study["artifacts"])=={"hold",*record["endpoints"]}
            and journal.fingerprint(root/"hold")==study["artifacts"]["hold"],"variant sources")
    require(read(root/"train/meta.json")==reference(journal.fingerprint(root/"study.json"),record,meta),
            "reference index")
    for path,state in record["endpoints"].items():
        require(study["artifacts"][path]==state["sha256"]==journal.fingerprint(root/path)
                ==journal.fingerprint(source/path),"training branch")
    return study


def run(root,guest):
    study = verify(root)
    src = root.parent/"H156"
    prior = read(src/"tests/audit.json")
    forecast = root.parent/"setup-H158/summary.json"
    expected = read(forecast)
    require(prior["replayed"] and expected["protocol"]=="H158" and
            expected["tests"]==prior["manifest_sha256"]==journal.fingerprint(src/"tests/meta.json") and
            expected["training"]==study["training"],"reference comparison")
    folder = root/"tests"
    iso = (guest/"iso.sha256").read_text().split()[0]
    require(read(src/"setup/meta.json")["iso"]==iso and shutil.disk_usage(root).free>(12<<30),
            "guest or storage")
    here = Path(__file__).parent
    meta = dict(protocol="H159",role="tests",created=time.time(),runs=[],iso=iso,
                study=journal.fingerprint(root/"study.json"),forecast=journal.fingerprint(forecast),
                setup=journal.fingerprint(src/"setup/meta.json"),lessons=study["training"],
                sources={p:journal.fingerprint(here/p) for p in SOURCES})
    first = peak = 0
    with bench.record(guest,folder,lab.BLANK) as streams,(folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        device,camera,_,_ = streams
        meta.update(clock=camera.start,devices=classroom.check_device(device.stream,guest,training=False))
        journal.store(folder/"meta.json",meta)
        for condition in lab.schedule("tests"):
            entry = lab.case(streams,folder,study,condition,first,peak,log)
            peak = max(peak,entry["info"]["peak"])
            first += entry["count"]
            meta["runs"].append(entry)
            journal.store(folder/"meta.json",meta)
    meta.update(completed=time.time(),hashes={p:journal.fingerprint(folder/p) for p in
                ("actions.jsonl","journal.jsonl","clock.jsonl","guest.mp4")})
    journal.store(folder/"meta.json",meta)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("--guest",type=Path)
    args = cli.parse_args()
    if args.guest:
        run(args.archive.resolve(),args.guest.resolve())
    else:
        prepare(args.archive.resolve())
