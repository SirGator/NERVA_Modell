"""Offline E5 and E6 scoring and English captions. No guest or model access."""
from collections import Counter
from string import ascii_lowercase


PRACTICE = 272
CONTEXT_PRACTICE = 320
EXTRA_CELLS = 16_384
SLOTS = 6
SECTIONS = {
    "context_loaded": "Larger network    /    External setup",
    "context_practice": "Scheduled fragments    /    Learning active · 16,384 added cells",
    "context_shift": "1    /    Frozen · Five spaces right · Six choices per cue",
    "context_zoom": "2    /    Frozen · Smaller text · Six choices per cue",
    "sequence_loaded": "Saved network    /    External setup",
    "sequence_practice": "Scheduled key pairs    /    Learning active",
    "sequence_shift": "1    /    Frozen · Five spaces right · Six choices per cue",
    "sequence_zoom": "2    /    Frozen · Smaller text · Six choices per cue",
}
CHAPTERS = {
    "context_loaded": "Earlier training restored",
    "context_practice": "Two and three keys at a time",
    "context_shift": "Which key comes third?",
    "context_zoom": "Smaller text",
    "sequence_loaded": "Saved network",
    "sequence_practice": "Practice in pairs",
    "sequence_shift": "One cue, six choices",
    "sequence_zoom": "Smaller text",
}
GUIDE = {
    "context_loaded": ("Before filming, the larger network replayed 208 earlier practice trials.",),
    "context_practice": (
        "Two sequences share a second key. Can the network choose the right third key?",
        "Before filming, the circuit replayed 208 earlier trials with 26 motor ports.",
        "The larger network has 16,384 extra cells. The visual sensor stays the same.",
        "Each added cell has three fixed inputs from randomly chosen copy cells.",
        "The lab types fragments of two or three letters and erases each fragment.",
        "Purple marks scheduled keys. Amber marks other lab actions.",
        "The practice set has four groups. Each group has two different starts.",
        "Within a group, both starts lead to the same second letter.",
        "The required third letter depends on which letter came first.",
        "The last step is taught separately as a pair. It ends both sequences.",
        "During practice the motor copies of nearby keys arrive 600 microseconds apart.",
        "The maps show encoded visual changes. The spike trace counts actual events.",
        "The added cell trace counts how many different cells fired in each window.",
        "The link counts separate inputs from copy cells and inputs from added cells.",
        "Motor bars use a square root scale. The gold line marks the 0.25 threshold.",
        "A repeated port can arrive before its copy cell has recovered.",
        "A new process will load the saved network for the frozen tests.",
    ),
    "context_shift": (
        "The lab shows and erases one cue. Green marks keys chosen by the network.",
        "A fork counts when both starts produce their correct first three keys.",
        "Exact trials require four correct letters and two silent turns.",
        "A dash means silence. Dots mark turns still to come.",
    ),
    "context_zoom": (
        "The letters get smaller. The network still sees just one starting cue.",
        "The third key and all six decisions have separate scores.",
        "The target is for viewers only. The circuit uses its own motor feedback.",
    ),
    "sequence_loaded": ("The network resumes from its earlier letter practice.",),
    "sequence_practice": (
        "Can the network continue a sequence after seeing just one letter?",
        "The lab types pairs of letters and removes each pair with two Backspaces.",
        "The 17 different pairs come from nine separate chains of two to four keys.",
        "Each transition appears eight times. The lab shuffles the order.",
        "Purple events are scheduled keystrokes. Amber marks other lab actions.",
        "The two images on the right show encoded changes in local contrast.",
        "Each practice key sends a copy of its motor port to the network.",
        "The first simulation window lasts 600 microseconds. The second lasts 49.4 ms.",
        "Visual inputs arrive 8 ms later. Both arrive in the second window.",
        "Sensor spikes count events that actually fired during the displayed window.",
        "The circuit can grow connections from action copies to motor cells.",
        "The blue bars show potentials. The lab chooses both keys during practice.",
        "The gold line marks 0.25 on the smaller motor feedback scale.",
        "A new process will load the saved state for two tests with learning frozen.",
    ),
    "sequence_shift": (
        "Learning is frozen. The lab shows one letter and erases it.",
        "The network has six chances to act. The first choice should copy the cue.",
        "It must then complete the chain and stay silent for the remaining turns.",
        "A dash means silence. A dot marks a choice that has yet to happen.",
        "A single motor potential must lead and exceed 0.25 to send a key.",
        "Green events come from the network. The lab clears replies after six turns.",
        "Each further choice receives feedback from the previous action.",
        "One wrong key, missing key or extra key makes the whole trial a miss.",
    ),
    "sequence_zoom": (
        "The letters are smaller now. The network gets one cue per trial again.",
        "The six choices include every required pause after the last letter.",
        "The score counts only complete trials and resets for this block.",
        "The target row is for viewers. It never enters the circuit.",
        "The lab removes the replies after all six choices.",
        "The experiment tests learned transitions between individual keys.",
    ),
}


