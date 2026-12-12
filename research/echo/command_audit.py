"""E7. Verify the archived device stream, synaptic changes and frozen replays offline."""
import argparse
from collections import Counter, defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import json
import math
from pathlib import Path
import random
import struct
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops
from observatory import journal
from .audit import require, verify_actions as parent_actions
from .run import BINARY, KEYS, circuit
from .sequence import pulses
from .sequence_audit import COPY, check_port
from .transfer_audit import FROZEN, WINDOW, archive, camera, restore

WORDS = ("ls", "pwd", "zq", "vjk")
PHASES = ("home", "usr", "var")
SNAPSHOTS = ("large", "eSevenUsr", "eSevenVar")
SLOTS = 6
CALIBRATION = 208
PRACTICE = 160
PORTS = 27
MOTOR = COPY+PORTS
EXTRA = MOTOR+PORTS
WIDTH = 4096
WIRING = 91
FIXED = PORTS+3*WIDTH


def keyboard(layout):
    require(layout in ("normal", "reverse"), "unknown layout")
    return (*KEYS[::1 if layout == "normal" else -1], "ret")


def select(drive):
    require(len(drive) == PORTS and all(math.isfinite(v) for v in drive), "invalid motor potentials")
    peak = max(drive)
    return drive.index(peak) if peak > 0.25 and drive.count(peak) == 1 else None


def schedule(seed):
    """Regenerate the external presentation and targets independently."""
    rng = random.Random(seed)
    pairs = [(a, b) for word in WORDS for a, b in zip(word, (*word[1:], "ret"))]
    for epoch in range(8):
        for trial, pair in enumerate(rng.sample(pairs, len(pairs))):
            for slot, letter in enumerate(pair):
                yield "practice", epoch*len(pairs)+trial, slot, letter, (600, WINDOW-600)[slot]
    for phase in PHASES:
        for epoch in range(2):
            for trial, word in enumerate(rng.sample(WORDS, len(WORDS))):
                target = (*word, "ret") + (None,)*(SLOTS-len(word)-1)
                for slot, letter in enumerate(target):
                    yield phase, epoch*len(WORDS)+trial, slot, letter, WINDOW


def f32(value):
    return struct.unpack("<f", struct.pack("<f", value))[0]


@lru_cache(maxsize=16384)
def update(w, confirmed):
    """NERVA soft bounds, with the binary32 rounding points of the simulator."""
    room = f32(1-w) if confirmed else w
    if room == 0:
        return w
    amount = f32(0.16 if confirmed else 0.0004)
    step = f32(room*f32(-math.expm1(-f32(amount/room))))
    if not confirmed and step >= w:
        return f32(w*math.exp(-amount/w))
    return f32(w+step if confirmed else w-step)


def reconstruct(nets):
    """Derive every plastic connection solely from the observed presynaptic spikes.

    Conduction takes 10 us both for the observation and the candidate.
    A copy confirms older arrivals strictly less than 800 us away. Changes
    to a confirmed or missed arrival take effect at the next arrival.
    """
    recent, outgoing = deque(), defaultdict(dict)
    for i, net in enumerate(nets):
        formed = increased = decreased = 0
        movement = 0.0
        for t, source in sorted(net["spikes"]):
            while recent and recent[0][0]+800 <= t:
                recent.popleft()
            if COPY <= source < MOTOR:
                target = source-COPY
                for when, cell in recent:
                    if when == t:
                        continue
                    edges = outgoing[cell]
                    formed += target not in edges
                    value, last, _ = edges.get(target, (0.0, None, False))
                    edges[target] = (value, last, True)
            for target, (value, last, confirmed) in outgoing[source].items():
                if last is not None and t-last >= 800:
                    after = update(value, confirmed)
                    movement += abs(f32(after-value))
                    increased += after > value
                    decreased += after < value
                    value = after
                outgoing[source][target] = (value, t, False)
            recent.append((t, source))
        require((formed, 0, increased, decreased) ==
                tuple(net[k] for k in ("formed", "removed", "increase", "decrease"))
                and math.isclose(net["movement"], movement, rel_tol=0, abs_tol=1e-8),
                f"local weight update differs at step {i}")
    return {(source, target): val[0] for source, links in outgoing.items() for target, val in links.items()}


