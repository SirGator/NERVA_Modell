"""E8. Matched blind tests, time to correction and fixed-sequence text controls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from .lesson import ARMS, CUES, TARGET, blind, process, units
from .transfer_audit import archive

PROBES = {"known":("x","xx"),"transfer":("o","oo"),"own":("a","d")}


def summarize(cues, answers):
    require(len(cues)==len(answers)==12 and sorted(cues)==sorted(CUES*2), "missing blind pair")
    require(all(v in ("a","d",None) for v in answers),"unexpected port")
    pairs = {cue:[v for c,v in zip(cues,answers,strict=True) if c==cue] for cue in CUES}
    hits = {c:values.count(TARGET[c]) for c,values in pairs.items()}
    return dict(pairs=pairs,hits=hits,
                scores={name:sum(hits[c] for c in group) for name,group in PROBES.items()},
                silent=answers.count(None))


def failed(state,cue):
    return state["hits"][cue]==0 and None not in state["pairs"][cue]


def changes(base, before, immediate, delayed):
    """Report denominators, including arms with no induced error."""
    values = {}
    for c in CUES:
        previous,wrong,now,later = [s["hits"][c] for s in [base,before,immediate,delayed]]
        eligible = previous==2 and failed(before,c)
        values[c] = dict(induced=eligible,corrected=now==2 if eligible else None,
                         sustained=now==later==2 if eligible else None,
                         lost=wrong==2 and now<2,late_gain=now<2 and later==2,
                         own_error=wrong==2 and failed(immediate,c),
                         own_revision=later==2 if wrong==2 and failed(immediate,c) else None)
    return dict(cues=values,retained={k:immediate["scores"][k]==delayed["scores"][k]==4
                                     for k in PROBES})


def curve(before, tests):
    states = [before,*tests]
    def path(ok):
        successes = [j for j,s in enumerate(states) if ok(s)]
        first = successes[0] if successes else None
        return dict(first=first,lost_after=[j for j,s in enumerate(states)
                    if first is not None and j>first and not ok(s)])
    return dict(known=path(lambda t:t["scores"]["known"]==4),
                per_cue={cue:path(lambda t:t["hits"][cue]==2) for cue in CUES})


class Replay:
    def __init__(self, binary, folder, work):
        self.binary, self.folder, self.work = binary,folder,work
        self.meta, self.rows = archive(folder,journal.fingerprint(binary))
        self.seed = self.meta["seed"]
        self.table = {"normal":"ad","reverse":"da"}[self.meta["layout"]]
        self.order = blind(self.seed)
        self.files = {}
        self.templates = {None:self.meta["blank"]}
        for key,letter in self.meta["templates"].items():
            require(letter not in self.templates or self.templates[letter]==key,"ambiguous effect")
            self.templates[letter] = key
        require(set(self.templates)=={None,"a","d"} and len(set(self.templates.values()))==3,
                "missing template")
        for r in self.rows:
            for field in ("before","after","stimulus","demonstration","answer"):
                key = r[field]
                if key not in self.files:
                    path = work/f"{len(self.files)}.ppm"
                    journal.restore_frame(folder,key,path)
                    self.files[key] = path
            require(r["answer"]==self.templates[r["sent"]] and r["before"]==self.templates[None],
                    "unmatched physical outcome")
        self.tests = {}
        self.training = {}
        self.schedule = list(units(self.meta.get("mislead",4)))
        i = 0
        for arm,stage,phase,n,parent,child in self.schedule:
            batch = self.rows[i:i+n]
            require(len(batch)==n and all((r["i"],r["j"],r["arm"],r["stage"],r["phase"])==
                    (i+j,j,arm,stage,phase) for j,r in enumerate(batch)), "unexpected unit")
            i += n
            if phase=="blind":
                require([r["cue"] for r in batch]==self.order,"probe order")
                require(all(r["feedback"] is None and r["example"] is None and
                            r["before"]==r["after"] and r["demonstration"]==r["stimulus"] and
                            not r["net"]["movement"] and not r["net"]["formed"] for r in batch),
                        "test is not blind or frozen")
                inputs = [(r["before"],r["stimulus"]) for r in batch]
                if not self.tests:
                    self.pictures = inputs
                require(inputs==self.pictures,"blind display mismatch")
                self.tests[arm,stage] = summarize(self.order,[r["sent"] for r in batch])
            elif stage in ("training","mislead"):
                self.training.setdefault(arm,[]).extend(batch)
            if child:
                require(journal.fingerprint(self.path(child))==self.meta["checkpoints"][child],
                        "checkpoint changed")
        require(i==len(self.rows),"trailing observations")

    def path(self,name):
        return self.folder/(name+".nvm")

    def step(self, decide, observe, keys):
        choice = decide(*(self.files[k] for k in keys))
        port = choice["choice"]
        sent = None if port is None else self.table[port]
        # Never replay a different action's image. The blank and the two
        # physical outcomes were measured during the original free phase.
        evidence = observe(self.files[self.templates[sent]])
        require(evidence["choice"]==port,"revised choice")
        return sent,evidence

    def probe(self, checkpoint):
        with process(self.binary,checkpoint,"blind") as (decide,observe,_):
            replies = [self.step(decide,observe,[b,b,c,c])[0] for b,c in self.pictures]
        return summarize(self.order,replies)

    def branch(self,arm,omit=False):
        rows = self.training[arm]
        source = self.path("base" if arm=="wrong" else "wrong")
        before = self.tests["base" if arm=="wrong" else "wrong","before"]
        states,choices,changed,drives = [],[],[],[]
        for j,r in enumerate(rows):
            target = self.work/f"{arm}-{int(omit)}-{j}.nvm"
            with process(self.binary,source,r["phase"],target) as (decide,observe,_):
                fields = [r["before"],r["before" if omit else "after"],r["stimulus"],r["demonstration"]]
                letter,record = self.step(decide,observe,fields)
                if not omit:
                    require(letter==r["sent"] and record==r["net"],"split replay mismatch")
            choices.append(letter)
            if letter!=r["sent"]:
                changed.append(r["i"])
            if record["drive"]!=r["net"]["drive"]:
                drives.append(r["i"])
            source = target
            if not omit:
                states.append(self.probe(source))
        if not omit:
            require(journal.fingerprint(source)==self.meta["checkpoints"][arm],"split checkpoint mismatch")
            require(states[-1]==self.tests[arm,"before" if arm=="wrong" else "immediate"],
                    "split test mismatch")
            return dict(states=states,curve=curve(before,states))
        return dict(choices=choices,changed=changed,drives=drives,immediate=self.probe(source))

    def arm(self,arm):
        immediate,delayed = (self.tests[arm,s] for s in ("immediate","delayed"))
        rows = self.training[arm]
        result = dict(immediate=immediate,delayed=delayed,
                      feedback=sum(r["feedback"] is not None for r in rows),
                      examples=sum(r["example"] is not None for r in rows),
                      **changes(self.tests["base","before"],self.tests["wrong","before"],immediate,delayed),
                      **self.branch(arm))
        if result["feedback"]:
            result["no_text"] = self.branch(arm,omit=True)
        return arm,result

    def score(self,jobs):
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            groups = dict(pool.map(self.arm,ARMS))
        return dict(seed=self.seed,layout=self.meta["layout"],mislead=self.meta.get("mislead",4),
                    journal=self.meta["hashes"]["journal.jsonl"],binary=self.meta["binary"],
                    baseline=self.tests["base","before"],before=self.tests["wrong","before"],
                    exposure=self.branch("wrong"),calibration=self.meta["checkpoints"]["base"],
                    groups=groups)


def experiment(folder,binary,jobs=2):
    require(1<=jobs<=4,"invalid worker count")
    with TemporaryDirectory() as work:
        return Replay(binary,folder,Path(work)).score(jobs)


def matched(a,b):
    require(a["mislead"]==4 and b["mislead"]==12 and
            all(a[k]==b[k] for k in ("seed","layout","binary","baseline","calibration")) and
            a["exposure"]["states"]==b["exposure"]["states"][:4],"unmatched doses")
    return True


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--binary",required=True,type=Path)
    parser.add_argument("--out",type=Path)
    parser.add_argument("--jobs",default=2,type=int)
    args = parser.parse_args()
    os.umask(0o077)
    result = experiment(args.folder,args.binary,args.jobs)
    if args.out:
        with args.out.open("x") as stream:
            print(journal.compact(result),file=stream)
    else:
        print(journal.compact(result))
