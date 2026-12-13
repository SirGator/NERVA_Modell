"""H224. Partition the first sensor input after each instruction change.

python -B -m intrinsic.retained_codes "$INTR" "$INTR/setup-H224/results.json"
Offline readout only. The target is used to score responses after discharge.
"""
import argparse
import os
from pathlib import Path

from observatory import journal
from . import anticipate, quiet_release
from .audit import require
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .sequence_origin import archive, raster
from .terminal_audit import COMMANDS, PORTS, read


def confirmed(layer, quiet):
    def twice(counts):
        return frozenset(k for k,n in counts.items() if n==2)
    seen = twice(layer.seen)
    rows = [twice(c) for c in (*layer.coactive,*quiet)]
    require(len(rows)==len(PORTS)+2 and all(r<=seen for r in rows), "invalid H220 counters")
    return seen, rows


def discharge(memory, field):
    """Count each location-independent code once. Keep both quiet channels separate."""
    seen,rows = memory
    known = seen & field
    excite = [len(row & known) for row in rows]
    inhibit = [len(known)-n for n in excite]
    fired = [i for i,n in enumerate(excite[:-2]) if n and inhibit[i]<=8]
    quiet = [v>0 and v==len(known) for v in excite[-2:]]
    return dict(active=len(field), familiar=len(known), excite=excite[:-2], inhibit=inhibit[:-2],
                fired=fired, keys=[PORTS[i] for i in fired],
                quiet=dict(excite=excite[-2:],inhibit=inhibit[-2:],fired=quiet))


def contribution(response, index):
    return dict(active=response["active"],familiar=response["familiar"],
                excite=response["excite"][index], inhibit=response["inhibit"][index],
                quiet_excite=response["quiet"]["excite"][0],quiet_inhibit=response["quiet"]["inhibit"][0])


def partition(memory, prior, keep, reset, index):
    """Cross three disjoint spatial sets with presence in the last network input."""
    def measure(codes):
        return contribution(discharge(memory,codes),index)
    groups = {}
    for key,codes in (("common",keep&reset),("keep_only",keep-reset),("reset_only",reset-keep)):
        total,old,new = measure(codes),measure(codes&prior),measure(codes-prior)
        require(all(total[f]==old[f]+new[f] for f in total),"temporal partition")
        groups[key] = dict(total=total,old=old,new=new)
    for name,codes in (("keep",keep),("reset",reset)):
        union = groups["common"]
        unique = groups[name+"_only"]
        for sub,subset in (("total",codes),("old",codes&prior),("new",codes-prior)):
            require(all(v==union[sub][f]+unique[sub][f] for f,v in measure(subset).items()),
                    "paired partition")
    return groups


def entry(memory, prior, codes, row):
    actual = discharge(memory,codes)
    novel = discharge(memory,codes-prior)
    p,q = row["net"]["prediction"],row["net"]["quiet"]
    require(all(actual[k]==p[k] for k in ("active","familiar","excite","fired"))
            and all(actual["quiet"][k]==q[k] for k in ("excite","fired"))
            and q["connected"]==actual["quiet"]["fired"][0], "stored response disagrees")
    target = COMMANDS[row["task"]%2][0]
    for response in (actual,novel):
        response.update(target=contribution(response,PORTS.index(target)),correct=response["keys"]==[target])
    return dict(task=row["task"],target=target,i=row["i"],previous=row["i"]-1,
                observed=row["sent"],active_before=len(prior),lost=len(prior-codes),
                retained=len(prior&codes),full=actual,novel=novel)


def totals(rows):
    out = {}
    for key in ("full","novel"):
        items = [r[key] for r in rows]
        out[key] = dict(n=len(items),correct=sum(r["correct"] for r in items),
                        none=sum(not r["keys"] for r in items),multiple=sum(len(r["keys"])>1 for r in items),
                        quiet=sum(r["quiet"]["fired"][0] for r in items),
                        shifted=sum(r["quiet"]["fired"][1] for r in items),
                        no_familiar=sum(not r["familiar"] for r in items))
    return out


def measure(parent):
    old,new = parent/"H220",parent/"H223"
    _,baseline,train = archive(old,"tests")
    runs,audit,rows = archive(new,"tests")
    digest = journal.fingerprint(old/"tests/audit.json")
    study = read(new/"study.json")
    require(len(train)==baseline["windows"]==216 and len(rows)==audit["windows"]==272 and
            audit["matched_h220"]==144 and study["audit"]==digest and
            study["parent"]["sha256"]==journal.fingerprint(old/"course.nvm")==journal.fingerprint(new/"course.nvm")
            and all(r["before"]==study["parent"]["sha256"] for r in runs), "different origins")
    memory = confirmed(*quiet_release.memory(old))

    def codes(folder,row):
        return frozenset(anticipate.features(raster(folder/"tests",row),"pooled"))

    known = [r for r in train if r["arm"]=="local" and r["slot"]==1]
    require(len(known)==8 and len({r["task"] for r in known})==8, "eight H220 test starts")
    controls = []
    for r in known:
        prev = train[r["i"]-1]
        require(prev["role"]=="preview" and prev["trial"]==r["trial"] and not r["executed"], "preview order")
        controls.append(entry(memory,codes(old,prev),codes(old,r),r))
    pairs = []
    for j in range(8):
        arms = [rows[a:a+10] for a in (17*j,17*(j+8))]
        for a,b in zip(arms[0][:9],arms[1][:9],strict=True):
            require(all(a[k]==b[k] for k in ("slot","sensor","image","sent","executed","after","task"))
                    and exact(a["net"],b["net"]), "different preceding history")
        prev = arms[0][8]
        keep,reset = arms[0][9],arms[1][9]
        task = 18+j
        require(keep["arm"]=="keep" and reset["arm"]=="reset" and keep["task"]==reset["task"]==task
                and keep["slot"]==reset["slot"]==9 and keep["executed"]==reset["executed"]==prev["sent"]
                and prev["after"]==prev["image"], "unexpected task switch or last motor effect")
        prior,k,r = codes(new,prev),codes(new,keep),codes(new,reset)
        x,y = entry(memory,prior,k,keep),entry(memory,prior,r,reset)
        groups = partition(memory,prior,k,r,PORTS.index(x["target"]))
        delta = audit["pairs"][j]
        require(delta["task"]==task and not delta["delta"]["sensor"]["task"], "different assignment text")
        pairs.append(dict(task=task,target=x["target"],keep=x,reset=y,groups=groups,
                          sensor=delta["delta"]["sensor"]))
    summary = {k:totals([p[k] for p in pairs]) for k in ("keep","reset")}
    summary["controls"]=totals(controls)
    return dict(protocol="H224",source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H224.md")),h220=digest,
                h223=journal.fingerprint(new/"tests/audit.json"),course=study["parent"]["sha256"],
                ports=list(PORTS),controls=controls,pairs=pairs,totals=summary)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    parent,output=args.archive.resolve(),args.output.resolve()
    require(not args.output.is_symlink() and not output.exists()
            and output.parent==parent/"setup-H224","private output")
    memory_limit(100_000_000)
    result=measure(parent)
    output.parent.mkdir(exist_ok=True)
    with output.open("x") as f:
        f.write(journal.compact(result))
    print(result["totals"],journal.fingerprint(output))
