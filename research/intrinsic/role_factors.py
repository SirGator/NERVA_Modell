"""H250. Diagnose H248 receptor variation and H249 transfer from archived images only."""
import argparse
from itertools import combinations, product
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import role_course as course, role_study as lab, terminal_audit as k
from .sequence_origin import archive, raster

AXES = ("Q","A","B")
GROUPS = (*AXES,"R")
KEYS = tuple(product((38,40),"xy","xy"))
PORTS = (*k.PORTS,"quiet")


def key(pair,task):
    return task,pair[1][0].lower(),pair[0][-1]


def expected(case):
    q,a,b = case
    require(case in KEYS,"invalid question")
    return a if q==38 else b


def neighbor(case,axis):
    require(axis in AXES and case in KEYS,"unknown case or axis")
    j = AXES.index(axis)
    other, = [v for v in KEYS if v[j]!=case[j] and all(v[i]==case[i] for i in range(3) if i!=j)]
    return other


def partition(images,labels,names):
    """Classify each column by testing constancy within every level of each factor."""
    require(images.ndim==2 and len(images)==len(labels)>0 and all(len(x)==len(names) for x in labels),
            "incomplete design")
    changing = np.any(images!=images[0],axis=0)
    fits = {}
    for j,name in enumerate(names):
        fixed = changing.copy()
        for value in {x[j] for x in labels}:
            group = images[[x[j]==value for x in labels]]
            fixed &= np.all(group==group[0],axis=0)
        fits[name] = fixed
    number = np.sum(list(fits.values()),axis=0)
    return dict({name:mask & (number==1) for name,mask in fits.items()},
                mixed=changing & (number==0),ambiguous=number>1,constant=~changing)


def source_groups(images,labels):
    groups = partition(images,labels,GROUPS)
    empty,x,y = [images[next(i for i,v in enumerate(labels) if v[3]==s)] for s in ("-","x","y")]
    reply = groups["R"]
    groups.update(occupied=reply & (x==y),only_x=reply & (x!=empty) & (y==empty),
                  only_y=reply & (y!=empty) & (x==empty))
    require(np.array_equal(reply,groups["occupied"]|groups["only_x"]|groups["only_y"]),
            "nonbinary response")
    return groups


def location(pos,width):
    if not len(pos):
        return dict(count=0,box=None)
    y,x = np.divmod(pos,width)
    return dict(count=len(pos),box=list(map(int,(x.min(),y.min(),x.max()+1,y.max()+1))))


def read(images,outputs,query,omit):
    """A fixed optical readout on the retained columns. No tie-breaking or motor model."""
    require(images.ndim==2 and images.shape==(len(outputs),len(query)) and omit.shape==query.shape
            and omit.dtype==np.bool_, "invalid mask")
    keep = ~omit
    hits = np.flatnonzero(np.all(images[:,keep]==query[keep],axis=1)).tolist() if keep.any() else []
    active = {value for i in hits for value in outputs[i]}
    return dict(hits=hits, fired=sorted(active-{"quiet"}), quiet="quiet" in active)


def control(images,outputs,groups,queries):
    """Remove groups only from the comparison, never from the stored contacts."""
    result = {}
    for n in range(len(GROUPS)+1):
        for subset in combinations(GROUPS,n):
            omit = np.zeros(images.shape[1],dtype=bool)
            for name in subset:
                omit |= groups[name]
            tests = [read(images,outputs,queries[case],omit) for case in KEYS]
            result["".join(subset) or "intact"] = dict(removed=int(omit.sum()),
                unique=sum(t["fired"]==[expected(case)] and not t["quiet"]
                           for case,t in zip(KEYS,tests,strict=True)),
                competing=sum(len(t["fired"])>1 for t in tests),
                quiet=sum(t["quiet"] for t in tests),
                simultaneous=sum(t["quiet"] and bool(t["fired"]) for t in tests),
                absent=sum(not t["hits"] for t in tests),results=tests)
    return result


