"""E9e. Preserve and diagnose the initial captures excluded by strict full-frame comparison."""
import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops

from observatory import journal
from . import lesson_audit as lesson
from . import marker_audit as marker
from . import marker_compare as previous
from . import repeat_audit as repeat
from .audit import require
from .lesson import process
from .transfer_audit import archive, camera, restore

EXPECTED = {7811:{366:"eb",378:"x "},7813:{368:"wb"}}


def screens(rows,texts):
    """Report differences, never repair the observations or accept them as completed cues."""
    different = {}
    for r in rows:
        cue = r["cue"]
        mark = r["feedback"]["text"] if r["feedback"] else ""
        require((r["before"],r["after"],r["answer"])==(texts[""],texts[mark],texts[r["sent"] or ""]),
                "unexplained feedback or action frame")
        if (r["stimulus"],r["demonstration"])!=(texts[cue],texts[cue+(r["example"] or "")]):
            require(r["arm"]=="Q" and r["phase"]=="blind" and r["stimulus"]==r["demonstration"],
                    "unexplained teaching or display mismatch")
            different[r["i"]] = cue
    return different


def rgb_delta(actual,reference):
    with Image.open(actual) as a, Image.open(reference) as b:
        delta = ImageChops.difference(a,b)
        bounds = delta.getbbox()
        require(bounds is not None,"identical RGB images")
        left,top,right,bottom = bounds
        count = sum(delta.getpixel((x,y))!=(0,0,0) for y in range(top,bottom) for x in range(left,right))
        return dict(bounds_exclusive=bounds,changed_pixels=count)


def detail(net,sent):
    active = net["active"]
    hidden = sum(s>=repeat.field.EXTRA and t<=net["start"]+620 for t,s in net["spikes"])
    return dict(sent=sent,port=net["choice"],drive=net["drive"],active=active,field_pre_choice=hidden,
                sensory_effect=net["consequence"],spikes=len(net["spikes"]))


def isolate(check,state,source,rows,target,reference):
    """Hold the entire recorded Q prefix fixed. Substitute just the current cue's exposure."""
    digest = journal.fingerprint(source)
    with process(check.binary,source,"blind",field=(check.width,check.wiring)) as (decide,observe,_):
        for r in rows:
            if r["i"]==target:
                break
            lesson.replay_turn(r,check.images,check.texts,check.table,decide,observe)
        require(r["i"]==target,"missing isolated cue")
        reference_key = check.texts[r["cue"]]
        blank,screen = check.images[check.texts[""]],check.images[reference_key]
        choice = decide(blank,blank,screen,screen)
        sent = None if choice["choice"] is None else check.table[choice["choice"]]
        net = observe(check.images[check.texts[sent or ""]])
    require(choice["noise"] is None and net["choice"]==choice["choice"]
            and journal.fingerprint(source)==digest,"altered probe or unexpected action")
    require(reference==dict(cue=r["cue"],sent=sent,net=net),"different isolated and full-reference probes")
    check.packet(reference,state,"blind",r["net"]["start"],[],cue=r["cue"])
    actual = r["net"]
    matches = [key for key,sha in check.texts.items() if sha==r["stimulus"] and len(key)<4]
    return dict(i=target,j=r["j"],arm=r["arm"],cue=r["cue"],physical_sha256=r["stimulus"],
                reference_sha256=reference_key,exact_known_display=matches,
                difference=rgb_delta(check.images[r["stimulus"]],screen),
                captured=detail(actual,r["sent"]),reference=detail(net,sent),
                shared_channels=len(set(actual["active"]) & set(net["active"])),
                changed_fields=[k for k in actual if actual[k]!=net[k]],choice_changed=r["sent"]!=sent)


def guest(root,name,work):
    folder,scale = root/"repeat/initial"/name,root/"repeat/scale"/name/"n16384-s91"
    binary = root/"echo-delay"
    meta,rows = archive(folder,journal.fingerprint(binary))
    table = repeat.schedule(meta,rows)
    history,texts = repeat.ancestry(root,name,folder,meta)
    events = list(map(json.loads,(folder/"actions.jsonl").read_text().splitlines()))
    actions = repeat.device(events,rows,meta["clock"])
    clock = camera(folder,meta,rows)
    changed = screens(rows,texts)
    require(changed==EXPECTED[meta["seed"]],"different initial discrepancy set")
    extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"]) for r in rows]
    images = restore(folder,rows+extra,work/"frames")
    # Keep every real RGB image. An unmatched cue's SHA labels its sensor-cache
    # entry locally, and never enters the binary's four full-screen arguments.
    observed = [dict(r,cue=r["stimulus"]) if r["i"] in changed else r for r in rows]
    keys = dict(texts)
    for r in observed:
        if r["i"] in changed:
            keys[r["stimulus"]] = r["stimulus"]
    check = repeat.Numerical(table,binary,images,keys,meta["hidden"],meta["wiring"])
    graphs = repeat.replay(check,folder,work,meta,observed,history)
    require(check.totals["potentials"]==2*len(rows),"missing reproduced decision")
    measured = dict(check.totals)
    grid = repeat.mixed.cursor.cursor_grid({s:k for s,k in texts.items() if k in images},images)
    clock["markers"] = marker.marker_video(folder,actions["marker_windows"],images,
                                           dict(displays=texts,grid=grid),clock["frames"])
    info = json.loads((scale/"results.json").read_text())
    require(info["seed"]==meta["seed"] and info["binary"]==meta["binary"] and
            (info["hidden"],info["wiring"],info["lead"])==(check.width,check.wiring,check.lead),
            "different scale run")
    mismatches = []
    for r in rows:
        if r["arm"]=="Q" and r["phase"]=="lesson":
            history.advance(r["net"])
    for arm in repeat.ARMS:
        branch = info["branches"][arm]
        trace = previous.load(scale/(arm+".json.gz"),branch["trace"])
        require(branch["initial"]==graphs["x0"]["sha256"] and branch["state"]==graphs[arm]["sha256"]
                ==journal.fingerprint(scale/(arm+".nvm")),"different training state")
        actual = [r for r in rows if r["arm"]==arm]
        for r,standard in zip(actual,[*trace["history"],*trace["retention"][0]["blind"]],strict=True):
            if r["i"] not in changed:
                require(all(r[k]==v for k,v in standard.items()),"additional neural difference")
                continue
            mismatches.append(isolate(check,history,folder/(arm+".nvm"),actual[repeat.TRAIN:],
                                      r["i"],standard))
    return dict(seed=meta["seed"],layout=meta["layout"],binary=meta["binary"],
                journal=meta["hashes"]["journal.jsonl"],accepted=False,recorded=measured,
                exact_reference_windows=len(rows)-len(mismatches),checkpoints=graphs,device=actions,
                camera=clock,differences=mismatches,isolated_references=len(mismatches))


def audit(lab):
    guests = {}
    for name in previous.NAMES:
        with TemporaryDirectory() as temp:
            guests[name] = guest(lab/"09",name,Path(temp))
    deviations = [r for g in guests.values() for r in g["differences"]]
    return dict(accepted=False,reason="Incomplete stimulus frames during initial Q blind tests",
                windows=sum(g["recorded"]["potentials"]//2 for g in guests.values()),
                changed_images=len(deviations),changed_choices=sum(r["choice_changed"] for r in deviations),
                guests=guests)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    result = audit(args.lab.resolve())
    with args.out.open("x") as stream:
        print(journal.compact(result),file=stream)
    print({k:v for k,v in result.items() if k!="guests"})
