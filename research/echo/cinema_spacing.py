"""E8d. Compare stimulus timing on the model clock and the actual recording clock."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import textwrap

from PIL import Image, ImageDraw

from . import cinema as film
from . import cinema_lesson as lesson
from .audit import require
from .cinema import BG, GOLD, LILAC, MINT, MUTED, WHITE, label
from .cinema_text import timestamp
from .lesson import TARGET, blind
from .spacing import ARMS, LAGS, demonstrations, units

NOTES = (
    ("Does waiting longer before an example change what the network learns?",
     "Without examples, can it choose a for x and d for xx?"),
    ("Each branch restores the same network after twelve misleading examples.",
     "Green marks the network’s choice. A silent turn counts as a miss."),
    ("The model measures the gap in microseconds. The recording uses milliseconds.",
     "Every blind test presents the cue at 300 microseconds on the model clock."),
    ("The capture gap includes the added wait, keystroke and screen capture time.",
     "The weights freeze for testing. The network sees only the cue."),
    ("This 300 microsecond gap repeats the original alternating lesson.",
     "Look for four hits on x and xx. Each cue appears twice."),
    ("The lab switches the first cue to xx and keeps the same gap.",
     "The middle score checks whether the response carries over to o and oo."),
    ("The example still arrives at 600 microseconds. The cue now arrives earlier.",
     "A new frozen copy takes each test. The next branch starts from the saved state."),
    ("An earlier cue has longer to fade before the network chooses a key.",
     "The final column counts correct copies of a and d."),
    ("At the longest gap, the cue arrives as soon as the model window begins.",
     "Compare this test with the next one. Only the starting cue changes in practice."),
    ("The network receives screen images and copies of its own actions.",
     "This test measures immediate recall. Retention needs a separate test."),
)


def capture_ms(row):
    """Elapsed host time between the two recorded screen grabs, including device overhead."""
    return (row["shown_demo"]-row["shown"])/1000


def check_clocks(row, lag):
    training = row["phase"]=="lesson"
    require(row["t"]<=row["shown"]<=row["shown_demo"]<=row["seen"], "unordered screen captures")
    require(capture_ms(row)>=lag if training else capture_ms(row)==0, "wrong capture interval")
    net = row["net"]
    feedback,cue,example = net["views"]
    require(not feedback and cue and bool(example)==training, "wrong visual input")
    # Shared sensors are refractory on the second volley. The blind timing is fixed.
    offset = 600-lag if training else 300
    expected = [(offset,c) for c in cue]+[(600,c) for c in example if c not in cue]
    spikes = [(t-net["start"],c) for t,c in net["spikes"] if t<=net["start"]+610]
    require(sorted(spikes)==sorted(expected), "wrong model interval")


def validate(rows, meta):
    require(meta["lags"]=={a:int(a[1:]) for a in ARMS}, "unregistered timing")
    table = lesson.validate_schedule(rows,meta["layout"],units())
    answers = {**meta["templates"],meta["blank"]:None}
    pos = 0
    for block, spec in zip(meta["units"],units(),strict=True):
        arm,stage,phase,count,parent,child = spec
        require(tuple(block[k] for k in ("arm","stage","phase","count","parent","child"))==spec
                and block["start"]==pos, "unexpected checkpoint or stage")
        training = phase=="lesson"
        for j,cue in enumerate(demonstrations(arm) if training else blind(meta["seed"])):
            r = rows[pos+j]
            require((r["j"],r["cue"],r["expected"],r["pid"])==(j,cue,TARGET[cue],block["pid"])
                    and r["example"]==(TARGET[cue] if training else None), "wrong example or cue")
            require(r["feedback"] is None and not r["misleading"] and r["before"]==r["after"]==meta["blank"]
                    and (r["stimulus"]!=r["demonstration"])==training, "unexpected display")
            require(r["port"]==r["net"]["choice"] and answers[r["answer"]]==r["sent"], "wrong answer")
            check_clocks(r,meta["lags"][arm])
        pos += count
    return table


class Layout(lesson.Layout):
    study = "E8d"
    title = "Example timing   /   1,156 cells"
    question = "Does the delay matter?"
    intro = (
        ("Teaching", "The lab shows x with a and xx with d."),
        ("Two clocks", "Model gaps use µs. Capture gaps use ms."),
        ("Ten branches", "Five delays, each with both starting cues."),
        ("Immediate test", "The network sees each cue without an example."))
    arms = {a:f"{a}   /   Start with {demonstrations(a)[0]}   •   Model gap in practice {a[1:]} µs" for a in ARMS}

    @staticmethod
    def prompt(row):
        j = row["j"]+1
        if row["phase"]=="blind":
            return f"Test {j} / 12", "Cue at +300 µs   ·   No example", "Frozen"
        return f"Example {j} / 12", f"Captures {capture_ms(row):.1f} ms apart", "Learning"

    def current(self, d, mark):
        super().current(d,mark)
        # During a long pause the last input remains visible until the next complete pair.
        i = mark.seen+1
        if 0<i<len(self.rows) and self.rows[i]["t"]<=mark.captured:
            label(d,245,105,f"Preparing input {i+1}",17,GOLD,limit=205)


def captions(folder, name, frames, rows, hz):
    starts = {}
    for i,mark in enumerate(frames):
        if mark.seen>=0:
            row = rows[mark.seen]
            starts.setdefault((row["arm"],row["phase"]),i)
    require(list(starts)==[(a,p) for a,_,p,*_ in units()], "missing branch in recording")
    chapters, captions, overlay = [], [], []
    notes = [line for pair in NOTES for line in pair]
    stops = [*list(starts.values())[1:],len(frames)]
    for i,(((arm,phase),a),stop,text) in enumerate(zip(starts.items(),stops,notes,strict=True),1):
        if phase=="lesson" and arm[0]=="x":
            t = a//hz if chapters else 0
            chapters.append(f"{t//60:02}:{t%60:02} Model gap {arm[1:]} µs · Both starting cues")
        b = min(a+7*hz,stop)
        cue = f"{i}\n{timestamp(round(1000*a/hz))} --> {timestamp(round(1000*b/hz))}\n"
        captions.append(cue+textwrap.fill(text,46)+"\n")
        overlay.append(cue+text+"\n")
    (folder/f"{name}.en.srt").write_text("\n".join(captions))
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
        gaps = [capture_ms(r) for r in rows if r["arm"]==arm and r["phase"]=="lesson"]
        hits = "   /   ".join(f"{h} of {n}" for h,n in results[arm]["immediate"].values())
        report.append(f"{arm}   •   {min(gaps):.1f}–{max(gaps):.1f} ms   •   {hits}")
    answer = []
    for name,factor in (("Full",1),("Guide",speed)):
        chapter_text = captions(folder,name,frames,rows,int(fps*factor))
        title = (f"Does a Longer Pause Before an Example Help? | NERVA E8d • {meta['layout'].title()} "
                 f"• {meta['seed']} • {name}")
        description = (
            "The lab alternates x with a and xx with d, six examples of each. Each branch starts "
            "from the same saved network after twelve misleading examples in E8b. In x branches "
            "the first cue is x. In y branches it is xx. Purple marks the lab example and green "
            "the network’s own choice. The input panel updates once the complete display is available.\n\n"
            "The number in each branch name gives the practice gap on the model clock in microseconds. "
            "The example arrives at 600 µs and the network chooses at 610 µs. The cue moves earlier "
            "as the gap grows. The host adds one millisecond of waiting per microsecond of model gap. "
            "The measured interval between screen captures also includes device and recording time.\n\n"
            "In the immediate test, learning stops. The cue always arrives at 300 µs without an "
            "example. Each cue appears twice. A silent turn counts as a miss.\n\n"
            "Branch   •   Capture range   •   Hits on x / xx, o / oo, a / d\n"
            + "\n".join(report) +
            "\n\nThe study requires four hits on x and xx with both starting cues in both guests "
            "at the same delay. This recording covers one guest. Transfer to o and oo and copying "
            "a and d are separate checks. Retention is assessed offline.\n\n"
            "Only a unique motor maximum above 0.25 sends a key. The bars share a scale within "
            "a window. The maps show visual changes in the last completed window. Device cards "
            "count presses and releases by source. CPU and RAM refer to the model process. GPU "
            "and VRAM cover the device. The model clock follows each restored state.\n\n"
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
        require(display.mode=="RGB" and sha256(data).hexdigest()==key,"changed training image")
        band = display.crop((0,0,1280,165))
    image = Image.new("RGB",(1280,720),BG)
    d = ImageDraw.Draw(image)
    label(d,52,59,"NERVA    /    DEBIAN LAB",31,MINT,bold=True)
    label(d,46,170,"Does timing matter?",94,bold=True,limit=1180)
    label(d,52,304,"Model gap",35,MUTED)
    for lag,y in ((LAGS[0],380),(LAGS[-1],465)):
        label(d,52,y,f"{lag} µs",42,GOLD,bold=True)
        a,b = 1090-lag,1090
        d.line((a,y,b,y),MUTED,6)
        for x,col,tag,offset,anchor in ((a,WHITE,"Cue",-30,"rm"),(b,LILAC,"Example",30,"lm")):
            d.ellipse((x-13,y-13,x+13,y+13),fill=col)
            label(d,x+offset,y,tag,31,col,bold=True,anchor=anchor)
    image.paste(band,(0,555))
    image.save(folder/"Thumbnail.jpg",quality=94,subsampling=0)
    return dict(sample=0,field="demonstration",image=key)


def export(run, speed=1.5):
    meta = json.loads((run/"meta.json").read_text())
    require(meta.get("completed") and meta.get("lesson") and meta.get("spacing")
            and meta["mislead"]==12 and meta["source"]=="demonstration","expected a completed E8d run")
    for key in ("wrong",*ARMS):
        require(film.digest(run/(key+".nvm"))==meta["checkpoints"][key],f"changed checkpoint {key}")
    lesson.render(run,meta,speed,validate,Layout,editions,thumbnail,lesson=True,spacing=True,
                  mislead=12,lags=meta["lags"],parent_journal=meta["parent_journal"],
                  parent_binary=meta["parent_binary"],checkpoints=meta["checkpoints"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    args = parser.parse_args()
    export(args.run.resolve())
