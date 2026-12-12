"""Offline E5 sequence scoring and English captions. No guest or model access."""
from collections import Counter
from string import ascii_lowercase


PRACTICE = 272
SLOTS = 6
SECTIONS = {
    "sequence_loaded": "Saved network    /    External setup",
    "sequence_practice": "Scheduled key pairs    /    Learning active",
    "sequence_shift": "1    /    Frozen · Five spaces right · Six choices per cue",
    "sequence_zoom": "2    /    Frozen · Smaller text · Six choices per cue",
}
CHAPTERS = {
    "sequence_loaded": "Saved network",
    "sequence_practice": "Practice in pairs",
    "sequence_shift": "One cue, six choices",
    "sequence_zoom": "Smaller text",
}
GUIDE = {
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


def description(meta, results):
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


def validate(rows, actions, layout):
    """Check time, practice graph, response wiring and scored silence independently."""
    if len(rows) != PRACTICE + 2*26*SLOTS:
        raise ValueError("Incomplete sequence recording")
    restarts = [i for i in range(1,len(rows)) if rows[i-1]["pid"] != rows[i]["pid"]]
    if restarts != [PRACTICE]:
        raise ValueError("Expected one restart after pair practice")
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
    table = ascii_lowercase if layout == "normal" else ascii_lowercase[::-1]
    start = 41_600_001
    expected_events = []
    for i, row in enumerate(rows):
        practice = i < PRACTICE
        net = row["net"]
        if practice:
            phase = "practice"
            trial, slot = divmod(i, 2)
            duration = (600, 49400)[slot]
        else:
            block, offset = divmod(i-PRACTICE, 26*SLOTS)
            phase = ("shift", "zoom")[block]
            trial, slot = divmod(offset, SLOTS)
            duration = 50000
            if not offset and sorted(r["expected"] for r in rows[i:i+26*SLOTS:SLOTS]) != list(ascii_lowercase):
                raise ValueError("Expected 26 different starting cues")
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
        if row["copy"] != copy or copy_spikes != ([] if copy is None else [(net["start"],copy)]):
            raise ValueError("Unexpected action feedback")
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
