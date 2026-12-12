"""E9b. Independently derive sensory projection, impulses, motor readouts and growth."""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import json
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from observatory import journal
from . import lesson_audit as lesson
from . import mixed_audit as mixed
from .audit import require
from .command_audit import f32, update, visual_change
from .lesson import process
from .transfer_audit import FROZEN, WINDOW, archive, camera, restore

COPY = 1152
MOTOR = COPY+2
EXTRA = MOTOR+2
WIDTH = 16384
WIRING = 91
LAGS = {"wrong":300,**{a:450 for a in ("x0","x5","x12","y0","y5","y12")}}
FIELD_WEIGHT = f32(.55)


def triples(count, wiring):
    """SplitMix64 with rejection of the incomplete low residue class and repeated inputs."""
    modulus = 1 << 64
    for _ in range(count):
        triple = []
        while len(triple) < 3:
            wiring = (wiring+0x9E3779B97F4A7C15)%modulus
            z = ((wiring ^ (wiring >> 30))*0xBF58476D1CE4E5B9)%modulus
            z = ((z ^ (z >> 27))*0x94D049BB133111EB)%modulus
            z ^= z >> 31
            if z >= modulus%COPY and z%COPY not in triple:
                triple.append(z%COPY)
        yield tuple(triple)


def projection(count, wiring):
    outgoing = [[] for _ in range(COPY)]
    for i,inputs in enumerate(triples(count,wiring)):
        for source in inputs:
            outgoing[source].append(EXTRA+i)
    return outgoing


def field_spikes(outgoing, sensory):
    """Drive only the three fixed convergent inputs per hidden cell. No label information."""
    arrivals = defaultdict(Counter)
    for t,source in sensory:
        for target in outgoing[source]:
            arrivals[t+10][target] += 1
    state, spikes = {},[]
    for t,inputs in sorted(arrivals.items()):
        for cell,n in inputs.items():
            previous,voltage,ready = state.get(cell,(t,0.,0))
            if t < ready:
                continue
            voltage = f32(voltage*f32(math.exp(f32((previous-t)/300))))
            voltage = f32(voltage+f32(n*FIELD_WEIGHT))
            if voltage >= 1.:
                spikes.append((t,cell))
                voltage,ready = 0.,t+1000
            state[cell] = (t,voltage,ready)
    return sorted(spikes)


class Plasticity:
    """Track growth on each plastic input, separately from fixed sensory and copy contacts."""
    def __init__(self):
        self.edges = {}
        self.pending = {}
        self.end = 0

    def advance(self, net):
        require((net["start"],net["end"]) == (self.end+1,self.end+WINDOW),"wrong learning time")
        self.end += WINDOW
        copies = [(t,s-COPY) for t,s in net["spikes"] if COPY <= s < MOTOR]
        require(len(copies)<=1,"extra motor copies")
        formed = increased = decreased = 0
        movement = 0.
        for t,source in sorted(net["spikes"]):
            if COPY <= source < EXTRA:
                continue
            # At most one observation in a window. The 10 us propagation
            # delays are identical on a candidate and the corresponding anchor.
            for p in (0,1):
                key = source,p
                confirmed = any(c == p and 0 < at-t < 800 for at,c in copies)
                if key not in self.edges:
                    if confirmed:
                        self.edges[key] = 0.
                        formed += 1
                    continue
                if key in self.pending:
                    last,prior = self.pending[key]
                    require(t-last>=1000,"overlapping presynaptic impulses")
                    old = self.edges[key]
                    value = update(old,prior)
                    self.edges[key] = value
                    increased += value > old
                    decreased += value < old
                    movement += abs(f32(value-old))
                self.pending[key] = (t,confirmed)
        require((formed,0,increased,decreased) == tuple(net[k] for k in ("formed","removed","increase","decrease"))
                and math.isclose(net["movement"],movement,rel_tol=0,abs_tol=1e-8),
                f"growth or local weight change at {net['start']}")


