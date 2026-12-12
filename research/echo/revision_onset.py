"""E10 post hoc. Read archived sensory projections against the evolving graph, without simulation."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import struct

from observatory import journal
from . import field_audit as field
from . import lesson_audit, marker_compare, mixed_score, revision_audit, stop_birth, stop_witness
from .audit import require
from .transfer_audit import FROZEN, WINDOW

END = 64
ARMS = ("V","C","Y")


def readout(state,early,position,table,carry):
    """The measured order fixes both the clock and which decision can see residual current."""
    start = state.end+1+position*WINDOW
    incoming = [defaultdict(list),defaultdict(list)]
    if position==0:
        for port,t,weight in carry:
            require(state.end-WINDOW<t<=state.end,"stale free impulse")
            incoming[port][t].append(weight)
    # From the second blind image on, the last effect occurred at +8 ms in
    # a 50 ms window. Its exponential factor at readout rounds to zero in f32.
    for dt,cell in early:
        for port in (0,1):
            weight = state.edges.get((cell,port))
            if weight is not None:
                incoming[port][start+300+dt+10].append(weight)
    drive = [lesson_audit.potential(events,start+620) for events in incoming]
    choice = lesson_audit.select(drive,False)
    return dict(drive=drive,sent=None if choice is None else table[choice])


def verify(state,patterns,rows,table,carry):
    """Compare every actual blind motor pair to the prediction using W's pre-choice impulses."""
    require(len(rows)==36 and [r["cue"] for r in rows]==list(patterns),"different probe order")
    for j,r in enumerate(rows):
        net = r["net"]
        start = state.end+1+j*WINDOW
        early = patterns[r["cue"]]
        require(net["start"]==start and net["end"]==start+WINDOW-1 and all(net[k]==0 for k in FROZEN)
                and early==stop_witness.impulses(r,300),"wrong blind exposure")
        lesson_audit.verify_motor(dict(r,i=start,phase="blind",port=net["choice"]),table)
        test = readout(state,early,j,table,carry)
        require(test["sent"]==r["sent"] and test["drive"]==net["drive"] and
                struct.pack("!ff",*test["drive"])==struct.pack("!ff",*net["drive"]),
                f"blind bit mismatch at {start}")


def onset(series,cue):
    """Count delivered and action-matched effects through the specified window, inclusively."""
    hits = [row[cue]["sent"]==cue for row in series]
    first = next((i for i,correct in enumerate(hits,1) if correct),None)
    last_error = max((i for i,correct in enumerate(hits,1) if not correct),default=0)
    lasting = last_error+1 if last_error<len(hits) else None
    def counts(end):
        if end is None:
            return None
        rows = series[:end]
        return dict(actions=sum(r["sent"]==cue for r in rows),
                    visible=sum(r["shown"]==cue for r in rows),
                    matched=sum(r["sent"]==r["shown"]==cue for r in rows))
    return dict(first=first,lasting=lasting,correct=sum(hits),at_first=counts(first),
                at_lasting=counts(lasting),through_end=counts(len(series)))


def advance(state,row,table,phase,carry):
    net = row["net"]
    actual = dict(row,i=state.end+1,phase=phase,port=net["choice"])
    lesson_audit.verify_motor(actual,table)
    following = field.motor(actual,state.edges,carry)
    state.advance(net)
    return following


def trajectory(folder,arm,stats,initial,patterns,table,expected):
    records = marker_compare.load(folder/(arm+".json.gz"),stats["trace"])
    require([b["step"] for b in records]==[16,64,256,512],"wrong observation times")
    state = marker_compare.copy_state(initial)
    series,carry = [],[]
    probes = {c:(list(patterns).index(c),patterns[c]) for c in "ad"}
    for block in records[:2]:
        end = block["step"]
        require(len(series)+len(block["free"])==end and
                block["sha256"]==journal.fingerprint(folder/f"{arm}-{end}.nvm"),"wrong block or state")
        for r in block["free"]:
            shown = r["shown"]
            require(shown in expected and r["net"]["consequence"]==expected[shown]
                    and r["net"]["views"]==[[],[],[]] and (arm!="V" or shown==r["sent"])
                    and (arm!="C" or shown is None),"wrong visible effect")
            carry = advance(state,r,table,"free",carry)
            item = {cue:readout(state,early,j,table,carry) for cue,(j,early) in probes.items()}
            series.append(dict(step=len(series)+1,sent=r["sent"],shown=shown,**item))
        verify(state,patterns,block["blind"],table,carry)
    require(len(series)==END,"missing interpolation point")
    return dict(series=series,onset={cue:onset(series,cue) for cue in "ad"})


