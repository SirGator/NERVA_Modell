"""Generate English publication drafts from phase boundaries and logged key pairs."""
from collections import defaultdict
import textwrap

GUIDE = {
    "setup": ("Can a network learn to copy letters from screen changes alone?",
              "The terminal is already open in an offline Debian guest."),
    "practice": (
        "During practice an external schedule activates one motor port at a time.",
        "The terminal draws a letter. The network receives a copy of the active port.",
        "The sensor centres and rescales changes in brightness across the screen.",
        "The two maps show positive and negative responses to local contrast changes.",
        "A delayed port signal confirms earlier sensor activity at one motor cell.",
        "New connections start with zero weight. Repeated timing can strengthen them.",
        "Purple bars count connections. Blue bars show motor cell potentials.",
        "The lower traces follow sensor spikes, action copies and weight changes.",
        "The colours under the desktop identify who sent each device event.",
        "The experimenter erases each letter before the next trial.",
        "Port labels refer to the hardware layout. The network receives no letter names.",
    ),
    "shift": (
        "Now the weights are frozen. The prompt appears farther to the right.",
        "The experimenter erases the example before typing the network’s response.",
        "The network receives two screen images without the key identity.",
        "A single positive leader selects a motor port. Silence or a tie gives no key.",
        "The match count compares keys. An idle response also counts as a miss.",
    ),
    "zoom": (
        "The terminal font size changes. The same network gets a new set of prompts.",
        "Green events below the desktop identify keys sent by the network.",
        "Compare each prompt with the neural response and the resulting screen.",
    ),
    "font": (
        "This exploratory test changes the typeface.",
        "Watch the sensor maps and the largest motor potential.",
    ),
    "chain": (
        "New prompts arrive one by one. The network responds after each example.",
        "This test still presents every letter separately.",
    ),
}


def timestamp(ms):
    minutes, remainder = divmod(ms, 60_000)
    return f"{minutes//60:02}:{minutes%60:02}:{remainder//1000:02},{remainder%1000:03}"


def cues(stages, rate, count):
    for (first, phase), end in zip(stages, [i for i, _ in stages[1:]] + [count]):
        texts = list(GUIDE[phase])
        if end == count:
            texts.append("Copying a letter leaves command use and meaning untested.")
        slots = min(len(texts), (end-first)//(4*rate))
        if not slots:
            continue
        if slots < len(texts) and end == count and slots > 1:
            texts[slots-1] = texts[-1]
        for j in range(slots):
            start = first + j * (end-first) // slots
            stop = min(first + (j+1) * (end-first) // slots, start+7*rate)
            yield round(1000*start/rate), round(1000*stop/rate), texts[j]


def chapters(stages, rate, count):
    names = {"setup": "External setup", "practice": "Shuffled key practice",
             "shift": "New position", "zoom": "New size", "font": "New typeface",
             "chain": "Successive prompts"}
    # Keep short pilot sections in the text, even when chapter detection is unavailable.
    marks = []
    for frame, phase in stages:
        t = frame // rate
        if marks and (t - marks[-1][0] < 10 or count/rate-t < 10):
            marks[-1][1] += " / " + names[phase]
        else:
            marks.append([t, names[phase]])
    return "\n".join(f"{t//60:02}:{t%60:02} {name}" for t, name in marks)


def editions(folder, frames, rows, meta, fps, speed):
    stages = [(0, "setup")]
    results = defaultdict(list)
    for frame, mark in enumerate(frames):
        if mark.sample >= 0:
            phase = rows[mark.sample]["phase"]
            if phase != stages[-1][1]:
                if frame == 0:
                    stages.clear()
                stages.append((frame, phase))
    for row in rows:
        results[row["phase"]].append(row)
    report = []
    for phase, block in results.items():
        if phase != "practice":
            matches = sum(r["sent"] == r["expected"] for r in block)
            idle = sum(r["sent"] is None for r in block)
            report.append(f"{phase.title()} gave {matches} key matches in {len(block)} trials, "
                          f"including {idle} idle trials in the denominator.")
    entries = []
    for edition, factor in (("Full", 1), ("Guide", speed)):
        rate = int(fps * factor)
        subtitles = []
        for i, (start, end, text) in enumerate(cues(stages, rate, len(frames)), 1):
            subtitles.append(f"{i}\n{timestamp(start)} --> {timestamp(end)}\n"
                             + textwrap.fill(text, 46) + "\n")
        (folder / f"{edition}.en.srt").write_text("\n".join(subtitles))
        if edition == "Guide":
            overlay = ["\n".join([*block.splitlines()[:2], " ".join(block.splitlines()[2:]), ""])
                       for block in subtitles]
            (folder / "Guide-overlay.srt").write_text("\n".join(overlay))
        marks = chapters(stages, rate, len(frames))
        (folder / f"{edition}.chapters.txt").write_text(marks + "\n")
        title = f"Can a Spiking Network Copy a Letter? | NERVA • {meta['layout'].title()} • {meta['seed']} • {edition}"
        description = (
            f"An isolated Debian terminal, 26 motor ports and {len(results['practice'])} "
            f"externally driven practice trials. This small NERVA circuit uses changes in screen "
            f"brightness and a delayed copy of each active port. A fixed sensor centres and "
            f"rescales the changes. Connections grow and adapt locally.\n\n"
            f"During tests the experimenter shows one letter and erases it. The frozen network "
            f"can respond with one keystroke or remain silent. The prompt label is reserved for "
            f"evaluation. {' '.join(report)}\n\n"
            f"Key matches measure immediate imitation. They do not establish recognition of "
            f"words, autonomous exploration or understanding of Linux commands.\n\n"
            f"Amber marks external input, purple marks scheduled practice and green marks "
            f"neural input to the guest. Charts update with each completed observation pair. "
            f"CPU and RAM describe the model process. GPU and VRAM describe the whole device.\n\n"
            f"Silent {factor:g}× playback with all {len(frames):,} camera frames in order. "
            f"Recording time follows the original camera clock. English captions supplied.\n\n"
            f"Chapters\n{marks}")
        (folder / f"{edition}.txt").write_text(f"{title}\n\n{description}\n")
        entries.append(dict(edition=edition, title=title, description=description, language="en",
                            release="Pending owner approval", thumbnail="Thumbnail.jpg"))
    return entries
