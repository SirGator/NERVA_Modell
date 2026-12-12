"""English labels and passive checks for editor practice and terminal replies."""
from string import ascii_lowercase


ENTER = "↵"
ADDED = 4096
PRACTICE = 160
LINES = ("ls", "pwd", "zq", "vjk")
DIRECTORIES = {"home": "Home", "usr": "/usr", "var": "/var"}
SNAPSHOTS = {"home": "large", "usr": "eSevenUsr", "var": "eSevenVar"}
SECTIONS = {
    "command_loaded": "External setup    /    Opening Mousepad",
    "command_practice": "Mousepad    /    External demonstration · Learning active",
    "setup_home": "Process change    /    External restore · Home terminal",
    "setup_usr": "External restore    /    Terminal in /usr",
    "setup_var": "External restore    /    Terminal in /var",
    **{"command_"+phase: f"Terminal in {name}    /    Frozen · One visible cue · Six choices"
       for phase, name in DIRECTORIES.items()},
}
CHAPTERS = {
    "command_loaded": "Text editor setup",
    "command_practice": "Practice in pairs",
    "setup_home": "From editor to terminal",
    "setup_usr": "Restore /usr",
    "setup_var": "Restore /var",
    **{"command_"+phase: f"Six choices in {name}" for phase, name in DIRECTORIES.items()},
}
GUIDE = {
    "command_loaded": ("The lab prepares a text editor. Earlier letter practice is complete.",),
    "command_practice": (
        "Can the network type a command after practising pairs of keys?",
        "The lab types the pairs in a text editor. Enter starts a new line here.",
        "Purple marks demonstrations. Amber marks other external actions.",
        "The last port is Enter. A bent arrow marks that key.",
        "The lab shows ten different pairs. Each appears eight times.",
        "Before filming, the network replayed 208 earlier letter trials.",
        "The network has 27 motor ports. Each port controls a single key.",
        "The maps show encoded visual changes. The traces count actual spikes.",
        "Each of the 4,096 added cells has three inputs from different copy cells.",
        "One input is stronger. A cell can respond to the order of two keys.",
        "The gold trace counts distinct added cells that fired in each window.",
        "A new process will load the network with learning frozen.",
    ),
    "setup_home": (
        "The lab restores a terminal snapshot. The last editor readings stay visible.",
    ),
    "setup_usr": ("The lab restores a terminal in /usr. The network stays frozen.",),
    "setup_var": ("The lab restores a terminal in /var. The network stays frozen.",),
    "command_home": (
        "The lab shows and erases one letter. Green marks keys the network sends.",
        "Enter now submits the line to the shell. Watch the terminal’s response.",
        "An exact trial requires all six choices, including the silent turns.",
        "A dash means silence. Dots mark turns still to come.",
    ),
    "command_usr": (
        "The lab chose /usr. Compare the output of ls and pwd in this directory.",
        "The lab included zq and vjk to test what happens with invalid commands.",
        "The score measures key sequences. Even a rejected command can match.",
    ),
    "command_var": (
        "The lab chose /var. The network again receives only one letter as a cue.",
        "The lab clears the line and screen after each trial.",
        "The target is for viewers only. No shell result changes the weights.",
    ),
}


def physical_keys(layout):
    """Only letter ports reverse. The final physical key stays Enter."""
    if layout not in ("normal", "reverse"):
        raise ValueError("Unexpected key layout")
    letters = ascii_lowercase if layout == "normal" else ascii_lowercase[::-1]
    return (*letters, "ret")


def symbol(key):
    if key is None:
        return "—"
    return ENTER if key == "ret" else key.upper()


