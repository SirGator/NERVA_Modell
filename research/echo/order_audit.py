"""E8c. Verify the eight presentation orders against the matched E8b guest offline."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from observatory import journal
from . import lesson_audit as lesson
from .audit import require
from .command_audit import reconstruct, visual_change
from .lesson import process
from .run import BINARY
from .transfer_audit import FROZEN, WINDOW, archive, camera, restore

ARMS = tuple(f"{first}{run}" for run in (1,2,3,6) for first in "xy")
TRIALS = 12
HISTORY = 32+12


def cues(arm, seed):
    """Derive runs by position. The guest wiring does not select the starting cue."""
    require(arm in ARMS, "unknown order")
    size = int(arm[1])
    training = ["x"*(1+(j//size+int(arm[0]=="y"))%2) for j in range(TRIALS)]
    rng = random.Random(seed)
    blind = [cue for _ in range(2) for cue in rng.sample(tuple(lesson.TARGET),6)]
    return training,blind


def check_rows(rows, seed, table, *, arms=ARMS, order=cues):
    require(len(rows) == len(arms)*2*TRIALS, "incomplete demonstration recording")
    pids = set()
    blocks = []
    for pos,arm in enumerate(arms):
        start = pos*2*TRIALS
        for blind,sequence in enumerate(order(arm,seed)):
            stage,phase = ("immediate","blind") if blind else ("training","lesson")
            pid = rows[start+blind*TRIALS]["pid"]
            require(type(pid) is int and pid > 0 and pid not in pids, f"process reuse at {arm}")
            pids.add(pid)
            blocks.append(dict(arm=arm,stage=stage,phase=phase,start=start+blind*TRIALS,
                               count=TRIALS,parent=arm if blind else "wrong",
                               child=None if blind else arm,pid=pid))
            for j,cue in enumerate(sequence):
                slot = blind*TRIALS+j
                i = start+slot
                r = rows[i]
                net = r["net"]
                require((r["i"],r["j"],r["pid"],r["arm"],r["stage"],r["phase"]) ==
                        (i,j,pid,arm,stage,phase), f"fork boundary at {i}")
                target = lesson.TARGET[cue]
                require((r["cue"],r["example"],r["expected"]) == (cue,None if blind else target,target)
                        and r["feedback"] is None and r["reply_to"] is None and r["misleading"] is False,
                        f"presentation at {i}")
                t = (HISTORY+slot)*WINDOW
                require((net["start"],net["end"]) == (t+1,t+WINDOW), f"model clock at {i}")
                lesson.verify_motor(r,table)
    return blocks


def check_images(rows, images, reference, *, lags=None):
    """Match all five full RGB images to E8b. Recompute the signed retinal maps."""
    texts = {k:reference[k] for k in ("",*lesson.TARGET,"xa","xxd")}
    require(set(images) == set(texts.values()),"unexpected demonstration display")
    channels, changed = {}, Counter()

    def sensors(a,b):
        if (a,b) not in channels:
            channels[a,b] = visual_change(images[a],images[b])["sensors"]
        return channels[a,b]

    for r in rows:
        cue = r["cue"]
        example = cue+(r["example"] or "")
        answer = r["sent"] or ""
        keys = [r[k] for k in ("before","after","stimulus","demonstration","answer")]
        require(keys == [texts[k] for k in ("","",cue,example,answer)], f"E8b image mismatch at {r['i']}")
        b,a,c,d,e = keys
        gap = lags[r["arm"]] if lags and r["phase"]=="lesson" else 300
        lesson.check_spikes(r,[sensors(b,a),sensors(b,c),sensors(c,d)],sensors(b,e),gap=gap)
        changed.update(dict(cue=int(c!=b),example=int(d!=c),answer=int(e!=b)))
    return dict(displays=texts,grid=lesson.glyph_grid(texts,images),pairs=len(channels),changed=changed)


def replay_arm(binary, source, dest, training, blind, history, images, displays, table, *, lag=None):
    """Load a fresh copy for each arm. Only its trained state may enter the frozen probe."""
    chain = history.copy()
    for phase,batch,initial,save in (("lesson",training,source,dest),("blind",blind,dest,None)):
        frozen = reconstruct(chain) if phase == "blind" else None
        options = dict(lag=lag) if phase=="lesson" and lag is not None else {}
        with process(binary,initial,phase,save,**options) as (decide,observe,_):
            for r in batch:
                net = lesson.replay_turn(r,images,displays,table,decide,observe)
                require(lesson.independent_drive(r,chain,frozen) == net["drive"],
                        f"motor potentials at {r['i']}")
                require(net["synapses"] == chain[-1]["synapses"]+net["formed"] == 2+sum(net["edges"])
                        and net["removed"] == 0 and net["neurons"] == lesson.COPY+4,
                        f"network size at {r['i']}")
                if phase == "blind":
                    require(all(net[k] == 0 for k in FROZEN) and net["edges"] == chain[-1]["edges"],
                            f"plastic blind trial at {r['i']}")
                else:
                    chain.append(net)
    return dict(sha256=journal.fingerprint(dest),**lesson.graph(binary,dest,chain))


def check_parent(meta, prior, blocks, wrong):
    require(meta.get("order") is True and meta.get("lesson") is True and
            meta["source"] == "demonstration" and meta["model"] is None and meta["digest"] is None
            and meta["mislead"] == prior.get("mislead") == 12 and prior["rows"] == 544
            and all(meta[k] == prior[k] for k in ("seed","layout","binary","blank","templates","iso"))
            and meta["parent_journal"] == prior["hashes"]["journal.jsonl"], "wrong E8b parent")
    require(meta["rows"] == len(ARMS)*2*TRIALS and meta["units"] == blocks
            and set(meta["checkpoints"]) == {"wrong",*ARMS}, "wrong E8c forks")
    require(meta["checkpoints"]["wrong"] == wrong == prior["checkpoints"]["wrong"],
            "wrong initial checkpoint")


def match_original(layout, rows, prior, checkpoints, original):
    arm = "x1" if layout == "normal" else "y1"
    first = [r for r in rows if r["arm"] == arm]
    reference = [r for r in prior if r["arm"] == "D" and r["stage"] in ("training","immediate")]
    fields = ("stage","phase","cue","example","before","after","stimulus","demonstration","answer",
              "port","sent","net")
    require(len(first) == len(reference) == TRIALS*2 and all(r[k] == s[k]
            for r,s in zip(first,reference,strict=True) for k in fields), "D trajectory differs")
    require(checkpoints[arm] == original, "D checkpoint differs")
    return dict(arm=arm,windows=len(first),sha256=original["sha256"])


def audit(parent, folder, binary=BINARY):
    build = journal.fingerprint(binary)
    meta, rows = archive(folder,build)
    prior = json.loads((parent/"meta.json").read_text())
    table = "ad" if meta["layout"] == "normal" else "da"
    blocks = check_rows(rows,meta["seed"],table)
    source = folder/"wrong.nvm"
    wrong = journal.fingerprint(source)
    check_parent(meta,prior,blocks,wrong)
    report,original,old = verify_recording(parent,folder,binary,binary,meta,rows,blocks,ARMS)
    report["matched_D"] = match_original(meta["layout"],rows,old,report["checkpoints"],
                                          original["checkpoints"]["D"])
    return report


def verify_recording(parent,folder,binary,previous_binary,meta,rows,blocks,arms,*,lags=None):
    """The frozen probes always use the original clock, regardless of lesson timing."""
    table = "ad" if meta["layout"] == "normal" else "da"
    source = folder/"wrong.nvm"
    wrong = journal.fingerprint(source)
    events = list(map(json.loads,(folder/"actions.jsonl").read_text().splitlines()))
    device = lesson.verify_actions(events,rows,meta["clock"])
    clock = camera(folder,meta,rows)
    # Regenerate E8b from its initial seed, including both independent blind
    # probes. Only the free calibration and 12 misleading examples are ancestors.
    original = lesson.audit(parent,previous_binary)
    old = list(journal.entries(parent))
    history = [r["net"] for r in old if r["stage"] in ("calibration","mislead")]
    require(len(history) == HISTORY and original["journal"] == meta["parent_journal"]
            and original["checkpoints"]["wrong"]["sha256"] == wrong, "wrong regenerated parent")
    checkpoints = {"wrong":original["checkpoints"]["wrong"]}
    with TemporaryDirectory() as temp:
        work = Path(temp)
        extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"])
                 for r in rows]
        images = restore(folder,rows+extra,work/"frames")
        visual = check_images(rows,images,original["pixels"]["displays"],lags=lags)
        for pos,arm in enumerate(arms):
            start = pos*TRIALS*2
            training = rows[start:start+TRIALS]
            blind = rows[start+TRIALS:start+TRIALS*2]
            dest = work/(arm+".nvm")
            state = replay_arm(binary,source,dest,training,blind,history,images,visual["displays"],table,
                               lag=lags[arm] if lags else None)
            require(state["sha256"] == meta["checkpoints"][arm] == journal.fingerprint(folder/dest.name)
                    and journal.fingerprint(source) == wrong, f"changed checkpoint at {arm}")
            checkpoints[arm] = state
    return dict(seed=meta["seed"],layout=meta["layout"],binary=meta["binary"],parent_journal=original["journal"],
                journal=meta["hashes"]["journal.jsonl"],checkpoints=checkpoints,units=blocks,
                device=device,camera=clock,pixels=visual,
                replay=Counter(r["phase"] for r in rows),motor=dict(potentials=len(rows)*2)),original,old


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent",type=Path)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--binary",type=Path,default=BINARY)
    args = parser.parse_args()
    print(journal.compact(audit(args.parent,args.folder,args.binary.resolve())))
