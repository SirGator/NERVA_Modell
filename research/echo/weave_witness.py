"""E12 post hoc. Locate the first loss and account for the two different rightmost answers.

The only trajectories are the archived I, J, H and N histories at 16384/103.
Intermediate probe scores are arithmetic projections onto B spikes, never
learner inputs. Weight increments are grouped by the earlier emission whose
pending update they settle. This accounting is not an intervention.
"""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path

from observatory import journal
from . import contrast_audit, contrast_timing, field_audit, marker_compare, mixed_score
from . import revision_onset, stop_birth, stop_witness, weave_audit
from .audit import require
from .command_audit import update
from .transfer_audit import WINDOW

PAIR = (16384,103)
ARMS = "IJHN"
SINGLES = tuple(c for c in weave_audit.NEW if len(c.strip())==1)
# Selected after inspecting the archived outcomes. Spaces are part of the task.
RIGHT = ("  n","  s")
DIFFERENT = " l"
WAVES = {300:"cue",600:"example",8000:"effect"}


def physical(result,table):
    a,d = (result["drive"][table.index(k)] for k in "ad")
    return dict(a=a,d=d,margin=a-d,sent=result["sent"])


def singles(prediction,table):
    return {c:physical(prediction[c],table) for c in SINGLES}


def losses(baseline,after):
    return [c for c in SINGLES if baseline[c]["sent"]=="a" and after[c]["sent"]!="a"]


def changes(early,before,state,table,rows,start,step):
    """Attribute actual signed weight differences, splitting two emissions if needed.

    A cue or example spike may be followed by an effect spike on the same
    cell. Only that second transmission can settle a new pending change
    within this window. A newly formed contact starts at zero.
    """
    emitted = defaultdict(list)
    require(rows[step-1]["net"]["start"]==start+(step-1)*WINDOW,"wrong settlement window")
    for t,s in rows[step-1]["net"]["spikes"]:
        emitted[s].append(t)
    terms = []
    for dt,s in early:
        require((dt==0 and 0<=s<field_audit.COPY) or (dt==10 and s>=field_audit.EXTRA),
                "not a blind afferent")
        times = emitted[s]
        require(len(times)<=2 and (len(times)<2 or times[1]-times[0]>=1000),
                "unexpected repeated source")
        decay = math.exp((dt+10-320)/300)
        for port,k in enumerate(table):
            edge = s,port
            value = before.edges.get(edge,0.)
            pending = before.pending.get(edge)
            if edge not in before.edges:
                require(pending is None and state.edges.get(edge,0.)==0.,"nonzero initial contact")
                continue
            for t in times:
                if pending is not None:
                    prev,confirmed = pending
                    require(t-prev>=1000,"overlapping transmissions")
                    new = update(value,confirmed)
                    if new!=value:
                        i,offset = divmod(prev-start,WINDOW)
                        if i<0:
                            source,wave,task = 0,"parent",None
                        else:
                            lag = offset-dt
                            require(i<step and lag in WAVES and (lag!=600 or rows[i]["example"]),
                                    "unexpected pending source time")
                            source,wave,task = i+1,WAVES[lag],rows[i]["cue"]
                            require(confirmed==(lag!=8000 and rows[i]["sent"]==k),
                                    "pending update inconsistent with the observed copy")
                        terms.append(dict(cell=s,route="field" if dt else "sensor",source=source,
                                          cue=task,wave=wave,key=k,confirmed=confirmed,
                                          previous=prev,settled=t,delta=(new-value)*decay))
                        value = new
                # A recorded copy is at +720 us, before the answer effect at +8000.
                pending = t,rows[step-1]["sent"]==k and 0<start+(step-1)*WINDOW+720-t<800
            require(value==state.edges.get(edge,0.),"unaccounted edge change")
    return terms


def contribution(terms):
    a,d = (math.fsum(t["delta"] for t in terms if t["key"]==k) for k in "ad")
    return dict(a=a,d=d,margin=a-d,updates=len(terms))


def account(old,new,terms):
    sums = contribution(terms)
    error = max(abs(new[k]-old[k]-sums[k]) for k in "ad")
    require(error<0.0002,"voltage increment discrepancy")
    return dict(delta=sums,rounding=error)


def partition(old,new,terms):
    """Disjoint attribution by earlier emission, over one window or all 56."""
    groups = defaultdict(list)
    for t in terms:
        groups[t["source"],t["cue"],t["wave"]].append(t)
    records = [dict(step=i,cue=c,wave=w,
                    sensors=len({t["cell"] for t in items if t["route"]=="sensor"}),
                    field=len({t["cell"] for t in items if t["route"]=="field"}),**contribution(items))
               for (i,c,w),items in sorted(groups.items())]
    return dict(**account(old,new,terms),by_origin=records)


def verified(state,patterns,table,carry,rows,test):
    predicted = contrast_timing.predict(state,patterns,table,carry)
    contrast_timing.verify(rows,patterns,predicted,test,state.end+1)
    return singles(predicted,table)


