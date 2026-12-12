"""Reconstruct E5 practice, probes and controls offline from the E4 checkpoint."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require, winner
from .run import BINARY, KEYS
from .transfer import verify_actions as verify_parent
from .transfer_audit import FROZEN, PRACTICE, TRAIN, WINDOW, archive, camera, restore


LENGTHS = (2, 2, 2, 3, 3, 3, 3, 4, 4)
BLOCKS = ("shift", "zoom")
SLOTS = 6
REPEATS = 8
PRACTICE_ROWS = 2*REPEATS*(len(KEYS)-len(LENGTHS))
START = (TRAIN+PRACTICE)*WINDOW+1
COPY = 2*24*24
THRESHOLD = 0.25


def protocol(seed):
    """Derive every key independently of the facilitator and recorded labels."""
    rng = random.Random(seed)
    remaining = iter(rng.sample(KEYS, len(KEYS)))
    chains = ["".join(next(remaining) for _ in range(n)) for n in LENGTHS]
    pairs = [chain[i:i+2] for chain in chains for i in range(len(chain)-1)]
    practice = [pair for _ in range(REPEATS) for pair in rng.sample(pairs, len(pairs))]
    suffixes = {k: chain[i:] for chain in chains for i, k in enumerate(chain)}
    tests = {phase: [suffixes[k] for k in rng.sample(KEYS, len(KEYS))] for phase in BLOCKS}
    return chains, practice, tests


def trials(practice, tests):
    for trial, pair in enumerate(practice):
        for slot, letter in enumerate(pair):
            yield "practice", trial, slot, letter, (600, WINDOW-600)[slot]
    for phase in BLOCKS:
        for trial, suffix in enumerate(tests[phase]):
            for slot in range(SLOTS):
                yield phase, trial, slot, suffix[slot] if slot < len(suffix) else None, WINDOW


def select(drive, threshold=THRESHOLD):
    index = winner(drive)
    return index if index is not None and drive[index] > threshold else None


def check_port(actual, expected, issue):
    require(type(actual) is type(expected) and actual == expected, issue)


def check_spikes(net, copy, previous, first, issue):
    """Practice slot zero schedules its visual volley in slot one."""
    start = net["start"]
    active = set(net["active"])
    require(len(active) == len(net["active"]) and all(0 <= cell < COPY for cell in active),
            issue+" sensor set")
    copies = [(t, c) for t, c in net["spikes"] if c >= COPY]
    require(copies == ([] if copy is None else [(start, COPY+copy)]), issue+" motor feedback spike")
    visual = [(t, c) for t, c in net["spikes"] if c < COPY]
    if first:
        require(not visual, issue+" premature visual volley")
        return
    expected = {(start+(8000 if copy is not None else 0), c) for c in active}
    optional = set()
    if previous is not None:
        # A cell driven twice only 600 µs apart can still be refractory.
        prior = set(previous["active"])
        expected.update((previous["start"]+8000, c) for c in prior)
        optional = {(start+8000, c) for c in active & prior}
    require(len(set(visual)) == len(visual) and expected-optional <= set(visual) <= expected,
            issue+" visual spike timing")


def check_rows(rows, meta, parent, table, practice, tests):
    require(len(rows) == PRACTICE_ROWS+len(BLOCKS)*len(KEYS)*SLOTS, "incomplete E5 trial")
    changes = [i for i in range(1, len(rows)) if rows[i]["pid"] != rows[i-1]["pid"]]
    require(changes == [PRACTICE_ROWS] and meta["restart_at"] == PRACTICE_ROWS, "E5 restart boundary")
    require(meta["threshold"] == THRESHOLD, "unexpected E5 decision threshold")
    last, start = meta["clock"], START
    for i, (row, plan) in enumerate(zip(rows, trials(practice, tests), strict=True)):
        phase, trial, slot, letter, span = plan
        issue = f"E5 row {i}"
        learning = phase == "practice"
        require((row["i"], row["phase"], row["trial"], row["slot"], row["expected"]) ==
                (i, phase, trial, slot, None if learning else letter), issue+" sequence order")
        times = [row[k] for k in ("t", "seen", "decided", "captured", "sampled")]
        require(all(type(t) is int for t in times) and times == sorted(times) and last <= times[0],
                issue+" observation timing")
        if learning or not slot:
            require((row["input_start"], row["input_end"]) == (row["t"], row["seen"]),
                    issue+" stimulus timing")
        else:
            prior = rows[i-1]
            require((row["input_start"], row["input_end"]) == (prior["ready"], prior["captured"])
                    and (row["before"], row["after"]) == (prior["base"], prior["answer"]),
                    issue+" feedback images or timing")
        require(row["ready"] == row["t"] if learning else row["decided"] <= row["ready"] <= row["captured"],
                issue+" response timing")
        last = times[-1]
        net = row["net"]
        require(net["start"] == start and net["end"] == start+span-1, issue+" model clock")
        start += span
        choice = select(net["drive"])
        check_port(net["choice"], choice, issue+" visual or motor response")
        port = table.index(letter) if learning else choice
        copy = port if learning else rows[i-1]["port"] if slot else None
        check_port(row["copy"], copy, issue+" action feedback")
        check_port(row["port"], port, issue+" device port")
        check_spikes(net, copy, rows[i-1]["net"] if learning and slot else None, learning and not slot, issue)
        require(row["sent"] == (None if port is None else table[port]), issue+" physical key")
        require(net["neurons"] == parent["neurons"] and
                net["synapses"] == parent["synapses"]+net["formed"]-net["removed"], issue+" growth")
        if learning:
            require(row["base"] == row["before"] and row["answer"] == row["after"],
                    issue+" practice images")
            parent = net
        else:
            require(all(net[k] == 0 for k in FROZEN) and
                    all(net[k] == parent[k] for k in ("synapses", "edges", "routes")), issue+" plasticity")
            if slot and copy is None:
                require(row["before"] == row["after"], issue+" unexpected stimulus at rest")


def pixels(rows):
    counts = {phase: Counter() for phase in ("practice", *BLOCKS)}
    for i, r in enumerate(rows):
        c = counts[r["phase"]]
        changed = r["answer"] != r["base"]
        c["observations"] += 1
        c["visible_change"] += changed
        c["key_effect_disagreement"] += changed != (r["sent"] is not None)
        if r["slot"]:
            c["transitions"] += 1
            c["view_retained"] += r["base"] == rows[i-1]["answer"]
        elif r["phase"] != "practice":
            c["initial_prompts"] += 1
            c["prompt_removed"] += r["before"] == r["base"]
            c["first_matches_prompt"] += r["answer"] == r["after"]
            c["first_key_pixel_disagreement"] += (r["answer"] == r["after"]) != (r["sent"] == r["expected"])
    return counts


def score(tests, commands):
    """Score positions, including all idle intervals. A dash means no key."""
    require(len(commands) == len(BLOCKS)*len(KEYS)*SLOTS, "wrong response count")
    out = {}
    offset = 0
    for phase in BLOCKS:
        totals, lengths, starts = Counter(), defaultdict(Counter), {}
        for target in tests[phase]:
            response = "".join(k or "-" for k in commands[offset:offset+SLOTS])
            offset += SLOTS
            n = len(target)
            # A transition counts only if both endpoints occur consecutively
            # in their prescribed slots. An early silence is not a correct stop.
            transitions = sum(target[i-1:i+1] == response[i-1:i+1] for i in range(1,n))
            tail = response[n:] == "-"*(SLOTS-n)
            exact_trial = response == target.ljust(SLOTS, "-")
            stats = dict(trials=1, exact=int(exact_trial), first=int(response[0] == target[0]),
                         transitions=transitions, required_transitions=n-1,
                         stopped=int("-" not in response[:n] and tail), quiet_tail=int(tail),
                         long=int(n >= 3), long_exact=int(n >= 3 and exact_trial))
            totals.update(stats)
            lengths[n].update(stats)
            starts[target[0]] = dict(target=target, response=response, exact=exact_trial, first=bool(stats["first"]),
                                     transitions=transitions, stopped=bool(stats["stopped"]))
        out[phase] = dict(totals, by_length=dict(lengths), by_start=starts)
    return out


def compare(scores):
    result = {}
    for phase in BLOCKS:
        current = scores["plastic"][phase]["by_start"]
        prior = scores["prior"][phase]["by_start"]
        gained = "".join(key for key in KEYS if current[key]["exact"] and not prior[key]["exact"])
        lost = "".join(key for key in KEYS if prior[key]["exact"] and not current[key]["exact"])
        controls = ("prior", "late", "motor", "visual", "random")
        result[phase] = dict(gained=len(gained), lost=len(lost), gained_starts=gained, lost_starts=lost,
                             best_control=max(scores[a][phase]["exact"] for a in controls))
    return result


def probe(query, probes, images, table, arm):
    """Close each control loop using that control's own last motor choice."""
    commands = []
    previous = None
    for r in probes:
        copy = previous if r["slot"] else None
        # At rest a control sees no new change. With an active copy, the
        # recorded pair arrives long after readout, even on divergent paths.
        a = images[r["before"]]
        b = a if r["slot"] and copy is None else images[r["after"]]
        net = query(a, b, copy, WINDOW)
        if arm == "plastic":
            require(net == r["net"], f"E5 probe replay divergence at {r['i']}")
        require(all(net[k] == 0 for k in FROZEN), f"{arm} changed during a frozen probe")
        check_port(net["choice"], select(net["drive"]), f"{arm} readout")
        previous = select(net["drive"], 0 if arm == "zero" else THRESHOLD)
        commands.append(None if previous is None else table[previous])
    return commands


