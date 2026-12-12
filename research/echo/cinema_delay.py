"""Private E9d films. Practice and frozen probes use separate model timing."""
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
from . import cinema_marker as marker
from . import cinema_mixed as mixed
from . import delay_audit, field_audit
from .audit import require
from .cinema import BG, GOLD, LILAC, MINT, MUTED, PANEL, WHITE, label
from .cinema_text import timestamp

ARMS = marker.ARMS
LEAD = 1200
OFFSETS = {phase:dict(mark=0 if phase=="lesson" else None,cue=cue,
                      example=cue+300 if phase=="lesson" else None,
                      readout=cue+320,copy=cue+420,effect=cue+7700)
           for phase,cue in (("lesson",LEAD),("blind",300))}
NOTES = {
    "N": ("Practice cues now arrive 1,200 microseconds into each model window.",
          "There is no mark here. Only a first miss triggers an example on turn two.",
          "Each group repeats one cue three times. The dot in the panel means one space.",
          "The frozen test keeps the original timing. The motors are read at 620 microseconds.",
          *marker.NOTES["N"][4:]),
    "P": ("Practice restarts from the same saved network. Watch the marks between replies.",
          "The lab writes p after a hit and q after a miss, including silence.",
          "The model gets the mark first, then the cue 1,200 microseconds later.",
          *marker.NOTES["P"][3:]),
    "Q": ("The same saved state now sees q after a hit and p after a miss.",
          "A cell that fired for the mark has time to fire again for the cue.",
          "The motors are read at 1,520 microseconds. The device cards show real time.",
          "Purple dots fired by readout. Gold dots fired later.",
          *marker.NOTES["Q"][4:]),
    "S": marker.NOTES["S"],
}


def validate(rows,meta,parent,reference):
    table = delay_audit.schedule(meta,rows)
    outgoing = field_audit.projection(field.SIZE,meta["wiring"])
    initial = field_audit.Plasticity()
    for r in parent[:68]:
        initial.advance(r["net"])
    require(parent[67]["arm"]=="x0" and parent[67]["j"]==23, "unexpected continuation")
    # Match the same text to the earlier screen hashes, including p and q.
    pictures = {"":meta["blank"]}
    for r in [*parent,*reference,*rows]:
        cue = r["cue"] or ""
        mark = r["feedback"]["text"] if r["feedback"] else ""
        for key,text in (("before",""),("after",mark),("stimulus",cue),
                         ("demonstration",cue+(r["example"] or "")),("answer",r["sent"] or "")):
            require(r[key]==pictures.setdefault(text,r[key]), f"changed image at {r['i']}")
    require(len(pictures)==len(set(pictures.values())), "different text with identical image")
    for r in rows:
        net = r["net"]
        if not r["j"]:
            carry = []
            if r["phase"]=="lesson":
                state = deepcopy(initial)
        require(net["neurons"]==field.START+field.SIZE and net["synapses"]==2+3*field.SIZE+sum(net["edges"]),
                "wrong population or wiring")
        delay_audit.check_impulses(r,net["views"],net["consequence"],outgoing,LEAD)
        carry = delay_audit.motor(r,state,carry,LEAD)
        if r["phase"]=="lesson":
            state.advance(net)
    return table


