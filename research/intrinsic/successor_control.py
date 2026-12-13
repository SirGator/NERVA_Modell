"""H232. Replay disconnected temporal outputs on H227 and the common H231 prefixes.

python -B -m intrinsic.successor_control "$INTR" "$INTR/setup-H232/disconnected.json"
No generated action reaches the guest. The preview has no outgoing key.
"""
import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import successor_study as lab
from .audit import require
from .hundred import budget, process
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .prediction_prefix import motor
from .sequence_origin import archive
from .terminal_audit import N, PORTS, TICKS


def original(net, baseline):
    """Only the added report and elapsed microseconds may be ignored."""
    require("successor" in net and "successor" not in baseline and
            exact({k:v for k,v in net.items() if k != "successor"}, baseline), "H227 replay")


def readout(net, copy, connected):
    """Check all relay ticks and independently rank the 29 spike trains."""
    p, q, s = net["prediction"], net["quiet"], net["successor"]
    routes = set(net["local"]["fired"]) | set(p["fired"])
    quiet = q["fired"][0]
    if connected:
        routes.update(s["fired"])
        quiet = quiet or s["quiet"] or s["held"]
    require(p["relay"] == sorted(routes) and q["connected"] == quiet and
            all(b["inhibition"] == int(quiet) for b in net["bins"]), "incorrect output routing")
    return motor(net, copy, p["relay"])


def compare(active, control, copy):
    """Compare replay inputs through the core. Feedback from trace gating can diverge later."""
    require(all(active[k] == control[k] for k in ("start", "end", "neurons", "synapses",
            "visual_trace", "local", "successor")) and
            active["prediction"]["optical"] == control["prediction"]["optical"], "different optical drive")
    channels = [readout(net, copy, flag) for net,flag in ((active,True),(control,False))]
    changed = []
    for t,(a,b) in enumerate(zip(active["bins"], control["bins"], strict=True)):
        require(all(a[k] == b[k] for k in ("visual","visual_arrivals","planes","core","traffic",
                    "signature","copy","motor_arrivals","ever","fan","integrated")), "different core input")
        if a["motor"] != b["motor"]:
            changed.append(t)
    s = active["successor"]
    relay = [set(net["prediction"]["relay"]) for net in (active,control)]
    inhibition = [net["quiet"]["connected"] for net in (active,control)]
    added, removed = relay[0]-relay[1], relay[1]-relay[0]
    relevant = sorted({PORTS[p] for p in (added | removed)} | set(active["keys"]) | set(control["keys"]))
    def summary(net, channel):
        return dict(keys=net["keys"], impulses=sum(net["motor"]),
                    channels={k:channel[k] for k in relevant})
    return dict(temporal=[PORTS[p] for p in s["fired"]], quiet=s["quiet"], held=s["held"],
                spatial_quiet=active["quiet"]["fired"][0],
                added=[PORTS[p] for p in sorted(added)], removed=[PORTS[p] for p in sorted(removed)],
                inhibition=inhibition, drive=bool(added or removed or inhibition[0] != inhibition[1]),
                ticks=changed, proposal=active["keys"] != control["keys"],
                connected=summary(active, channels[0]), disconnected=summary(control, channels[1]))


def prefix(batch, query):
    """Stop on this action, before a divergent visual effect or key copy can enter."""
    events = []
    pending = []
    first_drive = first_spike = first_choice = None
    for slot,r in enumerate(batch):
        require(r["slot"] == slot and r["executed"] == pending
                and r["role"] == ("own" if slot else "preview"), "unmatched history")
        net = r["net"]
        replay = query(r["sensor"], pending)
        change = compare(net, replay, pending)
        if first_drive is None:
            if change["drive"]:
                first_drive = slot
                require(net["trace"] == replay["trace"] and
                        net["prediction"] == dict(replay["prediction"], relay=net["prediction"]["relay"])
                        and net["quiet"] == dict(replay["quiet"], connected=net["quiet"]["connected"]),
                        "earlier upstream change")
            else:
                require(exact(net, replay), "difference before changed motor drive")
        if change["ticks"] and first_spike is None:
            first_spike = [slot, change["ticks"][0]]
        pending = replay["keys"] if slot else []
        require(r["sent"] == (net["keys"] if slot else []), "incorrect outgoing action")
        events.append(dict(slot=slot, i=r["i"], task=r["task"], sensor=r["sensor"],
                           copy=r["executed"], sent=r["sent"], alternative=pending, **change))
        if pending != r["sent"]:
            require(first_drive is not None, "choice without intervention")
            first_choice = slot
            break
    return dict(windows=len(events), first_drive=first_drive, first_spike=first_spike,
                first_choice=first_choice, events=events)