def replay(binary, initial, work, rows, images, table, tests, checkpoint, seed):
    from .sequence import pulses

    learning, probes = rows[:PRACTICE_ROWS], rows[PRACTICE_ROWS:]

    def train(name, interval):
        state = work / (name+".nvm")
        with pulses(binary, initial, save=state) as (query, _):
            for r in learning:
                span = WINDOW-interval if r["slot"] else interval
                net = query(images[r["before"]], images[r["after"]], r["port"], span)
                if name == "plastic":
                    require(net == r["net"], f"E5 practice divergence at {r['i']}")
        return state

    learned = train("plastic", 600)
    require(journal.fingerprint(learned) == checkpoint, "reconstructed E5 checkpoint differs")
    late = train("late", 1200)

    def control(arm):
        state = {"prior": initial, "late": late}.get(arm, learned)
        block = arm if arm in ("visual", "motor") else None
        with pulses(binary, state, freeze=True, block=block) as (query, _):
            commands = probe(query, probes, images, table, arm)
        return arm, score(tests, commands)

    arms = ("plastic", "prior", "late", "motor", "visual", "zero")
    with ThreadPoolExecutor(max_workers=4) as pool:
        scores = dict(pool.map(control, arms))
    rng = random.Random(seed+991)
    scores["random"] = score(tests, [rng.choice((*KEYS, None)) for _ in probes])
    return scores