def fixed_inputs(wiring=WIRING, width=WIDTH):
    """Reconstruct the directed projection from the ordered SplitMix64 draws."""
    mask = (1 << 64)-1
    for target in range(PORTS, PORTS+width):
        chosen = set()
        while len(chosen) < 3:
            wiring = (wiring+0x9E3779B97F4A7C15) & mask
            z = ((wiring ^ (wiring >> 30))*0xBF58476D1CE4E5B9) & mask
            z = ((z ^ (z >> 27))*0x94D049BB133111EB) & mask
            z ^= z >> 31
            if z >= (1 << 64) % PORTS and z % PORTS not in chosen:
                chosen.add(z % PORTS)
                yield COPY+z%PORTS, target, f32(0.92 if len(chosen) == 1 else 0.84)


def detectors():
    """Only a weak pulse followed by the strong pulse reaches threshold at 600 us."""
    incoming = defaultdict(list)
    for source, target, _ in fixed_inputs():
        incoming[MOTOR+target].append(source-COPY)
    cells = defaultdict(list)
    for cell, (strong, a, b) in incoming.items():
        cells[a, strong].append(cell)
        cells[b, strong].append(cell)
    return cells


def graph(binary, path, nets, pairs):
    """Verify all fixed inputs and exact initial or learned plastic weights."""
    inspected = json.loads(subprocess.check_output([binary, "--inspect", path]))
    require(inspected["next"] == nets[-1]["end"]+1, "wrong saved model time")
    fixed, learned = {}, {}
    for source, target, weight, plastic, delay in inspected["edges"]:
        edges = learned if plastic else fixed
        require(type(plastic) is bool and delay == 10 and (source, target) not in edges
                and 0 <= weight <= 1, "invalid or duplicate synapse")
        edges[source, target] = weight
    expected = {(COPY+i, i):f32(0.1) for i in range(PORTS)}
    expected.update({(s,t):v for s,t,v in fixed_inputs()})
    require(expected == fixed, "incorrect directed wiring or fixed motor anchors")
    require(learned == reconstruct(nets), "saved synapses differ from spike-derived weights")
    routes = {(source-COPY, target):v for (source,target),v in learned.items() if COPY <= source < MOTOR}
    require(set(routes) == pairs and all(w > 0 for w in routes.values()), "unexplained motor routes")
    require(all(s < MOTOR for s, _ in learned), "unexpected learned context output after pair practice")
    return dict(fixed=len(fixed), plastic=len(learned), visual=len(learned)-len(routes),
                routes=[dict(source=s, target=t, weight=w) for (s,t),w in sorted(routes.items())])


def verify_actions(events, rows, clock, plan):
    """Match every press and release to exactly one recorded interval."""
    cursor, last = 0, clock
    counts, enters = Counter(), Counter()

    def event(kind, origin, values, lower, upper):
        nonlocal cursor, last
        require(cursor < len(events), "missing device event")
        e = events[cursor]
        require((e["type"], e["origin"], e["values"]) == (kind, origin, values) and
                type(e["t"]) is int and last <= e["t"] and lower <= e["t"] <= upper,
                f"unexplained device event {cursor}")
        last = e["t"]
        cursor += 1

    def tap(origin, keys, lower, upper):
        event("keys", origin, keys, lower, upper)
        event("keys", origin, [], last+1, upper)
        counts[origin] += 1
        if keys == ["ret"]:
            enters[origin] += 1

    for keys in (["alt","f2"], ["ctrl","a"], *([k] for k in "mousepad"), ["ret"]):
        tap("extern", keys, clock, rows[0]["t"])
    previous = clock
    snapshots = dict(zip(PHASES, SNAPSHOTS, strict=True))
    for row, (phase, trial, slot, letter, _) in zip(rows, plan, strict=True):
        t, seen, decided, ready, captured, sampled = [row[k] for k in
            ("t", "seen", "decided", "ready", "captured", "sampled")]
        require(previous <= t <= seen <= decided <= captured <= sampled, "wrong measurement order")
        if phase == "practice":
            require(ready == t and row["sent"] == letter, "wrong demonstration")
            tap("demonstration", [letter], t, seen)
            if slot == 1:
                tap("extern", ["ctrl","a"], captured, sampled)
                tap("extern", ["backspace"], captured, sampled)
        else:
            require(decided <= ready <= captured, "response before decision")
            if not slot:
                if not trial:
                    event("snapshot", "extern", [snapshots[phase]], previous, t)
                tap("extern", [letter], t, seen)
                tap("extern", ["backspace"], decided, ready)
            if row["sent"] is not None:
                tap("neuronal", [row["sent"]], ready, captured)
            if slot == SLOTS-1:
                tap("extern", ["ctrl","u"], captured, sampled)
                tap("extern", ["ctrl","l"], captured, sampled)
        previous = sampled
    require(cursor == len(events), "unaccounted device input")
    return dict(events=cursor, taps=counts, enter=enters, snapshots=snapshots)