def validate(rows, actions, layout):
    """Check all six choices against the transitions actually demonstrated in the editor."""
    table = physical_keys(layout)
    if len(rows) != PRACTICE + 3*8*6:
        raise ValueError("Incomplete editor and terminal recording")
    if [i for i in range(1,len(rows)) if rows[i]["pid"] != rows[i-1]["pid"]] != [PRACTICE]:
        raise ValueError("Expected a single new process after editor practice")
    pairs = {(a,b) for word in LINES for a,b in zip(word, (*word[1:],"ret"))}
    for i in range(0,PRACTICE,20):
        observed = {(rows[j]["sent"],rows[j+1]["sent"]) for j in range(i,i+20,2)}
        if observed != pairs:
            raise ValueError("Missing or unexpected demonstrated key pair")
    for i in range(PRACTICE,len(rows),24):
        if {r["expected"] for r in rows[i:i+24:6]} != {word[0] for word in LINES}:
            raise ValueError("Expected four distinct terminal cues per round")

    events = []

    def tap(*keys, origin="extern"):
        events.extend([(origin,"keys",list(keys)), (origin,"keys",[])])

    tap("alt","f2")
    tap("ctrl","a")
    for letter in "mousepad":
        tap(letter)
    tap("ret")
    start = 10_400_001
    for i, row in enumerate(rows):
        net = row["net"]
        practice = i < PRACTICE
        if practice:
            phase = "practice"
            trial, slot = divmod(i,2)
            duration = (600,49400)[slot]
            expected = None
            copy = row["port"]
            tap(row["sent"], origin="demonstration")
            if slot:
                tap("ctrl","a")
                tap("backspace")
        else:
            block, offset = divmod(i-PRACTICE,48)
            phase = tuple(DIRECTORIES)[block]
            trial, slot = divmod(offset,6)
            duration = 50000
            cue = rows[i-slot]["expected"]
            word = next(w for w in LINES if w[0] == cue)
            expected = (*word,"ret",None,None,None)[slot]
            copy = rows[i-1]["port"] if slot else None
            if not offset:
                events.append(("extern","snapshot",[SNAPSHOTS[phase]]))
            if not slot:
                tap(cue)
                tap("backspace")
            if row["sent"] is not None:
                tap(row["sent"], origin="neuronal")
            if slot == 5:
                tap("ctrl","u")
                tap("ctrl","l")
            if net["choice"] != row["port"] or any(net[k] for k in
                    ("movement","increase","decrease","formed","removed")):
                raise ValueError("Inconsistent frozen terminal decision")
        if ((row["phase"],row["trial"],row["slot"],row["expected"]) != (phase,trial,slot,expected)
                or net["start"] != start or net["end"] != start+duration-1):
            raise ValueError(f"Incorrect trial or clock at editor/terminal window {i+1}")
        if (net["hidden"] != ADDED or net["neurons"] != 1206+ADDED
                or len(net["drive"]) != 27 or len(net["edges"]) != 27
                or any(not start <= t < start+duration or not 0 <= n < net["neurons"] for t,n in net["spikes"])):
            raise ValueError("Inconsistent population, spike time or motor ports")
        spikes = [(t,n-1152) for t,n in net["spikes"] if 1152 <= n < 1179]
        if row["copy"] != copy or spikes != ([] if copy is None else [(start,copy)]):
            raise ValueError("Incorrect motor feedback")
        peak = max(net["drive"])
        winner = net["drive"].index(peak) if peak > 0.25 and net["drive"].count(peak) == 1 else None
        if row["port"] is not None and not 0 <= row["port"] < 27:
            raise ValueError("Invalid motor port")
        sent = None if row["port"] is None else table[row["port"]]
        if net["choice"] != winner or row["sent"] != sent:
            raise ValueError("Incorrect motor readout or key assignment")
        start += duration
    if events != [(a["origin"],a["type"],a["values"]) for a in actions]:
        raise ValueError("Editor demonstrations, snapshots or terminal events disagree with the device log")


def enter_feedback(rows):
    """Only count sensor spikes after an actual terminal Enter, excluding editor newlines."""
    tests = [row for row in rows if row["phase"] != "practice"]
    counts = [sum(n < 1152 for _,n in row["net"]["spikes"]) for row in tests if row["copy"] == 26]
    return dict(submitted=sum(row["sent"] == "ret" for row in tests), windows=len(counts),
                active=sum(n > 0 for n in counts), sensor_spikes=sum(counts))


def description(meta, results):
    correct = {word: 0 for word in LINES}
    scores = []
    for phase, directory in DIRECTORIES.items():
        rows = results[phase]
        matched = 0
        for i in range(0, len(rows), 6):
            trial = rows[i:i+6]
            word = "".join(r["expected"] for r in trial if r["expected"] not in (None, "ret"))
            if all(r["sent"] == r["expected"] for r in trial):
                matched += 1
                correct[word] += 1
        scores.append(f"{directory} {matched}/8")
    by_word = ", ".join(f"{word} {n}/6" for word, n in correct.items())
    feedback = enter_feedback(row for phase in DIRECTORIES for row in results[phase])
    return (
        f"Before filming, the network replayed 208 letter trials from run {meta['parent_seed']}. "
        "The lab opens Mousepad and demonstrates ten pairs of keystrokes, eight times each. "
        "Enter starts a new line in the editor. Purple marks demonstrations. Amber marks "
        "other lab actions, including each restore of the virtual desktop.\n\n"
        "Each of the 27 motor ports controls one key. The last port is Enter in both layouts. "
        "Each of the 4,096 added cells has one stronger and two weaker inputs from randomly "
        "chosen action copies. The gold trace counts the added cells that fired per window. "
        "The maps show encoded visual changes. Motor bars use a square root scale. The peak "
        "labels give the original values. A unique peak above 0.25 selects a key 20 microseconds "
        "into each window. The visual effect of an action arrives 8 ms into the following "
        "window, after that window’s choice.\n\n"
        "A new process loads the network with learning frozen. The lab restores a terminal "
        "in each of three directories. It shows and erases a single letter before six 50 ms choices. "
        "Green events come from the network. The bent arrow means Enter, a dash means silence "
        "and a dot marks a future turn. The lab clears the line and screen after each trial.\n\n"
        "The test includes ls and pwd alongside the invalid controls zq and vjk. "
        "An exact trial matches all six choices, including Enter and the remaining pauses. "
        f"Exact sequences by directory were {', '.join(scores)}. By cue they were {by_word}. "
        "The score compares keystrokes independently of the shell response. "
        f"The network pressed Enter {feedback['submitted']} times in the terminal. "
        f"Sensor cells fired in {feedback['active']} of the {feedback['windows']} windows "
        "that received feedback from these presses. The lab supplies "
        "the cue. The network receives no target, task description or score. This tests sequence "
        "production. Choosing an appropriate command from a written request remains untested."
    )
