"""E9c. Recompute substitutions and retention from real RGB changes and the actual ancestry."""
import argparse
from collections import Counter
import gzip
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from observatory import journal
from . import field_audit as field
from . import lesson_audit as lesson
from . import marker_audit as marker
from . import mixed_audit as mixed
from .audit import require
from .command_audit import visual_change
from .lesson import process
from .mixed_score import INTERVALS, NAMES, scores
from .spacing_score import relative_arrivals
from .transfer_audit import FROZEN, WINDOW, archive, restore

IMAGES = ("blank","p","q")


def copy_state(state):
    # The pending values are immutable pairs of the last timestamp and confirmation.
    branch = field.Plasticity()
    branch.end = state.end
    branch.edges = state.edges.copy()
    branch.pending = state.pending.copy()
    return branch


class Numerical:
    """Only retinal changes, motor copies, and logged free impulses can produce a response."""
    def __init__(self,table,binary,images,texts,*,width=field.WIDTH,wiring=field.WIRING):
        self.table,self.binary = table,binary
        self.images,self.texts = images,texts
        self.width,self.wiring = width,wiring
        self.outgoing = field.projection(width,wiring)
        self.fixed = field.fixed_edges(self.outgoing)
        self.changes,self.patterns = {},{}
        self.totals = Counter()

    def sensors(self,a,b):
        if (a,b) not in self.changes:
            left,right = (self.images[self.texts[s]] for s in (a,b))
            self.changes[a,b] = visual_change(left,right)["sensors"]
            require(bool(self.changes[a,b])==(a!=b),"invisible change")
        return self.changes[a,b]

    def packet(self,item,state,phase,start,carry,*,cue="",text="",example="",gap=300):
        net = item["net"]
        require((net["start"],net["end"])==(start,start+WINDOW-1),"wrong window")
        r = dict(item,i=start,phase=phase,port=net["choice"])
        lesson.verify_motor(r,self.table)
        views = [self.sensors("",text),self.sensors("",cue),self.sensors(cue,cue+example)]
        result = self.sensors("",r["sent"] or "")
        require(net["views"]==views and net["active"]==views[1] and net["consequence"]==result,
                "different marker, cue, example or action pixels")
        # A given tuple of RGB changes, phase and actual port has fixed spike times.
        # Derive it once, then compare every spike at its relative timestamp.
        key = phase,text,cue,example,r["port"],gap
        spikes = [(t-start,c) for t,c in net["spikes"]]
        if key not in self.patterns:
            marker.check_impulses(r,views,result,self.outgoing,gap=gap)
            self.patterns[key] = spikes
        require(spikes==self.patterns[key],"different spike identities or timing")
        following = field.motor(r,state.edges,carry)
        if phase=="blind":
            require(all(net[k]==0 for k in FROZEN),"plastic blind probe")
        else:
            state.advance(net)
        require(net["neurons"]==field.EXTRA+self.width and net["synapses"]==len(self.fixed)+len(state.edges)
                and net["edges"]==[sum(p==i for s,p in state.edges) for i in (0,1)],"different topology")
        self.totals.update({phase:1,"potentials":2,"spikes":len(spikes)})
        return following

    def inspect(self,path,sha,state):
        require(journal.fingerprint(path)==sha,"different checkpoint hash")
        saved = json.loads(subprocess.check_output([self.binary,"--inspect",path]))
        graph = field.graph(saved,state,self.fixed)
        self.totals["graphs"] += 1
        return dict(sha256=sha,**graph)


def trial_info(row,prior,source):
    previous = prior["sent"]
    status = "silent" if previous is None else "right" if previous==row["expected"] else "wrong"
    return dict(arm=row["arm"],i=row["i"],position=row["j"]%3+1,source=source,previous=previous,
                prior=status,expected=row["expected"],example=row["example"],
                shown=row["feedback"]["text"] if row["feedback"] else "blank")


