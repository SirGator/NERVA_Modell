"""E8/E8b. Audit archived RGB displays, device actions and neural state forks offline."""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import random
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops

from observatory import journal
from .audit import require
from .command_audit import f32, reconstruct, visual_change
from .lesson import DIGEST, process, units
from .run import BINARY
from .sequence_audit import COPY, check_port
from .transfer_audit import FROZEN, WINDOW, archive, camera, restore
from .tutor import MODEL, _explanations, safe_text

TARGET = {"x":"a", "xx":"d", "o":"a", "oo":"d", "a":"a", "d":"d"}
OTHER = {"a":"d", "d":"a"}
BLIND = 12


def check_units(meta, rows):
    """Use the declared protocol, then verify every actual fork and model clock."""
    dose = meta.get("mislead", 4)
    require(meta.get("lesson") is True and type(dose) is int and dose in (4,12)
            and (meta["seed"],meta["layout"]) in ((7811,"normal"),(7813,"reverse")),
            "unexpected E8 settings")
    model = (MODEL,DIGEST) if meta["source"] == "ai" else (None,None)
    require(meta["source"] in ("human","environment","ai") and
            (meta["model"],meta["digest"]) == model, "teacher provenance")
    require(meta["rows"] == len(rows) == 532+dose and len(meta["units"]) == 34, "incomplete units")
    index, ends, pids = 0, {None:0}, set()
    for block, spec in zip(meta["units"], units(dose), strict=True):
        arm, stage, phase, count, parent, child = spec
        pid = block["pid"]
        require(type(pid) is int and pid > 0 and pid not in pids and parent in ends
                and (child is None) == (phase == "blind") and (child is None or child not in ends)
                and block == dict(arm=arm,stage=stage,phase=phase,start=index,count=count,
                                  parent=parent,child=child,pid=pid), f"process boundary at {index}")
        pids.add(pid)
        end = ends[parent]
        for j in range(count):
            r = rows[index]
            net = r["net"]
            require((r["arm"],r["stage"],r["phase"],r["pid"],r["i"],r["j"]) ==
                    (arm,stage,phase,pid,index,j), f"unit at {index}")
            require((net["start"], net["end"]) == (end+1,end+WINDOW), f"fork clock at {index}")
            index += 1
            end += WINDOW
        if child:
            ends[child] = end
    require(index == len(rows) and set(meta["checkpoints"]) == set(ends)-{None}
            and len(ends) == 19, "branch or checkpoint count")


def verify_actions(events, rows, clock, *, after_clear=()):
    """Every logged down/up pair must have a unique role and a compatible host interval."""
    index, last = 0, clock
    counts = Counter()

    def tap(origin, keys, lo, hi):
        nonlocal index, last
        require(index+1 < len(events), "missing press or release")
        down, up = events[index:index+2]
        t, u = down["t"], up["t"]
        require(type(t) is int and type(u) is int and max(lo,last) <= t < u <= hi
                and down == dict(t=t,origin=origin,type="keys",values=keys)
                and up == dict(t=u,origin=origin,type="keys",values=[]),
                f"device timing or key at event {index}")
        index += 2
        last = u
        counts[origin] += 1

    def write(origin, text, lo, hi):
        for char in text:
            tap(origin, ["spc" if char == " " else char], lo, hi)

    previous = clock
    for r in rows:
        times = [r[k] for k in ("t","input_end","shown","shown_demo","seen","decided",
                                "captured","completed","sampled")]
        t, end, shown, demo, seen, decided, captured, completed, sampled = times
        require(all(type(v) is int for v in times) and previous <= t and times == sorted(times)
                and r["input_start"] == t and (t == end) == (r["feedback"] is None)
                and (t == shown) == (r["cue"] is None) and (shown == demo) == (r["example"] is None),
                f"host chronology at {r['i']}")
        if r["feedback"]:
            write("teacher",r["feedback"]["text"],t,end)
            tap("extern",["ctrl","u"],end,shown)
        if r["cue"]:
            write("extern",r["cue"],end,shown)
            if r["example"]:
                write("demonstration",r["example"],shown,demo)
            tap("extern",["ctrl","u"],decided,captured)
        delayed = bool(after_clear) and r["phase"]=="free" and r["arm"] in after_clear
        if delayed:
            require(captured<r["observed_at"]<=completed and r["observed"]==r["before"],
                    "invalid observation after clear")
        if r["sent"]:
            write("spontaneous" if r["phase"] == "free" else "neuronal",r["sent"],decided,captured)
            if delayed:
                tap("extern",["ctrl","u"],captured,r["observed_at"])
            else:
                tap("extern",["ctrl","u"],completed,sampled)
        previous = sampled
    require(index == len(events), "unaccounted device input")
    return dict(events=index,taps=counts)