def trajectory(arm,folder,b,initial,carry,patterns,baseline,table):
    data = marker_compare.load(folder/(arm+".json.gz"),b["trace"])
    rows = data["history"]
    mask = weave_audit.examples(arm,rows)
    require(mask==b["mask"] and 5*sum(mask)==b["examples"] and len(data["free"])==64 and
            journal.fingerprint(folder/(arm+".nvm"))==b["state"] and
            journal.fingerprint(folder/(arm+"-64.nvm"))==b["late"],"wrong branch")
    state = marker_compare.copy_state(initial)
    start = state.end+1
    positions = {c:list(patterns).index(c) for c in SINGLES}
    require(all(positions.values()),"a target is exposed to residual current")
    series,first = [baseline],None
    deposits = {c:[] for c in RIGHT}
    for step,r in enumerate(rows,1):
        before = marker_compare.copy_state(state)
        carry = revision_onset.advance(state,r,table,"lesson",carry)
        result = {c:physical(revision_onset.readout(state,patterns[c],j,table,carry),table)
                  for c,j in positions.items()}
        for c in RIGHT:
            deposits[c].extend(changes(patterns[c],before,state,table,rows,start,step))
        lost = losses(baseline,result)
        if lost and first is None:
            witnesses = {}
            for c in lost:
                terms = changes(patterns[c],before,state,table,rows,start,step)
                witnesses[c] = dict(before=series[-1][c],after=result[c],terms=terms,
                                    **partition(series[-1][c],result[c],terms))
            first = dict(step=step,cue=r["cue"],example=r["example"],sent=r["sent"],probes=witnesses)
        series.append(result)
    after = verified(state,patterns,table,carry,data["blind"],b["tests"]["0"])
    require(series[-1]==after,"lesson endpoint mismatch")
    decomposition = {c:partition(baseline[c],after[c],deposits[c]) for c in RIGHT}
    for r in data["free"]:
        carry = revision_onset.advance(state,r,table,"free",carry)
    delayed = verified(state,patterns,table,carry,data["delayed"],b["tests"]["64"])
    first_round = [dict(step=j,cue=r["cue"],**physical(dict(drive=r["net"]["drive"],sent=r["sent"]),table))
                   for j,r in enumerate(rows[:8],1)]
    switches = {c:[i for i in range(1,len(series)) if series[i-1][c]["sent"]!=series[i][c]["sent"]]
                for c in SINGLES}
    return dict(trace=b["trace"],examples=b["examples"],first_round=first_round,
                first_example=next((i for i,r in enumerate(rows,1) if r["example"]),None),
                first_loss=first,switches=switches,after=after,delayed=delayed,
                lost=losses(baseline,after),lost_delayed=losses(baseline,delayed),right=decomposition)


def compare(left,right):
    """Contrast the same probe and earlier cue type across two realized trajectories."""
    def keyed(arm):
        return {r["cue"]:r["sent"] for r in arm["first_round"]}
    a,b = keyed(left),keyed(right)
    different = [c for c in a if a[c]!=b[c]]
    require(different==[DIFFERENT] and set(left["lost"])^set(right["lost"])==set(RIGHT),
            "different first choices or different endpoint contrast")
    def part(arm,probe,task,limit):
        return math.fsum(r["margin"] for r in arm["right"][probe]["by_origin"]
                         if r["cue"]==task and r["wave"]=="cue" and r["step"]<=limit)
    out = {}
    for c in RIGHT:
        total = left["after"][c]["margin"]-right["after"][c]["margin"]
        cue = {s:part(left,c,s,56)-part(right,c,s,56) for s in weave_audit.TRAIN}
        first = part(left,c,DIFFERENT,8)-part(right,c,DIFFERENT,8)
        out[c] = dict(margin_gap=total,by_cue=cue,largest=max(cue,key=lambda s:abs(cue[s])),
                      first_different_cue=first,remainder=total-math.fsum(cue.values()))
    return out


def measure(lab,name):
    folder = lab/"12/scale"/name/stop_birth.label(*PAIR)
    path = folder/"results.json"
    stats = json.loads(path.read_text())
    seed = int(name[:4])
    table = "ad" if seed==7811 else "da"
    initial,carry,sha,source,_ = contrast_audit.history(lab,name,PAIR)
    require((stats["seed"],stats["hidden"],stats["wiring"])==(seed,*PAIR)
            and stats["binary"]==journal.fingerprint(lab/"09/echo-stop")
            and (sha,source)==(stats["initial"],stats["source"]),"unexpected parent")
    before = marker_compare.load(folder/"B.json.gz",stats["trace"])
    patterns = {r["cue"]:stop_witness.impulses(r,300) for r in before}
    require(list(patterns)==weave_audit.probes(seed),"different baseline order")
    baseline = verified(initial,patterns,table,carry,before,stats["baseline"])
    arms = {k:trajectory(k,folder,stats["branches"][k],initial,carry,patterns,baseline,table) for k in ARMS}
    return dict(seed=seed,table=table,source=journal.fingerprint(path),baseline=baseline,arms=arms,
                I_minus={k:compare(arms["I"],arms[k]) for k in "JHN"})


def report(lab):
    return dict(post_hoc=True,hidden=PAIR[0],wiring=PAIR[1],margin="a minus d",
                measured="B, after 56 lessons, after 64 additional free windows",
                projected="Training-window probes use the recorded B impulses and actual evolving weights.",
                verified_blind_motor_values=2*72*(1+2*len(ARMS))*len(mixed_score.NAMES),
                cases=[measure(lab,n) for n in mixed_score.NAMES])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    args = parser.parse_args()
    print(journal.compact(report(args.lab.resolve())))
