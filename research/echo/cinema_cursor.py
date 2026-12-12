"""E8f. Offline films of the six frozen cursor probes, including unscored spaces."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import textwrap

from PIL import Image, ImageDraw

from . import cinema as film
from . import cinema_lesson as lesson
from .audit import require
from .cinema import BG, BLUE, GOLD, MINT, MUTED, PANEL, WHITE, label
from .cinema_spacing import check_clocks
from .cinema_text import timestamp
from .cursor import ARMS, GLYPHS, probes, units
from .lesson_audit import verify_motor

GROUPS = ("x","o",GLYPHS[2:])
TITLES = {"base":"After free exploration","wrong":"After twelve misleading examples",
          **{a:f"{a}   /   24 examples   •   {'x' if a[0]=='x' else 'xx'} first   •   {a[1:4]} µs"
             for a in ARMS[2:]}}
NOTES = (
    "Does the network follow the letters or the cursor?",
    "A dot in the panel marks a typed space. The guest sees a real space.",
    "This frozen network previously saw twelve misleading examples.",
    "One visible letter calls for a. Two call for d. Spaces alone have no score.",
    "This network saw 24 correct examples with a gap of 300 microseconds.",
    "Plain pairs compare a single letter with a double letter.",
    "This branch started with xx. It sees the same 26 test inputs.",
    "At column two, a letter and a space compete with two letters.",
    "These examples used a longer gap. Can the network handle unfamiliar shapes?",
    "The last column pools four new letters. Each double counts in both rows.",
    "Every checkpoint is frozen. The green key comes from the network.",
    "A change of cursor position can influence a choice. Counting remains unproven.",
)


def scores(rows):
    """The double belongs to both contrasts. A space-only control belongs to neither."""
    result = {}
    for group in GROUPS:
        plain = {s for c in group for s in (c,c+c)}
        fixed = {s for c in group for s in (c+" "," "+c,c+c)}
        for name,displays in (("plain",plain),("column2",fixed)):
            answers = [r["sent"]==r["expected"] for r in rows if r["cue"] in displays]
            result[group+"-"+name] = (sum(answers),len(answers))
    return result


def validate(rows, meta):
    require(meta["layout"] in ("normal","reverse"),"unknown wiring")
    table = "ad" if meta["layout"]=="normal" else "da"
    answers = {**meta["templates"],meta["blank"]:None}
    order = probes(meta["seed"])
    images = {}
    pos = 0
    for block,spec in zip(meta["units"],units(),strict=True):
        arm,stage,phase,count,_,_ = spec
        require(tuple(block[k] for k in ("arm","stage","phase","count","parent","child"))==spec
                and block["start"]==pos, "unexpected checkpoint or stage")
        for j,cue in enumerate(order):
            r = rows[pos+j]
            net = r["net"]
            target = (None,"a","d")[len(cue.strip(" "))]
            require((r["arm"],r["stage"],r["phase"],r["pid"],r["j"],r["cue"],r["expected"])
                    ==(arm,stage,phase,block["pid"],j,cue,target), "wrong cursor probe")
            require(not r["misleading"] and r["example"] is None and r["feedback"] is None
                    and r["before"]==r["after"]==meta["blank"]!=r["stimulus"]
                    and r["stimulus"]==r["demonstration"]==images.setdefault(cue,r["stimulus"])
                    and answers[r["answer"]]==r["sent"], "unexpected visual evidence")
            require(net["neurons"]==1156 and not any(net[k] for k in
                    ("formed","removed","movement","increase","decrease")), "learning during test")
            verify_motor(r,table)
            check_clocks(r,300)
        pos += count
    require(len(rows)==pos and len(set(images.values()))==26, "missing or duplicated display")
    return table


class Layout(lesson.Layout):
    study = "E8f"
    title = "Cursor position   /   1,156 cells"
    question = "Which visual cue matters?"
    intro = (
        ("Six saved networks", "Each takes the same test with learning frozen."),
        ("One letter or two?", "The lab expects a for one letter and d for two."),
        ("Space controls", "A dot in the panel marks a typed space."),
        ("Cursor at column two", "A letter plus a space ends where two letters do."))

    def current(self,d,mark):
        if mark.seen<0:
            return super().current(d,mark)
        i = mark.seen
        row = self.rows[i]
        cue = row["cue"]
        title = TITLES[row["arm"]]
        label(d,1312,105,f"{title}     •     Frozen test",21,BLUE,anchor="rm",bold=True,limit=860)
        if i+1<len(self.rows) and self.rows[i+1]["t"]<=mark.captured:
            label(d,245,105,f"Preparing input {i+2}",17,GOLD,limit=195)
        label(d,1352,119,f"Input {i+1} / {len(self.rows)}",21,bold=True)
        label(d,1880,119,f"Probe {row['j']+1} / 26",20,BLUE,anchor="rm",bold=True)
        ready = mark.decided>=i
        answer = (row["sent"] or "Silent") if ready else "…"
        for j,(head,value,color) in enumerate((
                ("CUE",cue.replace(" ","·"),WHITE),("CURSOR COLUMN",len(cue),GOLD),
                ("CHOICE",answer,MINT if ready else MUTED))):
            x = 1352+180*j
            d.rounded_rectangle((x,149,x+168,247),10,fill=BG)
            label(d,x+84,173,head,15,MUTED,bold=True,anchor="mm")
            label(d,x+84,216,value,32,color,bold=True,anchor="mm",limit=149)
        label(d,1352,277,"· means one space",18,BLUE,bold=True)
        control = row["expected"] is None
        label(d,1880,277,"Unscored control" if control else "Cue only",18,
              GOLD if control else MUTED,anchor="rm")
        totals = scores(self.rows[self.block[i]:min(i,mark.decided)+1])
        label(d,1352,318,"Hits",17,MUTED)
        label(d,1352,355,"Plain pair",18,WHITE)
        label(d,1352,394,"Cursor at 2",18,WHITE)
        for x,group in zip((1552,1678,1810),GROUPS,strict=True):
            label(d,x,318,"  ".join(group),18,MUTED,anchor="mm")
            for y,kind in ((355,"plain"),(394,"column2")):
                hits,total = totals[group+"-"+kind]
                label(d,x,y,f"{hits} / {total}" if total else "—",20,MINT,bold=True,anchor="mm")


def captions(folder, name, frames, rows, hz):
    starts = {}
    for i,mark in enumerate(frames):
        if mark.seen>=0:
            row = rows[mark.seen]
            starts.setdefault((row["arm"],row["j"]//13),i)
    require(list(starts)==[(a,k) for a in ARMS for k in (0,1)], "missing probe group")
    sections = {"base":"Before and after misleading examples",
                "x300-24":"After 24 examples with a 300 µs gap",
                "x450-24":"After 24 examples with a 450 µs gap"}
    chapters, subtitles, overlay = [], [], []
    stops = [*list(starts.values())[1:],len(frames)]
    for i,(((arm,half),a),stop,note) in enumerate(zip(starts.items(),stops,NOTES,strict=True),1):
        if not half and arm in sections:
            t = a//hz if chapters else 0
            chapters.append(f"{t//60:02}:{t%60:02} {sections[arm]}")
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
        tests = [r for r in rows if r["arm"]==arm]
        counts = scores(tests)
        controls = [next(r["sent"] for r in tests if r["cue"]==" "*n) for n in (1,2)]
        results[arm] = dict(immediate=counts,spaces=controls)
        hits = "   •   ".join(f"{h}/{n}" for h,n in counts.values())
        report.append(f"{arm}   •   {hits}   •   " + ", ".join(v or "silent" for v in controls))
    film.write(folder/"Blind.json",results)
    answer = []
    for name,factor in (("Full",1),("Guide",speed)):
        chapter_text = captions(folder,name,frames,rows,int(fps*factor))
        title = (f"Letters or Cursor Position? | NERVA E8f • {meta['layout'].title()} "
                 f"• {meta['seed']} • {name}")
        description = (
            "Six frozen copies face the same 26 displays. The lab expects a for one visible "
            "letter and d for two. Only the screen images and copies of the network’s own actions "
            "reach the circuit. The score and column labels are for viewers. Green marks the "
            "network’s response. A dot in the panel stands for one real space on the desktop.\n\n"
            "Plain pairs compare x with xx, and likewise for each letter. The cursor starts at "
            "column zero. At column two the inputs are x·, ·x and xx. The double letter counts "
            "in both comparisons. Silence is a miss. One and two spaces alone have no target.\n\n"
            "The first two states come from before and after the misleading examples. The next "
            "four follow 24 correct examples. In x branches practice began with x. In y branches "
            "it began with xx. The numbers 300 and 450 give the earlier practice gap in microseconds. "
            "All probes here use the same timing and show no example.\n\n"
            "Hits in order of plain pair and cursor at two for x, then o, then i m v u. "
            "The last two letters or silences are the responses to one and two spaces.\n"
            + "\n".join(report) +
            "\n\nTransfer to i, m, v and u requires all eight plain decisions and all twelve "
            "decisions with the cursor at two for both starting cues and both guests under "
            "the same condition. This film covers one guest. Even success leaves general "
            "counting ability untested.\n\n"
            "The maps show the last completed window. Motor bars share a scale within a window. "
            "Only a unique maximum above 0.25 sends a key. Device cards count presses and releases. "
            "CPU and RAM refer to the model process. GPU and VRAM cover the device.\n\n"
            f"Silent {factor:g}× playback with all {len(frames):,} camera frames in order. "
            "English captions supplied.\n\nChapters\n"+chapter_text)
        (folder/f"{name}.txt").write_text(title+"\n\n"+description)
        answer.append(dict(edition=name,title=title,description=description,language="en",
                           release="Pending owner approval",thumbnail="Thumbnail.jpg"))
    return answer


def thumbnail(run, folder, rows):
    # Three actual terminal strips. Select by probe alone, before consulting any answer.
    image = Image.new("RGB",(1280,720),BG)
    d = ImageDraw.Draw(image)
    label(d,52,59,"NERVA    /    DEBIAN LAB",31,MINT,bold=True)
    label(d,46,175,"Letters or cursor?",98,bold=True,limit=1180)
    samples = []
    for j,cue in enumerate(("x "," x","xx")):
        row = next(r for r in rows if r["cue"]==cue)
        key = row["stimulus"]
        with Image.open(run/"frames"/(key+".png")) as display:
            data = f"{display.width},{display.height}:".encode()+display.tobytes()
            require(display.mode=="RGB" and sha256(data).hexdigest()==key,"changed probe image")
            strip = display.crop((0,27,780,97))
        y = 287+133*j
        d.rectangle((30,y,826,y+106),fill="black")
        image.paste(strip,(46,y+18))
        label(d,885,y+53,"Two letters" if j==2 else "One letter",42,GOLD if j==2 else WHITE,bold=True)
        samples.append(dict(sample=row["i"],field="stimulus",image=key))
    image.save(folder/"Thumbnail.jpg",quality=94,subsampling=0)
    return dict(strips=samples)


def export(run, speed=1.5):
    meta = json.loads((run/"meta.json").read_text())
    require(meta.get("completed") and meta.get("lesson") and meta.get("cursor")
            and meta["source"] is None and set(meta["checkpoints"])==set(ARMS), "expected E8f")
    for key in ARMS:
        require(film.digest(run/(key+".nvm"))==meta["checkpoints"][key],f"changed checkpoint {key}")
    lesson.render(run,meta,speed,validate,Layout,editions,thumbnail,lesson=True,cursor=True,
                  base_journal=meta["base_journal"],parent_journal=meta["parent_journal"],
                  checkpoints=meta["checkpoints"],controls="Spaces are unscored. One space, then two.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    args = parser.parse_args()
    export(args.run.resolve())