def metrics(row,image=None):
    """Count unique IDs relative to the actual motor sample. Optionally paint their activity."""
    net = row["net"]
    at = OFFSETS[row["phase"]]["readout"]
    early,late = set(),set()
    for stamp,cell in net["spikes"]:
        if cell>=field.START:
            require(cell<field.START+field.SIZE and net["start"]<=stamp<=net["end"], "invalid field event")
            (early if stamp<=net["start"]+at else late).add(cell-field.START)
    if image is not None:
        raster = Image.new("RGB",(field.SIDE,field.SIDE),BG)
        d = ImageDraw.Draw(raster)
        for group,color in ((early-late,LILAC),(late-early,GOLD),(early&late,WHITE)):
            if group:
                d.point([(k%field.SIDE,k//field.SIDE) for k in group],fill=color)
        image.paste(raster,(1726,505))
    return dict(i=row["i"],readout_us=at,by_readout=len(early),after_readout=len(late),
                both=len(early&late),active=len(early|late),population=field.SIZE,
                fraction=len(early|late)/field.SIZE)


class Layout(marker.Layout):
    study = "E9d"
    title = "Cue timing   /   17,540 cells"
    question = "What if the cue comes later?"
    intro = (
        ("Four branches", "Each restores the same saved network."),
        ("Practice", "The model sees the cue at 1,200 µs."),
        ("Model time", "The motors are read at 1,520 µs in practice."),
        ("Frozen tests", "The original readout at 620 µs stays in place."))

    def panel(self,i):
        image = super().panel(i)
        if i<0 or self.rows[i]["phase"]=="blind":
            return image
        # The four sensor maps are unchanged. Recompute the field split for
        # the completed practice window and replace its old readout labels.
        m = metrics(self.rows[i],image)
        d = ImageDraw.Draw(image)
        d.rectangle((1343,640,1894,670),fill=PANEL)
        d.rectangle((1540,670,1680,699),fill=PANEL)
        label(d,1352,655,f"By readout {m['by_readout']}",17,LILAC,bold=True)
        label(d,1551,655,f"Later {m['after_readout']}",17,GOLD,bold=True)
        label(d,1880,655,f"Active {m['fraction']:.2%}",17,WHITE,bold=True,anchor="rm")
        label(d,1604,684,f"+{m['readout_us']:,} µs",17,MUTED,anchor="mm")
        return image

    def current(self,d,mark):
        super().current(d,mark)
        if mark.seen<0 or self.rows[mark.seen]["phase"]=="blind":
            return
        row = self.rows[mark.seen]
        times = OFFSETS["lesson"]
        stamps = (["Mark 0"] if row["feedback"] else []) + [f"Cue +{times['cue']:,}"]
        if row["example"]:
            stamps.append(f"Example +{times['example']:,}")
        d.rectangle((1534,252,1894,291),fill=PANEL)
        label(d,1880,270,"  •  ".join(stamps)+" µs",17,MUTED,anchor="rm",limit=338)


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
    film.write(folder/"Activity.json",[metrics(r) for r in rows])
    results, report = {}, []
    for arm in ARMS:
        tests = [r for r in rows if r["arm"]==arm and r["phase"]=="blind"]
        counts = mixed.scores(tests)
        controls = [next(r["sent"] for r in tests if r["cue"]==" "*n) for n in (1,2)]
        results[arm] = dict(immediate=counts,spaces=controls)
        shown = [r for r in rows if r["arm"]==arm and r["example"]]
        copied = sum(r["sent"]==r["example"] for r in shown)
        repeated = sum(rows[r["i"]+1]["sent"]==r["example"] for r in shown)
        line = "   •   ".join(f"{h}/{n}" for h,n in counts.values())
        report.append(f"{arm}   •   {len(shown)} shown, {copied} copied, {repeated} correct next turn"
                      f"   •   {line}   •   "+", ".join(v or "silent" for v in controls))
    film.write(folder/"Blind.json",results)
    answer = []
    for name,factor in (("Full",1),("Guide",speed)):
        chapter_text = captions(folder,name,frames,rows,int(fps*factor))
        title = (f"What if the Cue Comes Later? | NERVA E9d • {meta['layout'].title()} "
                 f"• {meta['seed']} • {name}")
        description = (
            "The same Debian exercise as E9c uses a longer gap on the model clock. A visual "
            "sensor that fired for the mark can fire again for the cue. Every branch starts "
            "from the same saved network of 17,540 cells. The lab chose this state because "
            "it had difficulty with a single x.\n\n"
            "The lab expects a for one letter and d for two. A dot in the panel marks a typed "
            "space. Each of eight groups repeats a cue three times. If the first choice misses "
            "or stays silent, the lab shows one example on turn two. Turn three tests the same "
            "cue without an example while the network continues learning.\n\n"
            "On turns two and three a mark can appear before the cue. N has no marks. In P a "
            "hit is followed by p and a miss by q. In Q the roles reverse. In S turn two follows "
            "ppqqqqpp across the eight groups and turn three uses the other mark, independently "
            "of the previous choice. The lab clears the mark before typing the cue.\n\n"
            "The device cards show real time. Model times in microseconds from the start of each "
            "practice window are 0 for a possible mark, 1,200 for the cue, 1,500 for a possible "
            "example and 1,520 for the motor readout. A unique maximum above 0.25 sends a key. "
            "Its copy follows at 1,620 and the screen effect at 8,900. The frozen test keeps the "
            "original cue at 300 and readout at 620. Purple cells fired by the readout, gold cells "
            "later and white cells in both periods. Active counts each added cell once out of 16,384.\n\n"
            "A frozen copy sees 56 displays without marks or examples. Among the 28 new displays "
            "of b, e, k and w, twelve have one letter, four repeat a letter and twelve mix two "
            "letters. Always answering d gets 16 of 28. Scores are for viewers. Copying an example "
            "alone cannot establish understanding of the marks.\n\n"
            "The first three counts cover practice turns with an example and the next attempt. "
            "Frozen hits follow for singles, doubles, mixed pairs, earlier set, own keys and all "
            "new displays. Finally, one and two spaces have no target.\n" + "\n".join(report) +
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
    label(d,42,207,"What if the",99,bold=True,limit=730)
    label(d,43,330,"cue comes",99,GOLD,bold=True)
    label(d,42,453,"later?",99,GOLD,bold=True)
    label(d,49,609,"1,200 µs on the model clock",38,MUTED)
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
    root = run.parent.parent
    require(meta.get("completed") and meta.get("delay") and meta["lead"]==LEAD
            and meta["binary"]==film.digest(root/"echo-delay"), "expected a complete E9d recording")
    journals = []
    for study,key in (("field","parent_journal"),("marker","reference_journal")):
        source = root/study/run.name
        old = json.loads((source/"meta.json").read_text())
        require(old[study] and old["completed"] and all(meta[k]==old[k] for k in
                ("seed","layout","iso","templates","blank","hidden","wiring"))
                and meta[key]==old["hashes"]["journal.jsonl"]==film.digest(source/"journal.jsonl")
                and meta["checkpoints"]["x0"]==old["checkpoints"]["x0"]==film.digest(source/"x0.nvm"),
                f"mismatched {study} reference")
        journals.append(film.lines(source/"journal.jsonl","decided"))
    for key in ("x0",*ARMS):
        require(film.digest(run/(key+".nvm"))==meta["checkpoints"][key],f"changed checkpoint {key}")
    lesson.render(run,meta,speed,lambda rows,m: validate(rows,m,*journals),Layout,editions,thumbnail,
                  lesson=True,field=True,marker=True,delay=True,spacing=False,lead=LEAD,
                  hidden=field.SIZE,wiring=meta["wiring"],parent_journal=meta["parent_journal"],
                  reference_journal=meta["reference_journal"],checkpoints=meta["checkpoints"],
                  controls="Spaces are unscored. One space, then two.",model_offsets_us=OFFSETS,
                  activity="Distinct IDs from 1156 through 17539. The active fraction uses the union "
                           "of by_readout and after_readout. Readout time is relative to window start.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    args = parser.parse_args()
    export(args.run.resolve())