def motor(row, edges, carry):
    """Sum emitted impulses at their actual arrival times and sample both analog cells."""
    net = row["net"]
    free = row["phase"] == "free"
    sample = net["start"]+(10_000 if free else 620)
    incoming = [defaultdict(list),defaultdict(list)]
    for p,t,weight in carry:
        incoming[p][t].append(weight)
    if free:
        for t,p in row["noise"]["arrivals"]:
            incoming[p][t].append(1.)
    following = []
    for t,source in net["spikes"]:
        for p in (0,1):
            value = f32(.1) if source == COPY+p else edges.get((source,p))
            if value is not None:
                if t+10 <= sample:
                    incoming[p][t+10].append(value)
                elif free:
                    # Only the previous free window can leave an appreciable
                    # residue. It has a single sensory volley before its copy.
                    following.append((p,t+10,value))
    drive = [lesson.potential(inputs,sample) for inputs in incoming]
    require(drive == net["drive"],f"independent motor readout at {row['i']}")
    return following


def plan(seed):
    """Derive both continuations from the same wrong checkpoint. Tests are leaves."""
    yield "base","calibration","free",None,[(None,None)]*32
    wrong = [("x","d"),("xx","a")]
    yield "wrong","mislead","lesson","base",(wrong if seed==7811 else wrong[::-1])*6
    probes = [(s,None) for s in mixed.probes(seed)]
    for first in "xy":
        early = [("x","a"),("xx","d")]
        parent = first+"0"
        yield parent,"training","lesson","wrong",(early if first=="x" else early[::-1])*12
        for suffix in ("5","12"):
            arm = first+suffix
            yield arm,"training","lesson",parent,mixed.training(arm)[0]
            yield arm,"immediate","blind",arm,probes
            parent = arm


def schedule(meta, rows):
    require(all(meta.get(k) is True for k in ("field","spacing","lesson"))
            and meta["source"] == "demonstration" and meta.get("model") is None and meta.get("digest") is None
            and (meta["hidden"],meta["wiring"]) == (WIDTH,WIRING) and meta["lags"] == LAGS
            and (meta["seed"],meta["layout"]) in ((7811,"normal"),(7813,"reverse")),
            "unexpected E9b configuration")
    require(meta["rows"] == len(rows) == 364,"incomplete E9b recording")
    table = "ad" if meta["layout"] == "normal" else "da"
    blocks, pids, ends, index = [],set(),{None:0},0
    for arm,stage,phase,parent,items in plan(meta["seed"]):
        end = ends[parent]
        pid = rows[index]["pid"]
        require(type(pid) is int and pid > 0 and pid not in pids,"reused process")
        pids.add(pid)
        child = None if phase == "blind" else arm
        blocks.append(dict(arm=arm,stage=stage,phase=phase,start=index,count=len(items),
                           parent=parent,child=child,pid=pid))
        for j,(cue,example) in enumerate(items):
            r = rows[index]
            require((r["i"],r["j"],r["arm"],r["stage"],r["phase"],r["pid"]) ==
                    (index,j,arm,stage,phase,pid),f"process boundary at {index}")
            require((r["cue"],r["example"],r["expected"]) == (cue,example,cue and mixed.expected(cue))
                    and r["feedback"] is None and r["reply_to"] is None
                    and r["misleading"] is (arm=="wrong"),f"cue or help at {index}")
            net = r["net"]
            require((net["start"],net["end"]) == (end+1,end+WINDOW),f"model clock at {index}")
            if phase == "blind":
                require(all(net[k]==0 for k in FROZEN),f"plastic blind trial at {index}")
            lesson.verify_motor(r,table)
            index += 1
            end += WINDOW
        if child:
            ends[child] = end
    require(meta["units"] == blocks and set(meta["checkpoints"]) == set(ends)-{None},"incorrect ancestry")
    return table


def device(events, rows, clock):
    data = lesson.verify_actions(events,rows,clock)
    spaces = sum(e["values"] == ["spc"] for e in events)
    require(spaces == 116,"unexpected physical spaces")
    presses = (e["t"] for e in events if e["origin"]=="demonstration" and e["values"])
    key_delay, display_delay = [],[]
    for t,r in zip(presses,(r for r in rows if r["phase"]=="lesson"),strict=True):
        require(r["shown"]+1000*LAGS[r["arm"]] <= t <= r["shown_demo"],"premature example")
        key_delay.append(t-r["shown"])
        display_delay.append(r["shown_demo"]-r["shown"])
    return dict(**data,spaces=spaces,host_key_delay_us=key_delay,host_display_gap_us=display_delay)


