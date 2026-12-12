"""Generate English publication drafts from phase boundaries and logged key pairs."""
from collections import defaultdict
import textwrap

from . import cinema_command, cinema_sequence

GUIDE = {
    **cinema_command.GUIDE,
    **cinema_sequence.GUIDE,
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
    "spontaneous": (
        "Can the network learn to copy letters by trying keys on its own?",
        "Each motor cell receives independent Poisson pulses at the same rate.",
        "The lower chart shows motor potentials before each practice keystroke.",
        "A unique positive peak selects a port. A tie or silence leaves the keys idle.",
        "Purple events show spontaneous keys. Amber marks external actions.",
        "The experimenter erases each typed letter with Backspace.",
        "The network sees two full screens, one before the action and one after.",
        "A fixed sensor centres and rescales changes in screen brightness.",
        "ON and OFF show the two polarities of local contrast changes.",
        "Blue bars show the response to the images. It stays inside the circuit.",
        "The lower chart can advance while the last completed pair remains above.",
    ),
    "resumed": (
        "A new process has loaded the saved circuit and its random source.",
        "Practice continues from the next trial. The simulation clock carries on.",
        "A delayed signal tells the circuit which motor port it just used.",
        "An idle trial brings no copy spike and no external Backspace.",
        "The copy can confirm earlier sensory input at the active motor cell.",
        "New connections start at zero weight. Repeated timing can strengthen them.",
        "The middle purple bars count plastic inputs to each motor port.",
        "The three traces show spikes, action copies and total weight change.",
        "The letters under each chart identify ports for viewers.",
        "The network receives no letter names, target key or score.",
        "Some keys may occur more often. Each motor cell gets the same pulse rate.",
    ),
    "position_test": (
        "Practice ends. The weights freeze and the prompts move to the right.",
        "The lab erases each prompt. Green events show the network’s response.",
        "Only the visual response chooses a key. Idle trials count as misses.",
    ),
    "size_test": (
        "The text gets smaller. Can the circuit still reproduce individual letters?",
        "Compare each prompt with the neural response and the resulting screen.",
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
    "loaded": (
        "The saved network starts here with its weights frozen.",
    ),
    "transfer_chain": (
        "The frozen network sees one letter at a time. Its earlier replies stay visible.",
        "The lab erases each prompt before the network can type its answer.",
        "Amber events come from the lab. Green events come from the network.",
    ),
    "setup_cursor": (
        "The lab clears the line and changes the cursor. The neural charts pause.",
    ),
    "transfer_cursor": (
        "An I-beam replaces the block cursor. The typeface stays the same.",
        "The lab now erases each response before showing the next example.",
        "The score starts over in each block. Silence counts as a miss.",
    ),
    "setup_font": (
        "The lab restores the block cursor and changes the terminal font.",
    ),
    "transfer_font": (
        "The same circuit now sees Nimbus Mono PS Regular with the block cursor.",
        "Compare the prompt and the response. The lab still removes each answer.",
        "The two maps show contrast changes, including changes around the cursor.",
    ),
    "setup_practice": (
        "The lab replaces the block cursor with an I-beam.",
    ),
    "adapt_practice": (
        "Can the network adapt to a new cursor and keep its earlier skill?",
        "The network resumes after 624 earlier trials with a block cursor.",
        "Learning continues for 208 more trials with the I-beam cursor.",
        "The lab activates each motor port eight times in shuffled order.",
        "Purple events are scheduled keys. Amber marks other external actions.",
        "The lab erases each letter after recording its effect on the screen.",
        "The sensor sees brightness changes from both the cursor and the letter.",
        "Blue bars show the visual response. It stays inside the circuit in practice.",
        "A delayed signal tells the circuit which motor port the lab activated.",
        "Local weight changes can alter the response to the next example.",
        "The bottom trace measures the total size of those changes per trial.",
    ),
    "setup_shift": (
        "The lab moves the prompt five spaces to the right for the first test.",
    ),
    "adapt_shift": (
        "A new process has loaded the adapted network. Learning is now frozen.",
        "The I-beam moved five spaces right. Green events show neural replies.",
        "The lab erases the example before each reply, then erases the reply.",
    ),
    "setup_zoom": (
        "The lab reduces the text size by three zoom steps.",
    ),
    "adapt_zoom": (
        "The I-beam stays in place. The letters are now three zoom steps smaller.",
        "The score resets for each block. A missing reply counts as a miss.",
        "The experimenter removes each response before the next prompt.",
    ),
    "setup_retention": (
        "The lab restores the original text size and the block cursor.",
    ),
    "adapt_retention": (
        "The block cursor and original text size return. The five spaces remain.",
        "Can the same frozen network still reproduce letters in this setting?",
        "Compare each prompt with the neural response and the resulting screen.",
    ),
}


def transfer_section(rows, mark, adapt=False, sequence=False, context=False, command=False):
    """Keep the live desktop phase separate from the last completed response."""
    i = mark.sample
    phase = rows[i]["phase"] if i >= 0 else None
    prefix = "sequence_" if sequence else "adapt_" if adapt else "transfer_"
    if context:
        prefix = "context_"
    if command:
        prefix = "command_"
    if i+1 < len(rows) and rows[i+1]["phase"] != phase:
        following = rows[i+1]
        if mark.captured >= following["t"]:
            return prefix + following["phase"]
        if i < 0:
            if sequence or context or command:
                return prefix + "loaded"
            return "setup_practice" if adapt else "loaded"
        if mark.resource >= i:
            return "setup_" + following["phase"]
    return prefix + phase


def timestamp(ms):
    minutes, remainder = divmod(ms, 60_000)
    return f"{minutes//60:02}:{minutes%60:02}:{remainder//1000:02},{remainder%1000:03}"


def cues(stages, rate, count, normalize=False):
    for (first, phase), end in zip(stages, [i for i, _ in stages[1:]] + [count]):
        texts = list(GUIDE[phase])
        if normalize and phase == "context_practice":
            texts[1:1] = [
                "After practice the lab will weaken learned links from added cells to motors.",
                "Only in the frozen tests, those links will send 1/64 of their usual signal.",
            ]
        if end == count and phase == "context_zoom":
            texts.append("Language comprehension and command use remain untested.")
        elif end == count and phase == "command_var":
            texts.append("Typing a practised sequence leaves command understanding untested.")
        elif end == count:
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
             **cinema_command.CHAPTERS,
             **cinema_sequence.CHAPTERS,
             "spontaneous": "Spontaneous practice", "resumed": "Practice from saved state",
             "position_test": "Frozen test at a new position", "size_test": "Frozen test at a new size",
             "shift": "New position", "zoom": "New size", "font": "New typeface",
             "chain": "Successive prompts", "loaded": "Saved network",
             "transfer_chain": "Replies stay on screen", "setup_cursor": "Cursor setup",
             "transfer_cursor": "I-beam cursor", "setup_font": "Font setup",
             "transfer_font": "Nimbus Mono PS Regular",
             "setup_practice": "I-beam setup", "adapt_practice": "Scheduled practice",
             "setup_shift": "Move five spaces", "adapt_shift": "Frozen test after restart",
             "setup_zoom": "Reduce text size", "adapt_zoom": "Smaller text",
             "setup_retention": "Restore display", "adapt_retention": "Block cursor retention"}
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
    spontaneous = meta.get("noise", False)
    transfer = meta.get("transfer", False)
    adapt = meta.get("adapt", False)
    context = meta.get("context", False)
    command = meta.get("command", False)
    sequence = meta.get("sequence", False) or context or command
    for frame, mark in enumerate(frames):
        phase = rows[mark.sample]["phase"] if mark.sample >= 0 else "setup"
        if transfer or adapt or sequence:
            phase = transfer_section(rows, mark, adapt, sequence, context, command)
        elif spontaneous:
            if phase in ("practice", "setup") and mark.proposal >= 0:
                phase = "resumed" if mark.proposal >= meta["restart_at"] else "spontaneous"
            phase = {"shift": "position_test", "zoom": "size_test"}.get(phase, phase)
        if phase != stages[-1][1]:
            if frame == 0:
                stages.clear()
            stages.append((frame, phase))
    for row in rows:
        results[row["phase"]].append(row)
    report = []
    for phase, block in results.items():
        if not sequence and phase != "practice":
            matches = sum(r["sent"] == r["expected"] for r in block)
            idle = sum(r["sent"] is None for r in block)
            report.append(f"{phase.title()} gave {matches} key matches in {len(block)} trials, "
                          f"including {idle} idle trials in the denominator.")
    question = "Can a Spiking Network Copy a Letter?"
    practice = f"{len(results.get('practice', []))} externally driven practice trials."
    limits = "words, autonomous exploration or understanding of Linux commands."
    legend = "purple marks scheduled practice"
    if command:
        question = "Can a Network Type a Command After Practising Pairs of Keys?"
    elif context:
        question = "Which Key Comes Third After a Shared Second Key?"
        if meta.get("normalize"):
            question = "Can Weaker Motor Inputs Help a Network Stop on Time?"
    elif sequence:
        question = "Can a Network Learn a Chain from Pairs of Keys?"
    elif adapt:
        question = "Can a Network Adapt to a Different Cursor?"
    elif transfer:
        question = "Can a Frozen Network Copy Letters in a New Typeface?"
    elif spontaneous:
        question = "Can Spontaneous Practice Teach a Network to Copy Letters?"
        trials = results["practice"]
        keys = [r["sent"] for r in trials if r["sent"] is not None]
        practice = (
            f"{len(trials)} spontaneous practice trials. Independent Poisson pulses drive the "
            f"motor cells at equal rates. The unique positive peak selects a port. "
            f"The network tried {len(set(keys))} of 26 keys. It stayed idle in "
            f"{len(trials)-len(keys)} of {len(trials)} trials. After {meta['restart_at']} trials a new process "
            f"resumed from the saved neural state."
        )
        limits = "words, goal-directed exploration or understanding of Linux commands."
        legend = "purple marks spontaneous practice"
    entries = []
    for edition, factor in (("Full", 1), ("Guide", speed)):
        rate = int(fps * factor)
        subtitles = []
        for i, (start, end, text) in enumerate(cues(stages, rate, len(frames), meta.get("normalize", False)), 1):
            subtitles.append(f"{i}\n{timestamp(start)} --> {timestamp(end)}\n"
                             + textwrap.fill(text, 46) + "\n")
        (folder / f"{edition}.en.srt").write_text("\n".join(subtitles))
        if edition == "Guide":
            overlay = ["\n".join([*block.splitlines()[:2], " ".join(block.splitlines()[2:]), ""])
                       for block in subtitles]
            (folder / "Guide-overlay.srt").write_text("\n".join(overlay))
        marks = chapters(stages, rate, len(frames))
        (folder / f"{edition}.chapters.txt").write_text(marks + "\n")
        title = f"{question} | NERVA • {meta['layout'].title()} • {meta['seed']} • {edition}"
        if command:
            experiment = cinema_command.description(meta, results)
        elif sequence:
            experiment = cinema_sequence.description(meta, results)
        elif adapt:
            experiment = (
                f"The network resumes from run {meta['parent_seed']} at 31.2 seconds of simulation time. "
                f"It previously tried keys spontaneously with a block cursor for 624 trials. "
                f"The lab switches to an I-beam and drives each of the 26 motor ports eight times. "
                f"Learning continues from full screen changes and a delayed copy of each active port.\n\n"
                f"After 208 additional trials, a new process loads the saved state. Learning stays frozen "
                f"for three tests. The lab moves five spaces right, then reduces the text size by three "
                f"zoom steps. The retention test restores the original size and block cursor. "
                f"All tests keep the five spaces. Each prompt is erased before the reply and the lab "
                f"clears each reply before the next trial.\n\n"
                f"{' '.join(report)} The score resets each block. Key matches measure immediate imitation. "
                f"Command use and meaning remain untested.\n\n"
                f"Purple marks scheduled practice, amber marks other external actions and green marks "
                f"neural replies. Charts show the last completed screen pair."
            )
        elif transfer:
            experiment = (
                f"The network loads the state from run {meta['parent_seed']} after 624 spontaneous practice trials. "
                f"The simulation clock starts at 31.2 seconds. Learning stays frozen throughout.\n\n"
                f"The lab shows one letter and erases it before each response. The network "
                f"receives two screen images. Earlier responses remain visible in the first "
                f"block. In the next two blocks the lab removes each response. The second "
                f"block keeps the same monospace font and changes the block cursor to an I-beam. "
                f"The third restores the block cursor and uses Nimbus Mono PS Regular.\n\n"
                f"{' '.join(report)} The score starts over for each block. The experiment "
                f"measures immediate imitation. Recall of whole sequences and command use "
                f"remain untested. No command runs.\n\n"
                f"Amber marks external demonstrations and desktop setup. Green marks "
                f"network responses. The charts hold the last completed pair during setup."
            )
        else:
            experiment = (
                f"An isolated Debian terminal, 26 motor ports and {practice} "
                f"This small NERVA circuit uses changes in screen "
                f"brightness and a delayed copy of each active port. A fixed sensor centres and "
                f"rescales the changes. Connections grow and adapt locally.\n\n"
                f"During tests the experimenter shows one letter and erases it. The frozen network "
                f"can respond with one keystroke or remain silent. The prompt label is reserved for "
                f"evaluation. {' '.join(report)}\n\n"
                f"Key matches measure immediate imitation. They do not establish recognition of "
                f"{limits}\n\n"
                f"Amber marks external input, {legend} and green marks "
                f"neural input to the guest. Charts update with each completed observation pair."
            )
        description = (
            f"{experiment} "
            f"CPU and RAM describe the model process. GPU and VRAM describe the whole device.\n\n"
            f"Silent {factor:g}× playback with all {len(frames):,} camera frames in order. "
            f"Recording time follows the original camera clock. English captions supplied.\n\n"
            f"Chapters\n{marks}")
        (folder / f"{edition}.txt").write_text(f"{title}\n\n{description}\n")
        entries.append(dict(edition=edition, title=title, description=description, language="en",
                            release="Pending owner approval", thumbnail="Thumbnail.jpg"))
    return entries
