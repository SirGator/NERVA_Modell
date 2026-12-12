"""E8e. Resume the E8d lessons and show cumulative practice counts on both editions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import textwrap

from PIL import Image, ImageDraw

from . import cinema as film
from . import cinema_lesson as lesson
from . import cinema_spacing as spacing
from . import dose_audit
from .audit import require
from .cinema import BG, GOLD, GRID, MINT, MUTED, PANEL, WHITE, label
from .cinema_text import timestamp
from .dose import ARMS, BASES, demonstrations, units
from .lesson import TARGET

NOTES = (
    "Does a correct choice during practice survive when the example disappears?",
    "After 24 examples, the network sees each cue twice without help.",
    "Practice resumes from the saved network. The blind test ran on a separate copy.",
    "Look for four hits on x and xx. A silent turn counts as a miss.",
    "This branch started with xx. It already saw twelve examples in the earlier run.",
    "The goal is a for one x and d for two. The network chooses each key.",
    "Purple shows the example from the lab. Green shows the network’s own choice.",
    "The middle score tests a change of shape from x and xx to o and oo.",
    "The practice gap now grows to 450 microseconds on the model clock.",
    "The cue still arrives at 300 microseconds in each blind test.",
    "Each new block adds six examples of x with a and six of xx with d.",
    "The last column counts how often the network copies a and d.",
    "Watch the recorded capture time in milliseconds beside the model gap.",
    "The maps show the last completed window. The network receives screen images.",
    "The final block brings this branch to 36 examples in all.",
    "This test measures immediate recall. Retention needs a separate test.",
)


def total(arm):
    return int(arm.split("-")[1])


def validate(rows, meta, parent):
    dose_audit.schedule(meta,parent,rows)
    table = lesson.validate_schedule(rows,meta["layout"],units())
    answers = {**meta["templates"],meta["blank"]:None}
    for row in rows:
        spacing.check_clocks(row,meta["lags"][row["arm"]])
        require(row["before"]==row["after"]==meta["blank"]
                and (row["stimulus"]!=row["demonstration"])==(row["phase"]=="lesson")
                and answers[row["answer"]]==row["sent"], "unexpected visual evidence")
    return table


class Layout(spacing.Layout):
    study = "E8e"
    title = "More examples   /   1,156 cells"
    question = "Do more examples help?"
    intro = (
        ("Continued practice", "Each branch has already seen twelve examples."),
        ("Two training gaps", "The model uses gaps of 300 or 450 µs."),
        ("Two checkpoints", "We test after 24 and 36 examples in total."),
        ("Separate test copies", "Practice always resumes from a learning state."))
    arms = {a:f"{a}   /   {demonstrations(a)[0]} first   •   Model gap in practice {a[1:4]} µs" for a in ARMS}

    @staticmethod
    def prompt(row):
        count = total(row["arm"])
        if row["phase"]=="blind":
            return f"Test {row['j']+1} / 12", f"After {count} examples   ·   Cue only", "Frozen"
        _,gap,state = spacing.Layout.prompt(row)
        return f"Example {count-12+row['j']+1} of {count}",gap,state


def captions(folder, name, frames, rows, hz):
    starts = {}
    for i,mark in enumerate(frames):
        if mark.seen>=0:
            row = rows[mark.seen]
            starts.setdefault((row["arm"],row["phase"]),i)
    require(list(starts)==[(a,p) for a,_,p,*_ in units()], "missing practice or test")
    chapters, subtitles, overlay = [], [], []
    stops = [*list(starts.values())[1:],len(frames)]
    for i,(((arm,phase),a),stop,note) in enumerate(zip(starts.items(),stops,NOTES,strict=True),1):
        if phase=="lesson" and total(arm)==24:
            t = a//hz if chapters else 0
            first = demonstrations(arm)[0]
            chapters.append(f"{t//60:02}:{t%60:02} {arm[1:4]} µs · {first} first · 24 and 36 examples")
        b = min(a+7*hz,stop)
        cue = f"{i}\n{timestamp(round(1000*a/hz))} --> {timestamp(round(1000*b/hz))}\n"
        subtitles.append(cue+textwrap.fill(note,46)+"\n")
        overlay.append(cue+note+"\n")
    (folder/f"{name}.en.srt").write_text("\n".join(subtitles))
    if name=="Guide":
        (folder/"Guide-overlay.srt").write_text("\n".join(overlay))
    chapter_text = "\n".join(chapters)+"\n"
    (folder/f"{name}.chapters.txt").write_text(chapter_text)
    return chapter_text


def editions(folder, frames, rows, meta, fps, speed):
    results = lesson.blind_results(rows)
    film.write(folder/"Blind.json",results)
    report = []
    for arm in ARMS:
        training = [r for r in rows if r["arm"]==arm and r["phase"]=="lesson"]
        matches = sum(r["sent"]==TARGET[r["cue"]] for r in training)
        hits = "   /   ".join(f"{h} of {n}" for h,n in results[arm]["immediate"].values())
        report.append(f"{arm}   •   {matches} of 12   •   {hits}")
    answer = []
    for name,factor in (("Full",1),("Guide",speed)):
        chapter_text = captions(folder,name,frames,rows,int(fps*factor))
        title = (f"How Many Examples Does It Take? | NERVA E8e • {meta['layout'].title()} "
                 f"• {meta['seed']} • {name}")
        description = (
            "The lab shows x with a and xx with d. Four branches resume after twelve correct "
            "examples in E8d. Each adds twelve more examples, takes a blind test on a frozen copy, "
            "then resumes practice and repeats the test after 36 examples in total. The model "
            "clock follows the learning state each time it is restored.\n\n"
            "The first cue is x in x branches and xx in y branches. The number before the dash "
            "gives the model gap in microseconds. The number after it counts correct examples "
            "shown since the earlier misleading lesson. The experiment keeps the 300 µs control "
            "and explores 450 µs after seeing the earlier practice results.\n\n"
            "Purple shows the lab example and green the network’s own choice. The capture gap "
            "in milliseconds includes keyboard and display time. Each blind test presents a cue "
            "at 300 µs without an example. Each cue appears twice. Silence counts as a miss.\n\n"
            "Branch   •   Matches in the latest practice block   •   Blind hits on x / xx, o / oo, a / d\n"
            + "\n".join(report) +
            "\n\nThe study requires four hits on x and xx for both starting cues in both guests "
            "at the same gap and example count. This recording covers one guest. Transfer to o and oo, "
            "copying a and d, and retention after free practice are separate checks. Retention "
            "is assessed offline.\n\n"
            "Only a unique motor maximum above 0.25 sends a key. The bars share a scale within "
            "a window. The maps show visual changes in the last completed window. Device cards "
            "count presses and releases by source. CPU and RAM refer to the model process. GPU "
            "and VRAM cover the device.\n\n"
            f"Silent {factor:g}× playback with all {len(frames):,} camera frames in order. "
            "English captions supplied.\n\nChapters\n"+chapter_text)
        (folder/f"{name}.txt").write_text(title+"\n\n"+description)
        answer.append(dict(edition=name,title=title,description=description,language="en",
                           release="Pending owner approval",thumbnail="Thumbnail.jpg"))
    return answer


def thumbnail(run, folder, rows):
    key = rows[0]["demonstration"]
    with Image.open(run/"frames"/(key+".png")) as display:
        data = f"{display.width},{display.height}:".encode()+display.tobytes()
        require(display.mode=="RGB" and sha256(data).hexdigest()==key,"changed teaching image")
        band = display.crop((0,0,1280,165))
    image = Image.new("RGB",(1280,720),BG)
    d = ImageDraw.Draw(image)
    label(d,52,59,"NERVA    /    DEBIAN LAB",31,MINT,bold=True)
    label(d,46,170,"How many examples?",94,bold=True,limit=1180)
    d.line((160,398,1120,398),GRID,9)
    for x,n,color in ((230,12,MUTED),(640,24,WHITE),(1050,36,GOLD)):
        d.rounded_rectangle((x-172,288,x+172,506),20,fill=PANEL)
        label(d,x,361,n,94,color,bold=True,anchor="mm")
        label(d,x,454,"Earlier run" if n==12 else "Blind test",34,color,anchor="mm")
    image.paste(band,(0,555))
    image.save(folder/"Thumbnail.jpg",quality=94,subsampling=0)
    return dict(sample=0,field="demonstration",image=key)


def export(run, parent=None, speed=1.5):
    parent = parent or run.parents[1]/"spacing"/run.name
    meta = json.loads((run/"meta.json").read_text())
    prior = json.loads((parent/"meta.json").read_text())
    require(meta.get("completed") and prior.get("completed") and
            film.digest(parent/"journal.jsonl")==meta["parent_journal"], "missing or changed parent")
    for base in BASES:
        require(film.digest(parent/(base+".nvm"))==meta["checkpoints"][base+"-12"], "changed E8d state")
    for key in (*ARMS,*(b+"-12" for b in BASES)):
        require(film.digest(run/(key+".nvm"))==meta["checkpoints"][key],f"changed checkpoint {key}")
    lesson.render(run,meta,speed,lambda rows,m: validate(rows,m,prior),Layout,editions,thumbnail,
                  lesson=True,spacing=True,dose=True,mislead=12,lags=meta["lags"],
                  parent_journal=meta["parent_journal"],checkpoints=meta["checkpoints"],
                  schedule_audit=film.digest(Path(dose_audit.__file__)))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    parser.add_argument("--parent",type=Path,help="matched E8d folder if stored outside the study tree")
    args = parser.parse_args()
    export(args.run.resolve(),args.parent)