def explanation(source, feedback, last, cue, visible, rules):
    """Check policy and offered text against the previous physical answer. Never call a tutor."""
    other = "x" if cue == "xx" else "xx"
    missed = cue in last and last[cue] != rules[cue]
    retry = None if visible == rules[cue] else cue
    if retry:
        kind = ("repeat" if missed else "contrast" if visible and last.get(other) == visible
                else "correction")
    else:
        kind = "improvement" if missed else "confirm"
    following = retry or other
    choices = _explanations(kind,cue,following,rules)
    require(isinstance(feedback,dict) and safe_text(feedback["text"]), "missing or unsafe explanation")
    text = feedback["text"]
    selection = feedback["selection"]
    require((source == "ai" and selection == "model" and text in choices)
            or (source == "environment" and selection == "rule" and text == choices[0])
            or (source == "human" and (selection == "manual" or selection == "menu" and text in choices)),
            "unoffered explanation")
    require(feedback == dict(source=source, choices=choices, text=text, kind=kind, selection=selection,
                             model=MODEL if source == "ai" else None, next_cue=following, retry=retry),
            "feedback policy differs from visible reply")
    last[cue] = visible
    return following


def verify_schedule(meta, rows):
    rng = random.Random(meta["seed"])
    blind = [cue for _ in range(2) for cue in rng.sample(tuple(TARGET), len(TARGET))]
    offset = int(meta["layout"] == "reverse")
    for block in meta["units"]:
        arm, phase = block["arm"], block["phase"]
        wrong = phase == "lesson" and arm in ("wrong","X","R")
        rules = {c:OTHER[v] if wrong else v for c,v in TARGET.items()}
        pair = ("a","d") if arm == "R" else ("x","xx")
        last = {}
        for j in range(block["count"]):
            i = block["start"]+j
            row = rows[i]
            cue = example = reply_to = None
            if phase == "blind":
                cue = blind[j]
            elif phase == "lesson":
                cue = pair[(offset+j)%2]
                if arm in ("C","I","M","X") and j > (2 if arm in ("M","X") else 0):
                    reply_to = i-1
                    prev = rows[reply_to]
                    cue = explanation("environment" if arm == "C" else meta["source"],
                                      row["feedback"],last,prev["cue"],prev["sent"],rules)
                    if arm != "I" and cue == prev["cue"]:
                        example = rules[cue]
                elif arm in ("wrong","D","R") or arm in ("M","X") and j < 2:
                    example = rules[cue]
            require((row["cue"],row["example"],row["expected"],row["reply_to"]) ==
                    (cue,example,TARGET.get(cue),reply_to) and row["misleading"] is wrong
                    and (row["feedback"] is None) == (reply_to is None), f"stimulus policy at {i}")


def select(drive, free):
    require(len(drive) == 2 and all(type(v) in (float,int) and math.isfinite(v) and v >= 0
                                   for v in drive), "invalid motor potentials")
    peak = max(drive)
    return drive.index(peak) if peak > (0 if free else .25) and drive.count(peak) == 1 else None


