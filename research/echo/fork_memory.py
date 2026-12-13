"""E15 post hoc. Account for observed motor differences using archived impulses only.

The transmitting spike carries the old weight. Its arrival can settle an
earlier confirmation or miss, which affects subsequent transmissions. Track
that earlier spike separately from the one settling it. A new zero contact
does not itself transmit the spike that led to its formation.

No simulator, interventions or inferred choices. Check the two measured
binary32 drives before decomposing their differences into real-valued terms.

The accounting assumes the fixed feed-forward sensory field of E15. Only
contacts onto the two motors are plastic. A direct contact takes 10 us,
the field route takes 20 us and motor tau is 300 us. The 1000 us refractory
period exceeds the 800 us confirmation window. A copy at +720 precedes
the effect at +8000 but follows readout at +620. A guided predecessor's
last effect therefore has zero binary32 decay factor at the next readout.
Carry from free practice is retained into K. Match the actual pre-choice
impulses between uses of the same image, including their relative timing.
"""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
from typing import NamedTuple

from observatory import journal
from . import contrast_timing, field_audit as field, fork, fork_score, lesson_audit
from . import marker_compare, mixed_score, revision_onset, stop_witness
from .audit import require
from .command_audit import update
from .transfer_audit import WINDOW

FIFTH = 37  # 32 free windows, then four guided windows K.
FIRST = ("A","B","a","b")
SECOND = ("AB","BA","Ab","Ba","aB","bA","ab","ba")
ARMS = ("K",)+FIRST+SECOND
PARENTS = {a:"K" if a in FIRST else a[0] for a in FIRST+SECOND}
ORDERS = (("AB","BA"),("Ab","bA"),("aB","Ba"),("ab","ba"))
CONTRASTS = tuple((start,end) for end,start in PARENTS.items())+ORDERS+(
    ("A","BA"),("Ab","AB"),("Ba","BA"),("a","A"),("b","B"),
    ("ab","Ab"),("ab","aB"),("ba","Ba"),("ba","bA"),("aB","AB"),("bA","BA"))
WAVES = {300:"cue",600:"example",8000:"effect",42000:"free"}


class Change(NamedTuple):
    key: str
    amount: float
    group: str
    previous: str
    trigger: str
    born_fifth: bool


def clock(t,cell):
    trial,lag = divmod(t-1,WINDOW)
    return trial+1,lag-(10 if cell>=field.EXTRA else 0)


def updates(before,after,history,table,born):
    """Split the net change into the actual successive updates.

    'born' identifies contacts first formed in the fifth window. They may
    start changing at a later repeat, just like older contacts.
    """
    now = len(history)
    net = history[-1]["net"]
    require(now in (FIFTH,FIFTH+1) and before.end==net["start"]-1==(now-1)*WINDOW
            and after.end==net["end"]==now*WINDOW,"wrong update boundary")
    times = defaultdict(list)
    copies = []
    for t,s in sorted(net["spikes"]):
        if field.COPY<=s<field.EXTRA:
            copies.append((t,s-field.COPY))
            continue
        i,lag = clock(t,s)
        require(i==now and lag in (300,600,8000) and (lag!=600 or history[-1]["example"]),
                "unexpected episode or example time")
        times[s].append(t)
    port = net["choice"]
    require(copies==([] if port is None else [(net["start"]+720,port)]),"copy timing or identity")
    new = after.edges.keys()-before.edges.keys()
    require(before.edges.keys()<=after.edges.keys() and len(new)==net["formed"] and
            all(after.edges[k]==0. for k in new),"nonzero formation or lost contact")
    changed = defaultdict(list)
    formed = set()
    for s,spikes in times.items():
        require(len(spikes)<=2 and (len(spikes)<2 or spikes[1]-spikes[0]>=1000),
                "overlapping or excess sensory spikes")
        for p,key in enumerate(table):
            edge = s,p
            value = before.edges.get(edge)
            pending = before.pending.get(edge)
            for t in spikes:
                _,lag = clock(t,s)
                confirmed = p==port and 0<net["start"]+720-t<800
                if value is None:
                    require(pending is None,"pending non-contact")
                    if confirmed:
                        value = 0.
                        formed.add(edge)
                    continue
                if pending is not None:
                    earlier,hit = pending
                    origin,prior = clock(earlier,s)
                    require(t-earlier>=1000 and 1<=origin<=now and
                            (prior==42000 if origin<=32 else prior in (300,600,8000)),
                            "invalid pending time")
                    prev = history[origin-1]
                    anchor = 42440 if origin<=32 else 720
                    require(hit==(prev["sent"]==key and
                                 0<prev["net"]["start"]+anchor-earlier<800) and
                            (prior!=600 or prev["example"]),"wrong earlier confirmation")
                    weight = update(value,hit)
                    if weight!=value:
                        age = "within" if origin==now else "fifth" if origin==FIFTH else "older"
                        label = f"{now-32}.{age}.{'up' if hit else 'down'}"
                        require((weight>value)==hit,"change direction")
                        changed[s].append(Change(key,weight-value,label,WAVES[prior],WAVES[lag],
                                                 edge in born))
                    value = weight
                pending = t,confirmed
            require(after.edges.get(edge)==value and after.pending.get(edge)==pending,
                    "unexplained contact or pending confirmation")
    signs = Counter(c.amount>0 for changes in changed.values() for c in changes)
    require(formed==new and (signs[True],signs[False])==(net["increase"],net["decrease"]),
            "unexplained change count")
    return changed,new