def check_impulses(r, views, result, outgoing):
    net = r["net"]
    direct = [(t,s) for t,s in net["spikes"] if s < EXTRA]
    hidden = sorted((t,s) for t,s in net["spikes"] if s >= EXTRA)
    projected = dict(r,net=dict(net,spikes=direct))
    gap = LAGS[r["arm"]] if r["example"] else 300
    lesson.check_spikes(projected,views,result,gap=gap)
    sensory = [(t,s) for t,s in direct if s < COPY]
    require(hidden == field_spikes(outgoing,sensory),f"field spike timing at {r['i']}")
    return hidden


def pixels(meta, rows, images, texts, outgoing):
    """Compare every exposure to the earlier real guest frames before checking any spikes."""
    require(len(texts)==len(set(texts.values()))==63 and set(images)==set(texts.values()),
            "missing, extraneous or ambiguous frame")
    grid = mixed.cursor.cursor_grid(texts,images)
    grid["cursor_x"] = [grid["origin"][0]+j*grid["width"] for j in range(4)]
    templates = {r["answer"]:r["sent"] for r in rows[:32]}
    require(templates == meta["templates"] and set(templates.values()) >= {"a","d"}
            and meta["blank"]==texts[""],"incorrect spontaneous calibration")
    changes, fired, totals = {},set(),Counter()
    counts = defaultdict(Counter)

    def active(a,b):
        if (a,b) not in changes:
            changes[a,b] = visual_change(images[a],images[b])["sensors"]
            require(bool(changes[a,b]) == (a!=b),"invisible change")
        return changes[a,b]

    for r in rows:
        cue = r["cue"] or ""
        b,c,d,e = texts[""],texts[cue],texts[cue+(r["example"] or "")],texts[r["sent"] or ""]
        require((r["before"],r["after"],r["stimulus"],r["demonstration"],r["answer"]) ==
                (b,b,c,d,e),f"changed screen at {r['i']}")
        hidden = check_impulses(r,[[],active(b,c),active(c,d)],active(b,e),outgoing)
        fired.update(s for t,s in hidden)
        pre = sum(t <= r["net"]["start"]+620 for t,s in hidden)
        values = dict(pre_choice=pre,consequence=len(hidden)-pre)
        counts[r["arm"]+"/"+r["phase"]].update(values)
        totals.update(values)
    channels = {s:active(texts[""],texts[s]) for s in mixed.probes(0)}
    return dict(displays=texts,grid=grid,cue_channels=channels,
                distinct_maps=len(set(map(tuple,channels.values()))),
                field=dict(cells=len(fired),spikes=sum(totals.values()),by_block=counts,**totals))


def fixed_edges(outgoing):
    fixed = {(COPY+p,p):f32(.1) for p in (0,1)}
    for source,cells in enumerate(outgoing):
        for cell in cells:
            fixed[source,cell-MOTOR] = FIELD_WEIGHT
    return fixed


def graph(saved, state, fixed):
    require(saved["next"]==state.end+1,"incorrect saved model time")
    observed, plastic = {},{}
    for source,target,weight,learned,delay in saved["edges"]:
        contacts = plastic if learned else observed
        require(type(learned) is bool and delay==10 and (source,target) not in contacts
                and 0 <= weight <= 1,"invalid or duplicate contact")
        contacts[source,target] = weight
    require(observed==fixed,"different fixed sensory projection or copy anchors")
    require(plastic==state.edges,"learned edges differ from independent growth")
    return dict(next=saved["next"],fixed=len(observed),plastic=len(plastic),
                visual=sum(s<COPY for s,p in plastic),field=sum(s>=EXTRA for s,p in plastic),
                weights=[math.fsum(w for (s,p),w in plastic.items() if p==i) for i in (0,1)])