def verify_motor(row, table):
    net = row["net"]
    free = row["phase"] == "free"
    port = select(net["drive"], free)
    issue = f"motor decision at {row['i']}"
    check_port(net["choice"],port,issue)
    check_port(row["port"],port,issue)
    require(row["sent"] == (table[port] if port is not None else None) and
            ("noise" in row) == free, issue)
    if free:
        noise = row["noise"]
        require(noise["at"] == net["start"]+10_000 and noise["drive"] == net["drive"] and
                all(net["start"] <= t <= noise["at"] and p in (0,1) for t,p in noise["arrivals"]),
                issue+" background")
        check_port(noise["choice"],port,issue+" spontaneous")


def check_spikes(row, views, result, *, gap=300):
    net = row["net"]
    issue = f"retinal channels at {row['i']}"
    require(net["views"] == views and net["active"] == views[1] and net["consequence"] == result, issue)
    start = net["start"]
    # The first three volleys fall within one 1,000 us refractory period.
    fired, expected = set(), []
    for lag, cells in zip((0,600-gap,600), views, strict=True):
        expected.extend((start+lag,c) for c in cells if c not in fired)
        fired.update(cells)
    effect, copy = (42_000,42_440) if row["phase"] == "free" else (8_000,720)
    expected.extend((start+effect,c) for c in result)
    if row["port"] is not None:
        expected.append((start+copy,COPY+row["port"]))
    require(sorted(map(tuple,net["spikes"])) == sorted(expected), issue+" or action spike timing")


def potential(arrivals, sample):
    """Sum coincident inputs and leak the analog motor voltage between arrivals."""
    voltage, last = 0., 0
    for t, weights in [*sorted(arrivals.items()), (sample,[])]:
        if voltage:
            voltage = f32(voltage * f32(math.exp(f32((last-t)/300))))
        voltage = f32(voltage + f32(math.fsum(weights)))
        last = t
    return voltage


def independent_drive(row, history, frozen=None):
    """Predict both readouts from prior learning and impulses, without using this choice.

    Only the immediately preceding free turn can leave a measurable residue.
    Its effect and action arrive after 42 ms. Earlier events, including the
    last effect of a guided turn at 8 ms, decay to zero in binary32 before
    the next decision. Blind probes never enter the learning history.
    """
    net = row["net"]
    free = row["phase"] == "free"
    at = net["start"] + (10_000 if free else 610)
    events = [defaultdict(list), defaultdict(list)]

    def propagate(packet, graph):
        for t, source in packet["spikes"]:
            if t+10 <= at:
                for port in (0,1):
                    weight = f32(.1) if source == COPY+port else graph.get((source,port))
                    if weight is not None:
                        events[port][t+10].append(weight)

    if history and not history[-1]["active"] and history[-1]["end"]+1 == net["start"]:
        # A pulse travels at its pre-update weight. In the first free turn
        # the only returning current is the fixed 0.1 action anchor.
        propagate(history[-1],reconstruct(history[:-1]))
    if free:
        for t,p in row["noise"]["arrivals"]:
            events[p][t].append(1.)
    else:
        propagate(net, frozen if frozen is not None else reconstruct(history))
    return [potential(pulses,at) for pulses in events]


