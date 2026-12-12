"""Offline English editions of one continuous E8 capture. No guest or teacher connection."""
import argparse
from bisect import bisect_right
from collections import Counter
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import tempfile
import textwrap

from PIL import Image, ImageDraw

from . import cinema as film
from .audit import require
from .cinema import BG, BLUE, GOLD, GRID, LILAC, MINT, MUTED, PANEL, RED, WHITE, label, seconds
from .cinema_text import timestamp
from .lesson import CUES, TARGET, units

ARMS = {
    "base": "Initial practice", "wrong": "Reversed examples", "F": "Free practice",
    "D": "Demonstrations", "C": "Correction by rule", "I": "Feedback without examples",
    "M": "Mixed teaching", "X": "Mixed teaching with reversed guidance",
    "R": "Misleading examples on a and d",
}
STAGES = {"calibration": "Free exploration", "mislead": "Misleading examples",
          "before": "First blind test", "training": "Practice", "immediate": "Immediate blind test",
          "interval": "Further free practice", "delayed": "Delayed blind test"}
CATEGORIES = {"x / xx": ("x", "xx"), "o / oo": ("o", "oo"), "a / d": ("a", "d")}
ORIGINS = {"extern": ("LAB", GOLD), "teacher": ("TEACHER", BLUE),
           "demonstration": ("LAB EXAMPLE", LILAC), "spontaneous": ("SPONTANEOUS", MINT),
           "neuronal": ("NETWORK", MINT)}
SELECTION = {"model": "Local model · menu", "menu": "Human · menu",
             "manual": "Human · written", "rule": "Lab rule"}


@dataclass(frozen=True)
class Exposure(film.Mark):
    # sample is the last fully simulated window, including its visual effect.
    seen: int
    decided: int


def timeline(clock, rows, actions):
    """Match each host exposure to independently released fields. Hold missed frames intact."""
    start = clock[0]["start"]
    require(rows and actions and actions[0]["t"] >= start, "incomplete camera interval")
    last = start
    for i, r in enumerate(rows):
        stamps = [r[k] for k in ("t", "seen", "decided", "captured", "completed", "sampled")]
        require(r["i"] == i and last <= stamps[0] and stamps == sorted(stamps), f"window {i} timing")
        last = stamps[-1]
    tracks = ([r["completed"] for r in rows], [a["t"] for a in actions],
              [r["sampled"] for r in rows], [r["seen"] for r in rows], [r["decided"] for r in rows])
    frames = []
    previous = Exposure(start, -1, -1, -1, -1, -1)
    for entry in clock:
        t, missed = entry["captured"], entry["repeated"]
        require(entry["fps"] == 10 and entry["start"] == start and t >= previous.captured
                and missed >= 0 and entry["frame"] == len(frames)+missed
                and (not missed or frames), "broken camera clock")
        mark = Exposure(t, *(bisect_right(track, t)-1 for track in tracks))
        require(all(getattr(mark, key)-getattr(previous, key) <= 1 for key in ("seen", "decided", "sample")),
                "camera skipped a complete lesson event")
        frames.extend([previous]*missed)
        frames.append(mark)
        previous = mark
    require(previous.resource == len(rows)-1 and previous.action == len(actions)-1,
            "camera stopped before the last reading")
    return frames


def validate(rows, layout, mislead=4):
    return validate_schedule(rows, layout, units(mislead))