def describe(changes,new):
    counts = Counter()
    groups = defaultdict(list)
    for s,items in changes.items():
        for c in items:
            route = "field" if s>=field.EXTRA else "sensor"
            groups[c.group,c.previous,c.trigger,route,c.key,c.born_fifth].append(c.amount)
            counts[c.group] += 1
    return dict(formed_zero=len(new),updates=counts,details=[
        dict(group=g,previous=prev,trigger=now,route=r,key=k,born_fifth=fifth,
             updates=len(xs),weight=math.fsum(xs))
        for (g,prev,now,r,k,fifth),xs in sorted(groups.items())])


def physical(row,table):
    a,d = (row["net"]["drive"][table.index(k)] for k in "ad")
    return dict(a=a,d=d,margin=d-a,sent=row["sent"])


def early(row):
    """Use both the early cue and any actually fired example spikes."""
    net = row["net"]
    impulses = sorted((t-net["start"],s) for t,s in net["spikes"] if t<=net["start"]+620)
    require(impulses and len({s for _,s in impulses})==len(impulses)
            and all((dt in (300,600) and s<field.COPY) or
                    (dt in (310,610) and s>=field.EXTRA) for dt,s in impulses),
            "unexpected pre-choice spike")
    return impulses


def terms(impulses,changes,old,new):
    """Sum contributions on each physical key. Retain the f32 residual separately."""
    amounts = defaultdict(list)
    channels = defaultdict(list)
    cuts = defaultdict(list)
    for dt,s in impulses:
        if s not in changes:
            continue
        attenuation = math.exp((dt+10-620)/300.)
        for c in changes[s]:
            v = c.amount*attenuation
            channels[c.key].append(v)
            signed = v if c.key=="d" else -v
            amounts[c.group].append(signed)
            route = "field" if s>=field.EXTRA else "sensor"
            cuts[route].append(signed)
            cuts["prior_"+c.previous].append(signed)
            cuts["trigger_"+c.trigger].append(signed)
            if c.group=="6.fifth.up":
                cuts[f"fifth_up.{c.previous}.{c.trigger}.{route}"].append(signed)
            if c.born_fifth:
                cuts["born_fifth"].append(signed)
    residual = {}
    for key in "ad":
        residual[key] = (new[key]-old[key])-math.fsum(channels[key])
        # Exact binary32 reconstruction is checked independently. This
        # tolerance is only for the additional real-valued partition.
        require(abs(residual[key])<=2e-6*max(1.,old[key],new[key]),"motor decomposition mismatch")
    return dict(parts={k:math.fsum(v) for k,v in amounts.items()},
                cuts={k:math.fsum(v) for k,v in cuts.items()},
                rounding=residual["d"]-residual["a"],
                worst_key=max(map(abs,residual.values())))