def baseline(batch, query):
    pending = []
    for slot,r in enumerate(batch):
        require(r["slot"] == slot and r["executed"] == pending, "H227 copy history")
        net = query(r["sensor"], pending)
        original(net, r["net"])
        pending = net["keys"] if slot else []
        require(r["sent"] == pending, "H227 output mismatch")
    return dict(windows=len(batch), sent=sum(bool(r["sent"]) for r in batch),
                impulses=sum(sum(r["net"]["motor"]) for r in batch))


def run(root, source, study, tmp, reference=None):
    runs, audit, rows = archive(source, "tests")
    require(len(rows) == audit["windows"] == 136 and len(runs) == audit["trials"] == 8,
            "incomplete guest history")
    historical = reference is None
    if not historical:
        require(audit["reference"] == journal.fingerprint(root.parent/"H227/tests/audit.json"),
                "different reference")
    start = study["baseline" if historical else "parent"]
    binary = "field" if historical else "successor"
    observer, course = root/"disconnected", root/"course.nvm"
    image = tmp/"input.ppm"
    peak, trials = 0, []
    for spec,episode in zip(lab.schedule(), runs, strict=True):
        arm,part,j,first,second = spec
        batch = rows[17*j:17*(j+1)]
        require((episode["arm"], episode["part"], episode["binary"], episode["old"], episode["before"],
                 episode["tick"], episode["first"], episode["count"], episode["previous"]) ==
                (arm,part,binary,"course.nvm",start["sha256"],lab.START,17*j,17,[]) and
                all((r["trial"],r["arm"],r["slot"],r["task"]) ==
                    (j,arm,t,first if t<9 else second) and
                    r["net"]["start"] == (lab.START+TICKS*t)*10000+1 and
                    r["net"]["end"] == (lab.START+TICKS*(t+1))*10000 for t,r in enumerate(batch)),
                "episode or clock")
        require(journal.fingerprint(observer) == study["artifacts"]["disconnected"] and
                journal.fingerprint(course) == study["parent"]["sha256"], "intervention identity")
        guard = budget(tmp, N, study["dims"], peak)
        with process(observer, N, course, expected_tick=lab.START) as (info, query):
            cursor = iter(batch)
            def step(key, previous):
                row = next(cursor)
                journal.restore_frame(source/"tests", key, image)
                net = query(image, previous)
                if not historical:
                    prior = reference[row["i"]]
                    require(prior["sensor"] == key and prior["executed"] == previous and
                            prior["image"] == row["image"], "different original history")
                    original(net, prior["net"])
                return net
            detail = (baseline if historical else prefix)(batch, step)
        if not historical:
            require(detail["first_choice"] == audit["comparison"][j]["first_change"],
                    "different first divergence")
        require(info["peak"] < guard["reserve"], "unexpected peak")
        peak = max(peak, info["peak"])
        trials.append(dict(trial=j, first=first, second=second, **detail))
        print(source.name, j, detail["windows"], detail.get("first_drive"), detail.get("first_choice"), flush=True)
    return dict(audit=journal.fingerprint(source/"tests/audit.json"), peak=peak, trials=trials,
                windows=sum(r["windows"] for r in trials)), rows


def measure(parent, tmp):
    root = parent/"H231"
    study = lab.build.verify(root)
    require(lab.k.read(root/"tests/audit.json")["replayed"], "full H231 audit required")
    old, reference = run(root, parent/"H227", study, tmp)
    current, _ = run(root, root, study, tmp, reference)
    events = [e for trial in current["trials"] for e in trial["events"]]
    quiet = [e for e in events if e["quiet"] or e["held"]]
    return dict(protocol="H232", intervention="disconnected",
                plan=journal.fingerprint(Path(__file__).with_name("H232.md")),
                source=journal.fingerprint(Path(__file__)), study=journal.fingerprint(root/"study.json"),
                course=study["parent"]["sha256"], observer=study["artifacts"]["disconnected"],
                h227=old, h231=current, changed=sum(t["first_choice"] is not None for t in current["trials"]),
                active=sum(bool(e["temporal"]) for e in events), added=sum(bool(e["added"]) for e in events),
                quiet=len(quiet), overlap=sum(e["spatial_quiet"] for e in quiet))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    parent, output = args.archive.resolve(), args.output.resolve()
    require(not args.output.is_symlink() and not output.exists()
            and output.parent == parent/"setup-H232", "private output")
    memory_limit(100_000_000)
    output.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        result = measure(parent, Path(tmp))
    with output.open("x") as f:
        f.write(journal.compact(result))
    print(result["changed"], journal.fingerprint(output))
