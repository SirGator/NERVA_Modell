"""E9c. Show visible marks and the previous action alongside a new independent choice."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import textwrap

from PIL import Image, ImageDraw

from . import cinema as film
from . import cinema_field as field
from . import cinema_lesson as lesson
from . import cinema_mixed as mixed
from . import field_audit, marker_audit
from .audit import require
from .cinema import BG, BLUE, GOLD, LILAC, MINT, MUTED, PANEL, WHITE, label
from .cinema_text import timestamp

ARMS = {
    "N": "No visible mark",
    "P": "p after a hit   •   q after a miss",
    "Q": "q after a hit   •   p after a miss",
    "S": "Preset marks independent of the answer",
}
NOTES = {
    "N": ("Each practice cue appears three times. This branch has no written mark.",
          "After a first miss, the lab shows one example on the second turn.",
          "Turn three has no example. A dot in the panel means one space.",
          "A frozen copy sees 56 displays without marks or examples.",
          "For one visible letter the lab expects a. For two letters it expects d.",
          "All new combines singles, repeated letters and mixed pairs."),
    "P": ("Practice restarts from the same saved network.",
          "On turns two and three a mark refers to the previous reply.",
          "Here p follows a hit and q follows a miss, including silence.",
          "The new letters b, e, k and w appear alone and in ordered pairs.",
          "A mixed pair has two different letters, such as be or eb.",
          "The two space-only probes have no target. Silence elsewhere counts as a miss."),
    "Q": ("The same starting state now sees the opposite assignment.",
          "The lab writes q after a hit and p after a miss.",
          "The mark is cleared before the next cue. Both images reach the network.",
          "Purple dots fired by 620 microseconds and gold dots fired later.",
          "White dots fired in both periods. The active fraction counts each cell once.",
          "No score or correct key is sent to the network during the test."),
    "S": ("A fixed schedule now supplies p and q, regardless of the previous choice.",
          "Each practice group sees both marks. Their order was set in advance.",
          "The rule for showing a corrective example stays the same in all four branches.",
          "This final frozen test repeats the same 56 displays.",
          "The two own-key probes use a and d. Earlier letters have a separate score.",
          "A change in choice alone cannot show that the network understood the marks."),
}


def validate(rows,meta,parent):
    table = marker_audit.schedule(meta,rows)
    answers = {**meta["templates"],meta["blank"]:None}
    outgoing = field_audit.projection(field.SIZE,meta["wiring"])
    # The first three blocks in the parent journal lead to the same x0 state.
    initial = field_audit.Plasticity()
    for r in parent[:68]:
        initial.advance(r["net"])
    require(parent[67]["arm"]=="x0" and parent[67]["j"]==23, "unexpected continuation")
    pictures = {"":meta["blank"]}
    for r in rows:
        net = r["net"]
        if r["phase"]=="lesson" and not r["j"]:
            state = deepcopy(initial)
        cue = r["cue"]
        mark = r["feedback"]["text"] if r["feedback"] else ""
        for key,text in (("before",""),("after",mark),("stimulus",cue),
                         ("demonstration",cue+(r["example"] or "")),("answer",r["sent"] or "")):
            require(r[key]==pictures.setdefault(text,r[key]), f"changed image at {r['i']}")
        require(answers[r["answer"]]==r["sent"] and net["neurons"]==field.START+field.SIZE
                and net["synapses"]==2+3*field.SIZE+sum(net["edges"]), "wrong readout or wiring")
        marker_audit.check_impulses(r,net["views"],net["consequence"],outgoing)
        field_audit.motor(r,state.edges,[])
        if r["phase"]=="lesson":
            state.advance(net)
    require(len(pictures)==len(set(pictures.values())), "different text with identical image")
    return table


class Layout(field.Layout):
    study = "E9c"
    title = "Visible marks   /   17,540 cells"
    question = "Do visible marks change a choice?"
    intro = (
        ("Four branches", "Each restores the same saved network."),
        ("Three turns", "The same cue appears three times."),
        ("Visible marks", "Watch for p and q between replies."),
        ("Frozen tests", "The network sees 56 cues on their own."))

    def panel(self,i):
        image = super().panel(i)
        if i<0:
            return image
        # Preserve the spike raster at native resolution. Make room for a
        # fourth 24 by 24 sensor map by using three pixels per sensor.
        net = self.rows[i]["net"]
        d = ImageDraw.Draw(image)
        d.rectangle((1343,505,1691,641),fill=PANEL)
        for j,(key,cells) in enumerate(zip(("Mark","Cue","Example","Effect"),
                                           (*net["views"],net["consequence"]),strict=True)):
            x = 1352+88*j
            tile = Image.new("RGB",(96,96),BG)
            lesson.dots(ImageDraw.Draw(tile),0,0,cells)
            image.paste(tile.resize((72,72),Image.Resampling.NEAREST),(x,522))
            label(d,x+36,617,key,16,WHITE,anchor="mm")
        return image

    def current(self,d,mark):
        if mark.seen<0:
            return super().current(d,mark)
        i = mark.seen
        row = self.rows[i]
        cue,arm,j = row["cue"],row["arm"],row["j"]
        training = row["phase"]=="lesson"
        tint = LILAC if training else BLUE
        state = "Practice" if training else "Frozen test"
        heading = f"{arm}   /   {ARMS[arm]}   •   {state}"
        label(d,1312,105,heading,21,tint,bold=True,anchor="rm",limit=860)
        if i+1<len(self.rows) and self.rows[i+1]["t"]<=mark.captured:
            label(d,245,105,f"Preparing input {i+2}",17,GOLD,limit=195)
        label(d,1352,119,f"Input {i+1} / {len(self.rows)}",21,bold=True)
        group,turn = divmod(j,3)
        stage = f"Group {group+1} / 8   •   Turn {turn+1} / 3" if training else f"Probe {j+1} / 56"
        label(d,1880,119,stage,20,tint,anchor="rm",bold=True)
        visible = mark.decided>=i
        answer = (row["sent"] or "Silent") if visible else "…"
        mid = ("LAB EXAMPLE",row["example"] or "—",LILAC) if training else ("CURSOR COLUMN",len(cue),GOLD)
        for k,(head,value,color) in enumerate((("CUE",cue.replace(" ","·"),WHITE),mid,
                                               ("CHOICE",answer,MINT if visible else MUTED))):
            x = 1352+180*k
            d.rounded_rectangle((x,149,x+168,247),10,fill=BG)
            label(d,x+84,173,head,15,MUTED,bold=True,anchor="mm")
            label(d,x+84,216,value,32,color,bold=True,anchor="mm",limit=149)
        label(d,1352,270,"· means one space",17,BLUE,bold=True)
        if training:
            stamps = (["Mark 0"] if row["feedback"] else []) + ["Cue +300"]
            if row["example"]:
                stamps.append("Example +600")
            label(d,1880,270,"   •   ".join(stamps)+" µs",17,MUTED,anchor="rm",limit=338)
            previous = (self.rows[i-1]["sent"] or "Silent") if turn else "—"
            written = row["feedback"]["text"] if row["feedback"] else "—"
            source = ("Preset" if arm=="S" else f"For #{i}") if row["feedback"] else "No mark"
            for k,(key,value,color) in enumerate((("Previous choice",previous,WHITE),
                                                  ("Visible mark",written,GOLD),
                                                  ("Source",source,BLUE))):
                x = 1352+180*k
                label(d,x,315,key,18,MUTED)
                label(d,x,364,value,26,color,bold=True,limit=160)
            return
        family = next((name for name,group in mixed.GROUPS.items() if cue in group),"Unscored control")
        label(d,1880,270,family,17,GOLD if cue in mixed.UNCREDITED else BLUE,anchor="rm",bold=True)
        block = self.rows[self.block[i]:min(i,mark.decided)+1]
        totals = mixed.scores(block)
        for k,key in enumerate(("Singles","Doubles","Mixed pairs","All new","Earlier set","Own keys")):
            x,y = 1352+180*(k%3),301+65*(k//3)
            hits,total = totals[key]
            label(d,x,y,key,17,WHITE if family==key else MUTED,bold=family==key)
            label(d,x,y+29,f"{hits} / {total}" if total else "—",20,MINT,bold=True)


def captions(folder, name, frames, rows, hz):
    starts = {}
    for i,mark in enumerate(frames):
        if mark.seen>=0:
            row = rows[mark.seen]
            starts.setdefault((row["arm"],row["phase"]),i)
    require(list(starts)==[(a,p) for a in ARMS for p in ("lesson","blind")], "missing practice or test")
    chapters, subtitles, overlay = [], [], []
    for ((arm,phase),a),stop in zip(starts.items(),[*list(starts.values())[1:],len(frames)],strict=True):
        if phase=="lesson":
            t = a//hz if chapters else 0
            chapters.append(f"{t//60:02}:{t%60:02} {arm}   /   {ARMS[arm]}")
        notes = NOTES[arm][:3] if phase=="lesson" else NOTES[arm][3:]
        for j,note in enumerate(notes):
            first = a+j*(stop-a)//len(notes)
            end = min(first+7*hz,a+(j+1)*(stop-a)//len(notes))
            cue = f"{len(subtitles)+1}\n{timestamp(round(1000*first/hz))} --> {timestamp(round(1000*end/hz))}\n"
            subtitles.append(cue+textwrap.fill(note,46)+"\n")
            overlay.append(cue+note+"\n")
    (folder/f"{name}.en.srt").write_text("\n".join(subtitles))
    if name=="Guide":
        (folder/"Guide-overlay.srt").write_text("\n".join(overlay))
    chapter_text = "\n".join(chapters)+"\n"
    (folder/f"{name}.chapters.txt").write_text(chapter_text)
    return chapter_text


def editions(folder, frames, rows, meta, fps, speed):
    film.write(folder/"Activity.json",[field.metrics(r) for r in rows])
    results, report = {}, []
    for arm in ARMS:
        tests = [r for r in rows if r["arm"]==arm and r["phase"]=="blind"]
        counts = mixed.scores(tests)
        controls = [next(r["sent"] for r in tests if r["cue"]==" "*n) for n in (1,2)]
        results[arm] = dict(immediate=counts,spaces=controls)
        shown = sum(bool(r["example"]) for r in rows if r["arm"]==arm)
        line = "   •   ".join(f"{h}/{n}" for h,n in counts.values())
        report.append(f"{arm}   •   {shown} examples   •   {line}   •   "+", ".join(v or "silent" for v in controls))
    film.write(folder/"Blind.json",results)
    answer = []
    for name,factor in (("Full",1),("Guide",speed)):
        chapter_text = captions(folder,name,frames,rows,int(fps*factor))
        title = (f"Can Visible Marks Change a Choice? | NERVA E9c • {meta['layout'].title()} "
                 f"• {meta['seed']} • {name}")
        description = (
            "This Debian recording explores visible feedback in a network of 17,540 cells. Each "
            "branch restores the same E9b state after 24 correct examples. The lab chose this "
            "state because it had difficulty with a single x. Eight practice groups each show "
            "the same cue three times. The lab expects a for one letter and d for two. A dot "
            "in the viewer panel marks one typed space. Silence counts as a miss.\n\n"
            "On turn two the lab shows a correct example only after a first miss. On turns two "
            "and three it can write a mark before the cue. N has no marks. In P a hit is followed by p "
            "and a miss by q. In Q the roles reverse. In S turn two follows the sequence ppqqqqpp "
            "across the eight groups and turn three uses the opposite mark. S ignores the answer "
            "when choosing the mark. The number of examples can vary across branches.\n\n"
            "The lab clears the mark before typing the cue. The network receives screen images "
            "and copies of its own actions. Model times in microseconds are 0 for the mark, 300 "
            "for the cue, 600 for a possible example and 620 for the motor readout. A key "
            "requires a unique maximum above 0.25. The first four maps show visual changes. "
            "Purple cells in the large square fired by readout, gold cells later and white cells "
            "in both periods. Active counts each added cell once out of 16,384.\n\n"
            "After each lesson a frozen copy sees 56 displays without marks or examples. Among "
            "the 28 new displays of b, e, k and w, twelve have one letter, four repeat a letter "
            "and twelve mix two letters. The first three scores add to the last. Changing how "
            "a mark looks can itself affect a response. These films alone cannot establish "
            "understanding of the marks. The separate comparisons and retention checks run offline.\n\n"
            "Examples shown, then hits on singles, doubles, mixed pairs, earlier set, own keys "
            "and all new displays. The final two responses cover one space and two spaces. "
            "These controls have no target.\n" + "\n".join(report) +
            "\n\nDevice cards count presses and releases. CPU and RAM refer to the model process. "
            "GPU and VRAM cover the device. The model clock follows each restored state.\n\n"
            f"Silent {factor:g}× playback with all {len(frames):,} camera frames in order. "
            "English captions supplied.\n\nChapters\n"+chapter_text)
        (folder/f"{name}.txt").write_text(title+"\n\n"+description)
        answer.append(dict(edition=name,title=title,description=description,language="en",
                           release="Pending owner approval",thumbnail="Thumbnail.jpg"))
    return answer


def thumbnail(run, folder, rows):
    # The first marked trial in each contingent branch follows the same unmarked choice.
    marks = [next(r for r in rows if r["arm"]==a and r["feedback"]) for a in ("P","Q")]
    require({r["feedback"]["text"] for r in marks}=={"p","q"}, "initial marks did not reverse")
    image = Image.new("RGB",(1280,720),BG)
    d = ImageDraw.Draw(image)
    label(d,48,70,"NERVA    /    DEBIAN LAB",31,MINT,bold=True)
    label(d,42,207,"Can a mark",104,bold=True,limit=730)
    label(d,43,330,"change",104,GOLD,bold=True)
    label(d,42,453,"a choice?",104,GOLD,bold=True)
    label(d,49,609,"One network, four branches",38,MUTED)
    preview = []
    for j,row in enumerate(marks):
        key = row["after"]
        with Image.open(run/"frames"/(key+".png")) as display:
            data = f"{display.width},{display.height}:".encode()+display.tobytes()
            require(display.mode=="RGB" and sha256(data).hexdigest()==key,"changed feedback image")
            tile = display.crop((455,27,655,97)).resize((460,161),Image.Resampling.NEAREST)
        top = 174+257*j
        label(d,786,top-39,"Branch "+row["arm"],29,MUTED,bold=True)
        image.paste(tile,(786,top))
        preview.append(dict(sample=row["i"],field="after",image=key))
    image.save(folder/"Thumbnail.jpg",quality=94,subsampling=0)
    return dict(marks=preview)


def export(run, speed=1.5):
    meta = json.loads((run/"meta.json").read_text())
    require(meta.get("completed") and meta.get("marker"), "expected a complete E9c recording")
    parent = run.parent.parent/"field"/run.name
    old = json.loads((parent/"meta.json").read_text())
    require(old["field"] and old["completed"] and all(meta[k]==old[k] for k in
            ("seed","layout","iso","templates","blank","binary","hidden","wiring"))
            and meta["parent_journal"]==old["hashes"]["journal.jsonl"]==film.digest(parent/"journal.jsonl")
            and meta["checkpoints"]["x0"]==old["checkpoints"]["x0"]==film.digest(parent/"x0.nvm"),
            "parent recording mismatch")
    for key in ("x0",*ARMS):
        require(film.digest(run/(key+".nvm"))==meta["checkpoints"][key],f"changed checkpoint {key}")
    previous = film.lines(parent/"journal.jsonl","decided")
    lesson.render(run,meta,speed,lambda rows,m: validate(rows,m,previous),Layout,editions,thumbnail,
                  lesson=True,field=True,marker=True,spacing=False,hidden=field.SIZE,wiring=meta["wiring"],
                  parent_journal=meta["parent_journal"],checkpoints=meta["checkpoints"],
                  controls="Spaces are unscored. One space, then two.",
                  activity="Distinct IDs from 1156 through 17539. The active fraction uses the union "
                           "of by_readout and after_readout. Readout time is relative to window start.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    args = parser.parse_args()
    export(args.run.resolve())
