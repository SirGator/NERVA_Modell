"""Private E9e films. Reconstruct the dose and each retry from the earlier answers."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import textwrap

from PIL import Image, ImageDraw

from . import cinema as film
from . import cinema_delay as delay
from . import cinema_field as field
from . import cinema_lesson as lesson
from . import cinema_mixed as mixed
from . import delay_audit, field_audit, repeat_audit
from .audit import require
from .cinema import BG, BLUE, GOLD, LILAC, MINT, MUTED, WHITE, label
from .cinema_text import timestamp

ARMS = {
    "R": "Single example   •   p after a hit, q after a miss",
    "N": "Adaptive practice   •   No marks",
    "P": "Adaptive practice   •   p after a hit, q after a miss",
    "Q": "Adaptive practice   •   q after a hit, p after a miss",
}
NOTES = {
    "R": ("Can repeated examples help the network answer on its own?",
          "Each branch has 48 practice turns. A correct first choice advances the lesson.",
          "After a miss, this branch gets one example and then a retry if time permits.",
          "The lab writes p after a hit and q after a miss. The dot means one space.",
          "Now a frozen copy sees 56 test displays without marks or examples.",
          "The lab expects a for one visible letter and d for two.",
          "The new letters b, e, k and w appear alone, in doubles and in mixed pairs."),
    "N": ("Practice restarts from the same saved state. There are no written marks here.",
          "A failed retry doubles the next example count for that cue, up to eight.",
          "The lab tracks x with a space on the left separately from x with a space on the right.",
          "A correct first choice or retry resets that cue to one example.",
          "Only the cue appears during this frozen test. Silence on a scored trial counts as a miss.",
          "A mixed pair has two different letters, such as be or eb.",
          "Always answering d gets 16 of the 28 new displays right."),
    "P": ("The same adaptive practice now includes visible feedback.",
          "Each mark refers to the previous reply, even between two examples.",
          "First tries have no mark. Retries have a mark and no example.",
          "In practice the model reads the motors at 1,520 microseconds.",
          "The test keeps the original readout at 620 microseconds.",
          "Purple dots fired by readout. Gold dots fired later and white dots in both periods.",
          "The active fraction counts each added cell once per completed window."),
    "Q": ("The same starting state now sees q after a hit and p after a miss.",
          "The lab leaves room for a retry when it shortens an example block.",
          "The last turn may be a first try without room for another response.",
          "The device cards show real time. The model clock follows the restored state.",
          "This final frozen test repeats the same 56 displays.",
          "Own keys and earlier letters have separate scores. Spaces alone have no target.",
          "Copying a demonstration and succeeding on a later retry are separate measurements."),
}


def validate(rows,meta,parent,reference):
    table = repeat_audit.schedule(meta,rows)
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
        delay_audit.check_impulses(r,net["views"],net["consequence"],outgoing,delay.LEAD)
        carry = delay_audit.motor(r,state,carry,delay.LEAD)
        if r["phase"]=="lesson":
            state.advance(net)
    return table


def roles(rows):
    """The input budget is fixed. Each trial's role can use only preceding responses."""
    result = {}
    for arm in ARMS:
        training = [r for r in rows if r["arm"]==arm and r["phase"]=="lesson"]
        for row,step in zip(training,repeat_audit.roles(arm,training),strict=True):
            result[row["i"]] = step
    return result


