"""E9b. Inspect the 26 offline networks and compare their blind spikes with direct triple counts."""
import argparse
from collections import defaultdict
from copy import deepcopy
from fractions import Fraction
import hashlib
import json
from math import comb, isfinite
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory

from observatory import journal
from . import field, field_score, mixed
from .audit import require
from .command_audit import f32, visual_change
from .field_audit import COPY, EXTRA, FIELD_WEIGHT, Plasticity, triples
from .transfer_audit import FROZEN, WINDOW

ACTIVE = 80
INSPECT = ("base","x12","y12")
TWO = comb(ACTIVE,2)*(COPY-ACTIVE)
THREE = comb(ACTIVE,3)
TOTAL = comb(COPY,3)
REFERENCE = Fraction(TWO+THREE,TOTAL)


def sensory(folder):
    """Recover the 56 cue inputs independently from the archived E9a full RGB images."""
    meta = json.loads((folder/"meta.json").read_bytes())
    require(meta.get("completed") and meta.get("mixed") and
            folder.name == f"{meta['seed']}-{meta['layout']}" and
            meta["hashes"]["journal.jsonl"] == journal.fingerprint(folder/"journal.jsonl"),
            "wrong or changed E9a guest journal")
    order = mixed.probes(meta["seed"])
    blocks = defaultdict(list)
    for r in journal.entries(folder):
        if r["phase"] == "blind":
            blocks[r["arm"]].append(r)
    require(set(blocks)==set(mixed.ARMS) and len(set(order))==len(order)==56,"missing display block")
    result = {}
    with TemporaryDirectory() as work:
        blank = Path(work)/"blank.ppm"
        journal.restore_frame(folder,meta["blank"],blank)
        for i,cue in enumerate(order):
            rows = [blocks[a][i] for a in mixed.ARMS]
            key = rows[0]["stimulus"]
            require(all(r["cue"]==cue and r["before"]==r["after"]==meta["blank"] and
                        r["stimulus"]==r["demonstration"]==key for r in rows),"unmatched E9a cue")
            image = Path(work)/f"{i}.ppm"
            journal.restore_frame(folder,key,image)
            active = visual_change(blank,image)["sensors"]
            require(len(set(active))==len(active)==ACTIVE and
                    all(active==r["net"]["active"] for r in rows),f"changed sensory input for {cue!r}")
            result[cue] = active
    return meta,result


def wiring_info(inputs):
    """A repeated unordered triple still corresponds to distinct cells in the measured network."""
    cells = defaultdict(list)
    digest = hashlib.sha256()
    for i,group in enumerate(inputs):
        require(len(group)==len(set(group))==3 and all(0<=j<COPY for j in group),
                "expected three distinct sensor inputs")
        cells[tuple(sorted(group))].append(EXTRA+i)
        digest.update(struct.pack("<3H",*group))
    return dict(sha256=digest.hexdigest(),distinct=len(cells),duplicates=len(inputs)-len(cells),
                repeated=[dict(sensors=key,cells=ids) for key,ids in cells.items() if len(ids)>1])


def topology(graph,inputs,state):
    """Inspect uses absolute source IDs and target offsets relative to the first motor."""
    edges = graph["edges"]
    fixed = 2+3*len(inputs)
    require(graph["next"]==state.end+1 and len(edges)==fixed+len(state.edges),
            "checkpoint time or edge count")
    learned = {}
    by_motor = [0,0]
    via = [0,0]
    for i,(source,target,weight,plastic,delay) in enumerate(edges):
        require(type(source) is type(target) is type(delay) is int and delay==10 and
                type(plastic) is bool and type(weight) in (float,int) and isfinite(weight)
                and 0<=weight<=1,"invalid edge fields")
        if i<2:
            require((source,target,weight,plastic)==(COPY+i,i,f32(.1),False),"wrong copy anchor")
        elif i<fixed:
            index,slot = divmod(i-2,3)
            require((source,target,weight,plastic)==(inputs[index][slot],index+2,FIELD_WEIGHT,False),
                    f"wrong fixed projection to {EXTRA+index}")
        else:
            require(plastic and target in (0,1) and
                    (0<=source<COPY or EXTRA<=source<EXTRA+len(inputs)) and
                    (source,target) not in learned,"forbidden or duplicate plastic edge")
            learned[source,target] = weight
            by_motor[target] += 1
            via[target] += source>=EXTRA
    require(learned==state.edges,"plastic topology or weights disagree with learning history")
    return dict(next=graph["next"],anchors=2,sensory_contacts=fixed-2,plastic=by_motor,from_field=via,
                positive_from_field=sum(s>=EXTRA and w>0 for (s,_),w in learned.items()))


def coincidence(inputs,active):
    """Direct membership test, independent of the simulator and of the event-driven spike audit."""
    on = set(active)
    cells = []
    three = 0
    for i,(a,b,c) in enumerate(inputs):
        count = (a in on)+(b in on)+(c in on)
        if count>=2:
            cells.append(EXTRA+i)
            three += count==3
    return cells,three


def stats(count,signals):
    """Each display counts once, including spaces. Never pool checkpoints, wire seeds or guests."""
    per_cue = {cue:dict(fired=len(ids),all_three=n) for cue,(ids,n) in signals.items()}
    values = [r["fired"] for r in per_cue.values()]
    mean = sum(values)/len(values)
    expected = float(REFERENCE*count)
    return dict(displays=len(values),mean=mean,minimum=min(values),maximum=max(values),
                no_response=values.count(0),distinct_cells=len({i for ids,_ in signals.values() for i in ids}),
                fraction=mean/count if count else None,expected=expected,delta=mean-expected,by_cue=per_cue)