def validate_schedule(rows, layout, schedule):
    require(layout in ("normal", "reverse"), "unknown keyboard")
    table = "ad" if layout == "normal" else "da"
    pos = 0
    for arm, stage, phase, size, _, _ in schedule:
        block = rows[pos:pos+size]
        require(len(block) == size, "missing lesson windows")
        if phase == "blind":
            require(Counter(r["cue"] for r in block) == Counter({k: 2 for k in CUES}),
                    "incomplete blind contrasts")
        for r in block:
            net = r["net"]
            require((r["arm"],r["stage"],r["phase"]) == (arm,stage,phase), "lesson order")
            if phase != "lesson":
                require(r["feedback"] is None and r["example"] is None, "unexpected teacher input")
            if phase == "blind":
                require(r["expected"] == TARGET[r["cue"]] and not any(net[k] for k in
                        ("formed","removed","movement","increase","decrease")), "invalid blind test")
            drive = net["drive"]
            require(len(drive) == 2 and len(net["views"]) == 3 and net["neurons"] == 1156,
                    "unexpected population")
            peak = max(drive)
            port = drive.index(peak) if peak > (0 if phase == "free" else 0.25) and drive.count(peak) == 1 else None
            require(net["choice"] == port and r["sent"] == (None if port is None else table[port]),
                    "displayed decision disagrees with motor ports")
        pos += size
    require(pos == len(rows), "extra windows")
    return table


def blind_counts(rows):
    return {name: (sum(r["sent"] == r["expected"] for r in rows if r["cue"] in cues),
                   sum(r["cue"] in cues for r in rows)) for name, cues in CATEGORIES.items()}


def device_groups(actions, rows):
    """Consecutive keyboard transitions from one source within a turn share a card."""
    starts = [r["t"] for r in rows]
    groups = []
    for i, a in enumerate(actions):
        origin = a["origin"]
        require(origin in ORIGINS, "unknown device origin")
        row = bisect_right(starts, a["t"]) - 1
        if not groups or groups[-1][:2] != (row, origin):
            groups.append((row, origin, i))
    return groups


def verify_actions(actions, rows):
    """Reconstruct teacher text and device presses, including the absence of a press on silence."""
    starts = [r["t"] for r in rows]
    taps = {"neuronal": [], "spontaneous": [], "teacher": [], "demonstration": []}
    for a in actions:
        origin = a["origin"]
        if origin not in taps or not a["values"]:
            continue
        i = bisect_right(starts, a["t"]) - 1
        require(i >= 0 and a["type"] == "keys" and len(a["values"]) == 1, "unexpected physical input")
        r = rows[i]
        if origin in ("spontaneous","neuronal"):
            require(r["decided"] <= a["t"] <= r["captured"], "device key outside decision interval")
        else:
            require(a["t"] <= r["seen"], "late teaching input")
        key = a["values"][0]
        taps[origin].append((i," " if key == "spc" else key))
    expected = {origin: [] for origin in taps}
    for i,r in enumerate(rows):
        if r["sent"]:
            expected["spontaneous" if r["phase"] == "free" else "neuronal"].append((i,r["sent"]))
        if r["example"]:
            expected["demonstration"].append((i,r["example"]))
        if r["feedback"]:
            require(r["reply_to"] == i-1, "feedback refers to a different decision")
            expected["teacher"].extend((i,c) for c in r["feedback"]["text"])
    require(taps == expected, "source or keystroke mismatch")


def dots(draw, x, y, cells):
    draw.rectangle((x,y,x+96,y+96), BG)
    for k in range(0,97,24):
        draw.line((x+k,y,x+k,y+96), GRID)
        draw.line((x,y+k,x+96,y+k), GRID)
    for cell in cells:
        col, row = cell % 24, cell % 576 // 24
        px, py = x+4*col, y+4*row
        draw.rectangle((px,py,px+3,py+3), MINT if cell < 576 else GOLD)


def feedback_line(row):
    feedback = row["feedback"]
    if feedback:
        source = SELECTION[feedback["selection"]]
        if feedback["model"]:
            source = feedback["model"] + " · menu"
        return source, feedback["text"], f"Reply to #{row['reply_to']+1}"
    if row["phase"] == "blind":
        return "Independent test", "No teacher or example", "Frozen"
    if row["phase"] == "free":
        return "Free practice", "Equal noise rates on both motors", "Learning"
    return "Lab demonstration" if row["example"] else "Lab prompt", "No written feedback", "Learning"


def potential(value):
    return f"{value:.2e}" if 0 < value < 0.001 else f"{value:.3f}"


