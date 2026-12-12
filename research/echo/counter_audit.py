"""E8g. Audit padded displays, motor choices and the two matched E8e continuations."""
import argparse
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import cursor_audit as cursor
from . import lesson_audit as lesson
from . import order_audit as order
from .audit import require
from .command_audit import visual_change
from .lesson import process
from .transfer_audit import FROZEN, WINDOW, archive, camera, restore

ARMS = ("x0","x1","y0","y1")
TRAIN = 24
SPAN = TRAIN+cursor.N
GAP = 450
BASES = ("x450-24","y450-24")


def examples(arm):
    require(arm in ARMS,"unknown counterexample arm")
    singles = ("x","x") if arm.endswith("0") else ("x "," x")
    double = 1 if arm.startswith("x") else 0
    for j in range(TRAIN):
        yield ("xx","d") if j%2 == double else (singles[(j//2)%2],"a")


def schedule(meta, rows):
    require(meta.get("counter") is True and meta.get("spacing") is True and meta.get("lesson") is True
            and meta["source"] == "demonstration" and meta.get("model") is None and meta.get("digest") is None
            and (meta["seed"],meta["layout"]) in ((7811,"normal"),(7813,"reverse"))
            and meta["lags"] == dict.fromkeys(ARMS,GAP)
            and set(meta["checkpoints"]) == set(ARMS+BASES),"unexpected E8g conditions")
    require(meta["rows"] == len(rows) == len(ARMS)*SPAN,"incomplete E8g recording")
    table = "ad" if meta["layout"] == "normal" else "da"
    blocks, pids = [],set()
    for pos,arm in enumerate(ARMS):
        offset = pos*SPAN
        elapsed = 68*WINDOW
        for blind,items in enumerate((list(examples(arm)),[(s,None) for s in cursor.probes(meta["seed"])])):
            stage,phase = ("immediate","blind") if blind else ("training","lesson")
            start = offset+blind*TRAIN
            pid = rows[start]["pid"]
            require(type(pid) is int and pid > 0 and pid not in pids,"reused process")
            pids.add(pid)
            blocks.append(dict(arm=arm,stage=stage,phase=phase,start=start,count=len(items),pid=pid,
                               parent=arm if blind else arm[0]+"450-24",child=None if blind else arm))
            for j,(cue,example) in enumerate(items):
                i = start+j
                r = rows[i]
                require((r["i"],r["j"],r["arm"],r["stage"],r["phase"],r["pid"]) ==
                        (i,j,arm,stage,phase,pid),f"process boundary at {i}")
                expected = (None,"a","d")[len(cue.replace(" ",""))]
                require((r["cue"],r["example"],r["expected"]) == (cue,example,expected)
                        and r["feedback"] is None and r["reply_to"] is None and r["misleading"] is False,
                        f"presentation at {i}")
                net = r["net"]
                require((net["start"],net["end"]) == (elapsed+1,elapsed+WINDOW),f"model clock at {i}")
                if blind:
                    require(all(net[k] == 0 for k in FROZEN),f"plastic blind trial at {i}")
                lesson.verify_motor(r,table)
                elapsed += WINDOW
    require(meta["units"] == blocks,"unexpected checkpoint ancestry")
    return table


def device(events, rows, clock):
    data = lesson.verify_actions(events,rows,clock)
    spaces = sum(e["values"] == ["spc"] for e in events)
    require(spaces == TRAIN+len(ARMS)*(len(cursor.GLYPHS)*2+3),"missing physical spaces")
    presses = (e["t"] for e in events if e["origin"] == "demonstration" and e["values"])
    key_delay, display_delay = [],[]
    for t,r in zip(presses,(r for r in rows if r["phase"] == "lesson"),strict=True):
        require(r["shown"]+GAP*1000 <= t <= r["shown_demo"],"premature example")
        key_delay.append(t-r["shown"])
        display_delay.append(r["shown_demo"]-r["shown"])
    return dict(**data,spaces=spaces,host_key_delay_us=key_delay,host_display_gap_us=display_delay)


def pixels(rows, images, reference):
    """Match E8f cues and physical effects. Check the appended letter and cursor separately."""
    texts = dict(reference)
    pairs,examples_seen = {},{}

    def active(a,b):
        if (a,b) not in pairs:
            pairs[a,b] = visual_change(images[a],images[b])["sensors"]
            require(bool(pairs[a,b]) == (a!=b),"invisible change")
        return pairs[a,b]

    for r in rows:
        cue = r["cue"]
        b,c,e = texts[""],texts[cue],texts[r["sent"] or ""]
        d = texts.setdefault(cue+(r["example"] or ""),r["demonstration"])
        require((r["before"],r["after"],r["stimulus"],r["demonstration"],r["answer"]) ==
                (b,b,c,d,e),f"unexpected screen at {r['i']}")
        early,late = active(b,c),active(c,d)
        lesson.check_spikes(r,[[],early,late],active(b,e),gap=GAP if r["example"] else 300)
        if r["example"]:
            common, fired = set(early)&set(late), set(late)-set(early)
            examples_seen[cue] = dict(key=r["example"],column=len(cue),early=early,late=late,
                                      shared=sorted(common),late_spikes=sorted(fired),
                                      same_as_alone=late == active(b,texts[r["example"]]))
    require(set(images) == set(texts.values()) and len(set(texts.values())) == len(texts)
            and set(examples_seen) == {"x","xx","x "," x"},"missing counterexample displays")
    grid = cursor.cursor_grid(texts,images)
    grid["cursor_x"] = [grid["origin"][0]+j*grid["width"] for j in range(4)]
    return dict(displays=texts,grid=grid,examples=examples_seen)


def match_control(arm, training, earlier):
    """The first half of each unpadded control repeats E8e, except for host timing."""
    original = arm[0]+"450-36"
    previous = [r for r in earlier if r["arm"] == original and r["phase"] == "lesson"]
    fields = ("stage","phase","cue","example","expected","before","after","stimulus",
              "demonstration","answer","port","sent","net")
    require(arm in ("x0","y0") and len(previous) == 12 and len(training) == TRAIN
            and all(a[k] == b[k] for a,b in zip(training[:12],previous,strict=True) for k in fields),
            f"changed E8e trajectory at {arm}")
    return original


def split_replay(binary, work, source, arm, training, images, displays, table, final):
    """Make a temporary checkpoint after 12 examples, then verify exact continuation."""
    middle, end = work/(arm+"-middle.nvm"),work/(arm+"-end.nvm")
    for start,dest,items in ((source,middle,training[:12]),(middle,end,training[12:])):
        with process(binary,start,"lesson",dest,lag=GAP) as (decide,observe,_):
            for r in items:
                lesson.replay_turn(r,images,displays,table,decide,observe)
    require(journal.fingerprint(end) == final,f"interrupted learning differs at {arm}")
    return journal.fingerprint(middle)


def audit(lab,name):
    folder,probe,parent = (lab/sub/name for sub in ("counter","cursor","dose"))
    binary = lab/"echo-space"
    meta,rows = archive(folder,journal.fingerprint(binary))
    table = schedule(meta,rows)
    events = list(map(json.loads,(folder/"actions.jsonl").read_text().splitlines()))
    actions = device(events,rows,meta["clock"])
    clock = camera(folder,meta,rows)
    verified = cursor.audit(lab,name)
    prior = json.loads((parent/"meta.json").read_text())
    require(all(meta[k] == prior[k] for k in ("seed","layout","iso","templates","blank","binary"))
            and meta["parent_journal"] == verified["parent_journal"] == journal.fingerprint(parent/"journal.jsonl")
            and meta["probe_journal"] == verified["journal"] == journal.fingerprint(probe/"journal.jsonl"),
            "wrong dose or cursor parent")
    earlier,spaced,trained = (list(journal.entries(lab/sub/name)) for sub in ("long","spacing","dose"))
    states,halves,controls = {},{},{}
    for base in BASES:
        path = folder/(base+".nvm")
        expected = verified["checkpoints"][base]["sha256"]
        require(journal.fingerprint(path) == journal.fingerprint(parent/path.name) ==
                meta["checkpoints"][base] == prior["checkpoints"][base] == expected,
                f"changed starting state at {base}")
        states[base] = verified["checkpoints"][base]
    with TemporaryDirectory() as temp:
        work = Path(temp)
        extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"])
                 for r in rows]
        images = restore(folder,rows+extra,work/"frames")
        visual = pixels(rows,images,verified["pixels"]["displays"])
        displays = visual["displays"]
        for pos,arm in enumerate(ARMS):
            base = arm[0]+"450-24"
            source,dest = folder/(base+".nvm"),work/(arm+".nvm")
            chain = cursor.history(base,earlier,spaced,trained)
            start = pos*SPAN
            training,blind = rows[start:start+TRAIN],rows[start+TRAIN:start+SPAN]
            state = order.replay_arm(binary,source,dest,training,blind,chain,images,displays,table,lag=GAP)
            require(state["sha256"] == meta["checkpoints"][arm] == journal.fingerprint(folder/dest.name)
                    and state["next"] == blind[0]["net"]["start"],f"changed state at {arm}")
            states[arm] = state
            halves[arm] = split_replay(binary,work,source,arm,training,images,displays,table,state["sha256"])
            require(journal.fingerprint(source) == states[base]["sha256"],"modified parent")
            if arm.endswith("0"):
                original = match_control(arm,training,trained)
                require(halves[arm] == prior["checkpoints"][original] ==
                        journal.fingerprint(parent/(original+".nvm")),f"control checkpoint differs at {arm}")
                controls[arm] = dict(parent=original,windows=12,sha256=halves[arm])
    return dict(seed=meta["seed"],layout=meta["layout"],binary=meta["binary"],
                parent_journal=meta["parent_journal"],probe_journal=meta["probe_journal"],
                journal=meta["hashes"]["journal.jsonl"],units=meta["units"],checkpoints=states,
                midpoint=halves,controls=controls,device=actions,camera=clock,pixels=visual,
                motor=dict(potentials=len(rows)*2),replay=Counter(r["phase"] for r in rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=("7811-normal","7813-reverse"))
    args = parser.parse_args()
    print(journal.compact(audit(args.lab.resolve(),args.name)))
