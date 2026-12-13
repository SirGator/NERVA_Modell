"""H183. Audit the live AA and MM tests from lossless inputs through the final screens."""
import argparse
from hashlib import sha256
import os
from pathlib import Path

from observatory import journal
from . import clause_audit, course_replay, duration_audit, duration_replay
from . import majority_study as lab, order_audit, panel_audit, route_audit
from . import tail_motor, terminal_audit as k
from .audit import require
from .long_audit import checked_lines
from .scale_audit import recorded_budget
from .trace_audit import compare_prompt


def verify_run(root,study,run,case,trial,rows,events,last,peak):
    old,before,tick,binary = lab.origin(root,study,"tests",case.arm)
    parent = study["parents"][old]
    require((run["old"],run["before"],run["tick"],run["binary"]) == (old,before,tick,"signed")
            and binary == "signed" and run["save"] == f"tests/states/{case.arm}-{case.part}.nvm"
            and (parent["sha256"],parent["tick"],parent["last_action"]) == (before,tick,[]),
            "test origin")
    duration_replay.validate(case,trial,trial*6,run,rows)
    proc = run["info"]
    recorded_budget(run["budget"],k.N,peak,proc["peak"])
    require(proc["header"] == dict(n=k.N,tick=tick,seed=71) and last <= proc["start"] <= proc["ready"]
            and rows[-1]["captured"] <= proc["saving"] <= proc["finished"]
            and proc["bytes"] == (root/run["save"]).stat().st_size,"execution clock or size")
    core,ever,when = parent["core"],parent["ever"],proc["ready"]
    lab.actions(events,trial,case.task,lab.new_scene("tests",trial),when,rows[0]["t"])
    events.event("handover",[trial,0,"observe"],events.last+1_000_000,rows[0]["t"])
    for r in rows:
        require(when <= r["t"] <= r["decided"] <= r["released"] <=
                r["captured"]-(480000 if r["sent"] == ["ret"] else 200000),"window clock")
        if r["external"] or r["sent"]:
            events.tap(r["external"] or r["sent"],r["decided"],r["released"],
                       "demo" if r["external"] else "neuronal")
        require(r["net"]["dendritic"]["n"] == 288,"test observation count")
        core,ever = route_audit.check_net(r,tick,core,ever,True,shape=lab.lab.build.SHAPE,relay=True)
        when,tick = r["captured"],tick+32
    end = order_audit.endpoint(root,run)
    require((end["weights"],end["core"],end["ever"]) == (parent["weights"],core,ever),"checkpoint")
    return proc["finished"],max(peak,proc["peak"]),end


def screens(folder,rows,bands,study):
    """Include the screen after the last key in the text, panel and background checks."""
    displays = k.images(folder,rows,bands)
    require(displays["matching_task_band"] == len(rows),"task visibility")
    top = lab.desk.TOP*1280*3
    surfaces,seen = {},{}
    history = []
    for r in rows:
        task = r["task"]
        if r["slot"] == 0:
            require(r["image"] == study["images"][str(task)],"unmatched handover")
            history.clear()
        for field in ("image","after"):
            key = r[field]
            if key not in seen:
                raw = k.pixels(folder,key)
                require(sha256(raw[:top]).hexdigest() == lab.PANELS[lab.desk.layout(task)]
                        and raw[k.BAND] == bands[task],"wrong panel or text")
                seen[key] = task,sha256(raw[:k.BAND.start]+raw[k.BAND.stop:]).digest()
            label,rest = seen[key]
            signature = (r["cue"][0],tuple(history))
            require(label == task and surfaces.setdefault(signature,rest) == rest,
                    "uncontrolled desktop difference")
            if field == "image":
                history.append((tuple(r["external"]),tuple(r["sent"])))
    return displays,dict(groups=len(surfaces),variants=[],windows=0)


def scores(folder,batches):
    trials = [(duration_audit.score(c,b),b) for c,b in zip(lab.schedule(),batches,strict=True)]
    pairs = [duration_audit.paired(folder,a,b) for a,b in zip(trials[::2],trials[1::2],strict=True)]
    require(all(not any(pair["pixels"]["outside"]) for pair in pairs),"pair background")
    groups = []
    for arm in lab.ARMS:
        for cue in "pz":
            for base in lab.BASES:
                # Translate only the four task indices for the established CSCS scoring rule.
                g = clause_audit.quartet([dict(t,task=t["task"]-base+34) for t,_ in trials
                                         if (t["arm"],t["cue"]) == (arm,cue) and base <= t["task"] < base+4])
                seq = [batches[j] for j in g["trials"]]
                def contrast(i,j):
                    diff = compare_prompt(folder,seq[i],seq[j])
                    require(all(diff["inside"]) and not any(diff["outside"]),"invalid text contrast")
                    return dict(tasks=[base+i,base+j],**diff)
                groups.append(dict(g,base=base,contrasts=[contrast(0,3),contrast(1,2)],
                                   same_request=[contrast(0,2),contrast(1,3)]))
    return dict(pairs=pairs,quartets=groups)


