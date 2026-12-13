"""H251. Compare free choices only on H242 input histories still reachable by those choices."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import hundred, required_study as old, role_course as course, role_study as lab
from . import folder_lines, terminal_audit as k
from .audit import require
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .sequence_origin import archive, checked_lines, raster

SHA = journal.fingerprint
PINS = {
    "H242/study.json": "0e8b340cc560741fffde8bd2f4e0e9eee32912f89ae809310f19710dfeff0e8f",
    "H242/tests/audit.json": "0f0af96f8e474cc359994edb0043f075164d45ef8fb4f513a53b4f2d5e4963d2",
    "H249/study.json": "c14d960a8848ae0310fc3656348f2f4b3a2968e704cc51c694ed5de177efe924",
}
ARMS = ("original", "frozen", "joined")
WORKERS = 5


def prefix(rows, decide, original=False):
    """No next image and no archived motor copy after a different free decision."""
    previous = []
    observed = []
    for slot, row in enumerate(rows):
        require(row["slot"] == slot < 17 and row["role"] == ("own" if slot else "preview")
                and row["executed"] == previous and not row["external"] and not row["perturb"],
                "invalid handover or motor history")
        net = decide(row["sensor"], previous.copy())
        keys = net["keys"]
        require(len(keys) <= 1 and set(keys) <= set(k.PORTS), "invalid proposal")
        if original:
            require(exact(net, row["net"]), f"historical neural mismatch at {slot}")
        sent = keys.copy() if slot else []
        observed.append(dict(i=row["i"], slot=slot, sensor=row["sensor"], executed=previous,
                             net=net, sent=sent))
        if sent != row["sent"]:
            require(slot and not original, "historical action mismatch")
            return observed, dict(slot=slot, old=row["sent"], new=sent)
        previous = sent
    require(len(observed) == 17, "incomplete history")
    return observed, None


def describe(observed, change, expected):
    def sent(group):
        return [key for r in group for key in r["sent"]]
    first, second = sent(observed[1:9]), sent(observed[9:])
    bindings = [r for r in observed if "binding" in r["net"]]
    return dict(windows=len(observed), difference=change, preview=observed[0]["net"]["keys"],
                command=first, answer=second, same_command=len(observed)>=9 and
                (change is None or change["slot"]>=9) and first==["l","s","ret"],
                retained=change is None and second==[expected] and first==["l","s","ret"],
                motor=sum(sum(r["net"]["motor"]) for r in observed[1:]),
                inhibited=sum(r["net"]["quiet"]["connected"] for r in observed[1:]),
                binding=[dict(slot=r["slot"], hits=b["hits"], fired=[k.PORTS[i] for i in b["fired"]],
                              quiet=b["quiet"]) for r in bindings if (b:=r["net"]["binding"])["hits"]])


def sources(base):
    require({f:SHA(base/f) for f in PINS} == PINS, "different historical study")
    before, after = base/"H242", base/"H249"
    study = k.read(before/"study.json")
    latest = lab.verify(after)
    for root, experiment in ((before,study),(base/"H248",k.read(base/"H248/study.json"))):
        require(all(SHA(root/f)==h for f,h in experiment["artifacts"].items())
                and experiment["course"]==SHA(root/"course.json")
                and k.read(root/"course.json")["trace"]==SHA(root/"course.jsonl")
                and experiment["parent"]["sha256"]==experiment["artifacts"]["course.nvm"],
                "lesson or executable changed")
    runs, audit, rows = archive(before,"tests")
    folder = before/"tests"
    meta = k.read(folder/"meta.json")
    require(study["sources"]==old.build.sources() and meta["sources"]==old.sources()
            and meta["course"]==study["course"] and study["reference"]==SHA(base/"H239/study.json")
            and meta["setup"]==study["setup"]==SHA(base/"H239/setup/meta.json")
            and meta["hashes"]=={f:SHA(folder/f) for f in
                                  ("guest.mp4","clock.jsonl","actions.jsonl","journal.jsonl")}
            and len(rows)==272 and len(runs)==16 and audit["arms"]["joined"]["both"]==8
            and latest["dims"]==study["dims"] and latest["iso"]==study["iso"], "H242 provenance")
    cases = []
    for part,name in enumerate(old.NAMES):
        run = runs[8+part]
        first = 136+17*part
        batch = rows[first:first+17]
        saved = f"tests/states/joined-{part}.nvm"
        require((run["first"],run["arm"],run["part"],run["binary"],run["count"],run["old"],
                 run["before"],run["save"],run["tick"],run["previous"]) ==
                (first,"joined",part,"joined",17,"course.nvm",study["parent"]["sha256"],saved,32304,[])
                and SHA(before/saved)==run["after"]==audit["endpoints"][saved]["sha256"]
                and all((r["i"],r["trial"],r["episode"],r["arm"],r["task"]) ==
                        (first+j,8+part,part,"joined",8 if j<9 else 34) for j,r in enumerate(batch)),
                "wrong historical episode")
        cases.append((name,run,batch))
    return study,latest,cases


def replay(out, arm, study, name, reference, rows):
    before = out.parent/"H242"
    original = arm=="original"
    root = before if original else out.parent/"H249"
    binary = root/("joined" if original else arm)
    start = root/"course.nvm"
    tick = study["parent"]["tick"]
    guard = hundred.budget(out,k.N,study["dims"],reference["info"]["peak"])
    require(tick==(32304 if original else 33840) and not study["parent"]["last_action"]
            and SHA(start)==study["parent"]["sha256"] and SHA(binary)==study["artifacts"][binary.name]
            and hundred.sizes(binary)==study["dims"], "changed model or start")
    with TemporaryDirectory(dir=out) as work:
        frame, end = Path(work)/"input.ppm", Path(work)/"end.nvm"
        with hundred.process(binary,k.N,start,end,expected_tick=tick) as (info,query):
            def decide(sensor, previous):
                journal.restore_frame(before/"tests",sensor,frame)
                return query(frame,previous)
            observed, change = prefix(rows,decide,original)
        require(info["peak"]<guard["reserve"] and all(r["net"]["start"]==(tick+32*j)*10000+1
                and r["net"]["end"]==(tick+32*(j+1))*10000 for j,r in enumerate(observed)),
                "unexpected footprint or clock")
        after = SHA(end)
        if original:
            require(after==reference["after"] and info["bytes"]==reference["info"]["bytes"]
                    and observed[-1]["sent"]==reference["pending"],"different historical endpoint")
        else:
            require(all(r["net"]["binding"]["connected"]==(arm=="joined") and
                        not r["net"]["binding"]["learn"] and not r["net"]["binding"]["changes"]
                        for r in observed), "unexpected pathway")
            require(course.anticipation_study.header(start)["binding"]==
                    course.anticipation_study.header(end)["binding"],"modified contacts")
    result = describe(observed,change,name[0].lower())
    if change:
        net = observed[-1]["net"]
        result["at_difference"] = dict(temporal=net["successor"]["fired"],relay=net["prediction"]["relay"],
            motor=net["motor"], inhibited_ticks=sum(b["inhibition"] for b in net["bins"]),
            spike_ticks=[i for i,b in enumerate(net["bins"]) if any(b["motor"])])
    trace = out/f"{arm}-{reference['part']}.json.gz"
    journal.store(trace,dict(info=info,budget=guard,rows=observed,after=after))
    print(arm,name,change,result["command"],result["answer"],result["binding"],flush=True)
    return dict(result, name=name, after=after, trace=SHA(trace), peak=info["peak"])


def verify_course(out, study):
    """Repeat the passive lesson independently, including the native endpoint."""
    root = out.parent/"H248"
    summary = k.read(root/"course.json")
    rows = checked_lines(root/"course.jsonl",summary["trace"])
    require(len(rows)==48 and summary["start"]["sha256"]==SHA(root/"start.nvm")==
            SHA(out.parent/"H242/course.nvm"), "different H248 start")
    guard = hundred.budget(out,k.N,study["dims"],summary["peak"])
    with TemporaryDirectory(dir=out) as work:
        frame,end = Path(work)/"image.ppm",Path(work)/"learned.nvm"
        with hundred.process(root/"teach",k.N,root/"start.nvm",end,expected_tick=32304) as (info,query):
            for r in rows:
                journal.restore_frame(root/"train",r["sensor"],frame)
                require(exact(query(frame,[]),r["net"]),"H248 lesson mismatch")
        require(SHA(end)==study["parent"]["sha256"] and info["peak"]<guard["reserve"], "H248 end")
    return dict(windows=len(rows),after=study["parent"]["sha256"],peak=info["peak"],budget=guard)


def validate(out, latest, cases):
    """Independent pixel evidence and reconstruction of the new predictions."""
    import gzip
    import json
    from .role_audit import initial
    folder = out.parent/"H242/tests"
    refs = folder_lines.references(out.parent/"H239/setup",k.read(out.parent/"H239/setup/meta.json")["entries"])
    state,_ = initial(out.parent/"H249",latest)
    check = state[-1]
    for name,run,rows in cases:
        score = folder_lines.evaluate(folder,rows,refs,name)
        require(score["both"] and score["answer_visible"] and score["expected"]==name[0].lower(),
                "invalid historical success")
        for r in rows:
            require(k.pixels(folder,r["image"]).translate(k.ATTENUATE)==k.pixels(folder,r["sensor"]),
                    "different historical input")
        twins = []
        for arm in ARMS[1:]:
            path = out/f"{arm}-{run['part']}.json.gz"
            with gzip.open(path,"rt") as file:
                trial = json.load(file)["rows"]
            twins.append(trial)
            for r in trial:
                reference = rows[r["slot"]]
                require(r["sensor"]==reference["sensor"], "replayed image changed")
                check.observe(raster(folder,reference),r["net"],False,arm=="joined")
        for a,b in zip(*twins):
            require(a["sensor"]==b["sensor"] and a["executed"]==b["executed"], "unmatched history")
            if a["net"]["binding"]["fired"] or a["net"]["binding"]["quiet"]:
                break
            net = a["net"]
            require(exact(dict(net,binding=dict(net["binding"],connected=True)),b["net"]),
                    "difference before additional drive")


def run(out):
    memory_limit(100_000_000)
    require(out.name=="H251" and (not out.exists() or all(p.name=="preflight" for p in out.iterdir())),
            "use a fresh H251 destination")
    before,latest,cases = sources(out.parent)
    reserve = hundred.budget(out.parent,k.N,before["dims"],max(r["info"]["peak"] for _,r,_ in cases))
    require(WORKERS*reserve["reserve"] + 2*hundred.GIB <= 8*hundred.GIB, "process pool budget")
    print("per process",reserve,flush=True)
    out.mkdir(mode=0o700,exist_ok=True)
    with ProcessPoolExecutor(max_workers=WORKERS,mp_context=get_context("spawn")) as pool:
        course_job = pool.submit(verify_course,out,latest)
        jobs = {(arm,name):pool.submit(replay,out,arm,before if arm=="original" else latest,name,ref,rows)
                for name,ref,rows in cases for arm in ("joined","frozen","original")}
        groups = {arm:[jobs[arm,name].result() for name,_,_ in cases] for arm in ARMS}
        lesson = course_job.result()
    validate(out,latest,cases)
    report = dict(protocol="H251",pins=PINS,source=SHA(Path(__file__)),course=lesson,arms=groups,
                  workers=WORKERS,budget=reserve)
    journal.store(out/"results.json",report)
    for arm,group in groups.items():
        print(arm,sum(g["windows"] for g in group),sum(g["same_command"] for g in group),
              sum(g["retained"] for g in group),flush=True)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("destination",type=Path)
    run(cli.parse_args().destination.resolve())
