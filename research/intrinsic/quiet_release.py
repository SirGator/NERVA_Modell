"""H221. One free choice per fresh native restart from each H220 local endpoint.

python -B -m intrinsic.quiet_release "$INTR/H220" "$INTR/setup-H221/results.json"
Use an 8 GiB cgroup with swap disabled. No guest input or subsequent image.
"""
import argparse
from collections import Counter
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from observatory import journal
from . import anticipate, live_contacts, quiet_audit as check, quiet_study as lab
from .audit import require
from .hundred import budget, process
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .local_pattern import patterns
from .prediction_prefix import motor
from .sequence_origin import archive
from .terminal_audit import ATTENUATE, COMMANDS, N, PORTS, TICKS, pixels

START = lab.END + 9*TICKS
BRANCHES = ("local","open","other")


def inputs(last, other, pending):
    require(last["arm"]==other["arm"]=="local" and last["slot"]==8 and last["role"]=="own"
            and other["slot"]==0 and other["role"]=="preview" and other["task"]==last["task"]^1
            and not other["executed"] and not other["sent"] and last["sent"]==pending==last["net"]["keys"],
            "unpaired tasks or wrong pending motor copy")
    # Only the partner's raster is borrowed. Its state and preview gate never enter.
    return (("local",last["after"],pending),("open",last["after"],pending),("local",other["image"],pending))


def frame(folder, image):
    data = pixels(folder,image).translate(ATTENUATE)
    return data,sha256(b"1280,800:"+data).hexdigest()


def memory(root):
    """Recover the frozen counters without replaying a single teaching frame."""
    saved = lab.old.header(root/"course.nvm")["prediction"]
    def counts(row):
        return Counter({(0,int(c)):v for c,v in row.items()})
    layer = anticipate.Anticipation()
    layer.seen = counts(saved["seen"])
    layer.coactive = [counts(row) for row in saved["coactive"]]
    return layer,[counts(saved[k]) for k in ("quiet","shifted")]


def outcome(net, pending):
    channels = motor(net,pending,net["prediction"]["relay"])
    impulses = sum(net["motor"])
    leaders = [k for k,v in channels.items() if v["rank"]==1 and v["count"]]
    reason = "choice" if net["keys"] else ("tie" if impulses else "silent")
    return dict(keys=net["keys"],reason=reason,leaders=leaders,impulses=impulses,
                active=sum(v>0 for v in net["motor"]),channels=channels,
                relay=sum(sum(b["relay"]) for b in net["bins"]),
                inhibited_ticks=sum(b["inhibition"] for b in net["bins"]),
                quiet=net["quiet"],prediction=net["prediction"],local=net["local"])


def compare(local, control):
    require(local["prediction"]==control["prediction"] and local["local"]==control["local"]
            and control["quiet"]==dict(local["quiet"],connected=False)
            and local["visual_trace"]==control["visual_trace"], "different upstream response")
    for a,b in zip(local["bins"],control["bins"],strict=True):
        require(all(a[k]==b[k] for k in ("relay","core","traffic","motor_arrivals","copy","signature")),
                "different upstream motor inputs")
    if not local["quiet"]["connected"]:
        require(exact(local,control),"difference without inhibitory input")
    return dict(suppressed=bool(control["keys"]) and not local["keys"],
                changed=local["keys"]!=control["keys"],
                impulse_difference=sum(control["motor"])-sum(local["motor"]))


def totals(cases):
    counts = {}
    for branch in BRANCHES:
        obs = [c[branch] for c in cases]
        counts[branch] = dict(connected=sum(r["quiet"]["connected"] for r in obs),
                              relay=sum(r["relay"] for r in obs),impulses=sum(r["impulses"] for r in obs),
                              **{k:sum(r["reason"]==k for r in obs) for k in ("choice","tie","silent")})
    counts.update(correct=sum(c["correct"] for c in cases),
                  suppressed=sum(c["comparison"]["suppressed"] for c in cases),
                  released=sum(c["local"]["quiet"]["connected"] and not c["other"]["quiet"]["connected"]
                               for c in cases))
    return counts