def difference(old,new,components):
    """Signed path through two measured branches. Shared prefixes cancel."""
    def add(key):
        out = defaultdict(list)
        for sign,t in components:
            for k,v in t[key].items():
                out[k].append(sign*v)
        return {k:math.fsum(v) for k,v in out.items()}
    parts,cuts = add("parts"),add("cuts")
    delta = new["margin"]-old["margin"]
    rounding = math.fsum(sign*t["rounding"] for sign,t in components)
    require(math.isclose(math.fsum(parts.values())+rounding,delta,rel_tol=0,abs_tol=1e-10),
            "unbalanced path")
    # Pure inequality on two observed margins. No change to a stored
    # weight or choice. This comparison does not address the 0.25 floor.
    fifth = parts.get("6.fifth.up",0.)
    transition = (old["sent"] or "-")+(new["sent"] or "-")
    dominates = (transition in ("ad","da") and fifth*new["margin"]>0 and
                 abs(fifth)>abs(old["margin"])>abs(delta-fifth))
    return dict(delta=delta,parts=parts,cuts=cuts,rounding=rounding,
                worst_key=max(t["worst_key"] for sign,t in components),
                transition=transition,fifth_dominates=dominates)


def route(start,end):
    def path(arm):
        return [] if arm=="K" else path(PARENTS[arm])+[arm]
    a,b = path(start),path(end)
    return [(-1,k) for k in a if k not in b]+[(1,k) for k in b if k not in a]


def category(cue):
    text = cue.replace(" ","")
    return "single" if len(text)==1 else "equal" if text[0]==text[1] else "mixed"


def compare(start,end,states,steps):
    path = route(start,end)
    rows = {}
    for cue in fork.FRESH:
        old,new = states[start][cue],states[end][cue]
        d = difference(old,new,[(sign,steps[k][cue]) for sign,k in path])
        kind = category(cue)
        goal = "a" if kind=="single" else "d"
        gain = int(new["sent"]==goal)-int(old["sent"]==goal)
        rows[cue] = dict(**d,kind=kind,gain=gain,points=gain*(2 if kind=="single" else 1))
    return rows


def read_stage(state,rows,table,patterns,test,width):
    forecast = contrast_timing.predict(state,patterns,table,[])
    contrast_timing.verify(rows,patterns,forecast,test,state.end+1)
    require(fork_score.scores({r["cue"]:r["sent"] for r in rows})==test,
            "changed blind summary")
    out = {}
    for r in rows:
        net = r["net"]
        require(net["neurons"]==width+field.EXTRA and net["synapses"]==3*width+2+len(state.edges)
                and net["views"]==[[],net["active"],[]],"wrong frozen topology or assistance")
        lesson_audit.verify_motor(dict(r,i=net["start"],phase="blind",port=net["choice"]),table)
        if r["cue"] in fork.FRESH:
            out[r["cue"]] = physical(r,table)
    return out


def earlier_effect(changes):
    """Identify an older settlement by contact. It can happen only once per path."""
    earlier = {}
    for step in changes:
        for cell,items in step.items():
            for c in items:
                if ".older." in c.group:
                    coord = cell,c.key
                    require(coord not in earlier,"duplicate settlement of a pre-fifth impulse")
                    earlier[coord] = c.amount
    return earlier


