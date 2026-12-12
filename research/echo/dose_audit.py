"""E8e. Verify the continued E8d branches, their recordings and isolated frozen probes."""
import argparse
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import lesson_audit as lesson
from . import order_audit as order
from . import spacing_audit as spacing
from .audit import require
from .lesson import process
from .transfer_audit import WINDOW, archive, camera, restore

BASES = ("x300","y300","x450","y450")
LAGS = {f"{arm}-{dose}":int(arm[1:]) for arm in BASES for dose in (24,36)}
DOSE = 12


def schedule(meta, parent, rows):
    """Derive each presentation, clock and state link without the live recorder."""
    require(meta.get("lesson") is True and meta.get("spacing") is True and meta.get("dose") is True
            and parent.get("spacing") is True and not parent.get("dose")
            and meta["source"] == "demonstration" and meta["model"] is None and meta["digest"] is None
            and meta["mislead"] == 12 and meta["parent_journal"] == parent["hashes"]["journal.jsonl"]
            and all(meta[k] == parent[k] for k in ("seed","layout","iso","templates","blank","binary"))
            and (meta["seed"],meta["layout"]) in ((7811,"normal"),(7813,"reverse")),
            "wrong E8d parent or settings")
    roots = {arm+"-12":parent["checkpoints"][arm] for arm in BASES}
    require(meta["lags"] == LAGS and set(meta["checkpoints"]) == set(LAGS)|set(roots)
            and all(meta["checkpoints"][key] == sha for key,sha in roots.items()),
            "wrong spacing or initial checkpoint")
    require(meta["rows"] == len(rows) == len(LAGS)*2*DOSE,"incomplete E8e recording")
    table = "ad" if meta["layout"] == "normal" else "da"
    blocks, pids = [],set()
    for pos,(arm,lag) in enumerate(LAGS.items()):
        base,total = arm.split("-")
        previous = f"{base}-{int(total)-DOSE}"
        for blind,sequence in enumerate(spacing.alternating(base,meta["seed"])):
            start = (pos*2+blind)*DOSE
            stage,phase = ("immediate","blind") if blind else ("training","lesson")
            pid = rows[start]["pid"]
            require(type(pid) is int and pid > 0 and pid not in pids,f"reused process at {start}")
            pids.add(pid)
            blocks.append(dict(arm=arm,stage=stage,phase=phase,start=start,count=DOSE,pid=pid,
                               parent=arm if blind else previous,child=None if blind else arm))
            for j,cue in enumerate(sequence):
                i = start+j
                r = rows[i]
                require((r["i"],r["j"],r["arm"],r["stage"],r["phase"],r["pid"]) ==
                        (i,j,arm,stage,phase,pid),f"process boundary at {i}")
                target = lesson.TARGET[cue]
                require((r["cue"],r["example"],r["expected"]) == (cue,None if blind else target,target)
                        and r["feedback"] is None and r["reply_to"] is None and r["misleading"] is False,
                        f"presentation at {i}")
                if not blind:
                    require(r["shown_demo"]-r["shown"] >= 1000*lag,f"premature example at {i}")
                elapsed = (order.HISTORY+int(total)-DOSE+blind*DOSE+j)*WINDOW
                require((r["net"]["start"],r["net"]["end"]) == (elapsed+1,elapsed+WINDOW),
                        f"clock at {i}")
                lesson.verify_motor(r,table)
    require(meta["units"] == blocks,"unexpected checkpoint ancestry")
    return blocks


def device(events, rows, clock):
    """Verify every action, including the host delay before the demonstration press."""
    report = lesson.verify_actions(events,rows,clock)
    times = (e["t"] for e in events if e["origin"] == "demonstration" and e["values"])
    training = (r for r in rows if r["phase"] == "lesson")
    intervals = {arm:[] for arm in LAGS}
    for t,r in zip(times,training,strict=True):
        arm = r["arm"]
        delay = t-r["shown"]
        require(delay >= LAGS[arm]*1000,f"early demonstration key at {r['i']}")
        intervals[arm].append(delay)
    return dict(**report,host_key_delay_us=intervals)


def ancestry(base, earlier, spacing_rows):
    """Only learning trajectories enter the next fork. A probe occupies the same model time."""
    chain = [r["net"] for r in earlier if r["stage"] in ("calibration","mislead")]
    require(len(chain) == order.HISTORY,"wrong initial learning history")
    chain.extend(r["net"] for r in spacing_rows if r["arm"] == base and r["phase"] == "lesson")
    require(len(chain) == order.HISTORY+DOSE and all(
            (net["start"],net["end"]) == (j*WINDOW+1,(j+1)*WINDOW)
            for j,net in enumerate(chain)),"wrong E8d learning history")
    return chain