def check_rows(rows, meta, table, plan):
    require(len(rows) == PRACTICE+len(PHASES)*8*SLOTS, "incomplete E7 recording")
    require([i for i in range(1,len(rows)) if rows[i]["pid"] != rows[i-1]["pid"]] == [PRACTICE]
            and meta["restart_at"] == PRACTICE, "incorrect restart")
    start = CALIBRATION*WINDOW+1
    pairs = detectors()
    for i, (row, (phase, trial, slot, key, span)) in enumerate(zip(rows, plan, strict=True)):
        issue = f"E7 row {i}"
        practice = phase == "practice"
        net = row["net"]
        require((row["i"], row["phase"], row["trial"], row["slot"], row["expected"]) ==
                (i, phase, trial, slot, None if practice else key), issue+" presentation")
        require((net["start"], net["end"]) == (start, start+span-1), issue+" simulation clock")
        start += span
        if practice or not slot:
            require((row["input_start"], row["input_end"]) == (row["t"], row["seen"]), issue+" cue timing")
        else:
            prev = rows[i-1]
            require((row["before"], row["after"], row["input_start"], row["input_end"]) ==
                    (prev["base"], prev["answer"], prev["ready"], prev["captured"]), issue+" feedback images")
        peak = select(net["drive"])
        check_port(net["choice"], peak, issue+" winner")
        port = table.index(key) if practice else peak
        copy = port if practice else rows[i-1]["port"] if slot else None
        check_port(row["copy"], copy, issue+" feedback")
        check_port(row["port"], port, issue+" port")
        require(row["sent"] == (None if port is None else table[port]), issue+" physical key")
        require(net["neurons"] == EXTRA+WIDTH and net["hidden"] == WIDTH and
                len(net["edges"]) == PORTS and net["synapses"] == FIXED+sum(net["edges"]) and
                net["context_edges"] == 0, issue+" topology")
        active = net["active"]
        require(active == sorted(set(active)) and len(active) <= 80 and all(0 <= c < COPY for c in active),
                issue+" sensor indices")
        copies = [(t,c) for t,c in net["spikes"] if COPY <= c < EXTRA]
        require(copies == ([] if copy is None else [(net["start"], COPY+copy)]), issue+" copy spike")
        if practice:
            require(row["base"] == row["before"], issue+" demonstration base")
            visual, added = [], []
            if slot:
                # Both delayed images arrive in the second window. The
                # 1000 us refractory period suppresses overlapping sensors.
                prior = rows[i-1]
                older = prior["net"]
                visual = [(older["start"]+8000,c) for c in older["active"]]
                visual.extend((net["start"]+8000,c) for c in set(active)-set(older["active"]))
                added = [(net["start"]+10,c) for c in pairs[prior["copy"], copy]]
            require(sorted(map(tuple,net["spikes"])) == sorted(visual+added+copies), issue+" practice spikes")
        else:
            require(all(net[k] == 0 for k in FROZEN) and all(net[k] == rows[PRACTICE-1]["net"][k]
                    for k in ("edges", "synapses", "routes")), issue+" plasticity")
            spikes = sorted((t,c) for t,c in net["spikes"] if c < COPY)
            when = net["start"]+(8000 if copy is not None else 0)
            require(spikes == [(when,c) for c in active], issue+" visual spike timing")
            require(not any(c >= EXTRA for _,c in net["spikes"]), issue+" isolated context spike")