def scores(rows):
    """Report only completed six-slot trials, leaving future labels off screen."""
    result = []
    matched = done = 0
    for row in rows:
        if row["phase"] != "practice":
            if row["slot"] == 0:
                exact = True
                if row["trial"] == 0:
                    matched = done = 0
            exact &= row["sent"] == row["expected"]
            if row["slot"] == SLOTS-1:
                done += 1
                matched += exact
        result.append((matched, done))
    return result


def report(rows):
    exact, count = scores(rows)[-1]
    cues = sum(r["slot"] == 0 and r["sent"] == r["expected"] for r in rows)
    extras = sum(r["sent"] is not None and r["expected"] is None for r in rows)
    long = [rows[i:i+SLOTS] for i in range(0,len(rows),SLOTS) if rows[i+2]["expected"] is not None]
    longer = sum(all(r["sent"] == r["expected"] for r in trial) for trial in long)
    return (f"{rows[0]['phase'].title()} gave {exact} exact trials out of {count}. "
            f"Of the {len(long)} sequences of three or more letters, {longer} were exact. "
            f"The first key matched in {cues} trials. There were {extras} extra keystrokes "
            f"during required silence.")


def context_scores(rows):
    """Count a fork only after both third choices are available."""
    result = []
    forks, third, count = {}, 0, 0
    for i, row in enumerate(rows):
        if row["phase"] != "practice":
            if not row["slot"] and not row["trial"]:
                forks, third, count = {}, 0, 0
            if row["slot"] == 2:
                count += 1
                third += row["sent"] == row["expected"]
                branch = forks.setdefault(rows[i-1]["expected"], [])
                branch.append(all(r["sent"] == r["expected"] for r in rows[i-2:i+1]))
        complete = [all(pair) for pair in forks.values() if len(pair) == 2]
        result.append((sum(complete), len(complete), third, count))
    return result


def context_report(rows):
    forks, total, third, n = context_scores(rows)[-1]
    exact, count = scores(rows)[-1]
    four = sum(all(r["sent"] == r["expected"] for r in rows[i:i+4]) for i in range(0,len(rows),SLOTS))
    return (f"{rows[0]['phase'].title()} gave {forks}/{total} forks, {third}/{n} correct third keys, "
            f"{four}/{n} correct four-letter sequences and {exact}/{count} exact trials.")