def measure(task):
    lab,name,pair = task
    folder = lab/"10/scale"/name/stop_birth.label(*pair)
    path = folder/"results.json"
    stats = json.loads(path.read_text())
    state,initial,source = revision_audit.history(lab,name,pair)
    seed = int(name[:4])
    table = "ad" if seed==7811 else "da"
    require(stats["seed"]==seed and (stats["hidden"],stats["wiring"])==pair and
            stats["initial"]==initial and stats["source"]==source and
            stats["state"]==journal.fingerprint(folder/"W.nvm"),"different E10 ancestry")
    trace = marker_compare.load(folder/"W.json.gz",stats["trace"])
    require(len(trace["history"])==36,"incomplete W history")
    for j,r in enumerate(trace["history"]):
        require((r["cue"],r["example"])==revision_audit.demonstration(seed,j),"changed example")
        advance(state,r,table,"lesson",[])
    patterns = {r["cue"]:stop_witness.impulses(r,300) for r in trace["blind"]}
    require(list(patterns)==revision_audit.probes(seed),"different W evidence")
    verify(state,patterns,trace["blind"],table,[])
    for stage,key in (("baseline","baseline"),("blind","wrong")):
        replies = {r["cue"]:r["sent"] for r in trace[stage]}
        require(replies==stats[key]["replies"] and all(replies[c]==("ad" if key=="baseline" else "da")[i]
                for i,c in enumerate("ad")),"not an induced reversal")
    expected = {None:[],**{c:[s for dt,s in patterns[c] if dt==0] for c in "ad"}}
    arms = {a:trajectory(folder,a,stats["branches"][a],state,patterns,table,expected) for a in ARMS}
    for lo,hi in ((0,16),(16,64)):
        own = [r["sent"] for r in arms["V"]["series"][lo:hi]]
        require([r["shown"] for r in arms["Y"]["series"][lo:hi]]==own[-1:]+own[:-1],
                "different shifted images")
    return dict(seed=seed,hidden=pair[0],wiring=pair[1],table=table,source=journal.fingerprint(path),
                positions={c:list(patterns).index(c)+1 for c in "ad"},arms=arms)


def summarize(cases):
    totals = {}
    for arm in ARMS:
        observations = [case["arms"][arm]["onset"][cue] for case in cases for cue in "ad"]
        def histogram(field):
            return Counter(str(o[field]) if o[field] is not None else "none" for o in observations)
        totals[arm] = dict(n=len(observations),first=histogram("first"),lasting=histogram("lasting"),
                           never=sum(o["first"] is None for o in observations),
                           matched_at_first=Counter(str(o["at_first"]["matched"]) for o in observations
                                                    if o["first"] is not None),
                           matched_at_lasting=Counter(str(o["at_lasting"]["matched"]) for o in observations
                                                      if o["lasting"] is not None))
    return totals


def report(lab):
    tasks = [(lab,n,p) for n in mixed_score.NAMES for p in stop_birth.PAIRS]
    with ProcessPoolExecutor(max_workers=4) as pool:
        cases = list(pool.map(measure,tasks))
    pilot = [c for c in cases if (c["hidden"],c["wiring"])==stop_birth.GUEST]
    other = [c for c in cases if (c["hidden"],c["wiring"])!=stop_birth.GUEST]
    return dict(post_hoc=True,through=END,anchors=[0,16,64],analytical_choices=2*END*3*len(cases),
                verified_motor_values=2*36*(1+2*3)*len(cases),pilot=summarize(pilot),
                remaining=summarize(other),overall=summarize(cases),cases=cases)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    args = parser.parse_args()
    print(journal.compact(report(args.lab.resolve())))
