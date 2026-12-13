"""H256. Paired, action-consistent replay between H252 and the H254 spatial observer."""
import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from .hundred import budget, process
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .prediction_prefix import motor
from .sequence_origin import archive
from .terminal_audit import N, PORTS, TICKS, read

START = 33840
PAIRS = (("Brinx", "Ymint"), ("Briny", "Ymint"), ("Brinx", "Xmint"), ("Briny", "Xmint"))
OLD = ((0, 43), (0, 44), (3, 44), (3, 43), (3, 45), (3, 46), (0, 46), (0, 45))
BLOCK = ((0, 38), (3, 40), (0, 40), (3, 38))
FIRST = ("hits", "proposal", "relay", "inhibition", "drive", "spikes", "decoder", "choice")
digest = journal.fingerprint


def design(tag):
    if tag == "H249":
        return [(i//2, q, q, 0) for i, q in enumerate((38, 40, 40, 38, 38, 40, 40, 38))]
    if tag == "H252":
        return [(p, q, 38 if q % 2 else 40, (q-43)//2) for p, q in OLD]
    require(tag == "H255", "unknown recording")
    return [(p, 43+2*((i+j) % 4)+int(q == 40), q, (i+j) % 4)
            for i in range(4) for j, (p, q) in enumerate(BLOCK)]


def routed(net, previous):
    """Check all simultaneous contributions, the actual 32-tick drive and the final rank."""
    bind, source = net["binding"], net["source"]
    p, q, seq = net["prediction"], net["quiet"], net["successor"]
    require(bind["connected"] and not bind["learn"] and bind["changes"] == 0
            and source["connected"] and not seq["changes"], "path disconnected or learning")
    routes = sorted(set(bind["fired"]) | set(source["prediction"]["fired"]) |
                    set(seq["fired"]) | set(p["fired"]) | set(net["local"]["fired"]))
    quiet = bind["quiet"] or source["quiet"]["connected"] or seq["quiet"] or seq["held"] or q["fired"][0]
    require(p["relay"] == routes and q["connected"] == quiet and
            all(b["inhibition"] == int(quiet) for b in net["bins"]), "inconsistent motor drive")
    channels = motor(net, previous, routes)
    return dict(hits=bind["hits"], proposed=[PORTS[k] for k in bind["fired"]], quiet=bind["quiet"],
                relay=[PORTS[k] for k in routes], inhibition=quiet, spikes=sum(net["motor"]),
                decoder=net["keys"]), channels


def displacement(net):
    info, bind = net["displacement"], net["binding"]
    require((info["gap"], info["radius"], info["groups"]) == (128, 64, [3240, 409, 27])
            and len(info["matches"]) == bind["hits"] == len({m["unit"] for m in info["matches"]}),
            "wrong displacement or hit count")
    for match in info["matches"]:
        require(0 <= match["unit"] < bind["units"] and len(match["offsets"]) == len(info["groups"])
                and all(group and len(group) == len(set(group)) and
                        all(type(d) is int and abs(d) <= info["radius"] for d in group)
                        for group in match["offsets"]), "invalid offsets")
    return info["matches"]


def shared(net, *, upstream=False):
    """Remove only report-only fields. At the first changed drive isolate its descendants."""
    out = {k:v for k,v in net.items() if k != "displacement"}
    out["binding"] = {k:v for k,v in net["binding"].items() if k not in ("hits", "quiet", "fired")}
    if upstream:
        for field in ("motor", "keys"):
            del out[field]
        out["prediction"] = {k:v for k,v in net["prediction"].items() if k != "relay"}
        out["quiet"] = {k:v for k,v in net["quiet"].items() if k != "connected"}
        out["bins"] = [{k:v for k,v in tick.items() if k not in ("relay", "inhibition", "motor")}
                       for tick in net["bins"]]
    return out


def compare(original, replay, previous, *, shifted_guest, same_drive_history):
    expanded, fixed = (original, replay) if shifted_guest else (replay, original)
    require("displacement" not in fixed, "original must be the fixed-location observer")
    matches = displacement(expanded)
    old, a = routed(original, previous)
    new, b = routed(replay, previous)
    changes = {name:old[name] != new[name] for name in ("hits", "relay", "inhibition", "decoder")}
    changes["proposal"] = any(old[k] != new[k] for k in ("proposed", "quiet"))
    changes["drive"] = changes["relay"] or changes["inhibition"]
    ticks = [j for j,(x,y) in enumerate(zip(original["bins"], replay["bins"], strict=True))
             if x["motor"] != y["motor"]]
    changes["spikes"] = bool(ticks)
    if same_drive_history:
        upstream = changes["drive"]
        require(exact(shared(original, upstream=upstream), shared(replay, upstream=upstream)),
                "difference before changed motor drive")
        if upstream:
            require(changes["proposal"], "drive changed without a different proposal")
            start = 0 if changes["inhibition"] else 1
            require(not ticks or ticks[0] >= start, "motor change before first altered relay tick")
    if changes["drive"] or ticks or changes["decoder"]:
        names = set(old["decoder"] + new["decoder"] + old["proposed"] + new["proposed"])
        for side, channels in ((old, a), (new, b)):
            side["channels"] = {k:channels[k] for k in sorted(names)}
    return dict(recorded=old, replay=new, changes=changes, ticks=ticks, offsets=matches,
                same_measurements=exact({k:v for k,v in expanded.items() if k != "displacement"}, fixed))


def prefix(batch, query, *, shifted_guest):
    """Do not even request a successor frame after the first different physical choice."""
    pending = []
    first = dict.fromkeys(FIRST)
    events = []
    for slot, row in enumerate(batch):
        require((row["slot"], row["executed"], row["role"]) ==
                (slot, pending, "own" if slot else "preview"), "copy or phase mismatch")
        net = row["net"]
        require(row["sent"] == (net["keys"] if slot else []), "wrong recorded output")
        replay = query(row["sensor"], pending)
        event = compare(net, replay, pending, shifted_guest=shifted_guest,
                        same_drive_history=first["drive"] is None)
        sent = replay["keys"] if slot else []
        event["changes"]["choice"] = sent != row["sent"]
        for field in FIRST:
            if event["changes"][field] and first[field] is None:
                first[field] = slot
        events.append(dict(slot=slot, i=row["i"], sensor=row["sensor"], copy=pending,
                           sent=row["sent"], alternative=sent, **event))
        if first["choice"] is not None:
            require(first["drive"] is not None and first["spikes"] is not None,
                    "physical choice without a changed drive and motor response")
            break
        pending = sent
    require(events, "empty history")
    return dict(windows=len(events), first=first, events=events,
                first_motor_tick=None if first["spikes"] is None else events[first["spikes"]]["ticks"][0])


def quiet_check(trials):
    """Condition only on the recorded success. All seven intended windows remain in the denominator."""
    eligible = [t for t in trials if t["both"]]
    events = [e for t in eligible for e in t["events"][10:]]
    require(all(not e["sent"] for e in events), "extra recorded key after a correct answer")
    return dict(planned=len(eligible)*7, reached=len(events),
                quiet_only=sum(e["replay"]["quiet"] and not e["replay"]["proposed"] for e in events),
                inhibited=sum(e["replay"]["inhibition"] for e in events),
                no_spikes=sum(not e["replay"]["spikes"] for e in events),
                silent=sum(not e["alternative"] for e in events),
                identical=sum(e["same_measurements"] for e in events))

def identity(parent, tag):
    folder = parent/tag
    study = read(folder/"study.json")
    course = digest(parent/"H248/course.nvm")
    require(study["study"] == tag and study["parent"]["tick"] == START and
            study["parent"]["last_action"] == [] and
            study["parent"]["sha256"] == study["artifacts"]["course.nvm"] ==
            digest(folder/"course.nvm") == course and
            study["artifacts"]["joined"] == digest(folder/"joined"), "observer identity")
    return study


def episode(rows, run, label, spec, trial, part, course):
    """Labels only check pairing in the archive and never enter the observer."""
    pair, task, canonical, spaces = spec
    expected = PAIRS[pair][1][0].lower() if canonical == 38 else PAIRS[pair][0][-1]
    require((label["trial"], label["episode"], tuple(label["pair"]), label["task"], label["expected"],
             label.get("canonical", task), label.get("spaces", spaces)) ==
            (trial, part, PAIRS[pair], task, expected, canonical, spaces), "wrong case")
    require((run["arm"], run["part"], run["first"], run["count"], run["previous"], run["binary"],
             run["tick"], run["old"], run["before"], run["save"]) ==
            ("joined", part, trial*17, 17, [], "joined", START, "course.nvm", course,
             f"tests/states/joined-{part}.nvm"), "checkpoint provenance")
    batch = rows[trial*17:trial*17+17]
    require(len(batch) == 17 and all(
        (r["trial"], r["episode"], r["arm"], r["slot"], r["task"], r["net"]["start"], r["net"]["end"]) ==
        (trial, part, "joined", s, 8 if s < 9 else task, (START+TICKS*s)*10000+1, (START+TICKS*(s+1))*10000)
        for s,r in enumerate(batch)), "task timeline")
    return batch


def run(parent, tag, tmp):
    shifted_guest = tag == "H255"
    source, observer = parent/tag, parent/("H252" if shifted_guest else "H254")
    study = identity(parent, tag)
    other = identity(parent, observer.name)
    base = "H254" if shifted_guest else "H252"
    require(study["artifacts"]["joined"] == identity(parent, base)["artifacts"]["joined"]
            != other["artifacts"]["joined"], "wrong pair of programs")
    runs, audit, rows = archive(source, "tests")
    cases = audit["arms"]["joined"]["trials"]
    plan = design(tag)
    offset = 8 if tag == "H249" else 0
    require(len(runs) == audit["trials"] == offset+len(plan) and len(rows) == audit["windows"] == len(runs)*17
            and audit["manifest_sha256"] == digest(source/"tests/meta.json"), "incomplete trials")
    binary, start = observer/"joined", observer/"course.nvm"
    frame, save = tmp/"sensor.ppm", tmp/"replayed.nvm"
    trials, peak = [], 0
    for part, (spec, state, label) in enumerate(zip(plan, runs[offset:], cases, strict=True)):
        j = part+offset
        batch = episode(rows, state, label, spec, j, part, other["parent"]["sha256"])
        target = source/state["save"]
        require(digest(target) == state["after"] == audit["endpoints"][state["save"]]["sha256"]
                and digest(binary) == other["artifacts"]["joined"] and digest(start) == state["before"],
                "changed files")
        check = budget(tmp, N, study["dims"], peak)
        with process(binary, N, start, save, expected_tick=START) as (info, query):
            def observe(sensor, pending):
                journal.restore_frame(source/"tests", sensor, frame)
                return query(frame, pending)
            detail = prefix(batch, observe, shifted_guest=shifted_guest)
        require(info["peak"] < check["reserve"], "unexpected memory peak")
        peak = max(peak, info["peak"])
        complete = detail["first"]["choice"] is None
        endpoint = digest(save)
        save.unlink()
        trials.append(dict(trial=j, pair=label["pair"], task=spec[1], canonical=spec[2], spaces=spec[3],
                           expected=label["expected"], both=label["both"], recorded_state=state["after"],
                           replay_state=endpoint, same_end=endpoint == state["after"] if complete else None,
                           **detail))
        print(tag, j, detail["windows"], detail["first"], flush=True)
    return dict(study=digest(source/"study.json"), audit=digest(source/"tests/audit.json"),
                observer=observer.name, build=digest(observer/"study.json"), program=digest(binary),
                peak=peak, windows=sum(t["windows"] for t in trials), trials=trials, quiet=quiet_check(trials))


def measure(parent, out, regression):
    out.mkdir(exist_ok=True, mode=0o700)
    require(not out.is_symlink() and out.is_dir(), "private directory")
    path = out/("regression.json" if regression else "results.json")
    require(not path.exists() and not path.is_symlink(), "preserve previous results")
    tags = ("H249", "H252") if regression else ("H255",)
    result = dict(protocol="H256", plan=digest(Path(__file__).with_name("H256.md")),
                  source=digest(Path(__file__)), course=digest(parent/"H248/course.nvm"))
    with TemporaryDirectory(dir=out) as name:
        for tag in tags:
            result[tag] = run(parent, tag, Path(name))
    with path.open("x") as handle:
        handle.write(journal.compact(result))
    print(path.name, digest(path))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("--regression", action="store_true", help="H254 on H249 and H252, instead of H252 on H255")
    args = cli.parse_args()
    root = args.archive.resolve()
    memory_limit(100_000_000)
    measure(root, root/"H256", args.regression)
