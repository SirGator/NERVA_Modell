"""E9d. Account for the 1200 µs choices from recorded arrivals only.

No simulator calls. The four sums share all pre-choice impulses and timestamps.
The two switches in the arithmetic are the early marker contribution and the
weight difference on a second transmission. Only the live and independently
recorded blank decisions are observations. No alternative is continued here.
"""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re

from observatory import journal
from . import delay_audit as audit
from . import field_audit as field
from . import lesson_audit as lesson
from . import marker_compare as previous
from .audit import require
from .command_audit import f32, update
from .transfer_audit import archive

LEAD = 1200
SAMPLE = LEAD + 320
WAVES = {0:"marker", LEAD:"cue", LEAD+300:"example"}
# (include the marker at the motor, include the pending update at a repeat)
SUMS = {"baseline":(False,False), "marker_only":(True,False),
        "update_only":(False,True), "live":(True,True)}
KEYS = ("a","d")


def canonical(values):
    """CPU canonical_input_summary. Sequential binary64 addition, then one f32 cast."""
    total = 0.
    for value in sorted(values,key=lambda x:(-abs(x),x)):
        total += value
    return f32(total)


def readout(inputs):
    """A zero amplitude preserves the time of integration. Empty buckets are absent."""
    value,last = 0.,0
    for t,weights in [*sorted(inputs.items()),(SAMPLE,[])]:
        require(last<=t<=SAMPLE,"arrival outside the decision")
        if value:
            value = f32(value*f32(math.exp(f32((last-t)/300))))
        value,last = f32(value+canonical(weights)),t
    return value


def choice(drive):
    index = lesson.select([drive[k] for k in KEYS],False)
    return KEYS[index] if index is not None else None


def emitted(net):
    """Preserve the clock and verify canonical spike order within each volley."""
    pulses = [(t-net["start"],s) for t,s in net["spikes"] if t+10<=net["start"]+SAMPLE]
    require(pulses==sorted(set(pulses)),"duplicate or unordered impulses")
    for t,s in pulses:
        require((0<=s<field.COPY or field.EXTRA<=s<field.EXTRA+field.WIDTH)
                and t-(10 if s>=field.EXTRA else 0) in WAVES,"unexpected impulse before choice")
    return pulses


def subtract(x,y):
    return {k:x[k]-y[k] for k in KEYS}


def magnitude(x):
    return max(abs(v) for v in x.values())


def totals(terms):
    return {k:math.fsum(terms[k]) for k in KEYS}


def compare_blank(blank,live,state,table,baseline,pulses):
    """At 1200 µs all later sensory and field spikes must match even by ID."""
    net = blank["net"]
    require(net["start"]==live["start"] and net["end"]==live["end"]
            and net["views"]==[[],*live["views"][1:]] and net["active"]==live["active"],
            "unmatched blank display")
    require(emitted(net)==[(t,s) for t,s in pulses if t>=LEAD],"different post-marker impulses")
    audit.transmission(dict(blank,i=net["start"]),state,[],LEAD)
    drive = dict(zip(table,net["drive"],strict=True))
    require(drive==baseline and blank["sent"]==choice(drive)
            and net["choice"]==lesson.select(net["drive"],False),"different blank readout")
    return dict(drive=drive,sent=blank["sent"])


