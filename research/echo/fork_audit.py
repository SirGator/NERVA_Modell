"""E15. Independent reconstruction of the exposure tree and the two error-dependent repeats."""
import argparse
import json
from pathlib import Path
import random

from observatory import journal
from . import contrast_audit, field_audit, mixed_audit, mixed_score, span_audit as common
from .audit import require
from .lesson_audit import verify_actions as device
from .transfer_audit import archive

TRAIN = ("g  ","gl "," l ","l g","  g"," gl")
FRESH = [s for x,y in ("fj","jo","os","sf") for s in
         (x.ljust(3),x.center(3),x.rjust(3),(2*x).ljust(3),x+" "+x,(2*x).rjust(3),
          (x+y).ljust(3),x+" "+y,(x+y).rjust(3))]
GUEST = (65536,101)
PARENT = {"K":"base","A":"K","B":"K","a":"K","b":"K","AB":"A","BA":"B",
          "Ab":"A","Ba":"B","aB":"a","bA":"b","ab":"a","ba":"b",
          "aa":"a","bb":"b","U":"a","V":"b","F":"K"}
LAGS = {a:300 if a in ("K","A","B","AB","BA","aB","bA") else None for a in PARENT}
DELAY = ("AB","BA","U","V","aa","bb")


def probes(seed):
    items = ["a","d",*TRAIN,*FRESH]
    require(len(items)==len(set(items))==44,"missing E15 item")
    return random.Random(seed).sample(items,44)


def blocks():
    yield "Z","baseline","blind",44,"base",None
    for arm,parent in PARENT.items():
        if arm=="F":
            yield arm,"practice","free",2,parent,arm
        else:
            yield arm,"training","lesson",4 if arm=="K" else 1,parent,arm
        yield arm,"immediate","blind",44,arm,None


class Exposures:
    """Recover the repeat decision from earlier visible actions, never from test answers."""
    def __init__(self):
        self.first = {}

    def validate(self,arm,rows):
        require(arm in PARENT and arm!="F" and len(rows)==(4 if arm=="K" else 1),"wrong exercise count")
        if arm=="K":
            cues = TRAIN[:4]
        else:
            cues = [TRAIN[4] if arm in ("A","a","BA","Ba","bA","ba","aa","U") else TRAIN[5]]
        count = 0
        for r,cue in zip(rows,cues,strict=True):
            target = mixed_audit.expected(cue)
            show = LAGS[arm] is not None
            if arm in ("U","V"):
                previous = PARENT[arm]
                require(previous in self.first,"no earlier response")
                show = self.first[previous]!=target
            require(r["cue"]==cue and r["example"]==(target if show else None)
                    and r.get("feedback") is None and r["sent"] in (None,"a","d"),
                    "wrong exercise, example or action")
            count += show
        if arm in ("a","b"):
            require(arm not in self.first,"duplicate first attempt")
            self.first[arm] = rows[0]["sent"]
        return count


def schedule(meta,rows):
    seed = meta["seed"]
    require(all(meta.get(k) is True for k in ("fork","field","lesson","settled","spacing"))
            and not any(meta.get(k) for k in ("delay","stop","repeat","marker","grid","revision","span"))
            and meta["source"]=="environment" and meta.get("model") is None and meta.get("digest") is None
            and (meta["hidden"],meta["wiring"])==GUEST and meta["lags"]==LAGS
            and (seed,meta["layout"]) in ((7811,"normal"),(7813,"reverse"))
            and meta["rows"]==len(rows)==858,"wrong E15 configuration")
    return common.check_blocks(meta,rows,blocks(),probes(seed),Exposures().validate,LAGS,base_windows=32)


def ancestry(lab,name,meta):
    """Read the actual E14 images and fork only from its free parent."""
    folder = lab/"14"/name
    old,rows = archive(folder,journal.fingerprint(lab/"14/echo-span"))
    common.schedule(old,rows)
    require(all(old[k]==meta[k] for k in ("seed","layout","iso","templates","blank","hidden","wiring","binary"))
            and old["hashes"]["journal.jsonl"]==meta["reference_journal"]
            and meta["checkpoints"]["base"]==old["checkpoints"]["base"]==journal.fingerprint(folder/"base.nvm"),
            "incorrect E14 calibration")
    known = {"":old["blank"],**{k:v for v,k in old["templates"].items() if k}}
    for r in rows:
        cue = r["cue"]
        if cue in TRAIN:
            screen = cue+(r["example"] or "")
            require(known.setdefault(screen,r["demonstration"])==r["demonstration"],"changed E14 display")
    require(len(known)==15,"incomplete E14 display set")
    return known


def stable(folder,meta,rows,known):
    path = folder/"stable.jsonl"
    samples = list(map(json.loads,path.read_text().splitlines()))
    require(journal.fingerprint(path)==meta["hashes"]["stable.jsonl"] and len(samples)==36
            and {r["cue"] for r in samples}==set(FRESH),"changed stable samples")
    complete = contrast_audit.confirm(samples,rows,known)
    require(len(complete)==len(set(complete.values()))==51,"ambiguous or missing E15 frames")
    return complete


def initial(lab,name,meta,check):
    """Recover pending plasticity and residual current before the first teaching action."""
    folder = lab/"14"/name
    require(journal.fingerprint(folder/"journal.jsonl")==meta["reference_journal"],"changed E14 journal")
    state,carry = field_audit.Plasticity(),[]
    with (folder/"journal.jsonl").open() as stream:
        for i in range(32):
            r = json.loads(stream.readline())
            require((r["i"],r["arm"],r["phase"])==(i,"base","free"),"earlier external intervention")
            carry = check.packet(r,state,"free",state.end+1,carry,r["sent"])
    return state,carry


def audit(lab,name):
    return common.check_recording(lab,name,"15",schedule,ancestry,stable,LAGS,initial=initial)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=mixed_score.NAMES)
    args = parser.parse_args()
    print(journal.compact(audit(args.lab.resolve(),args.name)))
