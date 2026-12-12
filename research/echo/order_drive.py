"""E8c. Passive decomposition of training decisions from the two recorded spike histories."""
import argparse
from collections import defaultdict
from copy import deepcopy
import json
import math
from pathlib import Path

from observatory import journal
from .audit import require
from .command_audit import f32, reconstruct, update
from .lesson_audit import COPY, check_spikes, check_units, graph, select, verify_motor, verify_schedule
from .order_audit import ARMS, HISTORY, TRIALS, check_parent, check_rows
from .run import BINARY
from .transfer_audit import archive

DECAY = math.exp(-1)  # 300 us from cue arrival (+310) to readout (+610), tau 300 us.
GROUPS = ("cue_only","shared","example_only")


def pair(a,d):
    return dict(a=a,d=d,d_minus_a=d-a)


def readout(early, late):
    """Match the binary32 reductions of the two convergent volleys."""
    return f32(f32(f32(early)*f32(DECAY)) + f32(late))


def split(net):
    """Verify that the early and late spike sets are exactly those implied by the views."""
    text,cue,example = net["views"]
    c,e = set(cue),set(example)
    require(not text and cue == sorted(c) and example == sorted(e)
            and all(0 <= i < COPY for i in c|e),"invalid input sets")
    actual = sorted((t-net["start"],s) for t,s in net["spikes"] if t <= net["start"]+610)
    require(actual == [(300,i) for i in sorted(c)]+[(600,i) for i in sorted(e-c)],
            "unexpected spike before readout or missing refractory suppression")
    return dict(cue_only=c-e,shared=c&e,example_only=e-c)


class History:
    """Track which older observation is settled by each new presynaptic arrival.

    In these recordings there is at most one copy per window. All sensor spikes
    are at least 1,000 us apart on the same cell. A new zero-weight edge starts
    tracking arrivals only on the next spike. A transmitted pulse always carries
    the earlier weight. No circuit is run or altered here.
    """
    def __init__(self):
        self.weights = {}
        self.pending = {}
        self.last = {}

    def advance(self, row):
        net = row["net"]
        copies = [(t,s-COPY) for t,s in net["spikes"] if s >= COPY]
        require(len(copies) <= 1 and all(p in (0,1) for t,p in copies),"unexpected action spikes")
        origin = (row["stage"],row["i"],row["cue"],row["sent"])
        changes, at_demo = [], {}
        for t,cell in sorted(net["spikes"]):
            if cell >= COPY:
                continue
            require(t-self.last.get(cell,-1000) >= 1000,"overlapping sensor spikes")
            self.last[cell] = t
            for port in (0,1):
                key = cell,port
                confirmed = any(p == port and 0 < at-t < 800 for at,p in copies)
                if key not in self.weights:
                    if confirmed:
                        self.weights[key] = 0.
                    continue
                if key in self.pending:
                    previous = self.pending[key]
                    before = self.weights[key]
                    after = update(before,previous is not None)
                    if before != after:
                        changes.append((key,previous,after-before,row["i"],t-net["start"]+10))
                    self.weights[key] = after
                self.pending[key] = origin if confirmed else None
                if t-net["start"] == 300:
                    at_demo[key] = self.weights[key]
        return at_demo,changes


def decompose(row, table, groups, before, at_demo):
    """Physical a/d order independent of the assignment of the two ports."""
    def currents(cells, weights=before):
        return [math.fsum(weights.get((s,table.index(key)),0.) for s in cells) for key in "ad"]

    only, common, late = (groups[k] for k in GROUPS)
    early_w, late_w = currents(only|common),currents(late)
    parts = {k:pair(*(w*(1. if k == "example_only" else DECAY) for w in currents(cells)))
             for k,cells in groups.items()}
    drive = [readout(a,b) for a,b in zip(early_w,late_w,strict=True)]
    require(drive == [row["net"]["drive"][table.index(k)] for k in "ad"],
            f"potential mismatch at {row['i']}")
    error = pair(*(drive[i]-math.fsum(part[k] for part in parts.values()) for i,k in enumerate("ad")))
    # Not observed. At +600 us the early volley has already arrived and may
    # have settled pending changes. Use that time's weights for the extra pulses.
    repeated = currents(common,at_demo)
    hypothetical = [readout(a,b+c) for a,b,c in zip(early_w,late_w,repeated,strict=True)]
    choice = select(hypothetical,False)
    return dict(row=row["i"],step=row["j"]+1,cue=row["cue"],example=row["example"],sent=row["sent"],
                measured=pair(*drive),contributions=parts,rounding=error,
                hypothetical_repeat=dict(extra=pair(*repeated),total=pair(*hypothetical),
                                         key=None if choice is None else "ad"[choice]))


