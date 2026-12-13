"""H225. Readout of local, transient traces on real H223 afferents, before the motor layer."""
import argparse
from copy import deepcopy
import os
from pathlib import Path

from observatory import journal
from . import retained_codes as old, follow_study
from .audit import require
from .hundred_controls import memory_limit
from .local_pattern import patterns

MODES = ("full", "omit", "restore", "both", "none", "one", "immediate")


class Traces:
    """One local bit change plus a saturating confirmation count per marked code."""
    def __init__(self):
        self.last = None
        self.quiet = False
        self.marks = {}

    def transition(self, field, optical, copy):
        """Read mature marks before updating. An input may change below optical threshold."""
        marks = self.marks
        change = self.last ^ field if self.last is not None else set()
        eligible = self.quiet and not copy
        unexpected = eligible and optical
        stable = eligible and not optical
        ready = {j for j in marks if j not in change} if unexpected else set()
        thresholds = [frozenset(j for j in ready if marks[j]>=n) for n in range(3)]
        for j in change:
            if j in marks:
                del marks[j]
            elif copy:
                marks[j] = 0
        for j,n in marks.items():
            if j not in change and n<2:
                marks[j] = n+1 if stable else 0
        self.last = field
        return thresholds,dict(marked=len(marks),mature=sum(n==2 for n in marks.values()),
                               changed=len(change),stable=stable,unexpected=unexpected)


def projections(field, thresholds):
    immediate,one,both = thresholds
    return dict(full=field,omit=field-both,restore=field|both,both=field^both,
                one=field^one,immediate=field^immediate)


def readout(memory, codes, expected, target):
    actual = old.discharge(memory,codes)
    return dict(active=len(codes),extra=len(codes-expected),missing=len(expected-codes),
                quiet=actual["quiet"]["fired"][0],keys=actual["keys"],
                correct=actual["keys"]==[target],target=old.contribution(actual,old.PORTS.index(target)))


def totals(items):
    def group(mode):
        values = [i["responses"][mode] for i in items]
        return dict(correct=sum(x["correct"] for x in values),quiet=sum(x["quiet"] for x in values),
                    empty=sum(not x["keys"] for x in values),
                    multiple=sum(len(x["keys"])>1 for x in values),
                    identical=sum(not x["missing"] and not x["extra"] for x in values),
                    agree=sum(x["keys"]==i["reference"]["keys"] and x["quiet"]==i["reference"]["quiet"]
                              for x,i in zip(values,items,strict=True)))
    return {mode:group(mode) for mode in MODES}


def measure(parent):
    root,prior = parent/"H223",parent/"H220"
    _,audit,rows = old.archive(root,"tests")
    study = follow_study.verify(root)
    require(audit["windows"]==len(rows)==272 and audit["matched_h220"]==144
            and study["audit"]==journal.fingerprint(prior/"tests/audit.json"),"H223 origin")
    memory = old.confirmed(*old.quiet_release.memory(prior))
    cache = {}

    def inputs(row):
        key = row["sensor"]
        if key not in cache:
            gray = old.raster(root/"tests",row)
            cache[key] = gray,frozenset(old.anticipate.features(gray,"pooled"))
        return cache[key]

    trials = []
    for arm,part,trial,first,second in follow_study.schedule():
        trace,absent = Traces(),Traces()
        history = []
        prev = None
        seq = rows[trial*17:trial*17+10]
        for j,row in enumerate(seq):
            require((row["trial"],row["arm"],row["slot"],row["task"],row["executed"])==
                    (trial,arm,j,first if j<9 else second,seq[j-1]["sent"] if j else []),"order or copy")
            gray,field = inputs(row)
            active = row["net"]["local"]["active"]
            if j:
                require(patterns(prev,gray)==active,"optical event")
            prev = gray
            real = old.discharge(memory,field)
            q = real["quiet"]["fired"][0]
            p = row["net"]["prediction"]
            require(row["net"]["quiet"]["connected"]==q and
                    all(real[k]==p[k] for k in ("active","familiar","excite","fired")),"H220 readout")
            ready,step = trace.transition(field,bool(active),bool(row["executed"]))
            blind,_ = absent.transition(field,bool(active),False)
            views = projections(field,ready)
            views["none"] = field^blind[2]
            history.append(step)
            if j<9:
                require(all(x==field for x in views.values()),"earlier projection changed")
                trace.quiet = absent.quiet = q
            if j==8:
                # The matched no-change control receives the identical input again.
                stable = deepcopy(trace)
                require(not row["sent"] and row["image"]==row["after"] and
                        not any(stable.transition(field,False,False)[0]),"spontaneous release")
        other = rows[17*(part+8)+9]
        require(other["arm"]=="reset" and other["task"]==second,"reference task")
        expected = inputs(other)[1]
        target = old.COMMANDS[second%2][0]
        vals = {mode:readout(memory,codes,expected,target) for mode,codes in views.items()}
        reference = readout(memory,expected,expected,target)
        trials.append(dict(arm=arm,task=second,trial=trial,target=target,history=history,
                           omit=len(ready[2]&field),restore=len(ready[2]-field),
                           responses=vals,reference=reference))
        print(arm,second,trials[-1]["omit"],trials[-1]["restore"],
              [(v["keys"],v["quiet"],v["extra"],v["missing"]) for v in list(vals.values())[:4]],flush=True)
    return dict(protocol="H225",source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H225.md")),
                h223=journal.fingerprint(root/"tests/audit.json"),course=study["parent"]["sha256"],
                readout=journal.fingerprint(Path(old.__file__)),trials=trials,
                totals={a:totals([t for t in trials if t["arm"]==a]) for a in follow_study.TEST})


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    parent,output=args.archive.resolve(),args.output.resolve()
    require(not args.output.is_symlink() and not output.exists()
            and output.parent==parent/"setup-H225","private output")
    memory_limit(100_000_000)
    result=measure(parent)
    output.parent.mkdir(exist_ok=True)
    with output.open("x") as f:
        f.write(journal.compact(result))
    print(result["totals"],journal.fingerprint(output))