def visual_change(before, after):
    """Recompute the signed 24² receptor response to the entire RGB change."""
    with Image.open(before) as a, Image.open(after) as b:
        box = ImageChops.difference(a,b).getbbox()
        if box is None:
            return dict(changed=0, box=None, sensors=[])
        old, new = a.crop(box), b.crop(box)
        changes = []
        mass = sx = sy = 0.
        changed = 0
        first = struct.iter_unpack("BBB", old.tobytes())
        second = struct.iter_unpack("BBB", new.tobytes())
        for i, (p,q) in enumerate(zip(first, second, strict=True)):
            if p == q:
                continue
            changed += 1
            v = .2126*(q[0]-p[0]) + .7152*(q[1]-p[1]) + .0722*(q[2]-p[2])
            if abs(v) < 1:
                continue
            x, y = box[0]+i%old.width+.5, box[1]+i//old.width+.5
            changes.append((x,y,v))
            mass += abs(v)
            sx += x*abs(v)
            sy += y*abs(v)
    if not mass:
        return dict(changed=changed, box=box, sensors=[])
    cx, cy = sx/mass, sy/mass
    moment = 0.
    for x,y,v in changes:
        moment += ((x-cx)*(x-cx)+(y-cy)*(y-cy))*abs(v)
    scale = 6/max(1., math.sqrt(moment/mass))
    grid = [0.]*(24*24)
    for x,y,v in changes:
        u, r = (x-cx)*scale+11.5, (y-cy)*scale+11.5
        for j in (math.floor(r), math.floor(r)+1):
            for i in (math.floor(u), math.floor(u)+1):
                if 0 <= i < 24 and 0 <= j < 24:
                    grid[j*24+i] += v*(1-abs(u-i))*(1-abs(r-j))
    strengths = []
    for y in range(1,23):
        for x in range(1,23):
            i = 24*y+x
            value = grid[i]-.25*(grid[i-1]+grid[i+1]+grid[i-24]+grid[i+24])
            if abs(value)>1e-6:
                strengths.append((i+576*(value<0),abs(value)))
    strengths.sort(key=lambda pair:-pair[1])
    return dict(changed=changed, box=box, sensors=sorted(c for c,_ in strengths[:80]))


def pixels(rows, images):
    """Separate evidence of a changed image from interpretation of shell output."""
    counts, exposures = defaultdict(Counter), []
    for i, r in enumerate(rows):
        c = counts[r["phase"]]
        c["observations"] += 1
        changed = r["answer"] != r["base"]
        c["changed"] += changed
        c["change_at_rest"] += changed and r["sent"] is None
        c["unchanged_after_key"] += not changed and r["sent"] is not None
        if r["phase"] == "practice":
            c["stable_demonstration"] += r["after"] == r["answer"]
            continue
        if r["slot"] == 0:
            c["cues"] += 1
            c["cue_removed"] += r["before"] == r["base"]
            c["same_as_cue"] += r["after"] == r["answer"]
        if r["sent"] != "ret":
            continue
        change = visual_change(images[r["base"]], images[r["answer"]])
        sent_back = r["slot"] < SLOTS-1
        if sent_back:
            next_row = rows[i+1]
            require(next_row["net"]["active"] == change["sensors"], f"Enter visual response at row {i}")
        c["submissions"] += 1
        c["visible_feedback"] += sent_back and bool(change["sensors"])
        exposures.append(dict(row=i, phase=r["phase"], trial=r["trial"], before=r["base"],
                              after=r["answer"], feedback_row=i+1 if sent_back else None, **change))
    return dict(by_phase=dict(counts), submissions=exposures)


