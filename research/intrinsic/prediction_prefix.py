"""H218. Replay the two H211 clean Show paths only as far as H217 can follow them.

python -B -m intrinsic.prediction_prefix "$INTR/H217" "$INTR/setup-H218/results.json"
Run in an 8 GiB cgroup with swap disabled. No guest or H217 test image is used.
"""
import argparse
from itertools import combinations
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import anticipation_study as lab
from .audit import require
from .hundred import budget, process
from .hundred_controls import memory_limit
from .terminal_audit import COMMANDS, N, PORTS, TICKS


def examples(rows):
    """The four demonstrations of each task must have identical sensor sequences."""
    groups = {}
    require(len(rows) == 48, "course length")
    for start in range(0, len(rows), 6):
        group = rows[start:start+6]
        task = group[0]["task"]
        require(task in (8, 9), "only H211 Show")
        goal = COMMANDS[task % 2]
        for j, row in enumerate(group):
            require(row["arm"] == "clean" and row["role"] == "observe" and row["task"] == task
                    and row["slot"] == j and row["trial"] == group[0]["trial"]
                    and row["external"] == goal[j:j+1] and not row["sent"] and not row["executed"]
                    and (not j or group[j-1]["after"] == row["image"]), "H211 clean trajectory")
        require(group[len(goal)]["sensor"] == group[-1]["sensor"], "unstable post-Enter image")
        groups.setdefault(task, []).append(group)
    require(set(groups) == {8, 9} and all(len(g) == 4 for g in groups.values()), "Show balance")
    for g in groups.values():
        require(len({tuple(r["sensor"] for r in seq) for seq in g}) == 1, "distinct Show views")
    return {task:g[0] for task, g in groups.items()}


def prefix(group, observe):
    """Only the current sensor reference and actual previous key reach observe."""
    trace = []
    previous = []
    matched = 0
    for slot, row in enumerate([group[0], *group]):
        result = observe(row["sensor"], previous)
        keys = result["keys"]
        require(keys == [] or (len(keys) == 1 and keys[0] in PORTS), "invalid key")
        expected = row["external"] if slot else None
        role = "preview" if not slot else ("own" if expected else "after_enter")
        trace.append(dict(result, slot=slot, i=row["i"], role=role, sensor=row["sensor"],
                          executed=previous, expected=expected))
        if not slot:
            continue
        if not expected:
            require(previous == ["ret"], "only first post-Enter window")
            return dict(trace=trace, matched=matched, complete=True, after=keys,
                        stop="extra" if keys else "quiet")
        if keys != expected:
            return dict(trace=trace, matched=matched, complete=False, after=None,
                        stop="wrong" if keys else "pause")
        previous = keys
        matched += 1
    raise ValueError("missing post-Enter window")


def motor(net, previous, relay):
    """Rank the channels independently from impulses. Relay arrivals are separate."""
    bins = net["bins"]
    require(len(bins) == TICKS, "motor duration")
    for t,b in enumerate(bins):
        require(b["copy"] == [t == 0 and previous == [k] for k in PORTS]
                and b["relay"] == [int(p in relay and 1 <= t <= 8) for p in range(len(PORTS))]
                and len(b["motor"]) == len(b["motor_arrivals"]) == len(PORTS)
                and all(v in (0, 1) for v in b["motor"])
                and b["increase"] == b["decrease"] == b["movement"] == 0, "copy, relay or learning")
    rank, channels = [], {}
    for p,key in enumerate(PORTS):
        events = [t for t,b in enumerate(bins) if b["motor"][p]]
        arrivals = [b["motor_arrivals"][p] for b in bins]
        first = events[0] if events else TICKS
        score = (len(events), -first, sum(arrivals))
        rank.append(score)
        channels[key] = dict(count=score[0], first=first if events else None, arrivals=score[2],
                             spikes=events, core=arrivals, relay=[t for t,b in enumerate(bins) if b["relay"][p]])
    best = max(rank)
    keys = [PORTS[rank.index(best)]] if best[0] and rank.count(best) == 1 else []
    require(net["motor"] == [s[0] for s in rank] and net["keys"] == keys, "motor decision")
    for score, channel in zip(rank, channels.values(), strict=True):
        channel["rank"] = 1+sum(s > score for s in rank)
    return channels