class Layout(delay.Layout):
    study = "E9e"
    title = "Repetition   /   17,540 cells"
    question = "Do more examples help?"
    intro = (
        ("Four branches", "Each restores the same saved network."),
        ("48 practice turns", "Examples and retries use the same budget."),
        ("First tries and retries", "Both ask for a choice without an example."),
        ("Frozen tests", "Each branch ends with 56 unaided probes."))

    def __init__(self,*args):
        super().__init__(*args)
        self.roles = roles(self.rows)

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
        if training:
            step = self.roles[i]
            stage = f"Group {step['group']+1}   •   Turn {j+1} / 48"
        else:
            stage = f"Probe {j+1} / 56"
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
            stamps = (["Mark 0"] if row["feedback"] else []) + ["Cue +1,200"]
            if row["example"]:
                stamps.append("Example +1,500")
            label(d,1880,270,"  •  ".join(stamps)+" µs",17,MUTED,anchor="rm",limit=338)
            role,n = step["role"],step["count"]
            previous = (self.rows[i-1]["sent"] or "Silent") if role!="first" else "—"
            written = row["feedback"]["text"] if row["feedback"] else "—"
            if role=="first":
                name,value = "First try","No example"
            elif role=="example":
                name,value = "Example",f"{step['step']} / {n}"
            else:
                name,value = "Retry",f"After {n} example"+("" if n==1 else "s")
            for k,(key,text,color) in enumerate((("Previous choice",previous,WHITE),
                                                 ("Visible mark",written,GOLD),
                                                 (name,value,BLUE))):
                x = 1352+180*k
                label(d,x,315,key,18,MUTED)
                label(d,x,364,text,26,color,bold=True,limit=160)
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
        notes = NOTES[arm][:4] if phase=="lesson" else NOTES[arm][4:]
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
    plan = roles(rows)
    activity = []
    for r in rows:
        stage = plan.get(r["i"])
        data = dict(delay.metrics(r),arm=r["arm"],phase=r["phase"],j=r["j"],role="blind")
        if stage:
            data.update({k:stage[k] for k in ("role","group","stage","count","step")})
        activity.append(data)
    film.write(folder/"Activity.json",activity)
    results, report = {}, []
    for arm in ARMS:
        tests = [r for r in rows if r["arm"]==arm and r["phase"]=="blind"]
        counts = mixed.scores(tests)
        controls = [next(r["sent"] for r in tests if r["cue"]==" "*n) for n in (1,2)]
        results[arm] = dict(immediate=counts,spaces=controls)
        totals = []
        for role in ("first","example","retry"):
            trials = [rows[i] for i,s in plan.items() if rows[i]["arm"]==arm and s["role"]==role]
            hits = sum(r["sent"]==r["expected"] for r in trials)
            totals.append(f"{hits}/{len(trials)}" if trials else "—")
        trained = [next(r["sent"] for r in tests if r["cue"]==cue) for cue in ("x "," x","xx")]
        line = "   •   ".join(f"{h}/{n}" for h,n in counts.values())
        report.append(f"{arm}   •   "+", ".join(totals)+"   •   "+line+"   •   "+
                      ", ".join(v or "silent" for v in [*trained,*controls]))
    film.write(folder/"Blind.json",results)
    capture = (
        "This is a full repeat. Three test images across the two original recordings caught "
        "the display mid-update. The host now waits for the screen to match the keys already "
        "typed. It checks the network's own key only after the choice. The real-time footage "
        "includes the wait.\n\n" if meta.get("settled") else "")
    answer = []
    for name,factor in (("Full",1),("Guide",speed)):
        chapter_text = captions(folder,name,frames,rows,int(fps*factor))
        title = (f"Can More Examples Help? | NERVA E9e • {meta['layout'].title()} "
                 f"• {meta['seed']} • {name}")
        description = capture + (
            "Four branches restore the same network of 17,540 cells for 48 practice turns each. "
            "The lab presents x with a following space, xx, x with a leading space and xx again. "
            "A dot in the panel marks a typed space. The expected keys are a for one visible "
            "letter and d for two. Silence counts as a miss.\n\n"
            "Each group starts without a written mark or an example. A correct answer advances "
            "to the next group. Otherwise the lab shows examples and asks for a retry without "
            "an example. When the budget runs low it reserves one turn for a retry if possible, "
            "even if no example fits. Learning continues during retries.\n\n"
            "R uses one example per correction. In N, P and Q a failed retry doubles the next "
            "example count for that cue up to eight. A correct first try or retry resets that "
            "count to one. Each position of the space has its own count. The lab decides how "
            "often to show an example from the visible replies. The number of groups can differ "
            "across branches.\n\n"
            "Before each example and retry, R and P show p after a hit and q after a miss. "
            "Q reverses that assignment and N uses no marks. The lab clears the mark before "
            "the cue. The model receives screen images and copies of its own actions. "
            "Practice times in microseconds are 0 for a possible mark, 1,200 for the cue, "
            "1,500 for a possible example and 1,520 for the motor readout. A unique maximum "
            "above 0.25 sends a key. The frozen test reads at 620. Purple cells fired by the "
            "readout, gold cells later and white cells in both periods. Active counts each "
            "added cell once out of 16,384.\n\n"
            "Each frozen copy sees 56 displays without marks or examples. Among 28 new displays "
            "of b, e, k and w, twelve have one letter, four repeat a letter and twelve mix two "
            "letters. Always answering d gets 16 of 28. Scores are for viewers.\n\n"
            "Practice hits on first tries, examples and retries. Frozen hits on singles, doubles, "
            "mixed pairs, earlier set, own keys and all new displays. Finally, individual answers "
            "for x·, ·x, xx and the unscored controls of one and two spaces. These three trained "
            "cues are already included in the earlier set.\n" + "\n".join(report) +
            "\n\nDevice cards count presses and releases. CPU and RAM refer to the model process. "
            "GPU and VRAM cover the device. The model clock follows each restored state.\n\n"
            f"Silent {factor:g}× playback with all {len(frames):,} camera frames in order. "
            "English captions supplied.\n\nChapters\n"+chapter_text)
        (folder/f"{name}.txt").write_text(title+"\n\n"+description)
        answer.append(dict(edition=name,title=title,description=description,language="en",
                           release="Pending owner approval",thumbnail="Thumbnail.jpg"))
    return answer


