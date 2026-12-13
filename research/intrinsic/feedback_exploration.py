"""H199. Evaluate the four complete trajectories without sending information to any model."""
import argparse
from collections import Counter
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import boundary_feedback as probe, feedback_prepare, damped_feedback, terminal_audit as k
from .sequence_origin import archive


def keys(rows,examples):
    """Count own actions at execution and sensory matches at the next observation."""
    sent,seen = Counter(),Counter()
    repeated = copies = 0
    prev = []
    for r in rows:
        role = r["role"]
        if role=="observe":
            require(not prev and not r["sent"],"unexpected delivery during demonstration")
            continue
        require(r["executed"]==prev,"unpaired copy")
        if prev:
            key, = prev
            if key in examples and examples[key]==r["net"]["local"]["active"]:
                seen[key] += 1
            if role=="own":
                copies += 1
                repeated += int(r["sent"]==prev)
        if role=="own":
            sent.update(r["sent"])
        else:
            require(role=="feedback" and not r["sent"],"invalid observation")
        prev = r["sent"]
    require(not prev and all(seen[b]<=sent[b] for b in examples),"missing outcome")
    return dict(sent=sorted(set(sent)&examples.keys()),matched=sorted(seen),copies=copies,
                repeated=repeated,occurrences=dict(sent),matching=dict(seen))


def check_frozen(rows,damped):
    """Verify local self-inhibition and count which local spikes it can remove."""
    cut = Counter()
    for r in rows:
        net = r["net"]
        local = net["local"]
        copied = [r["executed"]==[p] for p in k.PORTS]
        require(net["bins"][0]["copy"]==copied and
                [i for i,v in enumerate(local["drive"]) if v>=8]==local["fired"],"unexpected local spike")
        for i,(v,c) in enumerate(zip(local["drive"],copied,strict=True)):
            if c and 8<=v+128*int(damped)<=135:
                cut[k.PORTS[i]] += 1
    return dict(cut)


def measure(directory):
    examples,ref = probe.probes(directory/"H136")
    result = {}
    controls = feedback_prepare.verify(directory/"H197")
    for name in ("H197","H199"):
        root = directory/name
        if name=="H199":
            study = damped_feedback.verify(root)
            require(all(study[p]==controls[p] for p in ("parent","iso","setup","dims")),"unmatched start")
        _,train,rows = archive(root,"train")
        _,test,tests = archive(root,"tests")
        require(len(rows)==272 and len(tests)==408,"window count")
        arms = {}
        for arm in ("view","reset"):
            branch = [r for r in rows if r["arm"]==arm]
            data = keys(branch,examples)
            require(data["occurrences"]==train["arms"][arm]["own"]["keys"],"sent key counts")
            data["train_cut"] = check_frozen(branch,name=="H199")
            data["tests"] = {}
            for n in ("4","8"):
                group = [r for r in tests if r["arm"]==arm+n]
                scored = test["arms"][arm+n]
                own = [r for r in group if r["role"]=="own"]
                data["tests"][n] = dict(copies=sum(bool(r["executed"]) for r in own),
                    repeated=sum(bool(r["executed"]) and r["executed"]==r["sent"] for r in own),
                    affected=check_frozen(group,name=="H199"),
                    primary=scored["primary"],transfer=scored["transfer"],first=scored["first"])
            arms[arm] = data
            print(name,arm,"".join(data["sent"]),"".join(data["matched"]),data["copies"],
                  data["repeated"],data["tests"]["8"],flush=True)
        result[name] = dict(train=train["manifest_sha256"],tests=test["manifest_sha256"],arms=arms)
    return dict(protocol="H199",source=journal.fingerprint(Path(__file__)),H136=ref,experiments=result)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    root,output = args.archive.resolve(),args.output.resolve()
    require(not output.exists() and not args.output.is_symlink() and
            (not output.is_relative_to(root) or output.parent==root/"setup-H199"),"preserve archives")
    data = journal.compact(measure(root))
    with output.open("x") as stream:
        stream.write(data)
    print(journal.fingerprint(output))
