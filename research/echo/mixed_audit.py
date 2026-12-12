"""E9a. Check the E8g replication, intermediate state and mixed-pair blind trials offline."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from observatory import journal
from . import counter_audit as counter
from . import cursor_audit as cursor
from . import lesson_audit as lesson
from . import order_audit as order
from .audit import require
from .command_audit import visual_change
from .lesson import process
from .transfer_audit import FROZEN, WINDOW, archive, camera, restore

ARMS = ("x5","x12","y5","y12")
NEW = "bekw"
MIXED = tuple(a+b for a in NEW for b in NEW if a!=b)
N = 56


def probes(seed):
    def forms(alphabet):
        return [s for c in alphabet for s in (c,c+" "," "+c,c+c)]
    displays = forms(cursor.GLYPHS)+[" ","  "]+forms(NEW)+list(MIXED)+["a","d"]
    return random.Random(seed).sample(displays,N)


def expected(cue):
    return cue if cue in ("a","d") else (None,"a","d")[len(cue.replace(" ",""))]


def training(arm):
    """Stop when the fifth padded singleton has just been presented."""
    require(arm in ARMS,"unregistered mixed-pair branch")
    series = list(counter.examples(arm[0]+"1"))
    cut = [j+1 for j,(_,letter) in enumerate(series) if letter == "a"][4]
    return (series[:cut],0,arm[0]+"450-24") if arm.endswith("5") else (series[cut:],cut,arm[0]+"5")


def schedule(meta, rows):
    require(meta.get("mixed") is True and meta.get("spacing") is True and meta.get("lesson") is True
            and meta["source"] == "demonstration" and meta.get("model") is None and meta.get("digest") is None
            and meta["lags"] == dict.fromkeys(ARMS,450) and set(meta["checkpoints"]) == set(ARMS+counter.BASES)
            and (meta["seed"],meta["layout"]) in ((7811,"normal"),(7813,"reverse")),
            "unexpected E9a configuration")
    require(meta["rows"] == len(rows) == 2*counter.TRAIN+len(ARMS)*N,"incomplete E9a recording")
    table = "ad" if meta["layout"] == "normal" else "da"
    blocks, pids, index = [],set(),0
    for arm in ARMS:
        learn,offset,source = training(arm)
        elapsed = (68+offset)*WINDOW
        for blind,items in enumerate((learn,[(s,None) for s in probes(meta["seed"])])):
            stage,phase = ("immediate","blind") if blind else ("training","lesson")
            pid = rows[index]["pid"]
            require(type(pid) is int and pid > 0 and pid not in pids,"reused process")
            pids.add(pid)
            blocks.append(dict(arm=arm,stage=stage,phase=phase,start=index,count=len(items),pid=pid,
                               parent=arm if blind else source,child=None if blind else arm))
            for j,(cue,example) in enumerate(items):
                r = rows[index]
                require((r["i"],r["j"],r["arm"],r["stage"],r["phase"],r["pid"]) ==
                        (index,j,arm,stage,phase,pid),f"process boundary at {index}")
                require((r["cue"],r["example"],r["expected"]) == (cue,example,expected(cue))
                        and r["feedback"] is None and r["reply_to"] is None and r["misleading"] is False,
                        f"cue or help at {index}")
                net = r["net"]
                require((net["start"],net["end"]) == (elapsed+1,elapsed+WINDOW),f"model clock at {index}")
                if blind:
                    require(all(net[k] == 0 for k in FROZEN),f"plastic blind trial at {index}")
                lesson.verify_motor(r,table)
                index += 1
                elapsed += WINDOW
    require(meta["units"] == blocks,"incorrect branch ancestry")
    return table


def device(events, rows, clock):
    data = lesson.verify_actions(events,rows,clock)
    spaces = sum(e["values"] == ["spc"] for e in events)
    require(spaces == 24+len(ARMS)*(2*len(cursor.GLYPHS+NEW)+3),"unexpected physical spaces")
    presses = (e["t"] for e in events if e["origin"] == "demonstration" and e["values"])
    key_delay, display_delay = [],[]
    for t,r in zip(presses,(r for r in rows if r["phase"] == "lesson"),strict=True):
        require(r["shown"]+450_000 <= t <= r["shown_demo"],"premature example")
        key_delay.append(t-r["shown"])
        display_delay.append(r["shown_demo"]-r["shown"])
    return dict(**data,spaces=spaces,host_key_delay_us=key_delay,host_display_gap_us=display_delay)


def pixels(rows, images, reference):
    """Require the same glyph tile in either position, including every novel ordered pair."""
    texts = {k:reference[k] for k in ("","a","d","x a"," xa","xxd",*cursor.probes(0))}
    pairs = {}

    def active(a,b):
        if (a,b) not in pairs:
            pairs[a,b] = visual_change(images[a],images[b])["sensors"]
            require(bool(pairs[a,b]) == (a!=b),"invisible change")
        return pairs[a,b]

    for r in rows:
        cue = r["cue"]
        b,c,e = texts[""],texts.setdefault(cue,r["stimulus"]),texts[r["sent"] or ""]
        d = texts[cue+(r["example"] or "")]
        require((r["before"],r["after"],r["stimulus"],r["demonstration"],r["answer"]) ==
                (b,b,c,d,e),f"changed screen at {r['i']}")
        lesson.check_spikes(r,[[],active(b,c),active(c,d)],active(b,e),gap=450 if r["example"] else 300)
    require(set(images) == set(texts.values()) and len(set(texts.values())) == len(texts) == N+4,
            "missing or ambiguous mixed display")
    grid = cursor.cursor_grid(texts,images)
    grid["cursor_x"] = [grid["origin"][0]+j*grid["width"] for j in range(4)]
    channels = {s:active(texts[""],texts[s]) for s in sorted(probes(0))}
    return dict(displays=texts,grid=grid,cue_channels=channels,
                distinct_maps=len(set(map(tuple,channels.values()))),
                reversed_pairs={s:len(set(channels[s]) & set(channels[s[::-1]]))
                                for s in MIXED if s < s[::-1]})


def relative(net):
    """Align the clocks for the same stimulus presented at a different probe position."""
    start = net["start"]
    return dict(net,start=0,end=net["end"]-start,
                spikes=[[t-start,cell] for t,cell in net["spikes"]])


def compare(first, rows, previous):
    """Require the original training trajectory and final responses on all old displays."""
    original = [r for r in previous if r["arm"] == first+"1"]
    old_training = [r for r in original if r["phase"] == "lesson"]
    new_training = [r for r in rows if r["arm"][0] == first and r["phase"] == "lesson"]
    old_blind = [r for r in original if r["phase"] == "blind"]
    new_blind = {r["cue"]:r for r in rows if r["arm"] == first+"12" and r["phase"] == "blind"}
    fields = ("stage","phase","cue","expected","example","before","after","stimulus",
              "demonstration","answer","port","sent")
    require(len(old_training) == len(new_training) == counter.TRAIN and all(
            a[k] == b[k] for a,b in zip(old_training,new_training,strict=True) for k in (*fields,"net")),
            "changed training trajectory")
    require(len(old_blind) == cursor.N and len(new_blind) == N,"missing original probe")
    for a in old_blind:
        b = new_blind[a["cue"]]
        require(all(a[k] == b[k] for k in fields) and relative(a["net"]) == relative(b["net"]),
                f"changed final probe on {a['cue']!r}")
    return dict(arm=first+"1",training=len(new_training),blind=len(old_blind))


def original_order(binary, state, batch, seed, table, images, displays):
    """Check all six familiar forms in E8g order, independently of the 30 inserted trials."""
    keyed = {r["cue"]:r for r in batch}
    blank = images[displays[""]]
    with process(binary,state,"blind") as (decide,observe,_):
        for cue in cursor.probes(seed):
            old = keyed[cue]
            picture = images[displays[cue]]
            decision = decide(blank,blank,picture,picture)
            port = decision["choice"]
            require(decision == dict(choice=old["port"],noise=None),"old-order action mismatch")
            effect = "" if port is None else table[port]
            net = observe(images[displays[effect]])
            require(relative(net) == relative(old["net"]),"old-order neural mismatch")
    return cursor.N


def replay(folder, work, binary, meta, rows, table, images, displays, histories, verified):
    states,counts = {},{}
    for base in counter.BASES:
        sha = verified["checkpoints"][base]["sha256"]
        require(journal.fingerprint(folder/(base+".nvm")) == meta["checkpoints"][base] == sha,
                f"incorrect E8g starting point at {base}")
        states[base] = verified["checkpoints"][base]
    for arm in ARMS:
        _,_,parent = training(arm)
        source = (folder if parent in counter.BASES else work)/(parent+".nvm")
        dest = work/(arm+".nvm")
        learn = [r for r in rows if r["arm"] == arm and r["phase"] == "lesson"]
        blind = [r for r in rows if r["arm"] == arm and r["phase"] == "blind"]
        chain = histories[parent]
        require(learn[0]["net"]["start"] == chain[-1]["end"]+1 == states[parent]["next"],
                "probe altered the learning clock")
        state = order.replay_arm(binary,source,dest,learn,blind,chain,images,displays,table,lag=450)
        require(journal.fingerprint(source) == states[parent]["sha256"] and
                state["sha256"] == meta["checkpoints"][arm] == journal.fingerprint(folder/dest.name)
                and state["next"] == blind[0]["net"]["start"],f"changed state at {arm}")
        if arm.endswith("12"):
            require(state == verified["checkpoints"][arm[0]+"1"],"different final E8g checkpoint")
        counts[arm] = original_order(binary,dest,blind,meta["seed"],table,images,displays)
        require(journal.fingerprint(dest) == state["sha256"],"blind control modified state")
        histories[arm] = chain+[r["net"] for r in learn]
        states[arm] = state
    return states,counts


def audit(lab,name):
    prior = lab/"08"
    folder,parent,binary = lab/"09"/name,prior/"counter"/name,prior/"echo-space"
    meta,rows = archive(folder,journal.fingerprint(binary))
    table = schedule(meta,rows)
    events = list(map(json.loads,(folder/"actions.jsonl").read_text().splitlines()))
    actions = device(events,rows,meta["clock"])
    clock = camera(folder,meta,rows)
    old = json.loads((parent/"meta.json").read_text())
    require(old.get("counter") is True and all(meta[k] == old[k]
            for k in ("seed","layout","binary","iso","blank","templates")) and
            meta["parent_journal"] == old["hashes"]["journal.jsonl"] == journal.fingerprint(parent/"journal.jsonl"),
            "wrong E8g archive")
    previous = list(journal.entries(parent))
    matched = {first:compare(first,rows,previous) for first in "xy"}
    verified = counter.audit(prior,name)
    require(meta["parent_journal"] == verified["journal"],"different regenerated parent")
    earlier,spaced,trained = (list(journal.entries(prior/sub/name)) for sub in ("long","spacing","dose"))
    histories = {b:cursor.history(b,earlier,spaced,trained) for b in counter.BASES}
    with TemporaryDirectory() as temp:
        work = Path(temp)
        extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"])
                 for r in rows]
        images = restore(folder,rows+extra,work/"frames")
        visual = pixels(rows,images,verified["pixels"]["displays"])
        states,counts = replay(folder,work,binary,meta,rows,table,images,visual["displays"],histories,verified)
    return dict(seed=meta["seed"],layout=meta["layout"],binary=meta["binary"],
                parent_journal=verified["journal"],journal=meta["hashes"]["journal.jsonl"],units=meta["units"],
                checkpoints=states,matched_E8g=matched,original_order=counts,device=actions,camera=clock,
                pixels=visual,motor=dict(potentials=len(rows)*2),replay=Counter(r["phase"] for r in rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=("7811-normal","7813-reverse"))
    args = parser.parse_args()
    print(journal.compact(audit(args.lab.resolve(),args.name)))