def description(meta, results):
    if meta.get("context"):
        intervention = ""
        if meta.get("normalize"):
            intervention = (
                "Only during the frozen tests, the lab scales each learned weight from an added cell "
                "to a motor cell to 1/64 of its saved value. The change is external. Practice, the "
                "saved state and all other connections stay unaltered. "
            )
        return (
            f"Before filming, the network replayed 208 earlier practice trials from run {meta['parent_seed']}. "
            "The original 1,204 cells now share the circuit with 16,384 added cells. Each has three "
            "fixed, randomly selected inputs from the 26 motor copy cells. The visual input resolution "
            "stays the same. Both cell and connection counts increase. "
            f"The motor cells have a time constant of {meta['motor_tau']} microseconds.\n\n"
            "The lab types 128 fragments of two or three keys. Within each group, two starts share "
            "the same second key and require different third keys. The last step is taught as a "
            "separate pair. The lab never demonstrates a whole four-key sequence. A new process "
            "loads the saved circuit for the frozen tests.\n\n"
            f"{intervention}Each trial begins with one visible cue. The lab erases it and allows six choices. "
            "A unique motor peak above 0.25 selects a port 20 microseconds into each window. "
            "Motor bars use a square root scale. Peak labels give the original values. "
            "The copy port shows the action fed back. A copy cell cannot fire again for 1 ms. "
            "The maps show encoded visual changes. Added cells are counted once per window if they "
            "fire. Their connections to the motors are counted separately from direct copy links. "
            "Purple marks scheduled keys, amber other lab actions and green neural replies.\n\n"
            "Forks require the first three keys to match for both starts. The third-key score "
            "compares that position alone. Exact trials require four correct letters followed by "
            "two silent turns. Dashes mean silence and dots indicate future choices. "
            f"{context_report(results['shift'])} {context_report(results['zoom'])} "
            "This experiment tests a choice between learned continuations. Language comprehension "
            "and autonomous problem solving remain open."
        )
    return (
        f"The circuit starts from the saved state of run {meta['parent_seed']}. "
        "The lab presents 136 pairs of keystrokes. These cover 17 transitions from "
        "nine disjoint chains of two to four letters. The lab repeats each pair eight "
        "times and erases it each time. Purple marks scheduled practice. Amber marks "
        "other external input. Green marks keys chosen by the circuit.\n\n"
        "The practice windows last 600 and 49,400 microseconds. The maps show encoded "
        "inputs for the current screen change. The spike trace counts actual events "
        "in the window. An 8 ms delay places both visual inputs in the second window.\n\n"
        "A new process loads the saved circuit with learning frozen. The lab shows "
        "one letter five spaces to the right and erases it. The network gets six "
        "choices. Its own motor feedback drives further choices. The fixed feedback "
        "to the same port has weight 0.1. A unique peak above 0.25 selects a port. "
        "The potential chart uses separate scales for the visual cue and motor feedback. "
        "Each decision is read after 10 microseconds. The visual effects of its own "
        "keys arrive later. Each key remains visible until the six turns end. "
        "The second test reduces the text size by three zoom steps.\n\n"
        "An exact trial requires the cue, the rest of the chain and all remaining "
        "turns silent. A dash means silence. Dots mark future turns. The expected "
        "sequence and the scores are for evaluation only. "
        f"{report(results['shift'])} {report(results['zoom'])} "
        "Meaning and command use remain untested."
    )


def pair_protocol(rows):
    links = Counter((a["sent"], b["sent"]) for a,b in zip(rows[:PRACTICE:2],rows[1:PRACTICE:2]))
    if len(links) != 17 or set(links.values()) != {8}:
        raise ValueError("Expected eight presentations of each of 17 transitions")
    successor = dict(links.keys())
    suffixes = {}
    for cue in ascii_lowercase:
        chain = [cue]
        while chain[-1] in successor:
            if len(chain) >= 4:
                raise ValueError("Cycle or excessive chain length")
            chain.append(successor[chain[-1]])
        suffixes[cue] = chain + [None]*(SLOTS-len(chain))
    heads = set(ascii_lowercase)-set(successor.values())
    if (len(successor) != 17 or
            sorted(sum(k is not None for k in suffixes[h]) for h in heads) != [2]*3+[3]*4+[4]*2):
        raise ValueError("Inconsistent sequence graph")
    return [2]*136, suffixes


def context_protocol(rows):
    """Reconstruct expected continuations only from the actual practice fragments."""
    fragments = [[] for _ in range(128)]
    for row in rows[:CONTEXT_PRACTICE]:
        fragments[row["trial"]].append(row["sent"])
    distinct = Counter(tuple(f) for f in fragments)
    if (Counter(map(len, distinct)) != {2:8, 3:8} or set(distinct.values()) != {8}
            or any(len(set(map(tuple, fragments[j:j+16]))) != 16 for j in range(0,128,16))):
        raise ValueError("Expected eight rounds of sixteen fragments")
    endings = {f[0]:f[1] for f in distinct if len(f) == 2}
    targets, forks = {}, {}
    for f in distinct:
        if len(f) == 3:
            a, x, c = f
            if c not in endings:
                raise ValueError("Missing separately taught ending")
            targets[a] = [a,x,c,endings[c],None,None]
            forks.setdefault(x, []).append(endings[c])
    letters = {k for f in distinct for k in f}
    if (len(letters) != 24 or len(targets) != 8 or len(forks) != 4 or
            any(len(pair) != 2 or pair[0] != pair[1] for pair in forks.values())):
        raise ValueError("Inconsistent fork structure")
    return list(map(len, fragments)), targets