def replay(folder, work, binary, meta, rows, images, texts, table, fixed):
    """Regenerate from a fresh seed and independently update the graph on each ancestry."""
    branches, states = {None:(Plasticity(),[])},{}
    for block in meta["units"]:
        parent,child,phase = block["parent"],block["child"],block["phase"]
        state,carry = deepcopy(branches[parent])
        source = work/(parent+".nvm") if parent else meta["seed"]
        dest = work/(child+".nvm") if child else None
        lag = LAGS[child] if phase=="lesson" else None
        with process(binary,source,phase,dest,lag=lag,field=(WIDTH,WIRING)) as (decide,observe,_):
            for r in rows[block["start"]:block["start"]+block["count"]]:
                lesson.replay_turn(r,images,texts,table,decide,observe)
                net = r["net"]
                carry = motor(r,state.edges,carry)
                if child:
                    state.advance(net)
                require(net["neurons"]==EXTRA+WIDTH and net["synapses"]==len(fixed)+len(state.edges)
                        and net["edges"]==[sum(p==i for s,p in state.edges) for i in (0,1)],
                        f"wrong population or connection count at {r['i']}")
        if parent:
            require(journal.fingerprint(source)==states[parent]["sha256"],"source checkpoint changed")
        if child:
            with dest.open("rb") as file:
                require(file.read(8)==b"NERVA-F9","wrong archive type")
            sha = journal.fingerprint(dest)
            require(sha==meta["checkpoints"][child]==journal.fingerprint(folder/dest.name),
                    f"checkpoint mismatch at {child}")
            saved = json.loads(subprocess.check_output([binary,"--inspect",dest]))
            states[child] = dict(sha256=sha,**graph(saved,state,fixed))
            branches[child] = state,carry
    return states


def references(lab, name, meta):
    """The earlier archives supply pixel references only. No weights are inherited."""
    previous = lab/"09"/name
    calibration,old = archive(lab/"08/long"/name,journal.fingerprint(lab/"08/echo"))
    prior = json.loads((previous/"meta.json").read_text())
    require(all(meta[k]==prior[k]==calibration[k] for k in ("seed","layout","iso","blank","templates"))
            and meta["calibration_journal"]==calibration["hashes"]["journal.jsonl"]
            and meta["parent_journal"]==prior["hashes"]["journal.jsonl"]==journal.fingerprint(previous/"journal.jsonl"),
            "incorrect E8b/E9a archives")
    verified = mixed.audit(lab,name)
    require(meta["parent_journal"]==verified["journal"],"different regenerated E9a parent")
    texts = dict(verified["pixels"]["displays"])
    for r in old:
        if r["arm"] in ("wrong","D") and r["example"]:
            text = r["cue"]+r["example"]
            require(texts.setdefault(text,r["demonstration"])==r["demonstration"],"different E8b example")
    return texts


def audit(lab,name):
    binary,folder = lab/"09/echo-field",lab/"09/field"/name
    meta,rows = archive(folder,journal.fingerprint(binary))
    table = schedule(meta,rows)
    events = list(map(json.loads,(folder/"actions.jsonl").read_text().splitlines()))
    actions = device(events,rows,meta["clock"])
    clock = camera(folder,meta,rows)
    texts = references(lab,name,meta)
    outgoing = projection(WIDTH,WIRING)
    with TemporaryDirectory() as temp:
        work = Path(temp)
        extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"])
                 for r in rows]
        images = restore(folder,rows+extra,work/"frames")
        visual = pixels(meta,rows,images,texts,outgoing)
        states = replay(folder,work,binary,meta,rows,images,texts,table,fixed_edges(outgoing))
    return dict(seed=meta["seed"],layout=meta["layout"],binary=meta["binary"],
                parent_journal=meta["parent_journal"],calibration_journal=meta["calibration_journal"],
                journal=meta["hashes"]["journal.jsonl"],units=meta["units"],hidden=WIDTH,wiring=WIRING,
                checkpoints=states,device=actions,camera=clock,pixels=visual,
                motor=dict(potentials=len(rows)*2),replay=Counter(r["phase"] for r in rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=("7811-normal","7813-reverse"))
    args = parser.parse_args()
    print(journal.compact(audit(args.lab.resolve(),args.name)))