def measure(lab,name,pair,*,progress=False):
    label = fork_score.label(*pair)
    folder = lab/"15/scale"/name/label
    base = lab/"14/scale"/name/label
    path = folder/"results.json"
    if progress and not path.exists():
        path = folder/"progress.json"
    raw = path.read_bytes()
    stats = json.loads(raw)
    old = json.loads((base/"results.json").read_bytes())
    seed = int(name[:4])
    table = "ad" if seed==7811 else "da"
    require(all((d["seed"],d["hidden"],d["wiring"])==(seed,*pair) and
                f'{seed}-{d["layout"]}'==name for d in (old,stats)) and
            old["binary"]==stats["binary"]==journal.fingerprint(lab/"14/echo-span") and
            old["initial"]==stats["initial"] and
            stats["source"]==journal.fingerprint(base/"results.json") and
            (progress or tuple(stats["branches"])==fork.ARMS),"wrong starting evidence")
    initial = field.Plasticity()
    free = marker_compare.load(base/"base.json.gz",old["calibration"])
    require(len(free)==32,"wrong free exposure")
    carry = []
    for row in free:
        carry = revision_onset.advance(initial,row,table,"free",carry)
    partner = fork.Partner()
    probes = fork.probes(seed)
    states,changes,steps,lessons = {},{},{},{}
    trees,events_by_arm = {},{}
    traces = {}
    for arm in ARMS:
        b = stats["branches"][arm]
        traces[arm] = b["trace"]
        data = marker_compare.load(folder/(arm+".json.gz"),b["trace"])
        rows = data["history"]
        fork_score.remember(partner,arm,4 if arm=="K" else 1,rows)
        require(len(rows)==(4 if arm=="K" else 1) and
                sum(r["example"] is not None for r in rows)==b["examples"],"lesson mismatch")
        if arm=="K":
            state = initial
            history = free+rows
            patterns = {r["cue"]:stop_witness.impulses(r,300) for r in data["blind"]}
            require(list(patterns)==probes,"different blind order")
            for row in rows:
                carry = revision_onset.advance(state,row,table,"lesson",carry)
            require(not carry,"unaccounted guided residue")
            born = set()
        else:
            parent = PARENTS[arm]
            before,history,born = trees[parent]
            state = marker_compare.copy_state(before)
            history = history+rows
            row = rows[0]
            require(not revision_onset.advance(state,row,table,"lesson",[]),"guided carry")
            events,new = updates(before,state,history,table,born)
            changes[arm] = describe(events,new)
            lessons[arm] = dict(cue=row["cue"],example=row["example"],**physical(row,table))
            events_by_arm[arm] = events
            if arm in FIRST:
                born = new
        states[arm] = read_stage(state,data["blind"],table,patterns,b["tests"]["0"],pair[0])
        if arm not in SECOND:
            trees[arm] = state,history,born
        if arm!="K":
            steps[arm] = {c:terms([(300+dt,s) for dt,s in patterns[c]],events,
                                   states[parent][c],states[arm][c]) for c in fork.FRESH}
        if arm in SECOND:
            reference = arm[-1]
            trial = trees[reference][1][-1]
            require((trial["cue"],trial["example"])==(row["cue"],row["example"]) and
                    early(trial)==early(row),"unmatched fifth and sixth inputs")
            old_read,new_read = lessons[reference],lessons[arm]
            projected = terms(early(row),events_by_arm[parent],old_read,new_read)
            new_read["vs_first"] = dict(reference=reference,
                                         **difference(old_read,new_read,[(1,projected)]))
    paths = {f"{start}_{end}":compare(start,end,states,steps) for start,end in CONTRASTS}
    left = earlier_effect([events_by_arm[a] for a in ("A","AB")])
    right = earlier_effect([events_by_arm[a] for a in ("B","BA")])
    older = dict(ab=len(left),ba=len(right),different=sum(left.get(k)!=right.get(k)
                 for k in left.keys()|right.keys()))
    require(raw==path.read_bytes(),"changing branch inventory")
    return dict(seed=seed,hidden=pair[0],wiring=pair[1],table=table,
                source=journal.fingerprint(path),parent=stats["source"],
                traces=dict(calibration=old["calibration"],**traces),
                states=states,lessons=lessons,changes=changes,older=older,paths=paths)


