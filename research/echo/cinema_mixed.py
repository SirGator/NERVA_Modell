"""Private E9a films. Show the interrupted lesson, mixed pairs and independent tests."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import textwrap

from PIL import Image, ImageDraw

from . import cinema as film
from . import cinema_lesson as lesson
from . import cursor, mixed, mixed_audit
from .audit import require
from .cinema import BG, BLUE, GOLD, LILAC, MINT, MUTED, WHITE, label
from .cinema_spacing import capture_ms, check_clocks
from .cinema_text import timestamp

ARMS = mixed.ARMS
GROUPS = {
    "Singles": {s for s in mixed.NEW if len(s.strip())==1},
    "Doubles": {c+c for c in mixed.NOVEL},
    "Mixed pairs": set(mixed.MIXED),
    "Earlier set": {s for s in cursor.DISPLAYS if s.strip()},
    "Own keys": {"a","d"},
}
UNCREDITED = {" ","  "}
NOTES = (
    "Does a network respond to two letters when they are different?",
    "This first frozen test follows five examples of a single x beside a space.",
    "A dot in the panel stands for one real space on the desktop.",
    "The four new letters are b, e, k and w. Look for both be and eb.",
    "The 28 new displays include twelve mixed pairs. Each display counts once.",
    "Practice resumes from the saved network. The test ran on a separate copy.",
    "The lab expects a for one visible letter and d for two, even when they differ.",
    "The single-letter group includes letters with a space on either side.",
    "Doubles repeat one letter. A rule for matching letters can miss mixed pairs.",
    "The earlier set contains 24 displays. The two space controls have no score.",
    "This branch starts with two letters. The fifth single comes one turn later.",
    "The order of the 56 test displays stays the same for this guest.",
    "The cue appears on its own. A frozen copy must choose a key or stay silent.",
    "The own-key probes check whether the network can still copy a and d.",
    "Each double and each mixed pair leave the cursor in the same column.",
    "The final practice block completes the original sequence of 24 examples.",
    "The new displays test unseen letters in both positions and both orders.",
    "Green marks the network’s response. A silent turn counts as a miss.",
    "The network receives screen images and copies of its own actions.",
    "These tests measure immediate recall. Retention is assessed separately.",
)


def scores(rows):
    """The first three groups partition the novel displays. No blank control is scored."""
    result = {}
    for key,cues in GROUPS.items():
        answers = [r["sent"]==r["expected"] for r in rows if r["cue"] in cues]
        result[key] = (sum(answers),len(answers))
    result["All new"] = tuple(map(sum,zip(result["Singles"],result["Doubles"],result["Mixed pairs"])))
    return result


def validate(rows,meta,previous):
    table = mixed_audit.schedule(meta,rows)
    for first in "xy":
        mixed_audit.compare(first,rows,previous)
    require([len(g) for g in GROUPS.values()]==[12,4,12,24,2]
            and len(set.union(*GROUPS.values(),UNCREDITED))==56
            and set.union(*GROUPS.values(),UNCREDITED)==set(mixed.DISPLAYS), "overlapping test groups")
    answers = {**meta["templates"],meta["blank"]:None}
    images = {}
    for row in rows:
        training = row["phase"]=="lesson"
        check_clocks(row,450)
        require(row["before"]==row["after"]==meta["blank"]
                and row["stimulus"]==images.setdefault(row["cue"],row["stimulus"])
                and (row["stimulus"]!=row["demonstration"])==training
                and answers[row["answer"]]==row["sent"] and row["net"]["neurons"]==1156,
                "unexpected visual input or motor outcome")
    require(len(set(images.values()))==56,"missing distinct probe images")
    return table


def checkpoint(arm):
    first = "Single first" if arm[0]=="x" else "Double first"
    return f"{arm}   /   {first}   •   Test after {arm[1:]} padded singles"


class Layout(lesson.Layout):
    study = "E9a"
    title = "Mixed letters   /   1,156 cells"
    question = "Must the two letters match?"
    intro = (
        ("Two practice sequences", "One starts with a single x and one with xx."),
        ("Two test points", "Pause after 5 and 12 padded singles."),
        ("New letters", "Test b, e, k and w alone and in pairs."),
        ("Frozen tests", "The network sees no example during a test."))

    def current(self,d,mark):
        if mark.seen<0:
            return super().current(d,mark)
        i = mark.seen
        row = self.rows[i]
        cue,arm,j = row["cue"],row["arm"],row["j"]
        training = row["phase"]=="lesson"
        state = "Practice" if training else "Frozen"
        tint = LILAC if training else BLUE
        label(d,1312,105,f"{checkpoint(arm)}   •   {state}",21,tint,anchor="rm",bold=True,limit=860)
        if i+1<len(self.rows) and self.rows[i+1]["t"]<=mark.captured:
            label(d,245,105,f"Preparing input {i+2}",17,GOLD,limit=195)
        label(d,1352,119,f"Input {i+1} / {len(self.rows)}",21,bold=True)
        if training:
            offset = 0 if arm.endswith("5") else len(mixed.demonstrations(arm[0]+"5"))
            stage = f"Example {offset+j+1} / 24"
        else:
            stage = f"Probe {j+1} / 56"
        label(d,1880,119,stage,20,tint,anchor="rm",bold=True)
        answer = (row["sent"] or "Silent") if mark.decided>=i else "…"
        mid = ("LAB EXAMPLE",row["example"],LILAC) if training else ("CURSOR COLUMN",len(cue),GOLD)
        for k,(head,value,color) in enumerate((("CUE",cue.replace(" ","·"),WHITE),mid,
                                               ("CHOICE",answer,MINT if mark.decided>=i else MUTED))):
            x = 1352+180*k
            d.rounded_rectangle((x,149,x+168,247),10,fill=BG)
            label(d,x+84,173,head,15,MUTED,bold=True,anchor="mm")
            label(d,x+84,216,value,32,color,bold=True,anchor="mm",limit=149)
        label(d,1352,270,"· means one space",17,BLUE,bold=True)
        block = self.rows[self.block[i]:min(i,mark.decided)+1]
        if training:
            shown = self.rows[self.block[i]:i+1]
            singles = sum(r["example"]=="a" for r in shown)+(0 if arm.endswith("5") else 5)
            label(d,1880,270,f"{singles} padded singles so far" if singles!=1 else "1 padded single so far",
                  17,GOLD,anchor="rm")
            label(d,1352,316,f"Model gap 450 µs   •   Captures {capture_ms(row):.1f} ms apart",20,limit=520)
            label(d,1352,360,"Recent choices in this practice block",17,MUTED)
            choices = "   ".join(r["sent"] or "–" for r in block[-12:])
            label(d,1352,394,choices or "—",20,MINT,bold=True,limit=524)
            return
        family = next((name for name,group in GROUPS.items() if cue in group),"Unscored control")
        label(d,1880,270,family,17,GOLD if cue in UNCREDITED else BLUE,anchor="rm",bold=True)
        totals = scores(block)
        for k,key in enumerate(("Singles","Doubles","Mixed pairs","All new","Earlier set","Own keys")):
            x,y = 1352+180*(k%3),301+65*(k//3)
            hits,total = totals[key]
            label(d,x,y,key,17,WHITE if family==key else MUTED,bold=family==key)
            label(d,x,y+29,f"{hits} / {total}" if total else "—",20,MINT,bold=True)


def captions(folder, name, frames, rows, hz):
    starts = {}
    for i,mark in enumerate(frames):
        if mark.seen>=0:
            r = rows[mark.seen]
            part = 0 if r["phase"]=="lesson" else 1+r["j"]//14
            starts.setdefault((r["arm"],part),i)
    require(list(starts)==[(a,k) for a in ARMS for k in range(5)], "incomplete probe group")
    chapters, subtitles, overlay = [], [], []
    stops = [*list(starts.values())[1:],len(frames)]
    for i,(((arm,part),a),stop,note) in enumerate(zip(starts.items(),stops,NOTES,strict=True),1):
        if not part:
            t = a//hz if chapters else 0
            chapters.append(f"{t//60:02}:{t%60:02} {checkpoint(arm)}")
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
    results, report = {}, []
    for arm in ARMS:
        tests = [r for r in rows if r["arm"]==arm and r["phase"]=="blind"]
        counts = scores(tests)
        controls = [next(r["sent"] for r in tests if r["cue"]==" "*n) for n in (1,2)]
        results[arm] = dict(immediate=counts,spaces=controls)
        line = "   •   ".join(f"{h}/{n}" for h,n in counts.values())
        report.append(arm+"   •   "+line+"   •   "+", ".join(v or "silent" for v in controls))
    film.write(folder/"Blind.json",results)
    answer = []
    for name,factor in (("Full",1),("Guide",speed)):
        chapter_text = captions(folder,name,frames,rows,int(fps*factor))
        title = (f"Must the Two Letters Match? | NERVA E9a • {meta['layout'].title()} "
                 f"• {meta['seed']} • {name}")
        description = (
            "The lab shows one x beside a space with the example a, and xx with the example d. "
            "Practice starts with a single in x branches and a double in y branches. Each repeats "
            "a previous lesson. The first test follows five padded singles, after nine examples "
            "in x5 and ten in y5. The second follows twelve singles and twelve doubles in total. "
            "Each test uses a frozen copy. Learning resumes from the saved state before the test.\n\n"
            "A dot in the viewer panel marks one typed space. Purple marks the lab example and "
            "green the network’s answer. The model gap is 450 µs in practice. Capture times "
            "include the added wait and device time. Tests show only the cue. No score reaches "
            "the circuit.\n\n"
            "Each test contains 28 new displays of b, e, k and w. Twelve show a single letter alone "
            "or beside a space, four repeat the same letter, and twelve show different letters in "
            "both orders. The lab expects a for one letter and d for two. Silence counts as a miss. "
            "The 24 earlier displays and two own-key probes are separate. One and two spaces alone "
            "have no target.\n\n"
            "Hits on singles, doubles, mixed pairs, earlier set, own keys and all 28 new displays. "
            "The last two responses are to one and two spaces.\n"
            + "\n".join(report) +
            "\n\nThe study requires all 28 new displays correct at the first test with both starts "
            "and both guests. This recording covers one guest. Retention after 32, 128 and 512 "
            "free turns is tested offline. Even full success would apply only to this display family.\n\n"
            "The maps show visual changes in the last completed window. A unique motor maximum "
            "above 0.25 sends a key. Device cards count presses and releases. CPU and RAM refer "
            "to the model process. GPU and VRAM cover the device.\n\n"
            f"Silent {factor:g}× playback with all {len(frames):,} camera frames in order. "
            "English captions supplied.\n\nChapters\n"+chapter_text)
        (folder/f"{name}.txt").write_text(title+"\n\n"+description)
        answer.append(dict(edition=name,title=title,description=description,language="en",
                           release="Pending owner approval",thumbnail="Thumbnail.jpg"))
    return answer


def thumbnail(run, folder, rows):
    image = Image.new("RGB",(1280,720),BG)
    d = ImageDraw.Draw(image)
    label(d,52,59,"NERVA    /    BLIND TEST",31,MINT,bold=True)
    label(d,46,175,"Must the letters match?",91,bold=True,limit=1180)
    samples = []
    for j,(cue,tag) in enumerate((("b ","Single"),("bb","Double"),("be","Mixed"))):
        row = next(r for r in rows if r["phase"]=="blind" and r["cue"]==cue)
        key = row["stimulus"]
        with Image.open(run/"frames"/(key+".png")) as display:
            data = f"{display.width},{display.height}:".encode()+display.tobytes()
            require(display.mode=="RGB" and sha256(data).hexdigest()==key,"changed probe image")
            strip = display.crop((0,27,780,97))
        y = 287+133*j
        d.rectangle((30,y,826,y+106),fill="black")
        image.paste(strip,(46,y+18))
        label(d,877,y+53,tag,52,GOLD if j==2 else WHITE,bold=True)
        samples.append(dict(sample=row["i"],field="stimulus",image=key))
    image.save(folder/"Thumbnail.jpg",quality=94,subsampling=0)
    return dict(strips=samples)


def export(run, parent=None, speed=1.5):
    parent = parent or run.parents[1]/"08"/"counter"/run.name
    meta = json.loads((run/"meta.json").read_text())
    require(meta.get("completed") and meta.get("mixed") and
            film.digest(parent/"journal.jsonl")==meta["parent_journal"], "expected completed matched E9a")
    previous = film.lines(parent/"journal.jsonl","decided")
    for key in (*ARMS,"x450-24","y450-24"):
        require(film.digest(run/(key+".nvm"))==meta["checkpoints"][key],f"changed checkpoint {key}")
    for first in "xy":
        for key,prior in ((first+"12",first+"1"),(first+"450-24",first+"450-24")):
            require(film.digest(parent/(prior+".nvm"))==meta["checkpoints"][key],"E8g state mismatch")

    def check(rows,metadata):
        return validate(rows,metadata,previous)

    lesson.render(run,meta,speed,check,Layout,editions,thumbnail,lesson=True,mixed=True,
                  spacing=True,lags=meta["lags"],parent_journal=meta["parent_journal"],
                  checkpoints=meta["checkpoints"],audit=film.digest(Path(mixed_audit.__file__)),
                  controls="Spaces are unscored. One space, then two. All new counts only b, e, k and w.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    parser.add_argument("--parent",type=Path,help="matched E8g folder outside the study tree")
    args = parser.parse_args()
    export(args.run.resolve(),args.parent)