def measure(root,tmp):
    folder = root/"tests"
    runs,audit,rows = archive(root,"tests")
    require(root.name=="H220" and audit["windows"]==len(rows)==216 and audit["trials"]==len(runs)==24
            and audit["source"]==journal.fingerprint(Path(check.__file__)), "full H220 audit")
    study = lab.build.verify(root)
    learned = lab.course(root)
    layer,counts = memory(root)
    previews = {r["task"]:r for r in rows if r["arm"]=="local" and r["slot"]==0}
    require(set(previews)==set(lab.TASKS) and START==31056, "local task coverage")
    cases = []
    peak = 0
    ppm = tmp/"sensor.ppm"
    for arm,part,trial,task in lab.schedule():
        if arm!="local":
            continue
        run = runs[trial]
        last,other = rows[trial*9+8],previews[task^1]
        name = f"tests/states/local-{part}.nvm"
        saved = root/name
        endpoint = audit["endpoints"][name]
        pending = run["pending"]
        require((last["task"],last["trial"],run["save"],run["count"])==(task,trial,name,9)
                and run["after"]==endpoint["sha256"] and endpoint["tick"]==START
                and endpoint["last_action"]==pending and last["net"]["end"]==START*10000,
                "H220 local endpoint")
        target = COMMANDS[(task^1)%2][0]
        case = dict(task=task,trial=trial,last=last["i"],pending=pending,endpoint=endpoint["sha256"],
                    primary=audit["arms"]["local"]["trials"][part]["primary"],
                    last_connected=last["net"]["quiet"]["connected"],
                    last_changed=last["image"]!=last["after"],other_task=task^1,target=target)
        model,prior,_ = live_contacts.history(saved,START)
        nets = {}
        for branch,(program,image,copy) in zip(BRANCHES,inputs(last,other,pending),strict=True):
            require(journal.fingerprint(saved)==endpoint["sha256"] and
                    journal.fingerprint(root/program)==study["artifacts"][program], "changed endpoint or program")
            data,sensor = frame(folder,image)
            if branch=="other":
                require(sensor==other["sensor"],"partner sensor mismatch")
            ppm.write_bytes(b"P6\n1280 800\n255\n"+data)
            guard = budget(tmp,N,study["dims"],peak)
            with process(root/program,N,saved,expected_tick=START) as (info,query):
                net = query(ppm,copy)
            require(info["peak"]<guard["reserve"] and net["start"]==START*10000+1
                    and net["end"]==(START+TICKS)*10000, "resource use or timing")
            peak=max(peak,info["peak"])
            gray = np.frombuffer(data,np.uint8).reshape(800,1280,3).sum(2,dtype=np.int16)
            fields = anticipate.features(gray,"pooled")
            local = live_contacts.observe(model,patterns(prior,gray),PORTS.index(copy[0]) if copy else None,
                                          learn=False)
            require(net["local"]==dict(local,coupled=True), "local field or motor copy")
            check.ref.check_prediction(net,fields,"tolerant",layer,model.on,learned)
            check.verify_quiet(net,fields,program,layer.seen,counts)
            case[branch] = dict(image=image,sensor=sensor,program=program,**outcome(net,copy))
            nets[branch] = net
        case["comparison"] = compare(nets["local"],nets["open"])
        case["correct"] = case["other"]["keys"]==[target]
        cases.append(case)
        print(task,pending,[case[b]["keys"] for b in BRANCHES],target,flush=True)
    require(len(cases)==8,"all local endpoints")
    return dict(protocol="H221",source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H221.md")),
                study=learned["study"],course=journal.fingerprint(root/"course.json"),
                audit=journal.fingerprint(folder/"audit.json"),tick=START,peak=peak,
                cases=cases,totals=totals(cases))


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    root,output=args.archive.resolve(),args.output.resolve()
    require(not args.output.is_symlink() and not output.exists()
            and output.parent==root.parent/"setup-H221", "private output")
    memory_limit(100_000_000)
    output.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        result=measure(root,Path(tmp))
    with output.open("x") as f:
        f.write(journal.compact(result))
    print(result["totals"],journal.fingerprint(output))