def drive_note(row):
    if row["phase"] != "free":
        return "Threshold 0.25"
    count = len(row["noise"]["arrivals"])
    if not count:
        return "No new noise pulses"
    return "1 noise pulse" if count == 1 else f"{count} noise pulses"


class Layout:
    sequence = True  # Full edition footer uses “Last completed window”.
    study = None
    title = "Learning from feedback"
    question = "Can feedback change a choice?"
    arms = ARMS
    prompt = staticmethod(feedback_line)
    intro = (
        ("Two possible keys", "The network can send a, d or stay silent."),
        ("One mark or two?", "The lab assigns a to x and d to xx."),
        ("Blind tests", "The network sees the cue alone."),
        ("Learning from its own keys", "Can it keep the mapping after free practice?"))

    def __init__(self, base, meta, rows, actions, table):
        self.base, self.meta, self.rows = base, meta, rows
        self.actions, self.table = actions, table
        self.groups = device_groups(actions, rows)
        self.starts = [i for _, _, i in self.groups]
        self.block = []
        for i, row in enumerate(rows):
            if not i or (row["arm"],row["stage"]) != (rows[i-1]["arm"],rows[i-1]["stage"]):
                first = i
            self.block.append(first)

    def panel(self, i):
        """Cached layer changes only after the simulator returns the full observation."""
        image = Image.new("RGB", film.SIZE, BG)
        d = ImageDraw.Draw(image)
        d.rectangle((0,0,1919,77), PANEL)
        d.line((34,54,34,24,64,54,64,24), MINT, 7)
        label(d,83,39,"NERVA",32,bold=True)
        label(d,231,39,self.title,27)
        study = self.study or ("E8b" if self.meta.get("mislead",4) == 12 else "E8")
        label(d,660,39,f"{study}   /   Seed {self.meta['seed']}   /   {self.meta['layout'].title()} layout",21,MUTED)
        label(d,1240,39,"Recording",19,MUTED)
        label(d,1544,39,"Model clock",19,MUTED)
        label(d,32,105,"DEBIAN 13    /    XFCE",19,MUTED,bold=True)
        d.rectangle((1336,89,1900,1018), PANEL)
        for y in (424, 918):
            d.line((1352,y,1881,y), GRID, 2)
        if i < 0:
            label(d,1886,39,"—",24,anchor="rm")
            for j,(head,body) in enumerate(self.intro):
                label(d,1352,475+105*j,head,23,MINT,bold=True)
                label(d,1352,510+105*j,body,20,limit=520)
            return image
        row = self.rows[i]
        n = row["net"]
        label(d,1886,39,f"{n['end']/1e6:.3f} s",24,anchor="rm")
        label(d,1352,453,f"Completed window {i+1}",21,bold=True)
        label(d,1880,453,STAGES[row["stage"]],18,MUTED,anchor="rm",limit=265)
        label(d,1352,491,"Encoded visual changes",18,MUTED)
        label(d,1800,491,"ON",16,MINT,bold=True,anchor="rm")
        label(d,1880,491,"OFF",16,GOLD,bold=True,anchor="rm")
        maps = [*n["views"], n["consequence"]]
        for j,(name,cells) in enumerate(zip(("Feedback","Cue","Example","Own effect"),maps,strict=True)):
            x = 1360 + 139*j
            dots(d,x,516,cells)
            label(d,x+48,635,name,17,WHITE,anchor="mm")
        free = row["phase"] == "free"
        label(d,1352,684,"Motor potential",21,bold=True)
        label(d,1880,684,drive_note(row),18,LILAC if free else BLUE,anchor="rm")
        maximum = max(1,*n["drive"])
        for j,(letter,value) in enumerate(zip(self.table,n["drive"],strict=True)):
            y = 723+39*j
            color = MINT if n["choice"] == j else MUTED
            label(d,1358,y,letter,24,color,bold=True)
            d.rectangle((1395,y-7,1750,y+7),BG)
            if value > 0:
                d.rectangle((1395,y-7,1395+round(355*value/maximum),y+7), color)
            label(d,1880,y,potential(value),20,color,anchor="rm",limit=115)
        for j,(name,value) in enumerate((
                ("Sensor spikes",sum(c < 1152 for _,c in n["spikes"])),
                ("Synapses",f"{n['synapses']:,}"), ("New links",n["formed"]),
                ("Weight movement",f"{n['movement']:.4f}"))):
            x,y = 1352+275*(j%2),829+49*(j//2)
            label(d,x,y,name,17,MUTED,limit=155)
            label(d,x+249,y,value,19,anchor="rm",limit=92)
        return image

    def current(self, d, mark):
        if mark.seen < 0:
            label(d,1312,105,"Preparing the terminal",22,GOLD,anchor="rm",bold=True)
            label(d,1352,137,"Before the first input",25,bold=True)
            label(d,1352,201,self.question,25,MINT,bold=True)
            return
        i = mark.seen
        row = self.rows[i]
        arm, stage, phase = row["arm"], row["stage"], row["phase"]
        title = self.arms[arm] if len(arm) > 1 else f"{arm}    /    {self.arms[arm]}"
        label(d,1312,105,f"{title}     •     {STAGES[stage]}",21,BLUE if phase=="blind" else LILAC,
              anchor="rm",bold=True,limit=1000)
        label(d,1352,119,f"Input {i+1} / {len(self.rows)}",21,bold=True)
        visible = mark.decided >= i
        misleading = row["misleading"] and (row["feedback"] or row["example"])
        right = "Misleading guidance" if misleading else "Blind test" if phase == "blind" else "Practice"
        label(d,1880,119,right,20,RED if misleading else BLUE,anchor="rm",bold=True,limit=290)
        answer = (row["sent"] or "Silent") if visible else "…"
        for j,(head,content,color) in enumerate((
                ("CUE",row["cue"] or "—",WHITE),
                ("LAB EXAMPLE",row["example"] or "—",RED if misleading else LILAC),
                ("CHOICE",answer,MINT if visible else MUTED))):
            x = 1352 + j*180
            d.rounded_rectangle((x,149,x+168,247),10,fill=BG)
            label(d,x+84,173,head,15,MUTED,bold=True,anchor="mm")
            label(d,x+84,216,content,32,color,bold=True,anchor="mm",limit=149)
        source, text, kind = self.prompt(row)
        label(d,1352,279,source,18,BLUE,bold=True,limit=338)
        label(d,1880,279,kind,18,MUTED,anchor="rm",limit=175)
        label(d,1352,320,f"“{text}”" if row["feedback"] else text,24,
              RED if misleading and row["feedback"] else WHITE,limit=524)
        if phase == "blind":
            totals = blind_counts(self.rows[self.block[i]:min(i,mark.decided)+1])
            for j,(key,(hits,total)) in enumerate(totals.items()):
                x = 1353+180*j
                label(d,x,360,key,18,MUTED)
                label(d,x,393,f"{hits} / {total}" if total else "—",20,MINT,bold=True)
            label(d,1880,393,"Hits",16,MUTED,anchor="rm")
        else:
            label(d,1352,362,"Recent choices in this stage",17,MUTED)
            last = min(i,mark.decided)
            choices = "   ".join(r["sent"] or "–" for r in self.rows[max(self.block[i],last-9):last+1])
            label(d,1352,393,choices or "—",21,MINT,bold=True,limit=524)

    def draw(self, image, mark):
        d = ImageDraw.Draw(image)
        self.current(d,mark)
        label(d,1480,39,seconds(mark.captured-self.base),24,anchor="rm")
        stats = self.rows[mark.resource]["system"] if mark.resource >= 0 else {}
        for x,key,title,unit in ((1352,"cpu","CPU","%"), (1477,"ram","RAM"," MiB"),
                                 (1620,"gpu","GPU","%"), (1740,"vram","VRAM"," MiB")):
            label(d,x,951,title,17,MUTED)
            v = stats.get(key)
            label(d,x,982,"—" if v is None else f"{v:.1f}{unit}",20,limit=140)
        end = bisect_right(self.starts,mark.action)
        for j,g in enumerate(range(max(0,end-5),end)):
            row,origin,first = self.groups[g]
            stop = min(mark.action+1,self.starts[g+1] if g+1 < len(self.starts) else len(self.actions))
            name,color = ORIGINS[origin]
            if row > mark.seen and origin in ("teacher","demonstration","extern"):
                name,color,text = "LAB",GOLD,"Preparing input"
            elif origin == "teacher":
                text = "Written feedback"
            else:
                text = "  ".join("+".join(a["values"]) for a in self.actions[first:stop] if a["values"]) or "Release"
            x = 32 + j*257
            d.rectangle((x,943,x+250,1018),PANEL)
            d.rectangle((x,943,x+3,1018),color)
            label(d,x+13,964,name,16,color,bold=True,limit=132)
            label(d,x+237,964,seconds(self.actions[first]["t"]-self.base),16,MUTED,anchor="rm")
            label(d,x+13,994,text,20,bold=True,limit=164)
            label(d,x+237,994,str(stop-first),17,MUTED,anchor="rm")
        return image


NOTES = {
    "base": ["Can a network learn a rule from visible feedback?",
             "Both motors have equal noise rates. Each controls one key.",
             "The network sees the effect of its own keystroke.",
             "In a blind test, only the cue appears. Learning stops."],
    "wrong": ["The lab now shows deliberately reversed examples.",
              "The agreed rule is a for one x and d for two."],
    "F": ["Seven branches start from the same saved network.",
          "F gets free practice. Other branches will see examples or written feedback."],
    "D": ["The lab shows a response beside each cue. The network chooses its own key.",
          "Purple marks a demonstration. Green marks the network’s own choice."],
    "C": ["A fixed rule selects a written reply to the previous choice.",
          "After an error the lab repeats the cue and demonstrates a response."],
    "I": ["A teacher selects feedback after each reply. No example is shown.",
          "Text reaches the network only as changes on the screen."],
    "M": ["M combines free practice, demonstrations and feedback.",
          "The teacher sees the exercise and the reply. The teacher cannot read cell activity."],
    "X": ["This branch uses a reversed rule for the quantities.",
          "Red flags misleading guidance for viewers. The network never sees the flag."],
    "R": ["The lab shows misleading examples for a and d themselves.",
          "Can the network recover after seeing its own keystrokes?",
          "Matching a visible cue alone cannot establish language comprehension."],
}


def blind_results(rows):
    results = {}
    for row in rows:
        if row["phase"] == "blind":
            results.setdefault(row["arm"], {}).setdefault(row["stage"], []).append(row)
    return {arm: {stage: blind_counts(block) for stage,block in tests.items()}
            for arm, tests in results.items()}


def editions(folder, frames, rows, meta, fps, speed):
    stages = []
    for frame, mark in enumerate(frames):
        if mark.seen < 0:
            continue
        arm = rows[mark.seen]["arm"]
        if not stages or stages[-1][1] != arm:
            stages.append((frame if stages else 0,arm))
    results = blind_results(rows)
    film.write(folder/"Blind.json", results)
    report = []
    for arm, tests in results.items():
        scores = []
        for stage, test in tests.items():
            scores.append(stage + " " + ", ".join(f"{h}/{n}" for h,n in test.values()))
        report.append(f"{arm} · {ARMS[arm]} · " + "   /   ".join(scores))
    teacher = {"ai":f"The local model {meta['model']} selects from phrases supplied by the lab.",
               "human":"A human chooses or writes each interactive explanation.",
               "environment":"A lab rule selects the explanations."}[meta["source"]]
    answer = []
    for name,factor in (("Full",1),("Guide",speed)):
        hz = int(fps*factor)
        subs, overlay, chapters = [], [], []
        for (start,arm),stop in zip(stages,[i for i,_ in stages[1:]]+[len(frames)],strict=True):
            seconds_in, title = start//hz, ARMS[arm]
            section = title if len(arm)>1 else arm+" · "+title
            chapters.append(f"{seconds_in//60:02}:{seconds_in%60:02} {section}")
            notes = list(NOTES[arm])
            if arm == "I":
                notes.append(teacher)
            slots = min((stop-start)//(4*hz),len(notes))
            for j in range(slots):
                a = start + j*(stop-start)//slots
                b = min(a+7*hz,start+(j+1)*(stop-start)//slots)
                cue = f"{len(subs)+1}\n{timestamp(round(1000*a/hz))} --> {timestamp(round(1000*b/hz))}\n"
                subs.append(cue + textwrap.fill(notes[j],46)+"\n")
                overlay.append(cue + notes[j]+"\n")
        (folder/f"{name}.en.srt").write_text("\n".join(subs))
        if name == "Guide":
            (folder/"Guide-overlay.srt").write_text("\n".join(overlay))
        chapter_text = "\n".join(chapters)+"\n"
        (folder/f"{name}.chapters.txt").write_text(chapter_text)
        dose = meta.get("mislead",4)
        study = "E8b" if dose == 12 else "E8"
        title = f"Can Visible Feedback Change a Key Choice? | NERVA {study} • {meta['layout'].title()} • {meta['seed']} • {name}"
        description = (
            "The lab assigns a to one x and d to two. The network sees full images and receives "
            "copies of its own actions. It can choose a, d or silence. The lab tests new shapes "
            "with o and oo and checks whether the network can copy a and d.\n\n"
            f"After 32 free choices, the lab shows {dose} reversed examples. Seven practice branches "
            "start from that saved state. Each has 12 practice turns, an immediate blind test, "
            "32 free turns and a delayed blind test. Each test uses a separate frozen copy. "
            "A test cannot change the next practice session.\n\n"
            f"{teacher} C uses a fixed rule. Any written feedback refers to the previous reply. "
            "The lab supplies the examples. The red warning and hit counts are for viewers only. "
            "Responses alone cannot establish that the network understood an explanation.\n\n"
            "Blind matches in order of cue family   x / xx   •   o / oo   •   a / d\n"
            "Each cue appears twice. Silence counts as a miss. Retention requires all four matches "
            "for the same family both immediately and after free practice.\n"
            + "\n".join(report) +
            "\n\nMaps show encoded changes in the last completed window. Green and amber indicate "
            "opposite contrast polarities. Motor bars share a scale within each window. "
            "Free choices use a unique positive peak. Even without new noise pulses, a small "
            "residual potential can select a key. Positive values below 0.001 use scientific notation. "
            "Device cards group consecutive transitions from one source within a turn. "
            "The count includes presses and releases. CPU and RAM refer to the model process. "
            "GPU and VRAM describe the whole device. The model clock follows each restored state.\n\n"
            f"Silent {factor:g}× playback with all {len(frames):,} camera frames in order. "
            "English captions supplied.\n\nChapters\n"+chapter_text)
        (folder/f"{name}.txt").write_text(title+"\n\n"+description)
        answer.append(dict(edition=name,title=title,description=description,language="en",
                           release="Pending owner approval",thumbnail="Thumbnail.jpg"))
    return answer


def thumbnail(run, folder, rows):
    # Choose the first completed explanation irrespective of the next answer.
    row = next(r for r in rows if r["feedback"])
    with Image.open(run/"frames"/(row["after"]+".png")) as display:
        band = display.convert("RGB").crop((0,0,1280,165))
    image = Image.new("RGB",(1280,720),BG)
    d = ImageDraw.Draw(image)
    label(d,52,65,"NERVA    /    DEBIAN LAB",32,MINT,bold=True)
    label(d,44,208,"Can feedback",94,bold=True,limit=730)
    label(d,44,327,"change a key?",94,GOLD,bold=True,limit=730)
    label(d,50,451,"One mark or two?",41,MUTED)
    for j,cue in enumerate(("x","xx")):
        x = 809+201*j
        d.rounded_rectangle((x,159,x+176,365),16,fill=PANEL)
        label(d,x+88,255,cue,97,WHITE,bold=True,anchor="mm")
    label(d,998,451,"Blind tests",32,MUTED,anchor="mm")
    image.paste(band,(0,555))
    image.save(folder/"Thumbnail.jpg",quality=94,subsampling=0)
    return dict(sample=row["i"],field="after",image=row["after"])


def render(run, meta, speed, check_rows, layout_type, make_editions, make_thumbnail, **study):
    """Render a verified classroom recording without changing its capture or journal."""
    target = run/"cinema"
    if target.exists():
        raise FileExistsError(target)
    sources = sorted(Path(__file__).parent.glob("cinema*.py"))
    renderer = {p.name:film.digest(p) for p in sources}
    for name in ("clock.jsonl","actions.jsonl","journal.jsonl","guest.mp4"):
        require(meta["hashes"][name] == film.digest(run/name), f"changed {name}")
    rows = film.lines(run/"journal.jsonl","decided")
    clock = film.lines(run/"clock.jsonl","captured")
    actions = film.lines(run/"actions.jsonl","t")
    require(meta["clock"] == clock[0]["start"] and meta["rows"] == len(rows), "wrong recording")
    table = check_rows(rows,meta)
    verify_actions(actions,rows)
    frames, fps = timeline(clock,rows,actions),clock[0]["fps"]
    source = run/"guest.mp4"
    raw = film.probe(source,len(frames),fps,film.SCREEN[2:])
    layout = layout_type(meta["clock"],meta,rows,actions,table)
    with tempfile.TemporaryDirectory(prefix=".lesson-",dir=run) as work:
        folder = Path(work)
        film.write(folder/"Metadata.json", make_editions(folder,frames,rows,meta,fps,speed))
        film.write(folder/"Frames.json",[asdict(m) for m in frames])
        preview = make_thumbnail(run,folder,rows)
        film.encode(source,folder,frames,fps,speed,layout)
        (folder/"Guide-overlay.srt").unlink()
        videos = {}
        for name,factor in (("Full",1),("Guide",speed)):
            video = folder/(name+".mp4")
            videos[name] = dict(film.probe(video,len(frames),int(fps*factor),film.SIZE),
                                **film.similarity(source,video,len(frames)))
        require(all(film.digest(p)==renderer[p.name] for p in sources), "renderer changed during export")
        film.write(folder/"Provenance.json",dict(
            **study,input=raw,journal=meta["hashes"],binary=meta["binary"],iso=meta["iso"],
            recorder=meta["sources"],renderer=renderer,
            guest_box_xywh=film.SCREEN,thumbnail=preview,files=videos,
            frames="Zero based inclusive indices. -1 means unavailable. Sample is completed, resource is sampled.",
            timing="Cue and feedback at seen. Choice at decided. Measurements at completed. Resources at sampled.",
            scores="Blind.json pairs contain hits and attempts, including silence.",
            sha256={p.name:film.digest(p) for p in sorted(folder.iterdir())}))
        folder.rename(target)
    print(f"{target} • {len(frames)} frames • {len(rows)} windows • {len(actions)} device events")


def export(run, speed=1.5):
    meta = json.loads((run/"meta.json").read_text())
    require(meta.get("completed") and meta.get("lesson"), "expected a completed E8 run")
    dose = meta.get("mislead",4)
    require(dose in (4,12), "unexpected number of misleading examples")
    render(run,meta,speed,lambda rows,m: validate(rows,m["layout"],dose),
           Layout,editions,thumbnail,lesson=True,mislead=dose)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    parser.add_argument("--speed",type=float,choices=(1.5,2,3),default=1.5)
    args = parser.parse_args()
    export(args.run.resolve(),args.speed)