def probe(net,active,ids,count,start):
    """Require the complete early impulse list, preserving multiplicities and exact timestamps."""
    require((net["start"],net["end"],net["neurons"])==(start,start+WINDOW-1,EXTRA+count)
            and all(net[k]==0 for k in FROZEN),"wrong frozen state, clock or size")
    require(net["views"]==[[],active,[]] and net["active"]==active,"unexpected visual input")
    early = []
    for t,cell in net["spikes"]:
        require(type(t) is type(cell) is int and start<=t<start+WINDOW and 0<=cell<EXTRA+count,
                "invalid spike ID or timestamp")
        if t<=start+620:
            early.append((t-start,cell))
        elif cell>=EXTRA:
            require(t==start+8010,"unexpected late field spike")
    expected = [(300,k) for k in active]+[(310,k) for k in ids]
    require(sorted(early)==expected,f"early sensory or field spikes at {start}")


def check_block(rows,active,signals,size,previous):
    require(len(rows)==len(active),"missing blind probe")
    for j,(r,cue) in enumerate(zip(rows,active,strict=True)):
        net = r["net"]
        require(r["cue"]==cue and net["edges"]==previous["edges"] and
                net["synapses"]==previous["synapses"],"changed probe order or connections")
        probe(net,active[cue],signals[cue][0],size,previous["end"]+j*WINDOW+1)
    return len(rows)


def circuit(folder,binary,digest,meta,active,inputs,wiring):
    data = json.loads((folder/"results.json").read_bytes())
    size = len(inputs)
    require((data["seed"],data["layout"],data["hidden"],data["wiring"],data["binary"],data["journal"])==
            (meta["seed"],meta["layout"],size,wiring,digest,meta["hashes"]["journal.jsonl"])
            and set(data["branches"])==set(field.ARMS),"wrong network identity or sources")
    signals = {cue:coincidence(inputs,channels) for cue,channels in active.items()}
    states = {None:Plasticity()}
    graphs = {}
    checked = {}
    for arm,_,phase,n,parent,_ in field.units():
        if phase=="blind":
            continue
        config = data["branches"][arm]
        state = deepcopy(states[parent])
        trace = field_score.load_trace(folder,arm+"-learn",config["trace"])
        require(len(trace)==n,"incomplete training history")
        for r in trace:
            state.advance(r["net"])
        states[arm] = state
        final = trace[-1]["net"]
        if arm in INSPECT:
            path = folder/(arm+".nvm")
            require(journal.fingerprint(path)==data["checkpoints"][arm],"altered checkpoint")
            graph = json.loads(subprocess.check_output([binary,"--inspect",path]))
            graphs[arm] = topology(graph,inputs,state)
            require(final["edges"]==graphs[arm]["plastic"] and final["synapses"]==len(graph["edges"]),
                    "learning summary disagrees with checkpoint")
        intervals = field_score.INTERVALS if arm in mixed.ARMS else ()
        require(set(config["probes"])=={str(i) for i in (0,*intervals)},"missing probe series")
        blind = field_score.load_trace(folder,arm+"-blind",config["probes"]["0"])
        checked[arm] = check_block(blind,active,signals,size,final)
        previous = 0
        for stop in intervals:
            key = f"{arm}-{stop}"
            raw = field_score.load_trace(folder,key,config["probes"][str(stop)])
            require(len(raw["free"])==stop-previous and
                    raw["free"][-1]["net"]["end"]==state.end+stop*WINDOW,"incorrect retention clock")
            checked[key] = check_block(raw["blind"],active,signals,size,raw["free"][-1]["net"])
            previous = stop
    return dict(hidden=size,wiring=wiring,topologies=graphs,base=stats(size,signals),
                checked=checked,blind_windows=sum(checked.values()),sha256=journal.fingerprint(folder/"results.json"))


def audit(root):
    binary = root/"echo-field"
    digest = journal.fingerprint(binary)
    routes = {}
    wiring = {}
    guests = {}
    for name in field_score.NAMES:
        meta,active = sensory(root/name)
        records = {}
        for n,w in field_score.CONDITIONS:
            key = field_score.label(n,w)
            inputs = tuple(triples(n,w))
            prefix = routes.get(w,())
            require(inputs[:len(prefix)]==prefix,"wiring prefix changed")
            routes[w] = inputs
            summary = wiring_info(inputs)
            require(summary==wiring.setdefault(key,summary),"wiring mismatch across guests")
            folder = root/"scale"/name/key
            try:
                records[key] = circuit(folder,binary,digest,meta,active,inputs,w)
            except ValueError as exc:
                raise ValueError(f"{name}/{key}: {exc}") from exc
        guests[name] = records
        routes.clear()
    rows = [r for g in guests.values() for r in g.values()]
    return dict(binary=digest,reference=dict(sensors=COPY,active=ACTIVE,exactly_two=TWO,all_three=THREE,
                unordered=TOTAL,fraction=str(REFERENCE),rate=float(REFERENCE)),
                networks=len(rows),topologies=sum(len(r["topologies"]) for r in rows),
                blind_windows=sum(r["blind_windows"] for r in rows),wiring=wiring,guests=guests)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path,help="private 09 experiment directory")
    args = parser.parse_args()
    print(json.dumps(audit(args.root.resolve()),allow_nan=False,indent=2))