def summary(records):
    """Count from individual replies without invoking the scoring routine under test."""
    require(len(records)==8,"missing feedback occasion")
    counts = dict(count=8,examples=0,correct=0,previous=dict.fromkeys(("right","wrong","silent"),0),
                  drives=0,keys=0,reverts=0,
                  by_image={k:dict(correct=0,silent=0,repeats=0,switches=0,changed=0) for k in IMAGES})
    if records[0]["arm"] in ("P","Q"):
        counts["relative"] = {key:dict(helps=0,harms=0) for key in ("swapped","absent")}
    for trial in records:
        shown,previous = trial["shown"],trial["previous"]
        choices = trial["outcomes"]
        keys = {k:o["sent"] for k,o in choices.items()}
        hits = {k:v==trial["expected"] for k,v in keys.items()}
        counts["previous"][trial["prior"]] += 1
        counts["examples"] += trial["example"] is not None
        counts["correct"] += hits[shown]
        counts["drives"] += choices["p"]["net"]["drive"]!=choices["q"]["net"]["drive"]
        counts["keys"] += keys["p"]!=keys["q"]
        counts["reverts"] += keys["blank"]!=keys[shown]
        for k,v in keys.items():
            entry = counts["by_image"][k]
            entry["correct"] += hits[k]
            entry["silent"] += v is None
            entry["changed"] += v!=keys["blank"]
            if previous is not None and v is not None:
                entry["repeats" if previous==v else "switches"] += 1
        for label,entry in counts.get("relative",{}).items():
            other = "blank" if label=="absent" else ("p" if shown=="q" else "q")
            if hits[shown]!=hits[other]:
                entry["helps" if hits[shown] else "harms"] += 1
    return counts


