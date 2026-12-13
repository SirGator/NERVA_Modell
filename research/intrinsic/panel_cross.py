"""H236. Factor the observed Xfce panel and assignment after an identical prefix."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from . import transfer_study as lab, terminal_audit as k
from .hundred import budget, process
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .sequence_origin import archive

PANEL = 27*1280*3


def crossed(target,donor):
    require(len(target)==len(donor)==1280*800*3,"sensor shape")
    return donor[:PANEL]+target[PANEL:]


def first_look(a,b):
    require(a[PANEL:k.BAND.start]==b[PANEL:k.BAND.start] and a[k.BAND.stop:]==b[k.BAND.stop:]
            and a[:PANEL]!=b[:PANEL] and a[k.BAND]!=b[k.BAND],"unmatched first look")
    def count(left,right):
        return sum(left[i:i+3]!=right[i:i+3] for i in range(0,len(left),3))
    return dict(panel=count(a[:PANEL],b[:PANEL]),text=count(a[k.BAND],b[k.BAND]))


def details(net):
    p = net["prediction"]
    return dict(keys=net["keys"],motor=net["motor"],relay=p["relay"],familiar=p["familiar"],
                gaps=[p["familiar"]-p["excite"][k.PORTS.index(key)] for key in ("l","p")],
                core=sum(sum(b["core"]) for b in net["bins"]),signature=net["bins"][-1]["signature"])


def probe(root,study,work,batch,donor,swap,peak):
    frame = work/"input.ppm"
    guard = budget(work,k.N,study["dims"],peak)
    folder = root/"tests"
    choice = None
    events = []
    pending = []
    with process(root/"successor",k.N,root/"course.nvm",expected_tick=lab.START) as (info,query):
        for slot,(r,peer) in enumerate(zip(batch,donor,strict=True)):
            require(r["executed"]==pending and r["slot"]==peer["slot"]==slot,"different history")
            original = k.pixels(folder,r["sensor"])
            altered = crossed(original,k.pixels(folder,peer["sensor"])) if swap and slot>=9 else original
            frame.write_bytes(b"P6\n1280 800\n255\n"+altered)
            net = query(frame,pending)
            if slot<9 or not swap:
                require(exact(net,r["net"]),"origin differs")
            pending = net["keys"] if slot else []
            if slot>=9:
                events.append(dict(slot=slot,input=sha256(b"1280,800:"+altered).hexdigest(),
                                   changed=not exact(net,r["net"]),**details(net)))
            if pending!=r["sent"]:
                require(swap and slot>=9,"different original choice")
                choice = slot
                break
    require(info["peak"]<guard["reserve"],"peak")
    return dict(task=batch[9]["task"],panel=(donor if swap else batch)[9]["task"],
                first_difference=choice,events=events),max(peak,info["peak"])


def measure(root,work):
    study = lab.verify(root)
    _,audit,rows = archive(root,"tests")
    require(audit["windows"]==len(rows)==272,"coverage")
    pair = [rows[17*i:17*(i+1)] for i in (12,13)]
    require([b[9]["task"] for b in pair]==[30,31] and all(b[0]["task"]==9 for b in pair),"trials")
    for a,b in zip(*pair,strict=True):
        if a["slot"]>=9:
            break
        require(a["sensor"]==b["sensor"] and a["sent"]==b["sent"] and
                a["executed"]==b["executed"] and exact(a["net"],b["net"]),"unequal prefix")
    first = [k.pixels(root/"tests",g[9]["sensor"]) for g in pair]
    delta = first_look(*first)
    for image,g in zip(first,pair,strict=True):
        require(all(k.pixels(root/"tests",r["sensor"])[:PANEL]==image[:PANEL] for r in g[9:]),
                "panel not stable")
    reports = []
    peak = 0
    for swap in (False,True):
        for i in (0,1):
            result,peak = probe(root,study,work,pair[i],pair[1-i],swap,peak)
            reports.append(result)
            print(result["task"],result["panel"],result["first_difference"],result["events"][0],flush=True)
    return dict(protocol="H236",peak=peak,delta=delta,reports=reports,
                source=journal.fingerprint(Path(__file__)),plan=journal.fingerprint(Path(__file__).with_name("H236.md")),
                study=journal.fingerprint(root/"study.json"),audit=journal.fingerprint(root/"tests/audit.json"))


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    root,path=args.archive.resolve(),args.output.resolve()
    require(root.name=="H234" and path.parent==root.parent/"setup-H236" and not args.output.is_symlink()
            and not path.exists(),"private output")
    memory_limit(100_000_000)
    path.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as tmp:
        result=measure(root,Path(tmp))
    with path.open("x") as f:
        f.write(journal.compact(result))
    print(journal.fingerprint(path))