def score(plan, responses):
    """Distinguish a matching sequence from an interpreted shell result."""
    require(len(plan) == len(responses) == len(PHASES)*8*SLOTS, "incomplete probes")
    summary = {}
    for phase in PHASES:
        totals, by_word, trials = Counter(), Counter(), []
        for i in range(0,len(responses),SLOTS):
            if plan[i][0] != phase:
                continue
            goal = [r[3] for r in plan[i:i+SLOTS]]
            reply = responses[i:i+SLOTS]
            enter = goal.index("ret")
            word = "".join(goal[:enter])
            match = reply == goal
            by_word[word] += match
            totals.update(dict(trials=1, exact=int(match), first=int(reply[0] == goal[0]),
                               submissions=reply.count("ret"), single_enter=int(reply.count("ret") == 1),
                               enter_on_time=int(reply[enter] == "ret"),
                               quiet_tail=int(not any(reply[enter+1:]))))
            trials.append(dict(trial=plan[i][1], word=word, response=reply, exact=match))
        require(Counter(t["word"] for t in trials) == {w:2 for w in WORDS}, "missing repetitions")
        summary[phase] = dict(totals, by_word=dict(by_word), passed=all(by_word[w] == 2 for w in WORDS),
                              paths=trials)
    return summary


def calibrate(binary, path, prior, images):
    nets = []
    with circuit(binary, ports=PORTS, width=(WIDTH,WIRING,300), asymmetric=True, depression=0.0004,
                 save=path, save_at=CALIBRATION) as (query, _):
        for row in prior[:CALIBRATION]:
            net = query(images[row["before"]], images[row["after"]], row["port"])
            require(net["drive"][-1] == 0 and net["edges"][-1] == 0, "Enter was already active")
            old = dict(net, drive=net["drive"][:-1], edges=net["edges"][:-1],
                       neurons=net["neurons"]-WIDTH-2, synapses=net["synapses"]-3*WIDTH-1)
            require(old == row["net"], f"E2a calibration divergence at {row['i']}")
            nets.append(net)
    return nets


def practice(binary, initial, dest, training, images, interval):
    replayed = []
    with pulses(binary, initial, save=dest, context=True) as (query, _):
        for r in training:
            span = WINDOW-interval if r["slot"] else interval
            net = query(images[r["before"]], images[r["after"]], r["port"], span)
            if interval == 600:
                require(net == r["net"], f"demonstration replay differs at {r['i']}")
            replayed.append(net)
    return replayed


def probe(query, rows, images, table, live):
    """Feed back only each arm's own last output. Never send a replay key."""
    response, previous = [], None
    for r in rows:
        copy = previous if r["slot"] else None
        before = images[r["before"]]
        after = before if r["slot"] and copy is None else images[r["after"]]
        net = query(before, after, copy, WINDOW)
        if live:
            require(net == r["net"], f"frozen replay differs at {r['i']}")
        require(all(net[k] == 0 for k in FROZEN), "plastic replay")
        previous = select(net["drive"])
        check_port(net["choice"], previous, "replay choice")
        response.append(None if previous is None else table[previous])
    return response


def retained(binary, state, old, images, table):
    require(len(old) == 52, "need 52 prior images")
    result = defaultdict(Counter)
    with pulses(binary, state, freeze=True, context=True) as (query, _):
        for row in old:
            net = query(images[row["before"]], images[row["after"]], None, WINDOW)
            choice = select(net["drive"])
            check_port(net["choice"], choice, "retention readout")
            require(all(net[k] == 0 for k in FROZEN), "retention altered weights")
            sent = None if choice is None else table[choice]
            result[row["phase"]].update(dict(trials=1, correct=int(sent == row["expected"]),
                                              changed=int(sent != row["sent"]), enter=int(sent == "ret")))
    return dict(result)


