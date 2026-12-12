"""Private E9f films. Evaluate the stop rule only after completed first attempts."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import textwrap

from PIL import Image, ImageDraw

from . import cinema as film
from . import cinema_delay as delay
from . import cinema_lesson as lesson
from . import cinema_mixed as mixed
from . import delay_audit, field_audit, stop, stop_audit
from .audit import require
from .cinema import BG, BLUE, GOLD, LILAC, MINT, MUTED, PANEL, WHITE, label
from .cinema_text import timestamp

START = field_audit.EXTRA
WIDTH, HEIGHT = 256,128
SIZE = WIDTH*HEIGHT
ARMS = {
    "S": "Stop on three distinct first-try hits",
    "K": "Fixed practice   •   32 turns",
    "L": "Fixed practice   •   48 turns",
}
LIMIT = {"S":48,"K":32,"L":48}
PRACTICE = ("x ","xx"," x")
NEW = frozenset(stop.NEW)|frozenset(stop.MIXED)
GROUPS = {
    "HJRT singles": {c for c in NEW if len(c.strip())==1},
    "HJRT doubles": {c*2 for c in "hjrt"},
    "HJRT mixed": set(stop.MIXED),
    "BEKW singles": mixed.GROUPS["Singles"],
    "BEKW doubles": mixed.GROUPS["Doubles"],
    "BEKW mixed": mixed.GROUPS["Mixed pairs"],
    "Earlier set": mixed.GROUPS["Earlier set"],
    "Own keys": mixed.GROUPS["Own keys"],
}


def scores(rows):
    """Eight disjoint scored groups. The three practised cues belong to the earlier set."""
    counts = {}
    for key,cues in GROUPS.items():
        answers = [r["sent"]==r["expected"] for r in rows if r["cue"] in cues]
        counts[key] = sum(answers),len(answers)
    for family in ("HJRT","BEKW"):
        groups = [counts[family+" "+kind] for kind in ("singles","doubles","mixed")]
        counts[family+" total"] = tuple(map(sum,zip(*groups)))
    answers = [r["sent"]==r["expected"] for r in rows if r["cue"] in PRACTICE]
    counts["Practice cues"] = sum(answers),len(answers)
    return counts


def roles(rows):
    """Record distinct correct first attempts since the last missed first attempt."""
    result = {}
    for arm in ARMS:
        training = [r for r in rows if r["arm"]==arm and r["phase"]=="lesson"]
        correct = set()
        for row,step in zip(training,stop_audit.roles(arm,training),strict=True):
            if step["role"]=="first":
                if row["sent"]==row["expected"]:
                    correct.add(row["cue"])
                else:
                    correct.clear()
            result[row["i"]] = dict(step,covered=[c for c in PRACTICE if c in correct])
            if arm=="S" and len(correct)==len(PRACTICE):
                require(row is training[-1],"practice continued past stopping point")
        require(len(training)==LIMIT[arm] or (arm=="S" and len(correct)==len(PRACTICE)
                and len(training)<LIMIT[arm]),"wrong practice length")
    return result


def validate(rows,meta,initial,texts):
    table = stop_audit.schedule(meta,rows)
    require([len(g) for g in GROUPS.values()]==[12,4,12,12,4,12,24,2]
            and len(set(stop.DISPLAYS))==len(stop.DISPLAYS)==84
            and set.union(*GROUPS.values(),mixed.UNCREDITED)==set(stop.DISPLAYS)
            and set(PRACTICE)<=GROUPS["Earlier set"], "incomplete or overlapping probe groups")
    outgoing = field_audit.projection(SIZE,meta["wiring"])
    pictures = dict(texts)
    for r in rows:
        net = r["net"]
        if not r["j"]:
            carry = []
            if r["phase"]=="lesson":
                state = deepcopy(initial)
        cue = r["cue"]
        mark = r["feedback"]["text"] if r["feedback"] else ""
        for key,text in (("before",""),("after",mark),("stimulus",cue),
                         ("demonstration",cue+(r["example"] or "")),("answer",r["sent"] or "")):
            require(text in pictures or text in NEW,"missing reference image")
            require(r[key]==pictures.setdefault(text,r[key]),f"changed {key} image at {r['i']}")
        require(net["neurons"]==START+SIZE and net["synapses"]==2+3*SIZE+sum(net["edges"]),
                "wrong population or wiring")
        delay_audit.check_impulses(r,net["views"],net["consequence"],outgoing,delay.LEAD)
        carry = delay_audit.motor(r,state,carry,delay.LEAD)
        if r["phase"]=="lesson":
            state.advance(net)
    require(len(pictures)==len(set(pictures.values())), "different text with identical image")
    return table


def metrics(row,image=None):
    """One position per added cell in identifier order, including repeated spikes."""
    net = row["net"]
    at = delay.OFFSETS[row["phase"]]["readout"]
    early,late = set(),set()
    for stamp,cell in net["spikes"]:
        if cell>=START:
            require(cell<START+SIZE and net["start"]<=stamp<=net["end"], "invalid field event")
            (early if stamp<=net["start"]+at else late).add(cell-START)
    if image is not None:
        raster = Image.new("RGB",(WIDTH,HEIGHT),BG)
        d = ImageDraw.Draw(raster)
        for group,color in ((early-late,LILAC),(late-early,GOLD),(early&late,WHITE)):
            if group:
                d.point([(k%WIDTH,k//WIDTH) for k in group],fill=color)
        image.paste(raster,(1624,505))
    return dict(i=row["i"],readout_us=at,by_readout=len(early),after_readout=len(late),
                both=len(early&late),active=len(early|late),population=SIZE,
                fraction=len(early|late)/SIZE)


class Layout(lesson.Layout):
    study = "E9f"
    title = "When to stop   /   33,924 cells"
    question = "When should practice stop?"
    intro = (
        ("Three branches", "Each restores the same saved network."),
        ("First tries", "There is no mark or example on a first try."),
        ("Two fixed lengths", "Compare the stopping rule with 32 or 48 turns."),
        ("Frozen tests", "Each branch ends with 84 unaided probes."))

    def __init__(self,*args):
        super().__init__(*args)
        self.roles = roles(self.rows)

    def panel(self,i):
        image = super().panel(i)
        if i<0:
            return image
        d = ImageDraw.Draw(image)
        d.rectangle((1343,474,1894,670),fill=PANEL)
        label(d,1352,489,"Sensors",18,MUTED)
        label(d,1485,489,"ON",16,MINT,bold=True)
        label(d,1544,489,"OFF",16,GOLD,bold=True)
        label(d,1752,489,"32,768 added cells",17,WHITE,anchor="mm")
        row = self.rows[i]
        net = row["net"]
        for j,(key,cells) in enumerate(zip(("Mark","Cue","Demo","Effect"),
                                           (*net["views"],net["consequence"]),strict=True)):
            x = 1356+65*j
            tile = Image.new("RGB",(96,96),BG)
            lesson.dots(ImageDraw.Draw(tile),0,0,cells)
            image.paste(tile.resize((48,48),Image.Resampling.NEAREST),(x,532))
            label(d,x+24,606,key,16,WHITE,anchor="mm")
        m = metrics(row,image)
        label(d,1352,655,f"By readout {m['by_readout']}",17,LILAC,bold=True)
        label(d,1551,655,f"Later {m['after_readout']}",17,GOLD,bold=True)
        label(d,1880,655,f"Active {m['fraction']:.2%}",17,WHITE,bold=True,anchor="rm")
        label(d,1604,684,f"+{m['readout_us']:,} µs",17,MUTED,anchor="mm")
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
        if training and arm=="S" and mark.sample>=i and len(self.roles[i]["covered"])==3:
            heading = f"S   /   Rule met at turn {j+1}   •   Three different cues correct"
            tint = MINT
        if not training and arm=="S":
            last = self.block[i]-1
            reason = "Rule met" if len(self.roles[last]["covered"])==3 else "Limit reached"
            heading = f"S   /   {reason} after {self.rows[last]['j']+1} turns   •   {state}"
        label(d,1312,105,heading,21,tint,bold=True,anchor="rm",limit=860)
        if i+1<len(self.rows) and self.rows[i+1]["t"]<=mark.captured:
            label(d,245,105,f"Preparing input {i+2}",17,GOLD,limit=195)
        label(d,1352,119,f"Input {i+1}",21,bold=True)
        if training:
            step = self.roles[i]
            budget = "48 max" if arm=="S" else str(LIMIT[arm])
            stage = f"Group {step['group']+1}   •   Turn {j+1} / {budget}"
        else:
            stage = f"Probe {j+1} / 84"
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
                label(d,x,303,key,17,MUTED)
                label(d,x,335,text,23,color,bold=True,limit=160)
            # The stop rule uses only answers already observed on the guest.
            done = min(mark.sample,i)
            covered = self.roles[done]["covered"] if done>=self.block[i] else []
            label(d,1352,388,"Cues correct on first try",16,MUTED,limit=280)
            for k,c in enumerate(PRACTICE):
                label(d,1659+69*k,388,c.replace(" ","·"),18,MINT if c in covered else MUTED,
                      anchor="mm",bold=True)
            label(d,1880,388,f"{len(covered)} / 3",17,MINT if len(covered)==3 else WHITE,
                  anchor="rm",bold=True)
            return
        family = next((name for name,group in GROUPS.items() if cue in group),"Unscored control")
        label(d,1880,270,"Practice cue" if cue in PRACTICE else family,17,
              GOLD if cue in mixed.UNCREDITED else BLUE,anchor="rm",bold=True)
        block = self.rows[self.block[i]:min(i,mark.decided)+1]
        totals = scores(block)
        for k,key in enumerate(("HJRT singles","HJRT doubles","HJRT mixed","HJRT total",
                                "BEKW total","Earlier set","Practice cues","Own keys")):
            x,y = 1352+135*(k%4),302+64*(k//4)
            hits,total = totals[key]
            active = family==key or (family.startswith("BEKW") and key=="BEKW total") or (
                key=="Practice cues" and cue in PRACTICE)
            label(d,x,y,key,16,WHITE if active else MUTED,bold=active,limit=128)
            label(d,x,y+28,f"{hits} / {total}" if total else "—",20,MINT,bold=True)


NOTES = {
    "S": ("Can a teacher tell when the network has practised enough?",
          "Only first tries count. Each new cue starts without a mark or an example.",
          "A first miss clears the count. Three different correct cues stop practice.",
          "A frozen copy sees 84 displays. There are no examples or marks.",
          "The new letters h, j, r and t appear alone, in doubles and in mixed pairs.",
          "The lab expects a for one visible letter and d for two.",
          "A dot in the panel means one typed space. Silence on a scored trial counts as a miss.",
          "Always answering d gets 16 of the 28 new displays right."),
    "K": ("This branch restores the same network and runs for 32 practice turns.",
          "A failed retry doubles the next example count for that cue up to eight.",
          "A correct first try or retry resets that cue to one example.",
          "This test repeats the same 84 displays. Only the cue appears.",
          "The first row of scores breaks down the 28 new displays.",
          "BEKW counts the earlier 28 displays of b, e, k and w.",
          "The three practised cues are also part of the earlier set of 24.",
          "The own-key probes use a and d. The two space-only probes have no target."),
    "L": ("The last branch restores the same state and practises for 48 turns.",
          "A mark refers to the previous reply. The teacher writes p after a hit and q after a miss.",
          "A retry can receive a mark. Only a first try can advance the stop rule.",
          "The final frozen test keeps the same cues and order.",
          "Purple dots fired by readout. Gold dots fired later and white dots in both periods.",
          "The active fraction counts each added cell once per completed window.",
          "The model clock follows each restored state. Device cards show real time.",
          "Compare the new 28 at each stopping point. Later recall is checked separately."),
}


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
    plan = roles(rows)
    activity = []
    for r in rows:
        stage = plan.get(r["i"])
        data = dict(metrics(r),arm=r["arm"],phase=r["phase"],j=r["j"],role="blind")
        if stage:
            data.update({k:stage[k] for k in ("role","group","stage","count","step","covered")})
        activity.append(data)
    film.write(folder/"Activity.json",activity)
    results, report = {}, []
    for arm in ARMS:
        tests = [r for r in rows if r["arm"]==arm and r["phase"]=="blind"]
        training = [r for r in rows if r["arm"]==arm and r["phase"]=="lesson"]
        counts = scores(tests)
        by_cue = {r["cue"]:r["sent"] for r in tests}
        controls = [by_cue[" "*n] for n in (1,2)]
        answers = [by_cue[c] for c in PRACTICE]
        results[arm] = dict(immediate=counts,spaces=controls,trained=answers)
        examples = sum(bool(r["example"]) for r in training)
        passed = len(plan[training[-1]["i"]]["covered"])==3
        reason = ("criterion met" if passed else "limit reached") if arm=="S" else "fixed length"
        groups = ("HJRT singles","HJRT doubles","HJRT mixed","HJRT total","BEKW total",
                  "Earlier set","Practice cues","Own keys")
        line = "   •   ".join(f"{h}/{n}" for h,n in (counts[g] for g in groups))
        report.append(f"{arm}   •   {len(training)} turns, {examples} examples, {reason}\n"+line+
                      "\n"+", ".join(v or "silent" for v in [*answers,*controls]))
    film.write(folder/"Blind.json",results)
    early,late = (results[a]["immediate"]["HJRT total"][0] for a in ("S","L"))
    turns = sum(r["phase"]=="lesson" and r["arm"]=="S" for r in rows)
    answer = []
    for name,factor in (("Full",1),("Guide",speed)):
        chapter_text = captions(folder,name,frames,rows,int(fps*factor))
        title = (f"When Should Practice Stop? | NERVA E9f • {meta['layout'].title()} "
                 f"• {meta['seed']} • {name}")
        description = (
            "Three branches start from the same saved network of 33,924 cells. Before this "
            "Debian recording, a separate replay used earlier screen images and the network's "
            "own choices for 32 free turns, 12 misleading examples and 24 corrective examples. "
            "The 32,768 added cells use wiring seed 101.\n\n"
            "Each group starts without a written mark or an example. The teacher cycles through "
            "x with a following space, xx, x with a leading space and xx again. A dot in the "
            "panel means one typed space. One visible letter calls for a and two call for d. "
            "Silence on a scored turn counts as a miss.\n\n"
            "S stops when all three different cues have received correct first answers since "
            "the last missed first try. A missed first try clears all three highlights. Examples "
            "and retries leave this count unchanged. S has a limit of 48 practice turns. K uses "
            "32 and L uses 48. A correct answer on a first try advances the lesson. Otherwise "
            "the teacher leaves room for a retry if possible and fits the examples before it.\n\n"
            "A failed retry doubles the next example count for that cue up to eight. A correct "
            "first try or retry resets it to one. Before an example or a retry the teacher writes "
            "p after a hit and q after a miss, then clears the mark before the cue. The network "
            "receives screen images and copies of its own actions. The scores are for viewers.\n\n"
            "Model times in microseconds during practice are 0 for a possible mark, 1,200 for "
            "the cue, 1,500 for a possible example and 1,520 for the motor readout. A unique "
            "maximum above 0.25 sends a key. Frozen tests use a cue at 300 and a readout at 620. "
            "The large map follows cell ID order. Purple indicates firing by readout, gold later "
            "and white in both periods. Active counts each added cell once per completed window.\n\n"
            "Each frozen copy sees 84 displays without examples or marks. Compare S with L on the "
            "28 new displays of h, j, r and t. A constant d scores 16 of 28. The earlier 28 displays "
            "of b, e, k and w stay separate. The three practised cues belong to the earlier set of "
            "24. They count once. Other networks and later recall are checked offline.\n\n"
            f"In this recording S ended after {turns} turns and scored {early}/28 on the new "
            f"displays. L scored {late}/28 after 48 turns. The difference S minus L is {early-late:+d}.\n\n"
            "Hits on HJRT singles, doubles, mixed pairs and total, then BEKW total, earlier set, "
            "practice cues and own keys. Individual answers follow for x·, xx, ·x, one space and "
            "two spaces. Spaces alone have no target.\n" + "\n\n".join(report) +
            "\n\nDevice cards count presses and releases. CPU and RAM refer to the model process. "
            "GPU and VRAM cover the device. The model clock follows each restored state.\n\n"
            f"Silent {factor:g}× playback with all {len(frames):,} camera frames in order. "
            "English captions supplied.\n\nChapters\n"+chapter_text)
        (folder/f"{name}.txt").write_text(title+"\n\n"+description)
        answer.append(dict(edition=name,title=title,description=description,language="en",
                           release="Pending owner approval",thumbnail="Thumbnail.jpg"))
    return answer


def thumbnail(run, folder, rows):
    # First mixed pair in the new family, irrespective of the selected key.
    row = next(r for r in rows if r["phase"]=="blind" and r["cue"] in stop.MIXED)
    key = row["stimulus"]
    with Image.open(run/"frames"/(key+".png")) as display:
        data = f"{display.width},{display.height}:".encode()+display.tobytes()
        require(display.mode=="RGB" and sha256(data).hexdigest()==key,"changed probe image")
        strip = display.crop((0,27,685,97))
    image = Image.new("RGB",(1280,720),BG)
    d = ImageDraw.Draw(image)
    label(d,48,70,"NERVA    /    DEBIAN LAB",31,MINT,bold=True)
    label(d,42,196,"When should",92,bold=True,limit=730)
    label(d,43,317,"practice",99,GOLD,bold=True)
    label(d,42,440,"stop?",99,GOLD,bold=True)
    d.rectangle((30,551,735,671),fill="black")
    image.paste(strip,(42,574))
    for j,(key,value) in enumerate((("S","Three cues"),("K","32 turns"),("L","48 turns"))):
        y = 172+169*j
        d.rounded_rectangle((802,y-57,1230,y+57),15,fill=PANEL)
        label(d,837,y,key,46,MINT,bold=True)
        label(d,918,y,value,36,WHITE,bold=True,limit=290)
    image.save(folder/"Thumbnail.jpg",quality=94,subsampling=0)
    return dict(sample=row["i"],field="stimulus",image=key)


def verify_stable(run,rows):
    """Check all three RGB samples on the first presentation of each new cue."""
    path = run/"stable.jsonl"
    samples = list(map(json.loads,path.read_text().splitlines()))
    first = {}
    for r in rows:
        if r["cue"] in NEW:
            first.setdefault(r["cue"],r)
    require(len(first)==len(samples)==28,"missing new display")
    for record,(cue,r) in zip(samples,first.items(),strict=True):
        at,keys = zip(*record["samples"],strict=True)
        require(record["cue"]==cue and len(at)==3 and r["t"]<=at[0]<at[1]<at[2]==r["shown"]
                and set(keys)=={r["stimulus"]},"unstable or mistimed display")
        with Image.open(run/"frames"/(keys[0]+".png")) as display:
            data = f"{display.width},{display.height}:".encode()+display.tobytes()
            require(display.mode=="RGB" and sha256(data).hexdigest()==keys[0],"changed new display")
    return film.digest(path)


def export(run, speed=1.5):
    meta = json.loads((run/"meta.json").read_text())
    root = run.parent.parent
    require(meta.get("completed") and meta.get("stop") and meta["lead"]==delay.LEAD
            and meta["hidden"]==SIZE and meta["wiring"]==101
            and meta["binary"]==film.digest(root/"echo-stop"), "expected a complete E9f recording")
    for key in ("x0",*ARMS):
        require(film.digest(run/(key+".nvm"))==meta["checkpoints"][key],f"changed checkpoint {key}")
    initial,texts = stop_audit.ancestry(root,run.name,run,meta)
    actions = film.lines(run/"actions.jsonl","t")
    rows = film.lines(run/"journal.jsonl","decided")
    device = stop_audit.device(actions,rows,meta["clock"])
    stable = verify_stable(run,rows)
    require(stable==meta["hashes"]["stable.jsonl"],"changed display log")
    incomplete = run/"incomplete.jsonl"
    lesson.render(run,meta,speed,lambda rows,m: validate(rows,m,initial,texts),Layout,editions,thumbnail,
                  lesson=True,field=True,marker=True,repeat=True,delay=True,stop=True,spacing=False,
                  lead=delay.LEAD,settled=meta["settled"],taps=device["taps"],stable_sha256=stable,
                  incomplete_sha256=film.digest(incomplete) if incomplete.exists() else None,
                  hidden=SIZE,wiring=meta["wiring"],parent_journal=meta["parent_journal"],
                  reference_journal=meta["reference_journal"],checkpoints=meta["checkpoints"],birth=meta["birth"],
                  controls="Spaces are unscored. One space, then two. Trained order is x·, xx, ·x.",
                  model_offsets_us=delay.OFFSETS,
                  practice="Group and j start at zero. Stage is the current limit for this cue. "
                           "Count is the actual example total on examples and retries. First tries "
                           "have step and count zero. The retry has step count plus one. Covered "
                           "lists distinct first-try hits since the last missed first try.",
                  activity="Distinct IDs from 1156 through 33923. The active fraction uses the union "
                           "of by_readout and after_readout. Readout time is relative to window start.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    args = parser.parse_args()
    export(args.run.resolve())