def adjacent(images,outputs,groups,queries,mask):
    """Count all edges of the cube. Compare both endpoints after omitting their differences."""
    result = []
    for axis in AXES:
        for a in KEYS:
            b = neighbor(a,axis)
            if a>b:
                continue
            diff = queries[a]!=queries[b]
            omit = diff[mask]
            left,right = [read(images,outputs,queries[c][mask],omit) for c in (a,b)]
            require(left==right,"the omitted pair must now agree")
            result.append(dict(axis=axis,left=a,right=b,changed=int(diff.sum()),selected=int(omit.sum()),
                               outside=int(diff[~mask].sum()),same_axis=np.array_equal(omit,groups[axis]),
                               different_goal=expected(a)!=expected(b),comparison=left))
    return result


def lesson(root):
    """Verify all 48 samples, including repeated frames, before identifying stored exemplars."""
    ref = lab.reference(root.parent/"H249")
    meta,_ = course.setup(root)
    path = root/"course.nvm"
    require(journal.fingerprint(path)==ref["parent"]["sha256"],"changed H248 endpoint")
    rows = k.h.lines(root/"course.jsonl")
    require(len(rows)==48,"lesson length")
    check = course.Check()
    labels,records,samples = [],[],[]
    for i,r in enumerate(rows):
        item = meta["entries"][(i//3)%8]
        stage = course.FRAMES[i%3]
        require(r["i"]==i and r["image"]==item[stage] and r["t"]==item[stage+"_at"]
                and r["sensor"]==rows[i%24]["sensor"],"lesson order")
        gray = raster(root/"train",r)
        check.observe(gray,r["net"],True,False)
        if i>=24 or stage=="quiet":
            continue
        case = key(item["pair"],item["task"])
        glyph = "-" if stage=="question" else expected(case)
        labels.append((*case,glyph))
        samples.append((gray<=71).ravel())
        records.append(dict(i=i,case=case,stage=stage,glyph=glyph,sensor=r["sensor"]))
    check.verify(path)
    full = np.stack(samples)
    require(len(check.images)==16 and set(x[:3] for x in labels[::2])==set(KEYS)
            and np.array_equal(full,np.stack(check.images)),"stored predecessor alignment")
    mask = check.mask()
    images = full[:,mask]
    outputs = [[PORTS[j] for j,n in row.items() if n==2] for row in check.rows]
    for r,out in zip(records,outputs,strict=True):
        r["confirmed"] = out
    groups = source_groups(images,labels)
    classified = {name:location(np.flatnonzero(mask)[subset],1280) for name,subset in groups.items()}
    questions = {label[:3]:v for label,v in zip(labels[::2],full[::2],strict=True)}
    by_case = {case:q[mask] for case,q in questions.items()}
    question_groups = partition(images[::2],[x[:3] for x in labels[::2]],AXES)
    active = [np.stack([v for c,v in questions.items() if expected(c)==letter]) for letter in "xy"]
    out = dict(course=ref["parent"]["sha256"],study=ref["reference"],units=records,
               varying=int(mask.sum()),receptors=int(mask.size),groups=classified,
               questions={name:int(x.sum()) for name,x in question_groups.items()},
               union_diff=int((active[0].any(0)!=active[1].any(0)).sum()),
               intersection_diff=int((active[0].all(0)!=active[1].all(0)).sum()),
               adjacent=adjacent(images,outputs,groups,questions,mask),
               control=control(images,outputs,groups,by_case))
    return out,dict(full=full,mask=mask,images=images,outputs=outputs,groups=groups,
                    question_index={label[:3]:i for i,label in enumerate(labels) if label[3]=="-"})


def match(model,case,image,binding):
    """Reconstruct the archived gate before any ablation or comparison with the answer."""
    mask = model["mask"]
    query = image[mask]
    original = read(model["images"],model["outputs"],query,np.zeros_like(query))
    require(len(original["hits"])==binding["hits"] and original["quiet"]==binding["quiet"]
            and original["fired"]==sorted(PORTS[j] for j in binding["fired"])
            and int(mask.sum())==binding["varying"] and not binding["learn"] and binding["changes"]==0,
            "model and archive disagree")
    index = model["question_index"][case]
    delta = image!=model["full"][index]
    old = model["images"]!=query
    require(int(delta[mask].sum())==int(old[index].sum()),"masked distance")
    return dict(reference=index,original=original,full=int(delta.sum()),inside=int(delta[mask].sum()),
                outside=int(delta[~mask].sum()),distances=old.sum(axis=1).tolist(),
                matches_reference=original["hits"]==[index])


def transfer(root,model,origin):
    study = lab.verify(root)
    runs,audit,rows = archive(root,"tests")
    require(audit["reference"]==study["reference"]==origin["study"]
            and study["parent"]["sha256"]==origin["course"]
            and len(rows)==audit["windows"]==272 and len(runs)==audit["trials"]==16,"test provenance")
    arms = {}
    snapshots = {arm:{} for arm in lab.TEST}
    for arm,part,trial,_,q in lab.schedule():
        record = audit["arms"][arm]["trials"][part]
        pair = lab.desk.TRANSFER[part//2]
        case = key(pair,q)
        row = rows[trial*17+9]
        net = row["net"]
        binding = net["binding"]
        require((row["arm"],row["trial"],row["i"],row["episode"],row["task"],row["slot"],row["role"])
                ==(arm,trial,17*trial+9,part,q,9,"own") and runs[trial]["before"]==origin["course"]
                and (record["trial"],record["pair"],record["expected"])==(trial,list(pair),expected(case))
                and binding["connected"]==(arm=="joined") and case not in snapshots[arm],"wrong transfer case")
        image = (raster(root/"tests",row)<=71).ravel()
        snapshots[arm][case] = image
        comparison = match(model,case,image,binding)
        report = dict(i=row["i"],trial=trial,case=case,sensor=row["sensor"],listing=record["verified_start"],
                      target=record["expected"],choice=row["sent"],primary=record["primary"],
                      relay=[PORTS[i] for i in net["prediction"]["relay"]],inhibition=net["quiet"]["connected"],
                      **comparison)
        arms.setdefault(arm,dict(trials=[]))["trials"].append(report)
    mask = model["mask"]
    for arm,images in snapshots.items():
        require(set(images)==set(KEYS),"missing cube vertex")
        queries = {k:v[mask] for k,v in images.items()}
        arms[arm].update(control=control(model["images"],model["outputs"],model["groups"],queries),
                         adjacent=adjacent(model["images"],model["outputs"],model["groups"],images,mask))
    return dict(audit=journal.fingerprint(root/"tests/audit.json"),arms=arms,
                paired=[dict(case=case,changed=int((snapshots["frozen"][case]!=snapshots["joined"][case]).sum()),
                             **entry) for case,entry in zip(snapshots["frozen"],audit["comparisons"],strict=True)])


def measure(base):
    training,model = lesson(base/"H248")
    tests = transfer(base/"H249",model,training)
    return dict(protocol="H250",keys=KEYS,training=training,tests=tests,
                script=journal.fingerprint(Path(__file__)),plan=journal.fingerprint(Path(__file__).with_name("H250.md")))


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("--lesson",action="store_true",help="verify the completed H248 lesson only")
    args = cli.parse_args()
    base = args.archive.resolve()
    if args.lesson:
        info,_ = lesson(base/"H248")
        print(journal.compact(info))
    else:
        data = measure(base)
        folder = base/"H250"
        folder.mkdir(exist_ok=True)
        path = folder/"results.json"
        with path.open("x") as stream:
            print(journal.compact(data),file=stream)
        print(journal.fingerprint(path))