def thumbnail(run, folder, rows):
    # Compare the first cue and its demonstration, independently of the response to it.
    row = next(r for r in rows if r["example"])
    image = Image.new("RGB",(1280,720),BG)
    d = ImageDraw.Draw(image)
    label(d,48,70,"NERVA    /    DEBIAN LAB",31,MINT,bold=True)
    label(d,42,207,"Can more",99,bold=True,limit=730)
    label(d,43,330,"examples",99,GOLD,bold=True)
    label(d,42,453,"help?",99,GOLD,bold=True)
    label(d,49,609,"48 turns per branch",38,MUTED)
    preview = []
    for j,key in enumerate(("stimulus","demonstration")):
        digest = row[key]
        with Image.open(run/"frames"/(digest+".png")) as display:
            data = f"{display.width},{display.height}:".encode()+display.tobytes()
            require(display.mode=="RGB" and sha256(data).hexdigest()==digest,"changed example image")
            tile = display.crop((455,27,685,97)).resize((460,140),Image.Resampling.NEAREST)
        top = 174+257*j
        label(d,786,top-39,"With example" if j else "Cue",29,MUTED,bold=True)
        image.paste(tile,(786,top))
        preview.append(dict(sample=row["i"],field=key,image=digest))
    image.save(folder/"Thumbnail.jpg",quality=94,subsampling=0)
    return dict(display=preview)


def export(run, speed=1.5):
    meta = json.loads((run/"meta.json").read_text())
    root = run.parent.parent
    require(meta.get("completed") and meta.get("repeat") and meta["lead"]==delay.LEAD
            and meta["binary"]==film.digest(root/"echo-delay"), "expected a complete E9e recording")
    journals = []
    for study,key in (("field","parent_journal"),("delay","reference_journal")):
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
    actions = film.lines(run/"actions.jsonl","t")
    rows = film.lines(run/"journal.jsonl","decided")
    device = repeat_audit.device(actions,rows,meta["clock"])
    incomplete = run/"incomplete.jsonl"
    lesson.render(run,meta,speed,lambda rows,m: validate(rows,m,*journals),Layout,editions,thumbnail,
                  lesson=True,field=True,marker=True,repeat=True,delay=True,spacing=False,lead=delay.LEAD,
                  settled=meta.get("settled",False),taps=device["taps"],
                  incomplete_sha256=film.digest(incomplete) if incomplete.exists() else None,
                  hidden=field.SIZE,wiring=meta["wiring"],parent_journal=meta["parent_journal"],
                  reference_journal=meta["reference_journal"],checkpoints=meta["checkpoints"],
                  controls="Spaces are unscored. One space, then two.",model_offsets_us=delay.OFFSETS,
                  practice="Group and j start at zero. Stage is the current limit for this cue. "
                           "Count is the actual example total on examples and retries. First tries "
                           "have step and count zero. The retry has step count plus one.",
                  activity="Distinct IDs from 1156 through 17539. The active fraction uses the union "
                           "of by_readout and after_readout. Readout time is relative to window start.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    args = parser.parse_args()
    export(args.run.resolve())