def comparison(first, second, groups, changes, table):
    """Attribute the change in the second xx readout to weight changes in between."""
    by_cell = {cell:k for k,cells in groups.items() for cell in cells}
    effects = defaultdict(lambda: [[],[]])
    recorded = defaultdict(lambda: [[],[]])
    for (cell,port),origin,delta,step,lag in changes:
        if cell in by_cell:
            group = by_cell[cell]
            gain = 1. if group == "example_only" else DECAY
            i = "ad".index(table[port])
            source = "unconfirmed" if origin is None else origin[2] if origin[0] == "training" else origin[0]
            effects[source][i].append(delta*gain)
            recorded[origin,step,lag,group][i].append(delta*gain)
    by_origin = {k:pair(math.fsum(a),math.fsum(d)) for k,(a,d) in sorted(effects.items())}
    details = []
    for (origin,step,lag,group),(a,d) in recorded.items():
        confirmation = None if origin is None else dict(zip(("stage","row","cue","sent"),origin,strict=True))
        details.append(dict(confirmation=confirmation,update_row=step,arrival_offset=lag,
                            group=group,changes=len(a)+len(d),delta=pair(math.fsum(a),math.fsum(d))))

    def diff(a,b):
        return pair(b["a"]-a["a"],b["d"]-a["d"])

    change = diff(first["measured"],second["measured"])
    rounding = diff(first["rounding"],second["rounding"])
    for key in "ad":
        require(math.isclose(change[key]-rounding[key],math.fsum(v[key] for v in by_origin.values()),
                             rel_tol=0,abs_tol=1e-10),"incomplete attribution of the change in drive")
    return dict(first=first["row"],second=second["row"],delta=change,rounding=rounding,
                by_group={k:diff(first["contributions"][k],second["contributions"][k]) for k in GROUPS},
                by_previous_confirmation=by_origin,details=details)


def branch(rows, table, history, maps):
    state = deepcopy(history)
    windows, changes = [], []
    first = transition = None
    for row in rows:
        groups = split(row["net"])
        cue = row["cue"]
        require(groups == maps.setdefault(cue,groups),"sensor groups changed between presentations")
        before = state.weights.copy()
        at_demo,delta = state.advance(row)
        measurement = decompose(row,table,groups,before,at_demo)
        windows.append(measurement)
        if cue == "xx" and transition is None:
            if first is None:
                first = measurement
            else:
                transition = comparison(first,measurement,groups,changes,table)
        if first is not None and transition is None:
            changes.extend(delta)
    require(transition is not None,"missing second xx")
    return dict(windows=windows,first_two_xx=transition),state.weights


def analyze(parent, folder, binary=BINARY):
    build = journal.fingerprint(binary)
    prior, old = archive(parent,build)
    meta, rows = archive(folder,build)
    check_units(prior,old)
    verify_schedule(prior,old)
    table = "ad" if meta["layout"] == "normal" else "da"
    blocks = check_rows(rows,meta["seed"],table)
    wrong = journal.fingerprint(folder/"wrong.nvm")
    check_parent(meta,prior,blocks,wrong)
    require(journal.fingerprint(parent/"wrong.nvm") == wrong,"changed E8b state")
    previous = [r for r in old if r["stage"] in ("calibration","mislead")]
    require(len(previous) == HISTORY,"wrong E8b ancestry")
    for r in previous+rows:
        verify_motor(r,table)
        check_spikes(r,r["net"]["views"],r["net"]["consequence"])
    nets = [r["net"] for r in previous]
    graph(binary,folder/"wrong.nvm",nets)
    history = History()
    for r in previous:
        history.advance(r)
    require(history.weights == reconstruct(nets),"initial synaptic history mismatch")

    branches,maps = {},{}
    for arm in ARMS:
        training = [r for r in rows if r["arm"] == arm and r["phase"] == "lesson"]
        require(len(training) == TRIALS,"wrong dose")
        result,weights = branch(training,table,history,maps)
        chain = nets+[r["net"] for r in training]
        checkpoint = folder/(arm+".nvm")
        require(journal.fingerprint(checkpoint) == meta["checkpoints"][arm],"changed training state")
        graph(binary,checkpoint,chain)
        require(weights == reconstruct(chain),"synaptic history mismatch")
        branches[arm] = result
    groups = {cue:{k:sorted(v) for k,v in g.items()} for cue,g in maps.items()}
    return dict(seed=meta["seed"],layout=meta["layout"],binary=build,parent_journal=meta["parent_journal"],
                journal=meta["hashes"]["journal.jsonl"],checkpoints=meta["checkpoints"],
                method=dict(units="Model microseconds. Rows start at zero, steps within each branch at one.",
                            early=300,late=600,delay=10,tau=300,readout=610,refractory=1000,
                            groups="Shared sensors fire early only. The late contribution of those cells is zero.",
                            rounding="Measured binary32 drive minus unrounded contributions at readout.",
                            hypothetical_repeat="Only add one pulse per shared cell at +600 with then-current "
                            "weights. Diagnostic arithmetic for this choice only, no trial or continued learning.",
                            by_previous_confirmation="Between xx readouts, credit weight increases to the "
                            "earlier action copy that confirmed them. Unconfirmed arrivals can decrease weights.",
                            details="Mislead rows refer to E8b. Updates and training rows refer to E8c. "
                            "Each group is defined by the second xx presentation."),
                groups=groups,branches=branches)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent",type=Path)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--binary",type=Path,default=BINARY)
    args = parser.parse_args()
    print(journal.compact(analyze(args.parent,args.folder,args.binary.resolve())))
