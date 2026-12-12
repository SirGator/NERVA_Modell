"""E13 post hoc. Compare recorded d-minus-a margins without changing any choice.

Rule fixed before inspecting the measurements. Each of B, M, N and F uses
its own frozen test for each configuration and time. Set the external cut
halfway between mean margins of the six g/l singles and the six g/l pairs.
Never reverse polarity. Strictly above predicts d, below predicts a, ties
miss. No new-letter scores enter the fit. This is a supervised diagnostic
outside the model and the partner.
"""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path

from observatory import journal
from . import grid_audit as audit
from . import lesson_audit, marker_compare, mixed_score, stop_birth
from .audit import require
from .transfer_audit import FROZEN, WINDOW

ARMS = "MNF"
TIMES = ("0","60")
STAGES = ("B",)+tuple(f"{k}{t}" for k in ARMS for t in TIMES)
SINGLES = tuple(c for c in audit.FRESH if len(c.strip())==1)
PAIRS = tuple(c for c in audit.FRESH if c not in SINGLES)
LOCATIONS = ("left","middle","right")


def mean(values):
    return math.fsum(values)/len(values)


def label(cue):
    return "a" if len(cue.strip())==1 else "d"


def cut(training):
    require(set(training)==set(audit.TRAIN) and all(math.isfinite(x) for x in training.values()),
            "the cut needs exactly the twelve g/l margins")
    centers = {k:mean([x for cue,x in training.items() if label(cue)==k]) for k in "ad"}
    return dict(**centers,threshold=(centers["a"]+centers["d"])/2)


def predict(value,threshold):
    return "d" if value>threshold else "a" if value<threshold else None


def score(cues,replies):
    single = sum(replies[c]==label(c)=="a" for c in cues)
    pair = sum(replies[c]==label(c)=="d" for c in cues)
    return dict(n=len(cues),hits=single+pair,single=single,pair=pair,
                silent_or_tied=sum(replies[c] is None for c in cues))


def direct(margins):
    """Delete one letter without moving its partner. Count each pair against both constituents."""
    rows = []
    for pair in PAIRS:
        occupied = [i for i,x in enumerate(pair) if x!=" "]
        for kept,added in (occupied,occupied[::-1]):
            single = pair[:added]+" "+pair[added+1:]
            rows.append(dict(single=single,pair=pair,glyph=pair[kept],letters=pair.replace(" ",""),
                             kept=LOCATIONS[kept],added=LOCATIONS[added],
                             arrangement=("last_two" if pair[0]==" " else
                                          "first_two" if pair[2]==" " else "spaced"),
                             delta=margins[pair]-margins[single]))
    require(Counter(r["single"] for r in rows)==dict.fromkeys(SINGLES,2)
            and Counter(r["pair"] for r in rows)==dict.fromkeys(PAIRS,2),"unbalanced additions")
    return rows


def signs(values):
    return dict(n=len(values),wins=sum(x>0 for x in values),ties=sum(x==0 for x in values),
                losses=sum(x<0 for x in values))