def audit(parent, folder, binary=BINARY):
    from .sequence import verify_actions

    binary_hash = journal.fingerprint(binary)
    meta, rows = archive(folder, binary_hash)
    # E4 need not have used the new sequence executable. Its recorded model
    # state, image archive hashes and device history identify the source.
    original, prior = archive(parent, json.loads((parent/"meta.json").read_text())["binary"])
    require(original.get("adapt") is True and meta.get("sequence") is True and
            meta["parent_seed"] == original["seed"] and meta["layout"] == original["layout"] and
            meta["iso"] == original["iso"] and meta["parent_journal"] == original["hashes"]["journal.jsonl"],
            "wrong E4 parent")
    initial = parent / "adapted.nvm"
    require(journal.fingerprint(initial) == original["checkpoint"] == meta["initial"], "changed E4 checkpoint")
    require(journal.fingerprint(folder / "learned.nvm") == meta["checkpoint"], "changed E5 checkpoint")
    verify_parent(parent, prior, original)
    table = KEYS if meta["layout"] == "normal" else KEYS[::-1]
    chains, practice, tests = protocol(meta["seed"])
    check_rows(rows, meta, prior[PRACTICE-1]["net"], table, practice, tests)
    events = verify_actions(folder, rows, meta)
    clock = camera(folder, meta, rows)

    def exposures():
        for r in rows:
            yield r
            # The pre-response screen is also an independent RGB observation.
            if r["base"] != r["before"]:
                yield dict(r, before=r["base"])

    with TemporaryDirectory() as temp:
        work = Path(temp)
        images = restore(folder, exposures(), work/"transfer")
        scores = replay(binary, initial, work, rows, images, table, tests, meta["checkpoint"], meta["seed"])
    totals = {key: sum(r["net"][key] for r in rows[:PRACTICE_ROWS]) for key in FROZEN}
    return dict(seed=meta["seed"], layout=meta["layout"], parent_seed=original["seed"],
                parent_journal=meta["parent_journal"], digest=meta["hashes"]["journal.jsonl"],
                initial=meta["initial"], checkpoint=meta["checkpoint"], binary=binary_hash,
                chains=chains, pairs=dict(Counter(practice)), routes=rows[-1]["net"]["routes"],
                events=events, camera=clock, images=len(images), pixels=pixels(rows), practice=totals,
                replay=dict(practice=PRACTICE_ROWS, probes=len(rows)-PRACTICE_ROWS),
                comparisons=compare(scores), scores=scores)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--binary", type=Path, default=BINARY)
    args = parser.parse_args()
    print(journal.compact(audit(args.parent, args.folder, args.binary.resolve())))