def split(row,state,table,blank=None):
    """Decompose a single observed window. Never update the input state here."""
    require(table in ("ad","da") and row["phase"]=="lesson","need E9d training window")
    net = row["net"]
    text = row["feedback"]["text"] if row["feedback"] else None
    require(bool(net["views"][0])==(text is not None),"marker mismatch")
    pulses = emitted(net)
    require(bool(pulses and pulses[0][0]==0)==bool(text),"missing or extra marker impulses")
    checked = audit.transmission(row,state,[],LEAD)
    # Bucket only connected afferents, including those whose current weight is zero.
    currents = {mode:{k:defaultdict(list) for k in KEYS} for mode in SUMS}
    terms = {label:{k:[] for k in KEYS} for label in (*WAVES.values(),"cue_update","example_update")}
    seen, changes, events = set(), Counter(), {}
    for t,s in pulses:
        via = s>=field.EXTRA
        label = WAVES[t-(10 if via else 0)]
        at = t+10
        factor = math.exp((at-SAMPLE)/300)
        event = events.setdefault(at,dict(at=at,wave=label,route="field" if via else "sensor",
                                          impulses=0,repeated=0,transmissions=0,changed=0))
        event["impulses"] += 1
        event["repeated"] += s in seen
        for port,k in enumerate(table):
            edge = s,port
            if edge not in state.edges:
                continue
            entry = weight = state.edges[edge]
            if s in seen and edge in state.pending:
                # The first delivery resolved the older pending arrival. That
                # change is visible to the second emission, never to the first.
                prior,confirmed = state.pending[edge]
                require(prior<net["start"],"pending impulse belongs to this window")
                weight = update(entry,confirmed)
                if weight!=entry:
                    changes["strengthened" if weight>entry else "weakened"] += 1
                    event["changed"] += 1
                    terms[label+"_update"][k].append((weight-entry)*factor)
            event["transmissions"] += 1
            terms[label][k].append(entry*factor)
            for mode,(mark,release) in SUMS.items():
                value = weight if release else entry
                currents[mode][k][at].append(value if mark or label!="marker" else 0.)
        seen.add(s)
    require(sum(changes.values())==checked["changed_transmissions"] and
            len(pulses)-len(seen)==checked["repeated_sources"],"repeat accounting")
    for at,event in events.items():
        # A missing edge causes no integration at this time. A connected
        # zero weight does, which can affect later rounding.
        for mode in ("baseline","live"):
            event[mode] = {k:canonical(currents[mode][k][at]) if at in currents[mode][k] else None
                           for k in KEYS}
    drives = {mode:{k:readout(signals[k]) for k in KEYS} for mode,signals in currents.items()}
    keys = {mode:choice(drive) for mode,drive in drives.items()}
    require(drives["live"]==dict(zip(table,net["drive"],strict=True))
            and keys["live"]==row["sent"],"live readout mismatch")
    reference = compare_blank(blank,net,state,table,drives["baseline"],pulses) if blank else None
    if text is None:
        require(all(d==drives["live"] for d in drives.values()),"unmarked difference")
    # Keep the precise operation order for all four sums, then compare them
    # to a separate binary64 grouping with one exponential per contribution.
    waves = {name:totals(term) for name,term in terms.items()}
    ideal,rounding = {},{}
    for mode,(mark,release) in SUMS.items():
        labels = ["cue","example"]+(["marker"] if mark else [])+(
            ["cue_update","example_update"] if release else [])
        ideal[mode] = {k:math.fsum(waves[label][k] for label in labels) for k in KEYS}
        rounding[mode] = subtract(drives[mode],ideal[mode])
    marker = subtract(drives["marker_only"],drives["baseline"])
    pending = subtract(drives["live"],drives["marker_only"])
    interaction = subtract(pending,subtract(drives["update_only"],drives["baseline"]))
    total = subtract(drives["live"],drives["baseline"])
    grouped = {k:math.fsum(waves[label][k] for label in ("marker","cue_update","example_update"))
               for k in KEYS}
    residual = subtract(total,grouped)
    return dict(i=row["i"],arm=row["arm"],position=row["j"]%3+1,cue=row["cue"],
                example=row["example"],shown=text,expected=row["expected"],blank=reference,
                events=list(events.values()),strengthened=changes["strengthened"],
                weakened=changes["weakened"],**checked,drive=drives,sent=keys,
                margin={name:d["d"]-d["a"] for name,d in drives.items()},
                marker=marker,pending=pending,total=total,ideal_terms=waves,grouped=grouped,
                rounding=rounding,interaction=interaction,residual=residual)


def summarize(rows):
    """Report crossings of the decision boundary separately from voltage changes."""
    require(rows,"empty E9d summary")
    def changes(before,after):
        return sum(r["sent"][before]!=r["sent"][after] for r in rows)
    return dict(windows=len(rows),with_marker=sum(bool(r["shown"]) for r in rows),
                blank_checks=sum(r["blank"] is not None for r in rows),
                **{k:sum(r[k] for r in rows) for k in
                   ("repeated_sources","changed_transmissions","strengthened","weakened")},
                shifted={k:sum(magnitude(r[k])>0 for r in rows) for k in ("marker","pending","total")},
                decisions=dict(total=changes("baseline","live"),
                               marker_first=changes("baseline","marker_only"),
                               update_last=changes("marker_only","live"),
                               update_first=changes("baseline","update_only"),
                               marker_last=changes("update_only","live")),
                max_abs_rounding=max(magnitude(v) for r in rows for v in r["rounding"].values()),
                **{"max_abs_"+k:max(magnitude(r[k]) for r in rows)
                   for k in ("marker","pending","total","interaction","residual")})


