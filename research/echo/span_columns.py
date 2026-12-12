"""E14. Direct contrasts between frozen single and pair displays, with no fitted readout.

Use both possible deletions per pair. A comparison is between two separate
blind answers in the same recorded test, not a live edit of the first image.
Fixed-column bounds concern a memoryless rule at one checkpoint. A residual
from a previous free window can reach the first probe only. Also report the
counts after dropping all comparisons involving that probe, in every arm.
"""
import argparse
from collections import Counter, defaultdict
from itertools import combinations, product
import json
from pathlib import Path

from observatory import journal
from . import lesson_audit, marker_compare, mixed_score, span_audit as audit, span_score
from .audit import require
from .transfer_audit import FROZEN, WINDOW

ARMS = "DLHNF"
STAGES = ("B",)+tuple(f"{arm}{t}" for arm in ARMS for t in (0,60))
KINDS = ("equal","mixed")
SLOTS = ("left","middle","right")
SUBSETS = tuple(s for n in (1,2) for s in combinations(range(3),n))
SINGLES = tuple(c for c in audit.FRESH if c.count(" ")==2)
PAIRS = {k:tuple(c for c in audit.FRESH if c.count(" ")==1 and
                 (len(set(c)-{" "})==1)==(k=="equal")) for k in KINDS}


def additions(kind):
    """For each ordering of the two occupied positions, keep one and add the other."""
    rows = []
    for pair in PAIRS[kind]:
        cells = [i for i,x in enumerate(pair) if x!=" "]
        for origin,(keep,add) in zip(("first","second"),(cells,cells[::-1]),strict=True):
            single = pair[:add]+" "+pair[add+1:]
            rows.append(dict(single=single,pair=pair,origin=origin,kept=SLOTS[keep],added=SLOTS[add]))
    require(len(rows)==24 and Counter(r["single"] for r in rows)==dict.fromkeys(SINGLES,2)
            and Counter(r["pair"] for r in rows)==dict.fromkeys(PAIRS[kind],2),
            "unbalanced direct comparisons")
    return rows


EDGES = {k:additions(k) for k in KINDS}


def project(cue,columns):
    return "".join(cue[i] for i in columns)


def fixed_bound(edges,columns):
    """Exact characters, including blanks. No assumption of an occupancy-only rule.

    A loop cannot give a changed margin or a different key. With two fixed
    columns every non-loop is either blank -> one or one -> two. Each exact
    one-glyph view occurs once as the destination of the former and once as
    the source of the latter. At most one of those two edges can have a -> d.
    """
    distinct,loops = [],[]
    for edge in edges:
        x,y = (project(edge[k],columns) for k in ("single","pair"))
        if x==y:
            loops.append(edge["pair"])
        else:
            distinct.append((x,y))
    require(columns in SUBSETS and len(loops)==24-8*len(columns),"invalid visible columns")
    bound = len(distinct)
    if len(columns)==2:
        first,last = Counter(),Counter()
        for x,y in distinct:
            require(x.count(" ")==y.count(" ")+1,"unmatched projection")
            if x=="  ":
                first[y] += 1
            else:
                last[x] += 1
        require(first==last and len(first)==8 and all(n==1 for n in first.values()),
                "missing or repeated exact-letter collision")
        bound -= sum(first.values())
    # Both origins can be correct only when neither deletion is a loop.
    full = len({r["pair"] for r in edges}-set(loops))
    return dict(increase=len(distinct),correct_switch=bound,both_origins=full)


def compatible(replies,keep,columns,*,occupancy=False):
    """Compare exact-character and occupied/empty hypotheses on the same replies."""
    choices = {}
    for c in keep:
        key = project(c,columns)
        if occupancy:
            key = tuple(x!=" " for x in key)
        if choices.setdefault(key,replies[c])!=replies[c]:
            return False
    return True


def rule_scores(replies):
    s = sum(replies[c]=="a" for c in SINGLES)
    e,m = (sum(replies[c]=="d" for c in PAIRS[k]) for k in KINDS)
    return dict(s=s,e=e,m=m,points=2*s+e+m,success=s+e>12 and s+m>12)


def direct_counts(rows):
    by_pair = Counter(r["pair"] for r in rows if r["transition"]=="ad")
    result = dict(n=len(rows),increase=sum(r["delta"]>0 for r in rows),
                  equal=sum(r["delta"]==0 for r in rows),decrease=sum(r["delta"]<0 for r in rows),
                  correct_switch=sum(r["transition"]=="ad" for r in rows),
                  reversed=sum(r["transition"]=="da" for r in rows),
                  both_wrong=sum(r["transition"][0]!="a" and r["transition"][1]!="d" for r in rows),
                  silent=sum("-" in r["transition"] for r in rows),
                  a_a=sum(r["transition"]=="aa" for r in rows),
                  d_d=sum(r["transition"]=="dd" for r in rows),
                  both_origins=sum(n==2 for n in by_pair.values()),
                  complete_pairs=sum(n==2 for n in Counter(r["pair"] for r in rows).values()))
    require(sum(result[k] for k in ("increase","equal","decrease"))==len(rows)
            and sum(result[k] for k in ("correct_switch","reversed","a_a","d_d","silent"))==len(rows),
            "incomplete comparisons")
    return result