def train(check,folder,work,rows,state,trials,stats):
    """Regenerate each source checkpoint separately. Continue only the displayed history."""
    require(len(trials)==16 and len(rows)==24,"incomplete training")
    source = folder/"x0.nvm"
    for j,row in enumerate(rows):
        if j%3:
            trial = trials[(j//3)*2+j%3-1]
            info = trial_info(row,rows[j-1],journal.fingerprint(source))
            outcomes = trial["outcomes"]
            require(trial==dict(info,outcomes=outcomes) and set(outcomes)==set(IMAGES)
                    and outcomes[info["shown"]]==dict(sent=row["sent"],net=row["net"]),
                    "wrong history or unmatched displayed variant")
            check.totals["histories"] += 1
            for key,alternative in outcomes.items():
                if key!=info["shown"]:
                    check.packet(alternative,copy_state(state),"lesson",state.end+1,[],
                                 cue=row["cue"],text="" if key=="blank" else key,example=row["example"] or "")
            check.totals["variants"] += 3
        check.packet(row,state,"lesson",state.end+1,[],cue=row["cue"],example=row["example"] or "",
                     text=row["feedback"]["text"] if row["feedback"] else "")
        target = work/f"{row['i']}.nvm"
        with process(check.binary,source,"lesson",target,field=(field.WIDTH,field.WIRING)) as (decide,observe,_):
            lesson.replay_turn(row,check.images,check.texts,check.table,decide,observe)
        if j:
            source.unlink()
        source = target
    require(journal.fingerprint(source)==stats["state"] and
            stats["unaided"]==sum(r["sent"]==r["expected"] for r in rows[::3]),"wrong split trajectory")
    positions = {str(n):summary([t for t in trials if t["position"]==n]) for n in (2,3)}
    require(positions==stats["positions"],"wrong feedback summary")
    return positions


def retention(check,dest,arm,state,records,stats,view,noise):
    """Probe a frozen copy. Keep the free state, including residual current, for the next interval."""
    require([d["step"] for d in records]==[0,*INTERVALS] and set(stats)=={"0","32","128","512"},
            "unexpected retention intervals")
    last,carry,graphs,tests = 0,[],{},{}
    for block in records:
        stop = block["step"]
        if stop:
            rows = block["free"]
            require(len(rows)==stop-last and relative_arrivals(rows)==noise[stop],"different background")
            for r in rows:
                carry = check.packet(r,state,"free",state.end+1,carry)
            graphs[str(stop)] = check.inspect(dest/f"{arm}-{stop}.nvm",block["sha256"],state)
        else:
            require(set(block)=={"step","blind"},"initial probe included free experience")
        require(len(block["blind"])==len(view)==56,"incomplete blind probe")
        answers = {}
        for j,(r,actual) in enumerate(zip(block["blind"],view,strict=True)):
            require(r["cue"]==actual["cue"],"changed probe sequence")
            if stop==0:
                require(r=={key:actual[key] for key in ("cue","sent","net")},"wrong physical blind control")
            check.packet(r,state,"blind",state.end+1+j*WINDOW,carry if j==0 else [],cue=r["cue"])
            answers[r["cue"]] = r["sent"]
        measured = scores(answers)
        require(measured==stats[str(stop)],"wrong probe results")
        tests[str(stop)] = {k:v for k,v in measured.items() if k!="replies"}
        last = stop
    return graphs,tests


def load(path,digest):
    require(journal.fingerprint(path)==digest,"different compressed trace")
    with gzip.open(path) as stream:
        return json.load(stream)


def background(root,name):
    source = root/"retention"/name
    data = json.loads((source/"results.json").read_text())
    require(data["journal"]==journal.fingerprint(root/name/"journal.jsonl"),"unmatched E9a background")
    records = load(source/"x5.json.gz",data["branches"]["x5"]["trace"])
    return {r["step"]:relative_arrivals(r["free"]) for r in records[1:]}


def guest(root,name,work):
    binary = root/"echo-field"
    folder,dest = root/"marker"/name,root/"marker/results"/name
    meta,rows = archive(folder,journal.fingerprint(binary))
    table = marker.schedule(meta,rows)
    prior,early = archive(root/"field"/name,meta["binary"])
    require(prior["hashes"]["journal.jsonl"]==meta["parent_journal"]
            and meta["checkpoints"]["x0"]==prior["checkpoints"]["x0"]
            and all(meta[k]==prior[k] for k in ("iso","seed","layout","blank","templates")),"wrong E9b archive")
    field.schedule(prior,early)
    report = json.loads((root/"marker"/f"audit-{meta['seed']}.json").read_text())
    data = json.loads((dest/"results.json").read_text())
    require(report["journal"]==meta["hashes"]["journal.jsonl"]==data["journal"]
            and report["binary"]==meta["binary"]==data["binary"] and report["seed"]==meta["seed"]==data["seed"]
            and data["initial"]==meta["checkpoints"]["x0"] and set(data["branches"])==set(marker.ARMS),
            "unmatched E9c recording")
    texts = report["pixels"]["displays"]
    require(data["images"]==dict(blank=texts[""],p=texts["p"],q=texts["q"]),"different feedback images")
    extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"]) for r in rows]
    images = restore(folder,rows+extra,work/"frames")
    check = Numerical(table,binary,images,texts)
    require(marker.pixels(meta,rows,images,texts,check.outgoing)==report["pixels"],"changed RGB evidence")
    state = field.Plasticity()
    for r in early[:68]:
        state.advance(r["net"])
    initial = check.inspect(folder/"x0.nvm",data["initial"],state)
    require(initial==report["checkpoints"]["x0"],"incorrect x0 graph")
    noise = background(root,name)
    first,arms = None,{}
    for arm in marker.ARMS:
        stats = data["branches"][arm]
        trace = load(dest/(arm+".json.gz"),stats["trace"])
        learn = [r for r in rows if r["arm"]==arm and r["phase"]=="lesson"]
        view = [r for r in rows if r["arm"]==arm and r["phase"]=="blind"]
        model = copy_state(state)
        positions = train(check,folder,work,learn,model,trace["trials"],stats)
        observed = trace["trials"][0]["outcomes"]
        require(first is None or observed==first,"different initial substitutions")
        first = observed
        graph = check.inspect(folder/(arm+".nvm"),stats["state"],model)
        require(graph==report["checkpoints"][arm] and graph["sha256"]==meta["checkpoints"][arm],
                "different end of physical training")
        graphs,tests = retention(check,dest,arm,model,trace["retention"],stats["tests"],view,noise)
        arms[arm] = dict(positions=positions,graphs={"0":graph,**graphs},tests=tests,trace=stats["trace"])
    require(data["first"]=={k:dict(sent=v["sent"],drive=v["net"]["drive"]) for k,v in first.items()},
            "wrong first substitution")
    return dict(seed=meta["seed"],binary=meta["binary"],journal=data["journal"],initial=initial,
                source=journal.fingerprint(dest/"results.json"),first=data["first"],arms=arms,
                totals=check.totals,background=dict(windows=sum(map(len,noise.values())),
                arrivals=sum(len(pulses) for interval in noise.values() for pulses in interval)))


def check(root):
    totals,guests = Counter(),{}
    for name in NAMES:
        with TemporaryDirectory() as temp:
            guests[name] = guest(root,name,Path(temp))
        totals.update(guests[name]["totals"])
    return dict(totals=totals,guests=guests)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path,help="private 09 archive")
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    result = check(args.root.resolve())
    with args.out.open("x") as stream:
        print(journal.compact(result),file=stream)
    print(result["totals"])