def summary(rows):
    if not rows:
        return dict(n=0)
    def average(key):
        groups = defaultdict(list)
        for row in rows:
            for k,v in row[key].items():
                groups[k].append(v)
        return {k:math.fsum(v)/len(rows) for k,v in sorted(groups.items())}
    scores = (dict(gain=sum(r["gain"] for r in rows),points=sum(r["points"] for r in rows))
              if "gain" in rows[0] else {})
    return dict(n=len(rows),transitions=Counter(r["transition"] for r in rows),**scores,
                fifth_dominates=sum(r["fifth_dominates"] for r in rows),
                increase=sum(r["delta"]>0 for r in rows),
                decrease=sum(r["delta"]<0 for r in rows),
                mean_delta=math.fsum(r["delta"] for r in rows)/len(rows),
                mean_parts=average("parts"),mean_cuts=average("cuts"),
                mean_rounding=math.fsum(r["rounding"] for r in rows)/len(rows),
                max_rounding=max(abs(r["rounding"]) for r in rows),
                max_key_error=max(r["worst_key"] for r in rows))


def aggregate(cases):
    out = {}
    for path in cases[0]["paths"]:
        rows = [r for c in cases for r in c["paths"][path].values()]
        out[path] = dict(all=summary(rows),lost=summary([r for r in rows if r["gain"]<0]),
                         gained=summary([r for r in rows if r["gain"]>0]),
                         **{g:summary([r for r in rows if r["kind"]==g])
                            for g in ("single","equal","mixed")})
    practice = {k:summary([c["lessons"][k]["vs_first"] for c in cases]) for k in SECOND}
    counts = {}
    for arm in FIRST+SECOND:
        steps = [c["changes"][arm] for c in cases]
        counts[arm] = dict(formed_zero=sum(t["formed_zero"] for t in steps),
                           updated_from_new_fifth=sum(r["updates"] for t in steps
                                                      for r in t["details"] if r["born_fifth"]),
                           updates=sum((t["updates"] for t in steps),Counter()))
    return dict(cases=len(cases),paths=out,practice=practice,changes=counts,
                identical_older_updates=sum(c["older"]["different"]==0 for c in cases))


def report(lab):
    cases = [measure(lab,n,p) for n in mixed_score.NAMES for p in fork_score.PAIRS]
    require(len(cases)==24,"incomplete E15 analysis")
    return dict(post_hoc=True,
        margin="physical d minus a, endpoint minus start. A_B denotes A to B.",
        paths="Matched immediate frozen probes. Gains count displays, points double singles. A transition joins two probe answers, not a temporal sequence.",
        practice="Same cue and example in position six versus position five.",
        parts="Settlement step (5/6), pending emission (older=free or K, fifth=5, within=same window), up/down. Signed contributions to d-a.",
        cuts="Alternative marginal sums: source population, prior or trigger volley, and subset of edges born at step 5. Do not add these partitions together.",
        fifth_up="6.fifth.up by previous volley, triggering volley and source population.",
        fifth_dominates="a/d switch, fifth up term points to new key and exceeds absolute old margin, absolute remainder smaller than old margin. No threshold claim.",
        older="Compare pre-fifth nonzero settlements by source, key and weight delta across AB and BA, independently of settlement time.",
        limitations="Arithmetic on observed trajectories. Fixed field, no motor reset, identical timed pre-choice spikes. No intervention or inference of alternative neural behavior.",
        rounding="Recorded change minus real exponential partition. Binary32 values checked separately.",
        verified_blind_motor_values=len(cases)*len(ARMS)*44*2,
        verified_training_motor_values=len(cases)*(32+4+len(FIRST)+len(SECOND))*2,
        overall=aggregate(cases),
        by_width={str(n):aggregate([c for c in cases if c["hidden"]==n])
                  for n in sorted({c["hidden"] for c in cases})},
        guests=aggregate([c for c in cases if (c["hidden"],c["wiring"])==fork.GUEST]),
        cases=cases)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    args = parser.parse_args()
    print(journal.compact(report(args.lab.resolve())))