def limits():
    """Compute bounds on the task set alone. No recordings enter these calculations."""
    all_bounds = {}
    for cols in SUBSETS:
        groups = defaultdict(Counter)
        for c in audit.FRESH:
            single = c in SINGLES
            groups[project(c,cols)]["a" if single else "d"] += 2 if single else 1
        optimum = sum(max(g.values()) for g in groups.values())
        bounds = [fixed_bound(EDGES[k],cols) for k in KINDS]
        require(optimum==32 and bounds[0]==bounds[1],"different one- or two-column ceiling")
        # A nonblank in one visible column suffices to attain the switch bound.
        # With two, a -> d on seeing the second visible letter also attains it.
        for use_both in (False,True):
            def rule(s):
                return " " not in s if use_both else s[0]!=" "
            for k in KINDS:
                wins = Counter(r["pair"] for r in EDGES[k]
                               if not rule(project(r["single"],cols)) and rule(project(r["pair"],cols)))
                require(sum(wins.values())==bounds[0]["correct_switch"],"unattained switch bound")
                if not use_both:
                    continue
                require(sum(n==2 for n in wins.values())==bounds[0]["both_origins"],
                        "unattained dual-origin bound")
        all_bounds["+".join(SLOTS[i] for i in cols)] = dict(points=optimum,**bounds[0])
    # Exhaust every deterministic mapping of one visible character to a, d or silence.
    alphabet = sorted({c for task in audit.FRESH for c in task})
    require(len(alphabet)==5,"wrong character set")
    checked = 0
    for i,answers in product(range(3),product(("a","d",None),repeat=5)):
        table = dict(zip(alphabet,answers,strict=True))
        replies = {c:table[c[i]] for c in audit.FRESH}
        require(rule_scores(replies)["points"]<=32,"one-column score overrun")
        for edges in EDGES.values():
            wins = Counter(r["pair"] for r in edges if replies[r["single"]]=="a" and replies[r["pair"]]=="d")
            require(sum(wins.values())<=8 and all(n==1 for n in wins.values()),"one-column overrun")
        checked += 1
    return dict(fixed=all_bounds,one_column_tables=checked)


def evaluate(items,first):
    """Use the archived physical order for both margin and reply. No estimated threshold."""
    require(set(items)==set(audit.FRESH),"incomplete E14 display set")
    replies = {c:v["sent"] for c,v in items.items()}
    performance = rule_scores(replies)
    tests = {}
    for kind in KINDS:
        rows = []
        for edge in EDGES[kind]:
            u,v = edge["single"],edge["pair"]
            transition = (replies[u] or "-")+(replies[v] or "-")
            delta = items[v]["margin"]-items[u]["margin"]
            require((transition!="ad" or delta>0) and (transition!="da" or delta<0),
                    "reply transition disagrees with motor order")
            rows.append(dict(**edge,transition=transition,delta=delta))
        summary = direct_counts(rows)
        pair_hits = performance["e" if kind=="equal" else "m"]
        require(summary["correct_switch"]-summary["both_wrong"]==2*(performance["s"]+pair_hits)-24,
                "paired score identity")
        clean = [r for r in rows if first not in (r["single"],r["pair"])]
        tests[kind] = dict(totals=summary,without_first=direct_counts(clean),rows=rows)
    def matches(skip,occupancy=False):
        keep = [c for c in audit.FRESH if c!=skip]
        return ["+".join(SLOTS[i] for i in cols) for cols in SUBSETS
                if compatible(replies,keep,cols,occupancy=occupancy)]
    return dict(**performance,items=items,compatible=matches(None),compatible_without_first=matches(first),
                occupancy=matches(None,True),occupancy_without_first=matches(first,True),
                **tests)