def pair(trial,row,prior):
    # Bind the variant to this exact arm, step, history and observed result.
    # echo.delay_compare handles regeneration of intermediate checkpoint hashes.
    expected = previous.trial_info(row,prior,trial["source"])
    require(re.fullmatch(r"[a-f0-9]{64}",trial["source"]) and
            all(trial[k]==v for k,v in expected.items()),"wrong variant origin or position")
    outcomes = trial["outcomes"]
    require(set(outcomes)==set(previous.IMAGES) and
            outcomes[trial["shown"]]==dict(sent=row["sent"],net=row["net"]),
            "live decision differs from paired replay")
    return outcomes["blank"]


def measure(root,name):
    folder = root/"delay"/name
    dest = root/"delay/results"/name/str(LEAD)
    meta,rows = archive(folder,journal.fingerprint(root/"echo-delay"))
    table = audit.schedule(meta,rows)
    initial,_ = audit.ancestry(root,name,folder,meta)
    info = json.loads((dest/"results.json").read_text())
    require(info["lead"]==meta["lead"]==LEAD and info["seed"]==meta["seed"] and
            info["initial"]==meta["checkpoints"]["x0"] and info["binary"]==meta["binary"]
            and info["reference"]==meta["reference_journal"]
            and set(info["branches"])==set(audit.marker.ARMS),"wrong replay family")
    results,summary,traces = [],{},{}
    first_source = None
    for arm in audit.marker.ARMS:
        b = info["branches"][arm]
        require(b["state"]==meta["checkpoints"][arm]==journal.fingerprint(folder/(arm+".nvm"))
                ==journal.fingerprint(dest/(arm+".nvm")),"different continuation")
        raw = previous.load(dest/(arm+".json.gz"),b["trace"])
        traces[arm] = b["trace"]
        observed = [r for r in rows if r["phase"]=="lesson" and r["arm"]==arm]
        require(len(observed)==len(raw["history"])==24 and len(raw["trials"])==16,
                "incomplete E9d trace")
        state = previous.copy_state(initial)
        branch = []
        for j,(r,history) in enumerate(zip(observed,raw["history"],strict=True)):
            require(history=={key:r[key] for key in ("j","cue","example","feedback","expected","sent","net")},
                    "different replay history")
            trial,blank = None,None
            if j%3:
                trial = raw["trials"][j//3*2+j%3-1]
                require(isinstance(trial,dict),"missing paired replay")
                blank = pair(trial,r,observed[j-1])
                if j==1:
                    first_source = first_source or trial["source"]
                    require(first_source==trial["source"],"different first feedback history")
            data = split(r,state,table,blank)
            data["source"] = trial["source"] if trial is not None else None
            branch.append(data)
            # Advance only our in-memory reconstruction with actual impulses.
            state.advance(r["net"])
        results.extend(branch)
        summary[arm] = summarize(branch)
    total = summarize(results)
    audit_path = root/"delay"/f"audit-{meta['seed']}.json"
    report = json.loads(audit_path.read_text())
    require(report["journal"]==meta["hashes"]["journal.jsonl"] and report["binary"]==meta["binary"]
            and report["lead"]==LEAD and all(report["motor"][k]==total[k]
            for k in ("changed_transmissions","repeated_sources")),"guest audit mismatch")
    return dict(journal=meta["hashes"]["journal.jsonl"],binary=meta["binary"],initial=info["initial"],
                audit=journal.fingerprint(audit_path),
                results=journal.fingerprint(dest/"results.json"),traces=traces,
                total=total,by_arm=summary,
                by_position={str(k):summarize([r for r in results if r["position"]==k]) for k in (2,3)},
                rows=results)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path,help="private 09 archive")
    args = parser.parse_args()
    output = dict(lead=LEAD,readout=SAMPLE,decay_tau=300,margin="d minus a",
                  baseline="Later arrivals at window-entry weights. Marker terms zero.",
                  marker_only="Baseline plus the early marker at window-entry weights.",
                  update_only="Baseline with recorded second-emission weights. Marker terms zero.",
                  live="All observed transmissions at emission weights.",
                  events="Arrival times relative to window start. Null denotes an absent connection.",
                  rounding="Binary32 chronological readout minus grouped binary64 estimate for each sum.",
                  marker="Marker-only minus baseline. Both use weights at window entry.",
                  pending="Live minus marker-only. Changes from older pending arrivals.",
                  residual="Live minus baseline less the binary64 marker and update terms.",
                  interaction="Difference between the two orders of adding the update in binary32.",
                  guests={name:measure(args.root.resolve(),name) for name in previous.NAMES})
    print(journal.compact(output))
