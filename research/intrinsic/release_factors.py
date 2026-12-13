"""H222. Independently cross the visible word and terminal contents after H220.

python -B -m intrinsic.release_factors "$INTR/H220" "$INTR/setup-H222/results.json"
"""
import argparse
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from observatory import journal
from . import anticipation_setup, quiet_release as q
from .audit import require
from .hundred import budget, process
from .hundred_controls import memory_limit
from .terminal_audit import ATTENUATE, BAND, COMMANDS, N, PORTS, TICKS, pixels, read

BRANCHES = ("same","word","clear","other")


def identity(raw):
    return sha256(b"1280,800:"+raw).hexdigest()


def location(mask):
    y,x = np.where(mask)
    require(x.size>0, "missing pixel contrast")
    return dict(pixels=int(x.size), x=[int(x.min()),int(x.max())], y=[int(y.min()),int(y.max())],
                positions=sha256(np.packbits(mask).tobytes()).hexdigest())


def check_images(images, word):
    def diff(a,b):
        return np.any(images[a]!=images[b],axis=2)
    letters = diff("clear","other")
    lower = diff("same","clear")
    require(np.array_equal(letters,word) and np.array_equal(diff("same","word"),word)
            and np.array_equal(diff("word","other"),lower) and not (letters & lower).any()
            and np.array_equal(diff("same","other"),letters|lower), "non-factorial image change")
    a,b = location(letters),location(lower)
    require(80<=a["y"][0]<=a["y"][1]<135 and b["y"][0]>=264, "outside intended regions")
    return dict(word=a,terminal=b)


def views(final, own, partner, mask):
    """Only 'word' is synthetic. All comparisons are repeated after attenuation."""
    def rgb(raw):
        return np.frombuffer(raw,np.uint8).reshape(800,1280,3)
    word = rgb(final).copy()
    word[mask] = rgb(partner)[mask]
    images = dict(same=final,word=word.tobytes(),clear=own,other=partner)
    raw = check_images({k:rgb(v) for k,v in images.items()},mask)
    sensor = {k:v.translate(ATTENUATE) for k,v in images.items()}
    difference = check_images({k:rgb(v) for k,v in sensor.items()},
                              mask & (rgb(sensor["clear"])!=rgb(sensor["other"])).any(2))
    return images,sensor,dict(rgb=raw,sensor=difference)


def selection(task,branch,keys):
    require(branch in BRANCHES, "unexpected condition")
    visible = task ^ int(branch in ("word","other"))
    target = COMMANDS[visible%2][0]
    return dict(task=visible,target=target,aligned=keys==[target] if keys else None)


def totals(cases):
    out = {}
    for branch in BRANCHES:
        obs = [c[branch] for c in cases]
        out[branch] = dict(connected=sum(r["quiet"]["connected"] for r in obs),
                           fired=[sum(r["quiet"]["fired"][j] for r in obs) for j in (0,1)],
                           impulses=sum(r["impulses"] for r in obs),relay=sum(r["relay"] for r in obs),
                           choices=[r["keys"] for r in obs],aligned=sum(r["aligned"] is True for r in obs),
                           **{key:sum(r["reason"]==key for r in obs) for key in ("choice","tie","silent")})
    return out


def measure(root,tmp):
    folder = root/"tests"
    runs,audit,rows = q.archive(root,"tests")
    study = q.lab.build.verify(root)
    learned = q.lab.course(root)
    prev = root.parent/"setup-H221/results.json"
    h = read(prev)
    require(root.name=="H220" and h["protocol"]=="H221" and h["tick"]==q.START
            and h["source"]==journal.fingerprint(Path(q.__file__))
            and h["plan"]==journal.fingerprint(Path(__file__).with_name("H221.md"))
            and h["study"]==learned["study"] and h["audit"]==journal.fingerprint(folder/"audit.json")
            and h["course"]==journal.fingerprint(root/"course.json"),"H221 origin")
    _,bands,masks,_ = anticipation_setup.setup(root.parent/"H217")
    layer,counts = q.memory(root)
    starts = {r["task"]:r for r in rows if r["arm"]=="local" and r["slot"]==0}
    require(len(h["cases"])==len(starts)==8,"task coverage")
    cases,peak = [],0
    ppm = tmp/"screen.ppm"
    for part,baseline in enumerate(h["cases"]):
        task = baseline["task"]
        run = runs[baseline["trial"]]
        origin = root/run["save"]
        end = audit["endpoints"][run["save"]]
        last,own,other = rows[baseline["last"]],starts[task],starts[task^1]
        pending = run["pending"]
        q.inputs(last,other,pending)
        require(task==last["task"]==q.lab.TASKS[part] and run["save"]==f"tests/states/local-{part}.nvm"
                and run["after"]==end["sha256"]==baseline["endpoint"] and end["tick"]==q.START
                and pending==end["last_action"]==baseline["pending"],"different local endpoint")
        images,sensors,delta = views(pixels(folder,last["after"]),pixels(folder,own["image"]),
                                    pixels(folder,other["image"]),masks[task&~1])
        require(identity(sensors["clear"])==own["sensor"] and identity(sensors["other"])==other["sensor"],
                "different opening sensor")
        case = dict(task=task,endpoint=end["sha256"],pending=pending,difference=delta)
        model,prior,_ = q.live_contacts.history(origin,q.START)
        for branch in BRANCHES:
            data = sensors[branch]
            require(journal.fingerprint(origin)==end["sha256"]
                    and journal.fingerprint(root/"local")==study["artifacts"]["local"], "changed model")
            ppm.write_bytes(b"P6\n1280 800\n255\n"+data)
            guard = budget(tmp,N,study["dims"],peak)
            with process(root/"local",N,origin,expected_tick=q.START) as (info,query):
                net = query(ppm,pending)
            require(info["peak"]<guard["reserve"] and net["start"]==q.START*10000+1
                    and net["end"]==(q.START+TICKS)*10000, "resource use or timing")
            peak=max(peak,info["peak"])
            gray = np.frombuffer(data,np.uint8).reshape(800,1280,3).sum(2,dtype=np.int16)
            fields = q.anticipate.features(gray,"pooled")
            local = q.live_contacts.observe(model,q.patterns(prior,gray),
                                              PORTS.index(pending[0]) if pending else None,learn=False)
            require(net["local"]==dict(local,coupled=True), "local field")
            q.check.ref.check_prediction(net,fields,"tolerant",layer,model.on,learned)
            q.check.verify_quiet(net,fields,"local",layer.seen,counts)
            result = dict(image=identity(images[branch]),sensor=identity(data),program="local",
                          **q.outcome(net,pending))
            if branch in ("same","other"):
                require(result==baseline["local" if branch=="same" else "other"], "H221 disagreement")
            label = selection(task,branch,result["keys"])
            require(images[branch][BAND]==bands[label["task"]], "wrong target text")
            case[branch] = dict(result,**label)
        print(task,[(case[b]["keys"],case[b]["impulses"]) for b in BRANCHES],flush=True)
        cases.append(case)
    return dict(protocol="H222", source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H222.md")),reference=journal.fingerprint(prev),
                tick=q.START,peak=peak,cases=cases,totals=totals(cases))


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    root,output=args.archive.resolve(),args.output.resolve()
    require(not args.output.is_symlink() and not output.exists()
            and output.parent==root.parent/"setup-H222", "private output")
    memory_limit(100_000_000)
    output.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        result=measure(root,Path(tmp))
    with output.open("x") as f:
        f.write(journal.compact(result))
    print(result["totals"],journal.fingerprint(output))