def summary(pairs,quartets):
    """Report the prespecified MM minus AA difference, with separate secondary counts."""
    arms = {}
    for arm in lab.ARMS:
        groups = [g for g in quartets if g["arm"] == arm]
        def counts(selected):
            ids = {i for g in selected for i in g["trials"]}
            matched = [p for p in pairs if p["a"]["trial"] in ids]
            require(len(ids) == 2*len(matched) == 4*len(selected) and
                    all(p["b"]["trial"] in ids for p in matched),"summary coverage")
            return dict(trials=len(ids),complete=sum(g["hits"] == 4 for g in selected),
                        hits=sum(g["hits"] for g in selected),copies=sum(g["responses"].count("C") for g in selected),
                        joint=sum(p["joint"] for p in matched),reverse=sum(p["reverse"] for p in matched))
        require(len(groups) == 4,"quartets per arm")
        replies = {(g["base"],g["cue"]):g["responses"] for g in groups}
        differences = [base+i for base in lab.BASES for i in range(4)
                       if replies[base,"p"][i] != replies[base,"z"][i]]
        arms[arm] = dict(counts(groups),different_responses=differences,
                         by_cue={cue:counts([g for g in groups if g["cue"] == cue]) for cue in "pz"},
                         by_base={str(base):counts([g for g in groups if g["base"] == base])
                                  for base in lab.BASES})
    return dict(arms=arms,complete_difference=arms["MM"]["complete"]-arms["AA"]["complete"])


def compare(study,batches):
    values,seen = [],{}
    for c,seq in zip(lab.schedule(),batches,strict=True):
        require(len(seq) == 6,"trial length")
        expected = study["predictions"][c.arm][str(c.task)]
        obs = seq[1]["net"]["dendritic"]["current"]
        require(len(expected) == len(k.PORTS) == 29 and expected == obs,
                f"forecast mismatch at trial {seq[0]['trial']}")
        p = k.PORTS.index(c.cue)
        values.append(dict(trial=seq[0]["trial"],matches=len(obs),expected=expected[p],
                           observed=obs[p],first=seq[2]["sent"]))
        seen[c.arm,c.task,c.cue] = seq
    require(len(values) == 32 and
            set(seen) == {(a,t,q) for a in lab.ARMS for t in lab.desk.INDICES for q in "pz"},
            "condition coverage")
    paired = []
    for task in lab.desk.INDICES:
        for cue in "pz":
            left,right = (seen[arm,task,cue] for arm in ("AA","MM"))
            first = None
            # Compare input before the decision, including the first divergent decision.
            # Its post-action screen can already differ between the two branches.
            for j,(a,b) in enumerate(zip(left,right,strict=True)):
                require(all(a[f] == b[f] for f in ("image","sensor","external","executed")),
                        f"different input history for {task} {cue} at slot {j}")
                if a["sent"] != b["sent"]:
                    first = j
                    break
            paired.append(dict(task=task,cue=cue,trials=[left[0]["trial"],right[0]["trial"]],
                               first_difference=first,checked=j+1))
    return dict(currents=values,paired=paired)


def audit(root):
    folder = root/"tests"
    study = lab.verify(root)
    prepared,bands = lab.setup(root)
    manifest = journal.fingerprint(folder/"meta.json")
    meta = k.read(folder/"meta.json")
    require((meta["protocol"],meta["role"],meta["iso"]) == ("H183","tests",study["iso"])
            and prepared["completed"] <= meta["created"] <= meta["completed"]
            and meta["lessons"] == study["training"] and meta["setup"] == study["setup"]
            and meta["study"] == journal.fingerprint(root/"study.json")
            and sorted(meta["devices"]) == k.DEVICES and meta["sources"] == study["sources"],"recording")
    require(meta["hashes"] == {p:journal.fingerprint(folder/p) for p in
            ("guest.mp4","journal.jsonl","actions.jsonl","clock.jsonl")},"files")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows) == 192 and len(meta["runs"]) == 32,"test extent")
    batches = [rows[i:i+6] for i in range(0,len(rows),6)]
    events = k.Events(folder,meta["clock"])
    last,peak = meta["clock"],0
    endpoints = {}
    for i,(run,c,seq) in enumerate(zip(meta["runs"],lab.schedule(),batches,strict=True)):
        require(c.preview == c.visible == 1,"exposure")
        last,peak,end = verify_run(root,study,run,c,i,seq,events,last,peak)
        endpoints[run["save"]] = end
    events.finish()
    require(len(endpoints) == 32 and
            set(endpoints) == {str(p.relative_to(root)) for p in (folder/"states").iterdir()},"state files")
    displays,background = screens(folder,rows,bands,study)
    entries = prepared["entries"]
    prep = k.camera(root/"setup",prepared["clock"],entries[0]["end"],entries[-1]["end"])
    panel_audit.video(root/"setup",prep,bands,[(t["index"],t["end"],t["end"]+350000) for t in entries])
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    panel_audit.video(folder,camera,bands,[(s[0]["task"],s[0]["t"],s[-1]["captured"]) for s in batches])
    arms = {a:k.totals([r for r in rows if r["arm"] == a]) for a in lab.ARMS}
    results = scores(folder,batches)
    comparison = dict(compare(study,batches),prediction=meta["study"])
    outcome = summary(**results)
    exe = tail_motor.verified(root.parent/"setup-H144")
    paths = {}
    for run,seq in zip(meta["runs"],batches,strict=True):
        paths[run["save"]] = course_replay.independent(root,"tests",run,seq,exe)
        print("checked",run["save"],flush=True)
    measured = k.replay(root,"tests",study,meta,rows)
    require(journal.fingerprint(folder/"meta.json") == manifest and
            journal.fingerprint(root/"study.json") == meta["study"],"changed study or recording")
    out = dict(protocol="H183",role="tests",manifest_sha256=manifest,
               source=journal.fingerprint(Path(__file__)),path=journal.fingerprint(Path(course_replay.__file__)),
               arms=arms,peak_acquisition=peak,camera=camera,calibration=prep,screens=displays,windows=len(rows),
               trials=len(batches),endpoints=endpoints,replayed=True,peak=measured,paths=paths,surface=background,
               comparison=comparison,summary=outcome,**results)
    journal.store(folder/"audit.json",out)
    print("passed",outcome,flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    audit(cli.parse_args().archive.resolve())