def ceiling(additions,global_wins):
    """Upper bound for any increasing threshold, including any horizontal offset.

    Two correct endpoints imply a strictly positive difference. One mistake
    can cover at most two non-wins among the additions, or twelve among the
    full cross product. Thus w >= 24 - 2*errors and v >= 144 - 12*errors.
    """
    require(0<=additions<=24 and 0<=global_wins<=144,"invalid pair counts")
    return 12+min(additions//2,global_wins//12)


def analyze(margins,replies):
    require(set(margins)==set(audit.TRAIN)|set(audit.FRESH)
            and all(math.isfinite(v) for v in margins.values()),"missing or invalid margin")
    fit = cut({c:margins[c] for c in audit.TRAIN})
    decisions = dict(recorded=replies,zero={c:predict(v,0.) for c,v in margins.items()},
                     external={c:predict(v,fit["threshold"]) for c,v in margins.items()})
    training = {k:score(audit.TRAIN,v) for k,v in decisions.items()}
    testing = {k:score(audit.FRESH,v) for k,v in decisions.items()}
    additions = direct(margins)
    local = signs([r["delta"] for r in additions])
    full = signs([margins[p]-margins[s] for p in PAIRS for s in SINGLES])
    limit = ceiling(local["wins"],full["wins"])
    require(all(v["hits"]<=limit for v in testing.values()),"impossible monotone readout")
    # Keep both the physical result and the externally computed answers for every exact string.
    items = {c:dict(margin=x,**{k:v[c] for k,v in decisions.items()}) for c,x in margins.items()}
    return dict(fit=fit,training=training,fresh=testing,additions=additions,direct=local,
                all_pairs=full,upper_bound=limit,items=items)


def assess(rows,test,seed,offset):
    require([r["cue"] for r in rows]==audit.probes(seed),"different probe order")
    table = "ad" if seed==7811 else "da"
    replies,margins = {},{}
    for j,r in enumerate(rows):
        c,n = r["cue"],r["net"]
        require((n["start"],n["end"])==((offset+j)*WINDOW+1,(offset+j+1)*WINDOW)
                and all(n[k]==0 for k in FROZEN) and n["views"]==[[],n["active"],[]],
                "different clock, learning or intervention in a blind row")
        lesson_audit.verify_motor(dict(r,i=j,phase="blind",port=n["choice"]),table)
        replies[c] = r["sent"]
        if c in audit.TRAIN or c in audit.FRESH:
            v = dict(zip(table,n["drive"],strict=True))
            margins[c] = v["d"]-v["a"]
    require(replies==test["replies"],"changed answer in a blind trace")
    summary = analyze(margins,replies)
    require((summary["training"]["recorded"]["hits"],summary["fresh"]["recorded"]["hits"])==
            (test["practice"],test["fresh"]),"incorrect g/l or new-letter score")
    return summary


def measure(lab,name,pair):
    tag = stop_birth.label(*pair)
    folder = lab/"13/scale"/name/tag
    path = folder/"results.json"
    stats = json.loads(path.read_text())
    seed = int(name[:4])
    require((stats["seed"],stats["hidden"],stats["wiring"])==(seed,*pair)
            and stats["binary"]==journal.fingerprint(lab/"09/echo-stop")
            and stats["initial"]==journal.fingerprint(lab/"10/scale"/name/tag/"V-64.nvm"),
            "wrong configuration or baseline")
    before = marker_compare.load(folder/"B.json.gz",stats["trace"])
    stages = {"B":assess(before,stats["baseline"],seed,200)}
    for arm in ARMS:
        b = stats["branches"][arm]
        data = marker_compare.load(folder/(arm+".json.gz"),b["trace"])
        require(len(data["history"])==len(data["free"])==60 and set(b["tests"])==set(TIMES)
                and b["state"]==journal.fingerprint(folder/(arm+".nvm"))
                and b["late"]==journal.fingerprint(folder/(arm+"-60.nvm")),"wrong branch")
        for t,block,offset in (("0","blind",260),("60","delayed",320)):
            stages[arm+t] = assess(data[block],b["tests"][t],seed,offset)
    return dict(seed=seed,hidden=pair[0],wiring=pair[1],source=journal.fingerprint(path),
                first_probe=before[0]["cue"],stages=stages)


def totals(items):
    return {k:sum(item[k] for item in items) for k in items[0]}


def summarize(items):
    groups = {}
    for field in ("glyph","letters","kept","added","arrangement"):
        buckets = defaultdict(list)
        for item in items:
            for r in item["additions"]:
                buckets[r[field]].append(r["delta"])
        groups[field] = {k:signs(v) for k,v in sorted(buckets.items())}
    scores = {sample:{rule:totals([x[sample][rule] for x in items])
                      for rule in ("recorded","zero","external")} for sample in ("training","fresh")}
    cases = [x["fresh"]["external"]["hits"]-x["fresh"]["recorded"]["hits"] for x in items]
    def locations(field,cues):
        return {c:signs([r["delta"] for x in items for r in x["additions"] if r[field]==c])
                for c in cues}
    return dict(configurations=len(items),**scores,
                better_than_recorded=signs(cases),positive_training_gap=sum(
                    x["fit"]["d"]>x["fit"]["a"] for x in items),
                upper_bound=sum(x["upper_bound"] for x in items),
                direct=totals([x["direct"] for x in items]),all_pairs=totals([x["all_pairs"] for x in items]),
                by=groups,by_single=locations("single",SINGLES),by_pair=locations("pair",PAIRS))


def report(lab):
    cases = [measure(lab,name,pair) for name in mixed_score.NAMES for pair in stop_birth.PAIRS]
    def group(selected):
        return {stage:summarize([c["stages"][stage] for c in selected]) for stage in STAGES}
    return dict(post_hoc=True,margin="physical d minus a",above="d",below="a",ties="miss",
                cut="midpoint of the g/l single and pair means per configuration and snapshot",
                direct="pair minus one constituent in the same position, twice per pair",
                bound="12 + min(direct wins // 2, all-pairs wins // 12) per configuration and snapshot",
                stages=group(cases),
                by_width={str(n):group([c for c in cases if c["hidden"]==n])
                          for n in sorted({c["hidden"] for c in cases})},cases=cases)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    args = parser.parse_args()
    print(journal.compact(report(args.lab.resolve())))