def glyph_grid(texts, images):
    """Audit the fixed terminal outside the model. Include line wraps and the cursor.

    Infer the cell size from a single typed letter and the displaced block cursor.
    Repeated glyphs in prompts, answers, demonstrations and explanations must have
    identical RGB bytes. No change anywhere outside these cells is allowed.
    """
    with Image.open(images[texts[""]]) as blank, Image.open(images[texts["a"]]) as letter:
        box = ImageChops.difference(blank,letter).getbbox()
        require(box is not None, "blank calibration letter")
        x,y,right,bottom = box
        width,height = (right-x)//2,bottom-y
        require(width > 0 and right-x == width*2, "invalid terminal pitch")
        columns = blank.width//width
        cursor = blank.crop((x,y,x+width,y+height))
        tiles = {None:cursor}
        for text, key in texts.items():
            with Image.open(images[key]) as picture:
                expected = blank.copy()
                for j, char in enumerate((*text,None)):
                    line,col = divmod(x//width+j,columns)
                    left,top = x%width+width*col,y+height*line
                    tile = picture.crop((left,top,left+width,top+height))
                    expected.paste(tiles.setdefault(char,tile),(left,top))
                require(ImageChops.difference(expected,picture).getbbox() is None,
                        f"RGB glyph or background mismatch for {text!r}")
        require(len({t.tobytes() for t in tiles.values()}) == len(tiles), "indistinguishable glyphs")
        return dict(width=width,height=height,columns=columns,glyphs=len(tiles)-1)


def pixels(meta, rows, images):
    """Verify display identities, then rederive every retinal volley from signed RGB."""
    texts = {"":meta["blank"]}
    templates, channels = {}, {}
    total = Counter()

    def sensors(a,b):
        if (a,b) not in channels:
            channels[a,b] = visual_change(images[a],images[b])["sensors"]
            require(bool(channels[a,b]) == (a != b), "invisible change")
        return channels[a,b]

    for r in rows:
        cue = r["cue"] or ""
        content = {"before":"", "after":r["feedback"]["text"] if r["feedback"] else "",
                   "stimulus":cue, "demonstration":cue+(r["example"] or ""), "answer":r["sent"] or ""}
        for key,text in content.items():
            require(texts.setdefault(text,r[key]) == r[key], f"{key} image at {r['i']}")
        if r["stage"] == "calibration":
            templates[r["answer"]] = r["sent"]
        require(r["answer"] == meta["blank"] or templates.get(r["answer"]) == r["sent"],
                "answer absent from spontaneous calibration")
        b, a, c, d = (r[field] for field in ("before","after","stimulus","demonstration"))
        views = [sensors(b,a),sensors(b,c),sensors(c,d)]
        result = sensors(b,r["answer"])
        check_spikes(r,views,result)
        total.update(dict(teacher=int(a!=b),cue=int(c!=b),example=int(d!=c),answer=int(r["answer"]!=b)))
    require(templates == meta["templates"] and set(templates.values()) >= {"a","d"}
            and len(set(texts.values())) == len(texts), "ambiguous display or calibration map")
    grid = glyph_grid(texts,images)
    return dict(distinct=len(images),displays=texts,grid=grid,pairs=len(channels),changed=total)


def graph(binary, path, chain):
    """Independently recover the learned edges from spikes along this ancestry only."""
    saved = json.loads(subprocess.check_output([binary,"--inspect",path]))
    require(saved["next"] == chain[-1]["end"]+1, "wrong saved model time")
    plastic, fixed = {}, {}
    for source,target,weight,learned,delay in saved["edges"]:
        edges = plastic if learned else fixed
        require(type(learned) is bool and delay == 10 and (source,target) not in edges
                and 0 <= weight <= 1 and target in (0,1), "unexpected synapse")
        edges[source,target] = weight
    require(fixed == {(COPY+i,i):f32(.1) for i in range(2)}, "motor anchors")
    require(all(0 <= s < COPY for s,_ in plastic) and plastic == reconstruct(chain),
            "spike-derived graph differs from saved synapses")
    return dict(next=saved["next"],fixed=len(fixed),plastic=len(plastic),
                weights=[math.fsum(w for (s,p),w in plastic.items() if p == i) for i in (0,1)])


def replay_turn(row, images, answers, table, decide, observe):
    """Obtain the decision first. Derive the effect from its own port, never the logged answer."""
    decision = decide(*(images[row[k]] for k in ("before","after","stimulus","demonstration")))
    issue = f"replay at {row['i']}"
    port = decision["choice"]
    check_port(port,row["port"],issue+" decision")
    require(decision == dict(choice=port,noise=row.get("noise")),issue+" noise")
    letter = table[port] if port is not None else ""
    actual = observe(images[answers[letter]])
    require(actual == row["net"], issue+" neural trajectory")
    return actual


def replay(binary, folder, work, meta, rows, images, answers, table):
    """Replay the entire fork tree in fresh processes from the initial seed."""
    chains = {None:[]}
    inspected, totals = {}, Counter()
    empty = []
    for block in meta["units"]:
        parent,child,phase = (block[k] for k in ("parent","child","phase"))
        source = work/(parent+".nvm") if parent else meta["seed"]
        dest = work/(child+".nvm") if child else None
        ancestry = chains[parent].copy()
        previous = ancestry[-1] if ancestry else dict(edges=[0,0],synapses=2)
        frozen = reconstruct(ancestry) if phase == "blind" else None
        with process(binary, source, phase, dest) as (decide,observe,_):
            for i in range(block["start"],block["start"]+block["count"]):
                net = replay_turn(rows[i],images,answers,table,decide,observe)
                drive = independent_drive(rows[i],ancestry,frozen)
                require(drive == net["drive"],f"independent motor potential at {i}")
                if phase == "free" and not rows[i]["noise"]["arrivals"]:
                    empty.append(dict(row=i,arm=block["arm"],stage=block["stage"],drive=drive,
                                      port=net["choice"],sent=rows[i]["sent"]))
                require(net["neurons"] == COPY+4 and len(net["edges"]) == 2 and
                        net["synapses"] == 2+sum(net["edges"]) == previous["synapses"]+net["formed"]
                        and net["removed"] == 0, f"network size at {i}")
                if phase == "blind":
                    require(all(net[k] == 0 for k in FROZEN) and previous["edges"] == net["edges"],
                            f"plastic blind trial at {i}")
                else:
                    ancestry.append(net)
                totals[phase] += 1
                previous = net
        if child:
            sha = meta["checkpoints"][child]
            require(journal.fingerprint(dest) == sha == journal.fingerprint(folder/dest.name),
                    f"checkpoint mismatch at {child}")
            inspected[child] = dict(sha256=sha,**graph(binary,dest,ancestry))
            chains[child] = ancestry
        if parent:
            require(journal.fingerprint(source) == meta["checkpoints"][parent], "modified parent")
    require(totals["blind"] == 16*BLIND and sum(totals.values()) == len(rows), "unreplayed trials")
    return inspected,totals,dict(potentials=len(rows)*2,without_arrivals=empty)


def audit(folder, binary=BINARY):
    build = journal.fingerprint(binary)
    meta, rows = archive(folder,build)
    check_units(meta,rows)
    table = "ad" if meta["layout"] == "normal" else "da"
    for r in rows:
        verify_motor(r,table)
    verify_schedule(meta,rows)
    events = list(map(json.loads,(folder/"actions.jsonl").read_text().splitlines()))
    device = verify_actions(events,rows,meta["clock"])
    clock = camera(folder,meta,rows)
    with TemporaryDirectory() as temp:
        work = Path(temp)
        extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"])
                 for r in rows]
        images = restore(folder,rows+extra,work/"frames")
        visual = pixels(meta,rows,images)
        checkpoints,totals,motor = replay(binary,folder,work,meta,rows,images,visual["displays"],table)
    return dict(seed=meta["seed"],layout=meta["layout"],mislead=meta.get("mislead",4),
                source=meta["source"],model=meta["model"],digest=meta["digest"],binary=build,
                journal=meta["hashes"]["journal.jsonl"],units=meta["units"],checkpoints=checkpoints,
                device=device,camera=clock,pixels=visual,replay=totals,motor=motor)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--binary", type=Path, default=BINARY)
    args = parser.parse_args()
    print(journal.compact(audit(args.folder,args.binary.resolve())))
