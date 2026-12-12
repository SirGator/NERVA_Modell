"""E8g. Compare plain and space-padded teaching, then replay all 26 frozen cursor probes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import textwrap

from PIL import Image, ImageDraw

from . import cinema as film
from . import cinema_lesson as lesson
from .audit import require
from .cinema import BG, BLUE, GOLD, LILAC, MINT, MUTED, WHITE, label
from .cinema_cursor import GROUPS, scores
from .cinema_spacing import capture_ms, check_clocks
from .cinema_text import timestamp
from .counter import ARMS, demonstrations, units
from .cursor import expected, probes
from .lesson_audit import verify_motor

NOTES = (
    "Can a space in a lesson change what a network learns?",
    "In the control, the lab shows x with a and xx with d.",
    "Purple marks the lab example. The network chooses its own key in green.",
    "Practice ends. A frozen copy sees 26 inputs without examples.",
    "A dot in the panel represents one typed space. The guest sees a real space.",
    "Practice starts again from the same saved state. Now a space fills the gap.",
    "A single x moves between the first and second positions.",
    "The example a also moves. It now follows two columns of input.",
    "Two letters and one letter plus a space leave the cursor in the same column.",
    "The last column pools four unfamiliar letters. Watch the doubles separately.",
    "This control begins with xx. It uses no spaces during practice.",
    "The model receives screen images and copies of its own actions.",
    "The model gap is 450 microseconds. The measured capture gap is in milliseconds.",
    "One and two spaces alone are controls. They have no target.",
    "Plain pairs test a single letter and a double letter without spaces.",
    "The final branch starts with xx and adds a space beside each single x.",
    "Both padded branches place the cursor at column two before each example.",
    "The score is only for viewers. It never reaches the network.",
    "Doubles count in both rows. A separate count shows whether they were lost.",
    "This test measures immediate recall. Retention needs a separate test.",
)


def title(arm):
    first = "Single first" if arm[0]=="x" else "Double first"
    content = "Plain examples" if arm[1]=="0" else "Space beside x"
    return f"{arm}   /   {first}   •   {content}"


def double_scores(rows):
    result = {}
    for group in GROUPS:
        cues = {c+c for c in group}
        choices = [r["sent"] for r in rows if r["cue"] in cues]
        result[group] = (choices.count("d"),len(choices))
    return result


def validate(rows, meta, reference, control):
    require(meta["layout"] in ("normal","reverse") and meta["lags"]==dict.fromkeys(ARMS,450),
            "unexpected wiring or model timing")
    table = "ad" if meta["layout"]=="normal" else "da"
    answers = {**meta["templates"],meta["blank"]:None}
    pos = 0
    for block,spec in zip(meta["units"],units(),strict=True):
        arm,stage,phase,count,_,_ = spec
        require(tuple(block[k] for k in ("arm","stage","phase","count","parent","child"))==spec
                and block["start"]==pos, "unexpected checkpoint or stage")
        training = phase=="lesson"
        order = demonstrations(arm) if training else probes(meta["seed"])
        require(len(order)==count, "wrong number of examples or probes")
        for j,cue in enumerate(order):
            r = rows[pos+j]
            net = r["net"]
            target = expected(cue)
            require((r["arm"],r["stage"],r["phase"],r["pid"],r["j"],r["cue"],r["expected"])
                    ==(arm,stage,phase,block["pid"],j,cue,target), "wrong demonstration or probe")
            require(not r["misleading"] and r["example"]==(target if training else None)
                    and r["feedback"] is None and r["before"]==r["after"]==meta["blank"]
                    and r["stimulus"]==reference[cue] and (r["stimulus"]!=r["demonstration"])==training
                    and answers[r["answer"]]==r["sent"], "unexpected visual evidence")
            if training and arm[1]=="0" and j<12:
                old = control[arm[0]][j]
                require(all(r[k]==old[k] for k in ("cue","example","demonstration","answer","net","sent")),
                        "control disagrees with E8e")
            require(net["neurons"]==1156 and (training or not any(net[k] for k in
                    ("formed","removed","movement","increase","decrease"))), "wrong or unfrozen network")
            verify_motor(r,table)
            check_clocks(r,450)
        pos += count
    require(len(rows)==pos==200, "incomplete E8g recording")
    return table


class Layout(lesson.Layout):
    study = "E8g"
    title = "Space in a cue   /   1,156 cells"
    question = "Can examples change the rule?"
    intro = (
        ("Two saved states", "Each has already seen 24 correct examples."),
        ("Two continuations", "A single x appears with or without a space."),
        ("Same model timing", "The lab example follows the cue by 450 µs."),
        ("One test", "Each frozen copy sees the same 26 inputs."))

    def current(self,d,mark):
        if mark.seen<0:
            return super().current(d,mark)
        i = mark.seen
        row = self.rows[i]
        cue = row["cue"]
        training = row["phase"]=="lesson"
        state = "Practice at 450 µs" if training else "Frozen test"
        color = LILAC if training else BLUE
        label(d,1312,105,f"{title(row['arm'])}   •   {state}",21,color,anchor="rm",bold=True,limit=860)
        if i+1<len(self.rows) and self.rows[i+1]["t"]<=mark.captured:
            label(d,245,105,f"Preparing input {i+2}",17,GOLD,limit=195)
        label(d,1352,119,f"Input {i+1} / {len(self.rows)}",21,bold=True)
        status = f"Example {row['j']+1} / 24" if training else f"Probe {row['j']+1} / 26"
        label(d,1880,119,status,20,color,anchor="rm",bold=True)
        ready = mark.decided>=i
        answer = (row["sent"] or "Silent") if ready else "…"
        middle = ("LAB EXAMPLE",row["example"],LILAC) if training else ("CURSOR COLUMN",len(cue),GOLD)
        for j,(head,value,tint) in enumerate((("CUE",cue.replace(" ","·"),WHITE),middle,
                                             ("CHOICE",answer,MINT if ready else MUTED))):
            x = 1352+180*j
            d.rounded_rectangle((x,149,x+168,247),10,fill=BG)
            label(d,x+84,173,head,15,MUTED,bold=True,anchor="mm")
            label(d,x+84,216,value,32,tint,bold=True,anchor="mm",limit=149)
        label(d,1352,272,"· means one space",17,BLUE,bold=True)
        known = self.rows[self.block[i]:min(i,mark.decided)+1]
        if training:
            label(d,1880,272,f"Cue ends at column {len(cue)}",17,GOLD,anchor="rm")
            label(d,1352,319,f"Captures {capture_ms(row):.1f} ms apart",22)
            label(d,1352,361,"Recent choices in this practice block",17,MUTED)
            choices = "   ".join(r["sent"] or "–" for r in known[-12:])
            label(d,1352,394,choices or "—",20,MINT,bold=True,limit=524)
            return
        control = row["expected"] is None
        label(d,1880,272,"Unscored control" if control else "Cue only",17,
              GOLD if control else MUTED,anchor="rm")
        totals, doubles = scores(known), double_scores(known)
        label(d,1352,306,"Hits",16,MUTED)
        for y,key in ((337,"Plain pair"),(369,"Cursor at 2"),(401,"Doubles")):
            label(d,1352,y,key,17,WHITE)
        for x,group in zip((1552,1678,1810),GROUPS,strict=True):
            label(d,x,306,"  ".join(group),17,MUTED,anchor="mm")
            counts = (totals[group+"-plain"],totals[group+"-column2"],doubles[group])
            for y,(hits,n) in zip((337,369,401),counts,strict=True):
                label(d,x,y,f"{hits} / {n}" if n else "—",19,MINT,bold=True,anchor="mm")


def captions(folder, name, frames, rows, hz):
    starts = {}
    for i,mark in enumerate(frames):
        if mark.seen>=0:
            r = rows[mark.seen]
            part = r["j"]//8 if r["phase"]=="lesson" else 3+r["j"]//13
            starts.setdefault((r["arm"],part),i)
    require(list(starts)==[(a,k) for a in ARMS for k in range(5)], "missing practice or test")
    chapters, subtitles, overlay = [], [], []
    stops = [*list(starts.values())[1:],len(frames)]
    for i,(((arm,part),a),stop,note) in enumerate(zip(starts.items(),stops,NOTES,strict=True),1):
        if not part:
            t = a//hz if chapters else 0
            chapters.append(f"{t//60:02}:{t%60:02} {title(arm)}")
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
        counts, doubles = scores(tests), double_scores(tests)
        controls = [next(r["sent"] for r in tests if r["cue"]==" "*n) for n in (1,2)]
        results[arm] = dict(immediate=counts,doubles=doubles,spaces=controls)
        line = []
        for g in GROUPS:
            by_shape = (counts[g+"-plain"],counts[g+"-column2"],doubles[g])
            line.append(g+"   "+", ".join(f"{h}/{n}" for h,n in by_shape))
        report.append(arm+"   •   "+"   •   ".join(line)+"   •   "+", ".join(v or "silent" for v in controls))
    film.write(folder/"Blind.json",results)
    answer = []
    for name,factor in (("Full",1),("Guide",speed)):
        chapter_text = captions(folder,name,frames,rows,int(fps*factor))
        heading = (f"Can a Space Change What the Network Learns? | NERVA E8g • "
                   f"{meta['layout'].title()} • {meta['seed']} • {name}")
        description = (
            "The lab expects a for one visible letter and d for two. Earlier replies also "
            "matched the distance the cursor moved. Can new examples change that pattern?\n\n"
            "Each guest has two saved networks after 24 correct examples. Each state continues "
            "twice with 24 more examples. In x0 and y0 the lab shows x and xx. In x1 and y1 "
            "it adds a space beside each single x, alternating sides. This also shifts where "
            "the example a appears. The x branches start with a single letter and the y branches "
            "with two. Purple marks the lab example and green the network’s choice. A dot in "
            "the viewer panel represents one typed space on the actual screen.\n\n"
            "The model gap stays at 450 µs. The capture times in milliseconds include the added "
            "wait and device time. After each practice block a frozen copy takes the same 26 tests "
            "without examples. A silent turn counts as a miss. The score is visible only to viewers.\n\n"
            "Each group lists hits on the plain pair, the three displays ending at column two, "
            "and the double alone. Each double also counts in the first two comparisons. "
            "The final two responses are to one and two spaces, which have no target.\n"
            + "\n".join(report) +
            "\n\nFor transfer to i, m, v and u the study requires eight plain hits and twelve hits "
            "with the cursor at two, in both starting orders and both guests for the same condition. "
            "This recording covers one guest. Retention after free practice is tested offline.\n\n"
            "The maps show visual changes in the last completed window. Motor bars share a scale "
            "within a window. Only a unique maximum above 0.25 sends a key. Device cards count "
            "presses and releases by source. CPU and RAM refer to the model process. GPU and VRAM "
            "cover the device. The model clock follows each restored state.\n\n"
            f"Silent {factor:g}× playback with all {len(frames):,} camera frames in order. "
            "English captions supplied.\n\nChapters\n"+chapter_text)
        (folder/f"{name}.txt").write_text(heading+"\n\n"+description)
        answer.append(dict(edition=name,title=heading,description=description,language="en",
                           release="Pending owner approval",thumbnail="Thumbnail.jpg"))
    return answer


def thumbnail(run, folder, rows):
    # Three actual demonstrations, chosen by cue before looking at any response.
    image = Image.new("RGB",(1280,720),BG)
    d = ImageDraw.Draw(image)
    label(d,52,59,"NERVA    /    LAB EXAMPLES",31,MINT,bold=True)
    label(d,46,175,"Same cursor. New lesson.",88,bold=True,limit=1180)
    samples = []
    for j,cue in enumerate(("x "," x","xx")):
        row = next(r for r in rows if r["arm"]=="x1" and r["phase"]=="lesson" and r["cue"]==cue)
        key = row["demonstration"]
        with Image.open(run/"frames"/(key+".png")) as display:
            data = f"{display.width},{display.height}:".encode()+display.tobytes()
            require(display.mode=="RGB" and sha256(data).hexdigest()==key,"changed teaching image")
            strip = display.crop((0,27,780,97))
        y = 287+133*j
        d.rectangle((30,y,826,y+106),fill="black")
        image.paste(strip,(46,y+18))
        label(d,877,y+53,"Two → d" if j==2 else "One → a",52,GOLD if j==2 else WHITE,bold=True)
        samples.append(dict(sample=row["i"],field="demonstration",image=key))
    image.save(folder/"Thumbnail.jpg",quality=94,subsampling=0)
    return dict(strips=samples)


def export(run, lab=None, speed=1.5):
    lab = lab or run.parents[1]
    meta = json.loads((run/"meta.json").read_text())
    require(meta.get("completed") and meta.get("lesson") and meta.get("counter") and meta.get("spacing")
            and meta["source"]=="demonstration" and set(meta["checkpoints"])=={*ARMS,"x450-24","y450-24"},
            "expected E8g")
    for key,value in meta["checkpoints"].items():
        require(film.digest(run/(key+".nvm"))==value,f"changed checkpoint {key}")
    journals = {}
    for folder,field in (("dose","parent_journal"),("cursor","probe_journal")):
        source = lab/folder/run.name
        journal = source/"journal.jsonl"
        require(film.digest(journal)==meta[field],"changed reference recording")
        journals[folder] = film.lines(journal,"decided")
        for key in ("x450-24","y450-24"):
            require(film.digest(source/(key+".nvm"))==meta["checkpoints"][key],"wrong parent")
    reference = {r["cue"]:r["stimulus"] for r in journals["cursor"]}
    control = {c:[r for r in journals["dose"] if r["arm"]==c+"450-36" and r["phase"]=="lesson"]
               for c in "xy"}
    require(len(reference)==26 and all(len(old)==12 for old in control.values()), "incomplete references")

    def check(rows,metadata):
        return validate(rows,metadata,reference,control)

    lesson.render(run,meta,speed,check,Layout,editions,thumbnail,lesson=True,counter=True,
                  spacing=True,lags=meta["lags"],parent_journal=meta["parent_journal"],
                  probe_journal=meta["probe_journal"],checkpoints=meta["checkpoints"],
                  controls="Spaces are unscored. One space, then two. Doubles enter both contrasts.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    parser.add_argument("--lab",type=Path,help="study root containing dose and cursor")
    args = parser.parse_args()
    export(args.run.resolve(),args.lab)