def replay(folder, work, binary, meta, rows, earlier, spacing_rows, verified, images, displays):
    """Regenerate each later checkpoint from the last plastic state, never from a probe."""
    table = "ad" if meta["layout"] == "normal" else "da"
    states = {}
    for base in BASES:
        chain = ancestry(base,earlier,spacing_rows)
        previous = base+"-12"
        source = folder/(previous+".nvm")
        initial = verified[base]
        require(journal.fingerprint(source) == initial["sha256"] == meta["checkpoints"][previous]
                and initial["next"] == chain[-1]["end"]+1,f"changed E8d state {previous}")
        states[previous] = initial
        for dose in (24,36):
            arm = f"{base}-{dose}"
            dest = work/(arm+".nvm")
            training = [r for r in rows if r["arm"] == arm and r["phase"] == "lesson"]
            blind = [r for r in rows if r["arm"] == arm and r["phase"] == "blind"]
            require(len(training) == len(blind) == DOSE and
                    training[0]["net"]["start"] == states[previous]["next"],"incomplete continuation")
            state = order.replay_arm(binary,source,dest,training,blind,chain,images,displays,table,lag=LAGS[arm])
            require(state["sha256"] == meta["checkpoints"][arm] == journal.fingerprint(folder/dest.name)
                    and state["next"] == blind[0]["net"]["start"] == (order.HISTORY+dose)*WINDOW+1
                    and journal.fingerprint(source) == states[previous]["sha256"],f"changed state {arm}")
            states[arm] = state
            chain.extend(r["net"] for r in training)
            previous,source = arm,dest
    return states


def uninterrupted(binary, source, work, spacing_rows, rows, images, displays, table, states):
    """Compare all 36 lessons against one run per base with no stops or blind probes."""
    outputs = {}
    for base in BASES:
        dest = work/("continuous-"+base+".nvm")
        training = [r for r in spacing_rows if r["arm"] == base and r["phase"] == "lesson"]
        training.extend(r for r in rows if r["arm"].startswith(base+"-") and r["phase"] == "lesson")
        require(len(training) == 3*DOSE,"missing continuous lessons")
        with process(binary,source,"lesson",dest,lag=LAGS[base+"-24"]) as (decide,observe,_):
            for r in training:
                lesson.replay_turn(r,images,displays,table,decide,observe)
        digest = journal.fingerprint(dest)
        require(digest == states[base+"-36"]["sha256"],f"interrupted trajectory differs at {base}")
        outputs[base] = dict(windows=len(training),sha256=digest)
    return outputs


def audit(lab,name):
    binary = lab/"echo-space"
    parent,prior,folder = (lab/sub/name for sub in ("long","spacing","dose"))
    meta,rows = archive(folder,journal.fingerprint(binary))
    previous = json.loads((prior/"meta.json").read_text())
    blocks = schedule(meta,previous,rows)
    require(f"{meta['seed']}-{meta['layout']}" == name,"wrong recording name")
    events = list(map(json.loads,(folder/"actions.jsonl").read_text().splitlines()))
    actions = device(events,rows,meta["clock"])
    clock = camera(folder,meta,rows)
    # Verify the full history again, including original E8b calibration, saved
    # E8d branches, their blind replays and the two matched E8c controls.
    verified = spacing.audit(parent,lab/"order"/name,prior,lab/"echo",binary)
    require(verified["journal"] == meta["parent_journal"] == journal.fingerprint(prior/"journal.jsonl")
            and verified["parent_journal"] == journal.fingerprint(parent/"journal.jsonl"),
            "changed parent journal")
    earlier,spacing_rows = list(journal.entries(parent)),list(journal.entries(prior))
    with TemporaryDirectory() as temp:
        work = Path(temp)
        extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"])
                 for r in rows]
        images = restore(folder,rows+extra,work/"frames")
        visual = order.check_images(rows,images,verified["pixels"]["displays"],lags=LAGS)
        states = replay(folder,work,binary,meta,rows,earlier,spacing_rows,verified["checkpoints"],
                        images,visual["displays"])
        continuous = uninterrupted(binary,prior/"wrong.nvm",work,spacing_rows,rows,images,visual["displays"],
                                   "ad" if meta["layout"] == "normal" else "da",states)
    return dict(seed=meta["seed"],layout=meta["layout"],binary=meta["binary"],lags=LAGS,
                parent_journal=verified["journal"],initial_journal=verified["parent_journal"],
                journal=meta["hashes"]["journal.jsonl"],units=blocks,checkpoints=states,
                device=actions,camera=clock,pixels=visual,replay=Counter(r["phase"] for r in rows),
                motor=dict(potentials=len(rows)*2),uninterrupted=continuous,
                host_gap_us={a:[r["shown_demo"]-r["shown"] for r in rows if r["arm"] == a
                               and r["phase"] == "lesson"] for a in LAGS})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=("7811-normal","7813-reverse"))
    args = parser.parse_args()
    print(journal.compact(audit(args.lab.resolve(),args.name)))