def window(net, arm, previous, tick, layer, inputs):
    p, local = net["prediction"], net["local"]
    expected = lab.predict(layer,inputs,arm,local["fired"])
    require(net["start"] == 10000*tick+1 and net["end"] == 10000*(tick+TICKS)
            and all(p[k] == v for k,v in expected.items()) and p["changes"] == [0]*4
            and local["up"] == local["down"] == local["formed"] == local["removed"] == 0,
            "H216 prediction or frozen state")
    return dict(keys=net["keys"], prediction=p, tick=tick, local=local,
                channels=motor(net,previous,p["relay"]))


def common_history(cases):
    """Compare only windows with the same prior choices and input."""
    comparisons = []
    for a,b in combinations(cases, 2):
        if a["task"] != b["task"]:
            continue
        count = 0
        for left,right in zip(a["trace"], b["trace"]):
            require(all(left[k] == right[k] for k in ("executed","sensor","tick","local"))
                    and all(left["channels"][k]["core"] == right["channels"][k]["core"] for k in PORTS)
                    and all(left["prediction"][f] == right["prediction"][f] for f in
                            ("active","familiar","excite","optical")), "unequal upstream history")
            count += 1
        comparisons.append(dict(task=a["task"], arms=[a["arm"],b["arm"]], windows=count))
    return comparisons


def measure(root, tmp):
    study = lab.build.verify(root)
    course = lab.course(root)
    source,rows = lab.teaching(root)
    groups = examples(rows)
    layer,_,batch = lab.frozen_course(root)
    lab.check_header(root/"course.nvm",layer)
    inputs = {r["sensor"]:v["pooled"] for r,v in zip(rows,batch,strict=True)}
    frame = tmp/"screen.ppm"
    peak = 0
    cases = []
    for arm in lab.TEST:
        for task,group in groups.items():
            require(course["endpoint"]["sha256"] == journal.fingerprint(root/"course.nvm")
                    and study["artifacts"][arm] == journal.fingerprint(root/arm), "changed H217 state")
            guard = budget(tmp, N, study["dims"], peak)
            with process(root/arm,N,root/"course.nvm",expected_tick=lab.END) as (info,query):
                tick = lab.END
                def observe(sensor, previous):
                    nonlocal tick
                    journal.restore_frame(source,sensor,frame)
                    net = query(frame, previous)
                    result = window(net,arm,previous,tick,layer,inputs[sensor])
                    tick += TICKS
                    return result
                case = prefix(group,observe)
            peak = max(peak,info["peak"])
            require(peak < guard["reserve"], "unexpected memory")
            cases.append(dict(arm=arm,task=task,**case))
            print(arm,task,case["matched"],case["stop"],[v["keys"] for v in case["trace"]],flush=True)
    return dict(protocol="H218", plan=journal.fingerprint(Path(__file__).with_name("H218.md")),
                source=journal.fingerprint(Path(__file__)), study=course["study"],
                course=journal.fingerprint(root/"course.json"), start=course["endpoint"],
                training=study["training"], peak=peak, cases=cases, comparisons=common_history(cases))


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    root,output=args.archive.resolve(),args.output.resolve()
    require(root.name=="H217" and not args.output.is_symlink() and not output.exists()
            and output.parent==root.parent/"setup-H218","private output")
    memory_limit(100_000_000)
    output.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        result=measure(root,Path(tmp))
    with output.open("x") as f:
        f.write(journal.compact(result))
    print(journal.fingerprint(output))