def replay(binary, meta, table, work, prior, old_images, rows, images, plan):
    initial, learned, late = [work/(s+".nvm") for s in ("initial","learned","late")]
    calibration = calibrate(binary, initial, prior, old_images)
    require(journal.fingerprint(initial) == meta["initial"], "initial checksum differs")
    training, probes = rows[:PRACTICE], rows[PRACTICE:]
    active = practice(binary, initial, learned, training, images, 600)
    require(journal.fingerprint(learned) == meta["checkpoint"], "learned checksum differs")
    delayed = practice(binary, initial, late, training, images, 1200)
    pairs = {(a["copy"], b["copy"]) for a,b in zip(training[::2], training[1::2], strict=True)}
    require(len(pairs) == 10, "missing practiced pairs")
    weights = dict(initial=graph(binary, initial, calibration, set()),
                   learned=graph(binary, learned, calibration+active, pairs),
                   late=graph(binary, late, calibration+delayed, set()))

    def control(name):
        state = {"prior":initial, "late":late}.get(name, learned)
        block = name if name in ("motor","visual") else None
        with pulses(binary, state, freeze=True, context=True, block=block) as (query, _):
            responses = probe(query, probes, images, table, name == "plastic")
        return name, score(plan[PRACTICE:], responses)

    with ThreadPoolExecutor(max_workers=2) as pool:
        scores = dict(pool.map(control, ("plastic", "prior", "late", "motor", "visual")))
    rng = random.Random(meta["seed"]+991)
    scores["random"] = score(plan[PRACTICE:], [rng.choice((*table,None)) for _ in probes])
    retention = {name:retained(binary, state, prior[CALIBRATION:], old_images, table)
                 for name,state in (("initial",initial),("learned",learned))}
    return weights, scores, retention


def audit(parent, folder, binary=BINARY):
    build = journal.fingerprint(binary)
    meta, rows = archive(folder, build)
    old, prior = archive(parent, json.loads((parent/"meta.json").read_text())["binary"])
    require((meta["seed"], old["seed"], meta["layout"]) in
            ((7711,7201,"normal"), (7713,7207,"reverse")) and meta["layout"] == old["layout"]
            and meta["parent_seed"] == old["seed"] and meta["parent_journal"] == old["hashes"]["journal.jsonl"]
            and old["iso"] == meta["iso"] and old["depression"] == 0.0004 and not old.get("noise"),
            "wrong calibration archive")
    require(meta.get("command") and meta.get("context") and meta.get("sequence")
            and meta.get("asymmetric") and meta["ports"] == PORTS and not meta.get("normalize")
            and (meta["hidden"],meta["wiring"],meta["motor_tau"],meta["threshold"]) == (WIDTH,WIRING,300,.25)
            and journal.fingerprint(folder/"initial.nvm") == meta["initial"]
            and journal.fingerprint(folder/"learned.nvm") == meta["checkpoint"], "incorrect E7 state")
    parent_actions(parent, prior, old)
    plan = list(schedule(meta["seed"]))
    table = keyboard(meta["layout"])
    check_rows(rows, meta, table, plan)
    events = list(map(json.loads, (folder/"actions.jsonl").read_text().splitlines()))
    device = verify_actions(events, rows, meta["clock"], plan)
    clock = camera(folder, meta, rows)
    with TemporaryDirectory() as temp:
        work = Path(temp)
        previous = restore(parent, prior, work/"earlier")
        extra = [dict(r, before=r["base"]) for r in rows if r["base"] != r["before"]]
        images = restore(folder, rows+extra, work/"frames")
        visual = pixels(rows, images)
        weights, scores, retention = replay(binary, meta, table, work, prior, previous, rows, images, plan)
    return dict(seed=meta["seed"], layout=meta["layout"], parent_seed=old["seed"], binary=build,
                parent_journal=meta["parent_journal"], journal=meta["hashes"]["journal.jsonl"],
                initial=meta["initial"], checkpoint=meta["checkpoint"], device=device, camera=clock,
                context_spikes=sum(c >= EXTRA for r in rows[:PRACTICE] for _,c in r["net"]["spikes"]),
                replay=dict(calibration=CALIBRATION, practice=PRACTICE, tests=len(rows)-PRACTICE,
                            prior_images=len(previous), images=len(images)), weights=weights,
                pixels=visual, scores=scores, retention=retention)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--binary", type=Path, default=BINARY)
    args = parser.parse_args()
    print(journal.compact(audit(args.parent, args.folder, args.binary.resolve())))
