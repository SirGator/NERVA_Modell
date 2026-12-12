"""H136. Same sealed H135 state in every condition. Only feedback inhibition and output coupling vary."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from . import local_build as base
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .hundred_controls import change, memory_limit
from .long_build import compile_models, hashes
from .terminal_audit import N, read

START = 24624
PARENT = "train/states/coupled-1.nvm"
ARMS = ("muted","coupled","damped","quiet")


def program(arm):
    return ("damped" if arm == "quiet" else arm)+"/hold"


def generate(root, profile):
    src = root.parent/"H135"
    files = base.generate(src, "coupled")
    require(hashes(files) == read(src/"study.json")["records"]["coupled"]["sources"], "H135 changed")
    if profile == "muted":
        files["hold.rs"] = change(files["hold.rs"],"const COUPLED: bool = true;", "const COUPLED: bool = false;")
    elif profile == "damped":
        key = "hundred/reentry.rs"
        files[key] = change(files[key],"16 * size + 15 * active.len() as i32;",
                            "16 * size + 15 * active.len() as i32 + 128 * i32::from(copy[i]);")
    else:
        require(profile == "coupled","unknown condition")
    return files


def origin(root):
    src = root.parent/"H135"
    prior = base.verify(src)
    audit = read(src/"train/audit.json")
    parent = audit["endpoints"][PARENT]
    require(audit["replayed"] and parent["tick"] == START and journal.fingerprint(src/PARENT) == parent["sha256"]
            and audit["manifest_sha256"] == journal.fingerprint(src/"train/meta.json")
            and read(src/"tests/meta.json")["hashes"]["journal.jsonl"] == journal.fingerprint(src/"tests/journal.jsonl")
            and journal.fingerprint(src/"coupled/hold") == prior["artifacts"]["coupled/hold"], "prior state")
    return src, parent


def check(tmp, src, binary, group, profile):
    def execute(old, save, first, last):
        guard = budget(tmp, N, sizes(binary), 0)
        trace = []
        with process(binary,N,old,save,expected_tick=START+32*first) as (info, query):
            for r in group[first:last]:
                image = tmp/"screen.ppm"
                journal.restore_frame(src/"tests", r["sensor"], image)
                trace.append(query(image,r["executed"]))
        require(info["peak"] < guard["reserve"], "resources")
        return trace

    mid, end, restart = (tmp/k for k in ("mid","end","restart"))
    direct = execute(src/PARENT,end,0,5)
    split = execute(src/PARENT,mid,0,3)+execute(mid,restart,3,5)
    require(all(exact(x,y) for x,y in zip(direct,split,strict=True))
            and journal.fingerprint(end) == journal.fingerprint(restart), "restart")
    for x,r in zip(direct,group,strict=True):
        expected = r["net"]
        if profile == "coupled":
            require(exact(x,expected), "original replay")
        else:
            local = dict(expected["local"],coupled=profile!="muted")
            if profile == "damped":
                local["drive"] = [v-128*int(c) for v,c in zip(local["drive"],x["bins"][0]["copy"],strict=True)]
                local["fired"] = [p for p,v in enumerate(local["drive"]) if v>=8]
            require(x["local"] == local and x["visual_trace"] == expected["visual_trace"], "local state")
            for j,(b,e) in enumerate(zip(x["bins"],expected["bins"],strict=True)):
                require(b["relay"] == [int(profile!="muted" and 1<=j<=8 and p in local["fired"])for p in range(29)]
                        and all(b[k]==e[k] for k in e if k not in ("us","motor","relay")), "unrelated change")
    digest = journal.fingerprint(end)
    for f in mid,end,restart:
        f.unlink()
    return digest


def build(root):
    memory_limit(100_000_000)
    require(not (root/"study.json").exists(), "preserve study")
    prior,parent = origin(root)
    group = [r for r in journal.entries(prior/"tests") if r["trial"]==4 and r["slot"]<5]
    require(len(group)==5 and group[0]["executed"]==parent["last_action"],"samples")
    artifacts, records = {}, {}
    with TemporaryDirectory(dir=root.parent) as work:
        for profile in ARMS[:3]:
            tmp = Path(work)/profile
            files = generate(root,profile)
            if profile == "coupled":
                tmp.mkdir()
                shutil.copy2(prior/"coupled/hold",tmp/"hold")
            else:
                compile_models(tmp,files)
            checks = check(tmp,prior,tmp/"hold",group,profile)
            records[profile] = dict(sources=hashes(files),restart=checks)
            artifacts[program(profile)] = journal.fingerprint(tmp/"hold")
            print("verified",profile,checks,flush=True)
        for file in artifacts:
            target = root/file
            target.parent.mkdir(exist_ok=True)
            require(not target.exists(),"preserve binary")
            shutil.copy2(Path(work)/file,target)
    shutil.copyfile(prior/PARENT,root/"start.nvm")
    artifacts["start.nvm"] = parent["sha256"]
    journal.store(root/"study.json",dict(study="H136",parent=parent,artifacts=artifacts,records=records,
                  dims=sizes(root/program("coupled")),builder=journal.fingerprint(Path(__file__)),
                  plan=journal.fingerprint(Path(__file__).with_name("H136.md"))))
    verify(root)


def verify(root):
    prior,parent = origin(root)
    data = read(root/"study.json")
    require(data["study"]=="H136" and data["parent"]==parent and data["artifacts"]["start.nvm"]==parent["sha256"]
            and data["plan"]==journal.fingerprint(Path(__file__).with_name("H136.md"))
            and data["builder"]==journal.fingerprint(Path(__file__))
            and set(data["artifacts"]) == {"start.nvm"} | {program(a) for a in ARMS}
            and all(journal.fingerprint(root/k)==v for k,v in data["artifacts"].items())
            and all(data["records"][p]["sources"]==hashes(generate(root,p)) for p in ARMS[:3]), "H136 source")
    return data


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    build(cli.parse_args().archive.resolve())
