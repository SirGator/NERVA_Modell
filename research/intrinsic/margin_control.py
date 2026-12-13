"""H270. Isolate visual margin recall on shared prefixes of four guest recordings."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time

import numpy as np
from observatory import journal
from .audit import require
from . import context_control as prior, local_margins as fields
from .anticipation_study import header
from .hundred import budget, process
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .sequence_origin import archive, raster
from .terminal_audit import N, PORTS

CONTROL = prior.control
PROGRAMS = {"original":("H260","joined"), "uniform":("H267","uniform"), "joined":("H267","joined")}
REFERENCES = {"H261":"original", "H262":"original", "H268":"joined", "H269":"joined"}
TRANSFER = (("Braxy","Ymint"), ("Brayx","Ymint"), ("Branaxy","Xmint"), ("Branayx","Xmint"),
            ("Braanaxy","Xmint"), ("Braanayx","Xmint"), ("Brixiy","Ymint"), ("Briyix","Ymint"))
COUNTERS = [[16,16,64], [12,16,104], [16,16,104], [16,2,104]]
WIDTHS = ((2,2), (2,6), (2,2), (16,2))
digest = journal.fingerprint


def design(tag):
    require(tag in REFERENCES, "unplanned source")
    if tag != "H269":
        return prior.design("H261" if tag == "H261" else "H262")
    return [(TRANSFER[i//2], q, canonical, spaces)
            for i,(_,q,canonical,spaces) in enumerate(prior.design("H262"))]


def common_state(path, calibrated):
    """Compare every non-calibration header and cell byte. The trailer covers the extended header."""
    token = b',"margins":'+journal.compact(COUNTERS).encode()
    with path.open("rb") as stream:
        require(stream.read(8)==b"NV203P01", "state format")
        size = int.from_bytes(stream.read(4),"little")
        require(0<size<=32*2**20 and path.stat().st_size==20+size+44*N,"state layout")
        body = stream.read(size)
        require(body.count(b'"margins":')==int(calibrated) and
                (not calibrated or body.count(token)==1), "unexpected calibration state")
        value = sha256(body.replace(token,b"",1))
        value.update(stream.read(44*N))
        require(len(stream.read())==8, "truncated checksum")
    return value.hexdigest()


class Optics:
    """Unpack the archived exemplars and verify every reported position from raw pixels."""
    def __init__(self, binding):
        def plane(key):
            word = np.asarray(binding[key],dtype="<u8")
            return np.unpackbits(word.view(np.uint8),bitorder="little").astype(bool)
        mask,base = plane("varying"),plane("base")
        self.outputs = prior.edge.contacts(binding)
        require(len(self.outputs)==16 and all(len(o)==1 for o in self.outputs), "expected H248 contacts")
        full = np.repeat(base[None,:],len(self.outputs),axis=0)
        for template,unit in zip(full,binding["units"],strict=True):
            template[unit["different"]] ^= True
        require(np.array_equal(mask,(full!=base).any(axis=0)), "invalid stored difference mask")
        self.reader = fields.Fields({"mask":mask,"full":full})
        self.cache = {}

    def check(self, folder, row, name, net):
        bounds = WIDTHS if name == "joined" else fields.BASE
        key = row["sensor"]
        if key not in self.cache:
            frame = raster(folder,row)<=71
            self.cache[key] = {widths:self.reader.read(frame,widths) for widths in (fields.BASE,WIDTHS)}
        matches = self.cache[key][bounds]
        d = net["displacement"]
        expanded = [len(g) for g in self.reader.arrays[bounds][-1]]
        require((d["gap"], d["radius"], d["groups"], d["context"], d["expanded"]) ==
                (32,64,prior.GROUPS,2,expanded), "group size or search range")
        require(d.get("margins") == (None if name=="original" else [list(p) for p in bounds]),
                "wrong readout margin")
        require(d["matches"]==matches, "template or position mismatch")
        b = net["binding"]
        outputs = {o for m in matches for o in self.outputs[m["unit"]]}
        require(b["hits"]==len(matches) and b["fired"]==[i for i,k in enumerate(PORTS) if k in outputs]
                and b["quiet"]==("quiet" in outputs), "stored output contacts")
        return matches


def restrict(uniform, joined):
    """An enlarged footprint cannot revive another unit or offset."""
    positions = {m["unit"]:m["offsets"] for m in uniform}
    for match in joined:
        i = match["unit"]
        require(i in positions and all(set(x)<=set(y) for x,y in
                zip(match["offsets"],positions[i],strict=True)), "additional placement from a stricter mask")


def invariant(old, uniform):
    """The implementation with uniform recall must reproduce the archived H260 network."""
    require(len(old)==len(uniform), "control length differs")
    for a,b in zip(old,uniform,strict=True):
        info = dict(b["displacement"])
        require(info.pop("margins")==[list(p) for p in fields.BASE], "control did not use two pixels")
        require(exact(a,dict(b,displacement=info)), "H260 and uniform histories differ")


def observe(name, trace, batch, optics, folder):
    records = []
    for i,net in enumerate(trace):
        row = batch[i]
        matches = optics.check(folder,row,name,net)
        event, channels = CONTROL.routed(net,row["executed"])
        records.append(dict(event, matches=matches, sent=net["keys"] if i else [],
                            times={k:c["spikes"] for k,c in channels.items() if c["spikes"]},
                            arrivals={k:c["arrivals"] for k,c in channels.items()},
                            counts=net["motor"]))
    return records


def intervention(a,b,x,y):
    summary = prior.contrast(a,b,x,y)
    summary["first"]["positions"] = None
    for i,(l,r) in enumerate(zip(x,y)):
        restrict(l["matches"],r["matches"])
        if l["matches"]!=r["matches"] and summary["first"]["positions"] is None:
            summary["first"]["positions"] = i
    return summary


def run(name, model, batch, tmp, folder, reference, peak):
    binary, meta, start = model
    guard = budget(tmp,N,meta["dims"],peak)
    frame,save = tmp/(name+".ppm"),tmp/(name+".nvm")
    require(digest(binary)==meta["artifacts"][binary.name] and
            digest(start)==meta["artifacts"]["course.nvm"], "changed model or start")
    with process(binary,N,start,save,expected_tick=CONTROL.START) as (info,query):
        def step(sensor,pending):
            journal.restore_frame(folder,sensor,frame)
            return query(frame,pending)
        trace = prior.collect(batch,step,reference)
    require(info["peak"]<guard["reserve"], "observer memory")
    end = digest(save)
    common = common_state(save,name!="original")
    save.unlink()
    return trace,end,common,info["peak"]


def record(label, batch, runs, ref, expected_end, optics, folder):
    traces = {k:v[0] for k,v in runs.items()}
    ends = {k:v[1] for k,v in runs.items()}
    common = {k:v[2] for k,v in runs.items()}
    require(len(traces[ref])==17 and ends[ref]==expected_end, "reference endpoint mismatch")
    invariant(traces["original"],traces["uniform"])
    require(common["original"]==common["uniform"], "control endpoint mismatch")
    paths = {k:observe(k,v,batch,optics,folder) for k,v in traces.items()}
    result = intervention(traces["uniform"],traces["joined"],paths["uniform"],paths["joined"])
    complete = result["windows"]==17 and result["first"]["choice"] is None
    result["same_end"] = ends["uniform"]==ends["joined"] if complete else None
    return dict(trial=label["trial"],pair=label["pair"],task=label["task"],expected=label["expected"],
                both=label["both"],sensors=[r["sensor"] for r in batch], paths=paths, endpoints=ends,
                normalized=common, comparisons={"uniform_joined":result})


def summaries(trials):
    def contrast(t):
        return t["comparisons"]["uniform_joined"]
    questions = [t for t in trials if contrast(t)["windows"]>=10]
    after = [t for t in questions if contrast(t)["windows"]>=11 and
             t["paths"]["uniform"][9]["sent"]==t["paths"]["joined"][9]["sent"]==[t["expected"]]]
    result = dict(trials=len(trials),questions=len(questions),followup=len(after),
                  common=sum(contrast(t)["windows"] for t in trials),
                  changed={s:sum(contrast(t)["first"][s] is not None for t in trials)
                           for s in contrast(trials[0])["first"]})
    for k in ("uniform","joined"):
        first = [(t["paths"][k][9],t["expected"]) for t in questions]
        follow = [t["paths"][k][10] for t in after]
        result[k] = dict(only_target=sum(v["proposed"]==[goal] and not v["quiet"] for v,goal in first),
                         correct=sum(v["sent"]==[goal] for v,goal in first),
                         extra=sum(bool(v["sent"]) for v in follow),
                         quiet_only=sum(v["quiet"] and not v["proposed"] for v in follow))
    return result


def swaps(tag,trials):
    """Report which of the two opposite orders leads to a changed proposal or key."""
    if tag=="H261":
        return []
    results = []
    for first in (range(0,16,4) if tag=="H269" else (8,12)):
        for q in (43,44):
            a,b = (t for t in trials[first:first+4] if t["task"]==q)
            left,right = a["pair"][0],b["pair"][0]
            require(a["pair"][1]==b["pair"][1] and left.translate(str.maketrans("xy","yx"))==right,
                    "the two names are not a swap")
            pair = dict(left=a["trial"],right=b["trial"],task=q,last=a["pair"][1],
                        distance=abs(left.index("x")-left.index("y")),
                        targets=[a["expected"],b["expected"]], observers={})
            for k in ("uniform","joined"):
                l,r = a["paths"][k],b["paths"][k]
                if min(len(l),len(r))<10:
                    pair["observers"][k] = None
                    continue
                require([v["sent"] for v in l[:9]]==[v["sent"] for v in r[:9]], "different prior choices")
                x,y = l[9],r[9]
                pair["observers"][k] = dict(
                    units_equal=[m["unit"] for m in x["matches"]]==[m["unit"] for m in y["matches"]],
                    offsets_equal=x["matches"]==y["matches"],
                    signals_equal=(x["proposed"],x["quiet"])==(y["proposed"],y["quiet"]),
                    drive_equal=(x["relay"],x["inhibition"])==(y["relay"],y["inhibition"]),
                    times_equal=x["times"]==y["times"], keys=[x["sent"],y["sent"]])
            results.append(pair)
    return results


def paired(old,new):
    """Compare H262 and H268 without following diverging actions into other histories."""
    result = []
    for a,b in zip(old,new,strict=True):
        require(all(a[k]==b[k] for k in ("pair","trial","task","expected")), "different assignment")
        common = 0
        stop = None
        for slot,(u,v) in enumerate(zip(a["sensors"],b["sensors"],strict=True)):
            if u!=v:
                stop = "sensor"
                break
            for k in PROGRAMS:
                require(a["paths"][k][slot]==b["paths"][k][slot], "different replay of same prefix")
            common += 1
            if a["paths"]["original"][slot]["sent"]!=b["paths"]["joined"][slot]["sent"]:
                stop = "choice"
                break
        result.append(dict(trial=a["trial"],windows=common,stop=stop))
    return result


def models(parent,tag):
    folder = parent/tag
    ref = REFERENCES[tag]
    legacy = CONTROL.identity(parent,"H260")
    learned = CONTROL.read(parent/"H267/study.json")
    study = CONTROL.read(folder/"study.json")
    builds = {"H260":legacy,"H267":learned}
    require(study["study"]==tag and learned["study"]=="H267" and
            study["dims"]==legacy["dims"]==learned["dims"], "changed study or dimensions")
    programs = {k:(parent/t/p,builds[t],parent/t/"course.nvm") for k,(t,p) in PROGRAMS.items()}
    for binary,meta,start in programs.values():
        require(meta["artifacts"][binary.name]==digest(binary)
                and meta["artifacts"]["course.nvm"]==digest(start),"build digest")
    require(len({digest(b) for b,_,_ in programs.values()})==3,"duplicate program")
    binary,_,start = programs[ref]
    for path in (binary,start):
        require(digest(path)==study["artifacts"][path.name]==digest(folder/path.name),
                "reference source mismatch")
    old,now = (programs[k][2] for k in ("original","joined"))
    calibration = parent/"H267/calibration.json"
    require(learned["initial"]["sha256"]==digest(old) and learned["reference"]==digest(parent/"H260/study.json")
            and learned["limits"]==COUNTERS and learned["calibration"]==digest(calibration)
            and CONTROL.read(calibration)["trace"]==digest(parent/"H267/calibration.jsonl")
            and learned["parent"]["sha256"]==digest(now) and learned["parent"]["tick"]==CONTROL.START,
            "calibration provenance")
    require(common_state(old,False)==common_state(now,True), "the state changed beyond calibration traces")
    require(header(now)["binding"]["margins"]==COUNTERS, "wrong local counters")
    return study,programs,Optics(header(old)["binding"])


def capacity(tmp,dims,peak):
    """Wait for all three reserves plus 6 GiB free, retaining the usual disk checks."""
    for _ in range(120):
        try:
            guard = budget(tmp,N,dims,peak)
        except MemoryError:
            time.sleep(5)
            continue
        require(3*guard["reserve"]<7*2**30, "observers too large for this group")
        if guard["available"]>=3*guard["reserve"]+6*2**30:
            return
        time.sleep(5)
    raise MemoryError("insufficient free memory for three observers")


def measure(parent,tag,tmp):
    folder = parent/tag
    ref = REFERENCES[tag]
    capacity(tmp,CONTROL.read(folder/"study.json")["dims"],0)
    study,programs,optics = models(parent,tag)
    course = study["artifacts"]["course.nvm"]
    states,audit,rows = archive(folder,"tests")
    tasks = design(tag)
    cases = audit["arms"]["joined"]["trials"]
    require(len(tasks)==len(states)==len(cases)==audit["trials"] and
            len(rows)==audit["windows"]==17*len(tasks), "incomplete guest audit")
    peaks = dict.fromkeys(PROGRAMS,0)
    trials = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        for i,(spec,state,label) in enumerate(zip(tasks,states,cases,strict=True)):
            batch = prior.case(spec,i,state,label,rows,course)
            expected = digest(folder/state["save"])
            require(expected==state["after"]==audit["endpoints"][state["save"]]["sha256"], "end state")
            capacity(tmp,study["dims"],max(peaks.values()))
            jobs = {k:pool.submit(run,k,v,batch,tmp,folder/"tests",k==ref,peaks[k])
                    for k,v in programs.items()}
            runs = {k:f.result() for k,f in jobs.items()}
            for k,(_,_,_,peak) in runs.items():
                peaks[k] = max(peaks[k],peak)
            result = record(label,batch,runs,ref,expected,optics,folder/"tests")
            trials.append(result)
            print(tag,i,result["comparisons"]["uniform_joined"]["first"],flush=True)
    data = dict(protocol="H270",plan=digest(Path(__file__).with_name("H270.md")),
                source=digest(Path(__file__)),helpers=[digest(Path(m.__file__)) for m in
                        (prior,CONTROL,prior.edge,fields,fields.ref)],
                recording=tag,reference=ref,study=digest(folder/"study.json"),
                audit=digest(folder/"tests/audit.json"),programs={k:digest(v[0]) for k,v in programs.items()},
                courses={k:digest(v[2]) for k,v in programs.items()},peaks=peaks,
                windows={k:sum(len(t["paths"][k]) for t in trials) for k in PROGRAMS},
                images=len(optics.cache),outputs=optics.outputs,counters=COUNTERS,widths=WIDTHS,
                summary=summaries(trials),swaps=swaps(tag,trials),trials=trials)
    if tag=="H268":
        path = parent/"H270/H262.json"
        old = CONTROL.read(path)
        require(old["recording"]=="H262" and old["audit"]==digest(parent/"H262/tests/audit.json")
                and all(old[k]==data[k] for k in ("programs","courses","plan","source","helpers")),
                "repeat check has different inputs")
        data.update(previous=digest(path),repetition=paired(old["trials"],trials))
    return data


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("studies",choices=tuple(REFERENCES),nargs="+")
    args = cli.parse_args()
    memory_limit(100_000_000)
    root = args.archive.resolve()
    out = root/"H270"
    out.mkdir(exist_ok=True,mode=0o700)
    require(not out.is_symlink() and len(set(args.studies))==len(args.studies), "private destination")
    for tag in args.studies:
        path = out/(tag+".json")
        require(not path.exists() and not path.is_symlink(), "preserve previous result")
        if tag=="H268":
            require((out/"H262.json").is_file(), "compare the prior H262 recording first")
        with TemporaryDirectory(dir=out) as name:
            data = measure(root,tag,Path(name))
        with path.open("x") as handle:
            handle.write(journal.compact(data))
        print(path.name,data["windows"],data["summary"],digest(path),flush=True)
