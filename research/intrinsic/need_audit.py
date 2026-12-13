"""H237. Observe optional information use separately from an unsubmitted final answer."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import need_study as lab, need_score, successor_audit as ref, follow_audit as old
from . import transfer_audit as crossed, quiet_study, located_trace as spatial, terminal_audit as k
from .sequence_origin import archive


def report(folder,rows,refs):
    trials,own = [],[]
    for i in range(0,len(rows),17):
        sequence = rows[i:i+17]
        first = old.ref.outcome(sequence[1:9],folder,refs)
        turns = sequence[9:]
        own.extend(turns)
        s = need_score.evaluate(folder,turns,refs,first)
        s.update(repeated=first["task"]%2==s["task"]%2,
                 changed=old.differences(folder,sequence[8],turns[0]),
                 quiet=[r["net"]["quiet"]["connected"] for r in turns],
                 predictions=[[k.PORTS[p] for p in r["net"]["prediction"]["fired"]] for r in turns],
                 motor=[sum(r["net"]["motor"]) for r in turns])
        trials.append(s)
    return dict(trials=trials,all_windows=old.stats(rows),own=old.stats(own),
                previous=sum(t["previous"]["primary"] for t in trials),
                inhibited=sum(sum(t["quiet"]) for t in trials),
                relay=sum(sum(b["relay"]) for r in own for b in r["net"]["bins"]),
                **{f:sum(t[f] for t in trials) for f in ("primary","both","first","first_free","exact",
                   "wrong_command","intermediate","backspaces","enters","pauses","visible","missing",
                   "useful","redundant","queried","answer_exact","silent","other_query")})


def selection(groups):
    """Compare the same text twice. No-lookup includes unrelated actions and errors."""
    pairs = []
    for i,task in enumerate(lab.desk.SECOND):
        trials = [groups[arm]["trials"][i] for arm in lab.TEST]
        require(all(t["task"]==task and t["verified_start"] for t in trials) and
                sum(t["missing"] for t in trials)==sum(t["visible"] for t in trials)==1,
                "unverified or unbalanced history")
        absent,shown = sorted(trials,key=lambda t:t["visible"])
        missing = absent["intermediate"]
        redundant = shown["intermediate"]
        pairs.append(dict(task=task,missing_lookup=missing,visible_lookup=redundant,
                          pattern={(True,False):"missing_only",(False,True):"visible_only",
                                   (True,True):"both",(False,False):"neither"}[missing,redundant],
                          missing_answer=absent["primary"],visible_answer=shown["primary"],
                          same_first=absent["slots"][0]==shown["slots"][0],
                          same_actions=absent["slots"]==shown["slots"]))
    def count(k):
        return sum(r[k] for r in pairs)
    counts = {key:sum(r["pattern"]==key for r in pairs)
              for key in ("missing_only","visible_only","both","neither")}
    require(count("missing_lookup")-count("visible_lookup")==counts["missing_only"]-counts["visible_only"],
            "unbalanced selection")
    return dict(pairs=pairs,counts=counts,after_missing_lookup=sum(r["missing_lookup"] and
                r["missing_answer"] for r in pairs),direct_visible=sum(r["visible_answer"] and
                not r["visible_lookup"] for r in pairs),
                **{v:count(v) for v in ("missing_lookup","visible_lookup","missing_answer","visible_answer",
                                         "same_first","same_actions")})


def validate_batch(root,run,start,end,batch,baseline,shared):
    grid,layer,model,learned,counts,saved,links,weights = shared
    old.check_field(root,run,batch,True)
    crossed.check_sequence(root/"tests",grid,batch,baseline,layer,model,learned,counts,
                           saved,quiet_study.old.header(root/run["save"]),links,weights)
    return old.trace(root,run,start,end,batch,True)


def audit(root,quick):
    folder,prior,origin = root/"tests",root.parent/"H220",root.parent/"H231"
    study = lab.verify(root)
    meta = k.read(folder/"meta.json")
    iso,bands,setup = lab.setup(root)
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"])==("H237","tests",iso)
            and sorted(meta["devices"])==k.DEVICES and meta["setup"]==study["setup"]
            and iso==study["iso"] and meta["study"]==journal.fingerprint(root/"study.json")
            and meta["sources"]==lab.sources() and meta["course"]==study["course"]
            and k.read(origin/"tests/meta.json")["completed"]<=meta["created"]
            and meta["hashes"]=={p:journal.fingerprint(folder/p) for p in
                    ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")},"recording provenance")
    rows = old.history.checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows)==272 and len(meta["runs"])==16,"coverage")
    _,baseline,original = archive(origin,"tests")
    require(baseline["windows"]==136 and k.read(origin/"study.json")["parent"]==study["parent"],"origin")
    refs = [set(line) for line in baseline["demo_line_hashes"]]
    learned = quiet_study.course(prior)
    layer = old.ref.course_state(prior,learned)
    counts = quiet_study.check_quiet(prior,[r["net"] for r in k.h.lines(prior/"course.jsonl")])
    model,gray,_ = old.live_contacts.history(root/"course.nvm",lab.START)
    grid = spatial.fields(gray)
    header = quiet_study.old.header
    saved = header(root/"course.nvm")["prediction"]
    links,weights = ref.check_lesson(origin,prior)
    start = study["parent"]
    last,peak = meta["clock"],0
    events = k.Events(folder,meta["clock"])
    endpoints,currents = {},{}
    # Independent histories permit bounded parallel reconstruction. The event
    # stream, trial order and device timings are still verified serially.
    shared = (grid,layer,model,learned,counts,saved,links,weights)
    jobs = {}
    with ProcessPoolExecutor(max_workers=3,mp_context=get_context("spawn")) as pool:
        for spec,run in zip(lab.schedule(),meta["runs"],strict=True):
            arm,part,j,first,second = spec
            save = f"tests/states/{arm}-{part}.nvm"
            require((run["first"],run["arm"],run["part"],run["binary"],run["count"],run["old"],
                     run["before"],run["save"],run["tick"],run["previous"])==
                    (j*17,arm,part,"successor",17,"course.nvm",start["sha256"],save,lab.START,[]),"checkpoint history")
            end = old.state(root,save,run["after"],lab.START+32*17,run["pending"])
            batch = rows[j*17:(j+1)*17]
            last,peak = old.verify_run(folder,run,start,end,batch,events,last,peak,spec,typing=lab.typing)
            source = next(r["i"] for r in original if r["slot"]==0 and r["task"]==first)
            jobs[save] = pool.submit(validate_batch,root,run,start,end,batch,original[source:source+9],shared)
            endpoints[save] = end
        for save,job in jobs.items():
            currents[save] = job.result()
            print("checked",save,flush=True)
    events.finish()
    require(set(endpoints)=={str(p.relative_to(root)) for p in (folder/"states").iterdir()},"unexpected state")
    screens = k.images(folder,rows,bands)
    require(screens["matching_task_band"]==len(rows),"assignment missing")
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    old.video(folder,camera,bands,[(g["task"],g["t"],rows[g["i"]+(7 if g["slot"] else 8)]["captured"])
                                  for g in rows if g["slot"] in (0,9)],task_count=42)
    groups = {arm:report(folder,[r for r in rows if r["arm"]==arm],refs) for arm in lab.TEST}
    decisions = selection(groups)
    out = dict(protocol="H237",matched_h231=9*16,selection=decisions,contrasts=crossed.contrasts(folder,rows),
               currents=currents,role="tests",temporal=ref.evidence(rows),
               manifest_sha256=journal.fingerprint(folder/"meta.json"),source=journal.fingerprint(Path(__file__)),
               checks={m.__name__:journal.fingerprint(Path(m.__file__)) for m in (old,ref,old.follow_lines,crossed,need_score)},
               line_check=journal.fingerprint(Path(old.follow_lines.__file__)),reference=journal.fingerprint(origin/"tests/audit.json"),
               endpoints=endpoints,peak_acquisition=peak,camera=camera,historical_setup=setup,screens=screens,
               arms=groups,demo_line_hashes=[sorted(v) for v in refs],windows=len(rows),trials=16,
               primary=sum(v["primary"] for v in groups.values()),both=sum(v["both"] for v in groups.values()),replayed=False)
    if not quick:
        out["peak"] = k.replay(root,"tests",study,meta,rows)
        out["replayed"] = True
    journal.store(folder/("audit-quick.json" if quick else "audit.json"),out)
    print("verified",len(rows),out["both"],"/",out["trials"],flush=True)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("--quick",action="store_true")
    args = cli.parse_args()
    audit(args.archive.resolve(),args.quick)
