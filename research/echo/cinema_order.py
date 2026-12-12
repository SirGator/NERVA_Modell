"""Offline English editions of the E8c recordings. Run python3 -m echo.cinema_order RUN."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import textwrap

from PIL import Image, ImageDraw

from . import cinema as film
from . import cinema_lesson as lesson
from .audit import require
from .cinema import BG, GOLD, LILAC, MINT, PANEL, WHITE, label
from .cinema_text import timestamp
from .lesson import TARGET, blind
from .order import ARMS, demonstrations, units

NOTES = {
    "x1": ("Can the same examples teach different responses in a different order?",
           "The examples disappear. Does the network choose a for x and d for xx?"),
    "y1": ("Every branch starts after the same twelve misleading examples.",
           "Only the cue is visible. The network can choose a, d or silence."),
    "x2": ("Now the lab shows each cue twice before switching.",
           "A frozen copy takes the test. The next branch starts from the original state."),
    "y2": ("This time the pair of double marks comes first.",
           "The score for o and oo checks whether the response carries over to another shape."),
    "x3": ("Three examples in a row. The purple key comes from the lab.",
           "Green marks the network’s choice. A silent turn counts as a miss."),
    "y3": ("The same four blocks now begin with xx.",
           "The last column counts how often the network copies a and d."),
    "x6": ("The lab shows all six examples of x before the six examples of xx.",
           "Look for four hits on x and xx. Each cue appears twice."),
    "y6": ("The final branch starts with six examples of xx.",
           "These tests measure immediate recall. Retention needs a later test."),
}


def validate(rows, meta):
    table = lesson.validate_schedule(rows, meta["layout"], units())
    templates = {**meta["templates"], meta["blank"]: None}
    pos = 0
    for unit, (arm,stage,phase,count,parent,child) in zip(meta["units"],units(),strict=True):
        expected = dict(arm=arm,stage=stage,phase=phase,count=count,start=pos,parent=parent,child=child)
        require(all(unit[k]==v for k,v in expected.items()), "wrong branch or checkpoint")
        training = phase=="lesson"
        cues = demonstrations(arm) if training else blind(meta["seed"])
        for j,cue in enumerate(cues):
            r = rows[pos+j]
            require((r["j"],r["cue"],r["expected"],r["pid"])==(j,cue,TARGET[cue],unit["pid"]),
                    f"wrong exercise in {arm} at {j}")
            require(r["example"]==(TARGET[cue] if training else None) and not r["misleading"]
                    and r["feedback"] is None and r["before"]==r["after"]==meta["blank"]
                    and (r["stimulus"]!=r["demonstration"])==training, "unexpected instruction")
            require(r["port"]==r["net"]["choice"] and r["answer"] in templates
                    and templates[r["answer"]]==r["sent"], "unexpected displayed response")
        pos += count
    return table


class Layout(lesson.Layout):
    study = "E8c"
    title = "Teaching order   /   1,156 cells"
    question = "Does example order matter?"
    intro = (
        ("One starting point", "Each branch loads the same saved network."),
        ("Twelve examples", "Six show x with a. Six show xx with d."),
        ("Eight orders", "The first cue and the block length vary."),
        ("Immediate test", "The network sees each cue without an example."))
    arms = {arm: f"{arm}    /    Start with {demonstrations(arm)[0]}    •    Block size {arm[1]}"
            for arm in ARMS}

    @staticmethod
    def prompt(row):
        j = row["j"]
        if row["phase"] == "blind":
            return f"Test {j+1} / 12", "Only the cue is shown", "Frozen"
        n = int(row["arm"][1])
        block = f"Block {j//n+1} of {12//n}   ·   Position {j%n+1} of {n}"
        return f"Example {j+1} / 12", block, "Learning"


def editions(folder, frames, rows, meta, fps, speed):
    results = lesson.blind_results(rows)
    film.write(folder/"Blind.json", results)
    report = []
    for arm in ARMS:
        hits = results[arm]["immediate"].values()
        report.append(f"{arm}   •   " + "   /   ".join(f"{h} of {n}" for h,n in hits))
    # A branch label or test note becomes visible with its first recorded cue.
    starts = {}
    for i,mark in enumerate(frames):
        if mark.seen >= 0:
            row = rows[mark.seen]
            starts.setdefault((row["arm"],row["phase"]),i)
    require(len(starts)==2*len(ARMS), "incomplete order recording")
    answer = []
    for name,factor in (("Full",1),("Guide",speed)):
        hz = int(fps*factor)
        subs, overlay, chapters = [], [], []
        for ((arm,phase),a),stop in zip(starts.items(),list(starts.values())[1:]+[len(frames)],strict=True):
            if phase=="lesson" and arm[0]=="x":
                t = a//hz if chapters else 0
                heading = "Switch after each example" if arm=="x1" else f"Blocks of {arm[1]}"
                chapters.append(f"{t//60:02}:{t%60:02} {heading} · Both starting cues")
            note = NOTES[arm][int(phase=="blind")]
            b = min(a+7*hz,stop)
            cue = f"{len(subs)+1}\n{timestamp(round(1000*a/hz))} --> {timestamp(round(1000*b/hz))}\n"
            subs.append(cue+textwrap.fill(note,46)+"\n")
            overlay.append(cue+note+"\n")
        (folder/f"{name}.en.srt").write_text("\n".join(subs))
        if name=="Guide":
            (folder/"Guide-overlay.srt").write_text("\n".join(overlay))
        chapter_text = "\n".join(chapters)+"\n"
        (folder/f"{name}.chapters.txt").write_text(chapter_text)
        title = (f"Does the Order of Examples Matter? | NERVA E8c • {meta['layout'].title()} "
                 f"• {meta['seed']} • {name}")
        description = (
            "The lab shows x with a six times and xx with d six times on a Debian desktop. "
            "Each of eight branches restores the same network after twelve reversed examples "
            "in E8b. Each branch changes the order of the correct examples. The lab supplies "
            "the examples in purple. The network chooses its own key in green or stays silent. "
            "It receives images of the screen and copies of its actions. Scores are visible only to viewers.\n\n"
            "In xN the first cue is x. In yN the first cue is xx. N counts consecutive examples "
            "of one cue. After twelve examples a frozen copy takes an immediate test with no "
            "examples. Every cue appears twice. Silence counts as a miss.\n\n"
            "Immediate hits by cue family   x / xx   •   o / oo   •   a / d\n"
            + "\n".join(report) +
            "\n\nThe study requires four hits on x and xx for both starting cues at the same "
            "block length in both guests. The o and oo scores measure transfer to another shape. "
            "The a and d scores measure copying. This recording covers one guest. Retention is "
            "assessed separately. The eight branches share a starting state.\n\n"
            "The 1,156 neurons include two motor cells. Only a unique maximum above 0.25 sends a key. "
            "Bars share a scale within a window. The maps show opposite polarities of visual changes "
            "in the last completed window. The feedback map stays empty. The simulation clock follows "
            "the restored state. Device cards group presses and releases by source within a turn. "
            "CPU and RAM refer to the model process. GPU and VRAM cover the device.\n\n"
            f"Silent {factor:g}× playback with all {len(frames):,} camera frames in order. "
            "English captions supplied.\n\nChapters\n"+chapter_text)
        (folder/f"{name}.txt").write_text(title+"\n\n"+description)
        answer.append(dict(edition=name,title=title,description=description,language="en",
                           release="Pending owner approval",thumbnail="Thumbnail.jpg"))
    return answer


def thumbnail(run, folder, rows):
    # First training image, selected without looking at the response.
    row = rows[0]
    key = row["demonstration"]
    with Image.open(run/"frames"/(key+".png")) as display:
        pixels = f"{display.width},{display.height}:".encode()+display.tobytes()
        require(display.mode=="RGB" and sha256(pixels).hexdigest()==key, "changed training image")
        band = display.crop((0,0,1280,165))
    image = Image.new("RGB",(1280,720),BG)
    d = ImageDraw.Draw(image)
    label(d,52,59,"NERVA    /    DEBIAN LAB",31,MINT,bold=True)
    label(d,46,164,"Same examples.",84,bold=True)
    label(d,46,271,"Different order.",84,GOLD,bold=True)
    for k,arm in enumerate(("x1","x6")):
        y = 392+83*k
        label(d,53,y,arm,32,LILAC,bold=True)
        for j,cue in enumerate(r["cue"] for r in rows if r["arm"]==arm and r["phase"]=="lesson"):
            x = 130+92*j
            d.rounded_rectangle((x,y-34,x+80,y+34),10,fill=PANEL)
            label(d,x+40,y,cue,32,WHITE if cue=="x" else MINT,bold=True,anchor="mm")
    image.paste(band,(0,555))
    image.save(folder/"Thumbnail.jpg",quality=94,subsampling=0)
    return dict(sample=0,field="demonstration",image=key)


def export(run, speed=1.5):
    meta = json.loads((run/"meta.json").read_text())
    require(meta.get("completed") and meta.get("lesson") and meta.get("order")
            and meta["mislead"]==12 and meta["source"]=="demonstration", "expected a completed E8c run")
    for key in ("wrong",*ARMS):
        require(film.digest(run/(key+".nvm"))==meta["checkpoints"][key], f"changed checkpoint {key}")
    lesson.render(run,meta,speed,validate,Layout,editions,thumbnail,lesson=True,order=True,
                  mislead=12,parent_journal=meta["parent_journal"],checkpoints=meta["checkpoints"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    args = parser.parse_args()
    export(args.run.resolve())