def assess(rows,test,seed,offset,width):
    require([r["cue"] for r in rows]==audit.probes(seed),"different E14 test order")
    table = "ad" if seed==7811 else "da"
    replies,items = {},{}
    for j,r in enumerate(rows):
        c,n = r["cue"],r["net"]
        require((n["start"],n["end"])==((offset+j)*WINDOW+1,(offset+j+1)*WINDOW)
                and n["neurons"]==width+1156 and all(n[k]==0 for k in FROZEN)
                and n["views"]==[[],n["active"],[]],"wrong time, population or blind input")
        lesson_audit.verify_motor(dict(r,i=j,phase="blind",port=n["choice"]),table)
        replies[c] = r["sent"]
        if c in audit.FRESH:
            physical = dict(zip(table,n["drive"],strict=True))
            items[c] = dict(**physical,margin=physical["d"]-physical["a"],sent=r["sent"])
    result = evaluate(items,rows[0]["cue"])
    require(replies==test["replies"] and sum(result[k] for k in ("s","e","m"))==test["fresh"],
            "different recorded score or keys")
    return result


def measure(lab,name,pair,binary):
    folder = lab/"14/scale"/name/span_score.label(*pair)
    path = folder/"results.json"
    stats = json.loads(path.read_text())
    seed = int(name[:4])
    require((stats["seed"],stats["hidden"],stats["wiring"])==(seed,*pair)
            and name==f'{seed}-{stats["layout"]}' and stats["binary"]==binary,
            "wrong population or build")
    base = marker_compare.load(folder/"B.json.gz",stats["trace"])
    stages = {"B":assess(base,stats["baseline"],seed,32,pair[0])}
    traces = {"B":stats["trace"]}
    for arm in ARMS:
        b = stats["branches"][arm]
        data = marker_compare.load(folder/(arm+".json.gz"),b["trace"])
        require(len(data["history"])==24 and len(data["free"])==60 and set(b["tests"])=={"0","60"},
                "wrong duration or observation time")
        for t,block,offset in (("0","blind",56),("60","delayed",116)):
            stages[arm+t] = assess(data[block],b["tests"][t],seed,offset,pair[0])
        traces[arm] = b["trace"]
        del data
    return dict(seed=seed,hidden=pair[0],wiring=pair[1],source=journal.fingerprint(path),
                first_probe=base[0]["cue"],traces=traces,stages=stages)


def counts(items):
    return {k:sum(item[k] for item in items) for k in items[0]}


def summarize(items):
    summary = counts([{k:x[k] for k in ("s","e","m","points","success")} for x in items])
    summary.update(n=len(items),above_32=sum(x["points"]>32 for x in items))
    for variant in ("compatible","compatible_without_first","occupancy","occupancy_without_first"):
        summary[variant] = dict(one=sum(any("+" not in c for c in x[variant]) for x in items),
                                two=sum(bool(x[variant]) for x in items))
    for kind in KINDS:
        tables = [x[kind] for x in items]
        result = {}
        for variant in ("totals","without_first"):
            values = [x[variant] for x in tables]
            result[variant] = dict(**counts(values),
                above_8_switches=sum(v["correct_switch"]>8 for v in values),
                above_8_increases=sum(v["increase"]>8 for v in values),
                above_16_increases=sum(v["increase"]>16 for v in values),
                any_dual=sum(v["both_origins"]>0 for v in values),
                above_4_dual=sum(v["both_origins"]>4 for v in values))
        for field in ("origin","kept","added"):
            buckets = defaultdict(list)
            for x in tables:
                for r in x["rows"]:
                    buckets[r[field]].append(r)
            result[field] = {k:{name:n for name,n in direct_counts(v).items()
                                if name not in ("both_origins","complete_pairs")}
                             for k,v in sorted(buckets.items())}
        summary[kind] = result
    return summary


def report(lab):
    bounds = limits()
    binary = journal.fingerprint(lab/"14/echo-span")
    cases = [measure(lab,name,pair,binary) for name in mixed_score.NAMES for pair in span_score.PAIRS]
    require(len(cases)==24,"incomplete E14 set")
    def group(selected):
        return {stage:summarize([c["stages"][stage] for c in selected]) for stage in STAGES}
    return dict(post_hoc=True,binary=binary,margin="physical d minus a",
                delta="pair margin minus single margin",
                transition="recorded single then pair, - means silence",
                origin="letter retained from the pair in reading order",
                correct_switch="a on the single and d on the pair",
                both_origins="both single constituents a and the corresponding pair d",
                without_first="exclude comparisons involving the first blind image",
                compatible="all 36 recorded replies match a fixed function of the selected exact characters",
                occupancy="same criterion, with each selected character reduced to occupied or empty",
                bounds=bounds,stages=group(cases),
                by_width={str(n):group([c for c in cases if c["hidden"]==n])
                          for n in sorted({c["hidden"] for c in cases})},
                by_seed={str(seed):group([c for c in cases if c["seed"]==seed]) for seed in (7811,7813)},
                cases=cases)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    args = parser.parse_args()
    print(journal.compact(report(args.lab.resolve())))