def validate(rows, actions, layout, context=False):
    """Check time, practice graph, response wiring and scored silence independently."""
    boundary, cues, start = (CONTEXT_PRACTICE,8,10_400_001) if context else (PRACTICE,26,41_600_001)
    if len(rows) != boundary + 2*cues*SLOTS:
        raise ValueError("Incomplete sequence recording")
    restarts = [i for i in range(1,len(rows)) if rows[i-1]["pid"] != rows[i]["pid"]]
    if restarts != [boundary]:
        raise ValueError("Expected one restart after practice")
    lengths, suffixes = context_protocol(rows) if context else pair_protocol(rows)
    plan = [(trial, slot, 600 if slot < length-1 else 50000-600*slot)
            for trial, length in enumerate(lengths) for slot in range(length)]
    table = ascii_lowercase if layout == "normal" else ascii_lowercase[::-1]
    expected_events = []
    last_spike = {}
    for i, row in enumerate(rows):
        practice = i < boundary
        net = row["net"]
        if context and (net["hidden"] != EXTRA_CELLS or net["neurons"] != EXTRA_CELLS+1204
                        or any(n >= net["neurons"] for _, n in net["spikes"])):
            raise ValueError("Inconsistent added population")
        if practice:
            phase = "practice"
            trial, slot, duration = plan[i]
        else:
            block, offset = divmod(i-boundary, cues*SLOTS)
            phase = ("shift", "zoom")[block]
            trial, slot = divmod(offset, SLOTS)
            duration = (50000,600,600,600,600,47600)[slot] if context else 50000
            if not offset and {r["expected"] for r in rows[i:i+cues*SLOTS:SLOTS]} != set(suffixes):
                raise ValueError("Unexpected starting cues")
            cue = rows[i-slot]["expected"]
            if cue not in suffixes or row["expected"] != suffixes[cue][slot]:
                raise ValueError("Target differs from the training transitions")
            if net["choice"] != row["port"] or any(net[k] for k in
                    ("movement","increase","decrease","formed","removed")):
                raise ValueError("Inconsistent frozen decision")
        if ((row["phase"], row["trial"], row["slot"]) != (phase,trial,slot) or
                net["start"] != start or net["end"] != start+duration-1):
            raise ValueError(f"Incorrect sequence timing or trial at window {i+1}")
        start += duration
        copy = row["port"] if practice else rows[i-1]["port"] if slot else None
        copy_spikes = [(t, n-1152) for t,n in net["spikes"] if 1152 <= n < 1178]
        # A 600 µs repeat may fall within the copy cell's 1 ms refractory period.
        fires = copy is not None and net["start"]-last_spike.get(copy,0) >= 1000
        if row["copy"] != copy or copy_spikes != ([(net["start"],copy)] if fires else []):
            raise ValueError("Unexpected action feedback")
        if fires:
            last_spike[copy] = net["start"]
        if practice and slot == 0 and any(n < 1152 for t,n in net["spikes"]):
            raise ValueError("Visual spikes precede the delayed inputs")
        peak = max(net["drive"])
        winner = net["drive"].index(peak) if peak > 0.25 and net["drive"].count(peak) == 1 else None
        if net["choice"] != winner:
            raise ValueError("Unexpected motor readout")
        sent = None if row["port"] is None else table[row["port"]]
        if sent != row["sent"]:
            raise ValueError("Port and key disagree")
        if sent is not None:
            origin = "exploration" if practice else "neuronal"
            expected_events.extend([(origin,"keys",[sent]), (origin,"keys",[])])
    actual = [(a["origin"],a["type"],a["values"]) for a in actions if a["origin"] != "extern"]
    if actual != expected_events:
        raise ValueError("Sequence responses disagree with device events")
