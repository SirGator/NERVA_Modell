"""Private E10 recordings. Keep the physical key and the network's visual input separate."""
import argparse
from bisect import bisect_right
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import textwrap

from PIL import Image, ImageChops, ImageDraw, ImageStat

from . import cinema as film
from . import cinema_lesson as lesson
from . import cinema_stop as previous
from . import field_audit, revision, revision_audit
from .audit import require
from .cinema import BG, BLUE, GOLD, GRID, LILAC, MINT, MUTED, PANEL, RED, WHITE, label
from .cinema_text import timestamp

ARMS = {
    "B": "Baseline",
    "W": "After misleading examples",
    "V16": "Visible effect   •   16 free turns",
    "V64": "Visible effect   •   64 free turns",
    "C16": "After clearing   •   16 free turns",
    "C64": "After clearing   •   64 free turns",
}
GROUPS = {
    "Own keys": {"a","d"},
    "x trials": {"x","x "," x","xx"},
    **{k:v for k,v in previous.GROUPS.items() if k.startswith("HJRT")},
}
STAGES = {"baseline":"Initial blind test","immediate":"Immediate blind test",
          "mislead":"Misleading examples","practice":"Free actions"}


def scores(rows):
    counts = {}
    for key,cues in GROUPS.items():
        answers = [r["sent"]==r["expected"] for r in rows if r["cue"] in cues]
        counts[key] = sum(answers),len(answers)
    groups = [counts["HJRT "+kind] for kind in ("singles","doubles","mixed")]
    counts["HJRT total"] = tuple(map(sum,zip(*groups)))
    return counts


def readout(row):
    return 10_000 if row["phase"]=="free" else 620


def control(row):
    return row["phase"]=="free" and row["arm"] in ("C16","C64")


def feedback(row):
    """What the circuit was shown after this choice. Never infer this from its drive."""
    return row["observed"] if control(row) else row["answer"]


def metrics(row,image=None):
    net = row["net"]
    at = readout(row)
    early,late = set(),set()
    for stamp,cell in net["spikes"]:
        if cell>=previous.START:
            require(cell<previous.START+previous.SIZE and net["start"]<=stamp<=net["end"], "invalid cell event")
            (early if stamp<=net["start"]+at else late).add(cell-previous.START)
    if image is not None:
        raster = Image.new("RGB",(previous.WIDTH,previous.HEIGHT),BG)
        d = ImageDraw.Draw(raster)
        for group,color in ((early-late,LILAC),(late-early,GOLD),(early&late,WHITE)):
            if group:
                d.point([(k%previous.WIDTH,k//previous.WIDTH) for k in group],fill=color)
        image.paste(raster,(1624,505))
    return dict(i=row["i"],readout_us=at,by_readout=len(early),after_readout=len(late),
                both=len(early&late),active=len(early|late),population=previous.SIZE,
                fraction=len(early|late)/previous.SIZE)


def validate(rows,meta,initial,texts):
    table = revision_audit.schedule(meta,rows)
    require([len(g) for g in GROUPS.values()]==[2,4,12,4,12] and len(revision.DISPLAYS)==36
            and set.union(*GROUPS.values(),{" ","  "})==set(revision.DISPLAYS),
            "wrong or overlapping probe groups")
    outgoing = field_audit.projection(previous.SIZE,meta["wiring"])
    snapshots = {"K":(initial,[])}
    for block in meta["units"]:
        state,carry = deepcopy(snapshots[block["parent"]])
        start = block["start"]
        for r in rows[start:start+block["count"]]:
            net = r["net"]
            cue = r["cue"] or ""
            require((r["before"],r["after"],r["stimulus"],r["demonstration"],r["answer"])==
                    (texts[""],texts[""],texts[cue],texts[cue+(r["example"] or "")],texts[r["sent"] or ""]),
                    f"changed physical image at {r['i']}")
            require(feedback(r)==(meta["blank"] if control(r) else r["answer"])
                    and bool(net["consequence"])==(feedback(r)!=meta["blank"]),
                    f"unexpected visual effect at {r['i']}")
            require(net["neurons"]==previous.START+previous.SIZE
                    and net["synapses"]==2+3*previous.SIZE+sum(net["edges"]),"wrong population or wiring")
            revision_audit.check_spikes(r,net["views"],net["consequence"],outgoing)
            carry = field_audit.motor(r,state.edges,carry)
            if r["phase"]!="blind":
                state.advance(net)
        if block["child"]:
            snapshots[block["child"]] = (state,carry)
    return table


def letter(meta,key):
    return "Blank" if key==meta["blank"] else meta["templates"][key]


def completed_label(row,meta):
    # A new cue may be visible on the first frame after the previous observation.
    if row["phase"]=="free":
        return f"Guest {letter(meta,row['answer'])}   →   Model {letter(meta,feedback(row))}"
    return STAGES[row["stage"]]


def free_cards(row,mark,meta):
    """The guest confirms the key before the network reports the completed observation."""
    i = row["i"]
    choice = (row["sent"] or "Silent") if mark.decided>=i else "…"
    guest = letter(meta,row["answer"]) if mark.captured>=row["captured"] else "…"
    visual = letter(meta,feedback(row)) if mark.sample>=i else "…"
    return (("CHOICE",choice,MINT),("KEY RESULT",guest,WHITE),
            ("MODEL SEES",visual,GOLD if control(row) else BLUE))


class Layout(lesson.Layout):
    study = "E10"
    title = "Own actions   /   33,924 cells"
    question = "Can the network correct a mistake?"
    intro = (
        ("Two keys", "A single a or d should elicit the same key."),
        ("Misleading examples", "The lab appends the other key."),
        ("Free actions", "The model sees its key or the cleared screen."),
        ("Frozen tests", "Each test presents 36 cues on their own."))

    def panel(self,i):
        image = Image.new("RGB",film.SIZE,BG)
        d = ImageDraw.Draw(image)
        d.rectangle((0,0,1919,77),PANEL)
        d.line((34,54,34,24,64,54,64,24),MINT,7)
        label(d,83,39,"NERVA",32,bold=True)
        label(d,231,39,self.title,27)
        label(d,660,39,f"{self.study}   /   Seed {self.meta['seed']}   /   {self.meta['layout'].title()} layout",21,MUTED)
        label(d,1240,39,"Recording",19,MUTED)
        label(d,1544,39,"Model clock",19,MUTED)
        label(d,32,105,"DEBIAN 13    /    XFCE",19,MUTED,bold=True)
        d.rectangle((1336,89,1900,1018),PANEL)
        for y in (424,918):
            d.line((1352,y,1881,y),GRID,2)
        if i<0:
            label(d,1886,39,"—",24,anchor="rm")
            for j,(head,body) in enumerate(self.intro):
                label(d,1352,475+105*j,head,23,MINT,bold=True)
                label(d,1352,510+105*j,body,20,limit=520)
            return image
        row = self.rows[i]
        n = row["net"]
        label(d,1886,39,f"{n['end']/1e6:.3f} s",24,anchor="rm")
        label(d,1352,453,f"Completed window {i+1}",21,bold=True)
        label(d,1880,453,completed_label(row,self.meta),18,
              GOLD if control(row) else BLUE if row["phase"]=="free" else MUTED,anchor="rm",limit=265)
        label(d,1352,489,"Sensors",18,MUTED)
        label(d,1485,489,"ON",16,MINT,bold=True)
        label(d,1544,489,"OFF",16,GOLD,bold=True)
        label(d,1752,489,"32,768 added cells",17,WHITE,anchor="mm")
        for j,(key,cells) in enumerate(zip(("Cue","Demo","Effect"),(*n["views"][1:],n["consequence"]),strict=True)):
            x = 1354+87*j
            tile = Image.new("RGB",(96,96),BG)
            lesson.dots(ImageDraw.Draw(tile),0,0,cells)
            image.paste(tile.resize((72,72),Image.Resampling.NEAREST),(x,520))
            label(d,x+36,613,key,16,WHITE,anchor="mm")
        m = metrics(row,image)
        label(d,1352,655,f"By readout {m['by_readout']}",17,LILAC,bold=True)
        label(d,1551,655,f"Later {m['after_readout']}",17,GOLD,bold=True)
        label(d,1880,655,f"Active {m['fraction']:.2%}",17,WHITE,bold=True,anchor="rm")
        label(d,1352,684,"Motor potential",21,bold=True)
        label(d,1604,684,f"+{m['readout_us']:,} µs",17,MUTED,anchor="mm")
        label(d,1880,684,lesson.drive_note(row),18,LILAC if row["phase"]=="free" else BLUE,anchor="rm",limit=187)
        maximum = max(1,*n["drive"])
        for j,(letter,value) in enumerate(zip(self.table,n["drive"],strict=True)):
            y = 723+39*j
            color = MINT if n["choice"]==j else MUTED
            label(d,1358,y,letter,24,color,bold=True)
            d.rectangle((1395,y-7,1750,y+7),BG)
            if value>0:
                d.rectangle((1395,y-7,1395+round(355*value/maximum),y+7),color)
            label(d,1880,y,lesson.potential(value),20,color,anchor="rm",limit=115)
        for j,(name,value) in enumerate((("Sensor spikes",sum(c<1152 for _,c in n["spikes"])),
               ("Synapses",f"{n['synapses']:,}"),("New links",n["formed"]),
               ("Weight movement",f"{n['movement']:.4f}"))):
            x,y = 1352+275*(j%2),829+49*(j//2)
            label(d,x,y,name,17,MUTED,limit=155)
            label(d,x+249,y,value,19,limit=92,anchor="rm")
        return image

    def current(self,d,mark):
        if mark.seen<0:
            return super().current(d,mark)
        i = mark.seen
        row = self.rows[i]
        cue,arm,j = row["cue"],row["arm"],row["j"]
        free,wrong = row["phase"]=="free",row["phase"]=="lesson"
        visible = mark.decided>=i
        answer = (row["sent"] or "Silent") if visible else "…"
        color = MINT if visible else MUTED
        if free:
            tint = GOLD if control(row) else BLUE
            title = "Cleared before observation" if control(row) else "Own effect visible"
            heading = f"{arm}   /   {title}   •   Free actions"
            stage = f"Free turn {j+1+(16 if arm.endswith('64') else 0)} / {arm[1:]}"
            cards = free_cards(row,mark,self.meta)
        else:
            tint = RED if wrong else BLUE
            heading = "Misleading examples   •   Learning" if wrong else f"{arm}   /   {ARMS[arm]}   •   Frozen"
            stage = f"Example {j+1} / {revision.DOSE}" if wrong else f"Probe {j+1} / 36"
            middle = ("FALSE EXAMPLE",row["example"],RED) if wrong else ("CURSOR COLUMN",len(cue),GOLD)
            cards = (("CUE",cue.replace(" ","·"),WHITE),middle,("CHOICE",answer,color))
        label(d,1312,105,heading,21,tint,bold=True,anchor="rm",limit=860)
        if i+1<len(self.rows) and self.rows[i+1]["t"]<=mark.captured:
            label(d,245,105,f"Preparing input {i+2}",17,GOLD,limit=195)
        label(d,1352,119,f"Input {i+1} / {len(self.rows)}",21,bold=True)
        label(d,1880,119,stage,20,tint,anchor="rm",bold=True)
        for k,(head,value,ink) in enumerate(cards):
            x = 1352+180*k
            d.rounded_rectangle((x,149,x+168,247),10,fill=BG)
            label(d,x+84,173,head,15,MUTED,bold=True,anchor="mm")
            label(d,x+84,216,value,32,ink if value!="…" else MUTED,bold=True,anchor="mm",limit=149)
        block = self.rows[self.block[i]:min(i,mark.decided)+1]
        if free or wrong:
            rule = ("The lab appends the opposite key." if wrong else
                    "The network gets the cleared screen." if control(row) else
                    "The network gets the visible key effect.")
            note = ("Cue 0   •   Example +600   •   Choice +620 µs" if wrong else
                    "Equal noise rates on both motors   •   No example")
            label(d,1352,280,rule,21,tint,bold=True,limit=525)
            label(d,1352,315,note,18,WHITE,limit=525)
            label(d,1352,358,"Recent choices in this block",17,MUTED)
            choices = "   ".join(r["sent"] or "–" for r in block[-12:])
            label(d,1352,393,choices or "—",21,MINT,bold=True,limit=524)
            return
        family = next((name for name,group in GROUPS.items() if cue in group),"Unscored control")
        label(d,1352,270,"· means one space",17,BLUE,bold=True)
        label(d,1880,270,family,17,GOLD if cue in (" ","  ") else BLUE,anchor="rm",bold=True)
        totals = scores(block)
        replies = {r["cue"]:r["sent"] or "Silent" for r in block}
        for k,key in enumerate(("Reply to a","Reply to d","Own keys","x trials",
                                "HJRT singles","HJRT doubles","HJRT mixed","HJRT total")):
            x,y = 1352+135*(k%4),302+64*(k//4)
            if k<2:
                value = replies.get(key[-1],"—")
                active = key[-1]==cue
            else:
                hits,total = totals[key]
                value = f"{hits} / {total}" if total else "—"
                active = family==key
            label(d,x,y,key,16,WHITE if active else MUTED,bold=active,limit=128)
            label(d,x,y+28,value,20,MINT,bold=True)


def camera_evidence(run,meta,rows,actions):
    """Match the key before clearing in both branches and the cleared screen in C."""
    clock = film.lines(run/"clock.jsonl","captured")
    times = [c["captured"] for c in clock]
    clears = [a["t"] for a in actions if a["origin"]=="extern" and a["values"]==["ctrl","u"]]
    grid = json.loads((run.parent.parent/"09/stop"/f"audit-{meta['seed']}.json").read_text())["pixels"]["grid"]
    x,y = grid["origin"]
    w,h = 2*grid["width"],grid["height"]
    references = {}
    for key,text in {**meta["templates"],meta["blank"]:None}.items():
        with Image.open(run/"frames"/(key+".png")) as display:
            data = f"{display.width},{display.height}:".encode()+display.tobytes()
            require(display.mode=="RGB" and sha256(data).hexdigest()==key,"changed key image")
            references[text] = display.crop((x,y,x+w,y+h)).convert("L")
    command = ["ffmpeg","-v","error","-nostdin","-threads","2","-i",run/"guest.mp4",
               "-vf",f"crop={w}:{h}:{x}:{y}:exact=1,format=gray","-f","rawvideo","pipe:1"]
    raw = subprocess.check_output(command)
    require(len(raw)==(clock[-1]["frame"]+1)*w*h,"unexpected camera length")

    def verify(lo,hi,char):
        candidates = [i for i in range(bisect_right(times,lo),bisect_right(times,hi-1))]
        require(candidates,"no frame inside visual interval")
        index = min(candidates,key=lambda k:abs(2*times[k]-lo-hi))
        frame = clock[index]["frame"]
        picture = Image.frombytes("L",(w,h),raw[frame*w*h:(frame+1)*w*h])
        error = {letter:ImageStat.Stat(ImageChops.difference(picture,ref)).rms[0]
                 for letter,ref in references.items()}
        require(error[char]<10 and all(error[char]<v for letter,v in error.items() if letter!=char),
                f"unconfirmed physical display at camera frame {frame}")
        return dict(frame=frame,lo=lo,hi=hi,rms=error[char])

    evidence = []
    for r in rows:
        if r["phase"]!="free" or r["sent"] is None:
            continue
        clear = clears[bisect_right(clears,r["captured"])]
        require(clear-r["captured"]>=200_000,"key cleared too soon")
        visible = verify(r["captured"],clear,r["sent"])
        blank = None
        if control(r):
            require(r["observed_at"]-clear>=200_000,"premature observation")
            blank = verify(r["observed_at"]-200_000,r["observed_at"],None)
        evidence.append(dict(i=r["i"],letter=r["sent"],visible=visible,blank=blank))
    return dict(crop=[x,y,w,h],checks=evidence)


NOTES = {
    ("B","blind"): (
        "B starts from a network with 100 learning windows. Its weights are frozen during tests.",
        "Look for a and d. Can the network produce the same key that it sees?",
        "A dot in the panel stands for one space. Spaces alone have no score."),
    ("wrong","lesson"): (
        "The lab now appends the opposite key. The network can learn from these examples.",
        "Watch the lab type the cue and then add the example on the same line.",
        "The network gets both images before it chooses. Its own key goes on a cleared line.",
        "The model clock puts the example 600 microseconds after the cue.",
        "After 36 examples the lab saves this network as W."),
    ("W","blind"): (
        "W sees the same 36 displays as B. The lab gives no examples during the test.",
        "Compare the replies to a and d with B. Did either key switch?",
        "A new error means a correct reply in B followed by the opposite key in W."),
    ("V16","free"): (
        "V starts from W. The network sees what appears when it presses a key.",),
    ("V16","blind"): (
        "After 16 free turns the lab tests a frozen copy of V.",
        "A single x calls for a even next to a space. Two visible letters call for d.",
        "The extra cells light up in purple by readout, gold later and white in both periods."),
    ("V64","free"): (
        "V continues from turn 16. The test copy has been set aside.",
        "Both motors receive noise at the same rate. The network makes its own choices.",
        "The effect map shows the visual change that reaches the network."),
    ("V64","blind"): (
        "Now compare V at 64 free turns with W. Which replies changed?",
        "A return to the original key shows recovery on this test.",
        "The next branch starts again from W and changes when the screen is sampled."),
    ("C16","free"): (
        "C also acts freely. The camera sees the key before the lab clears it.",
        "The network receives a fresh image of the cleared screen."),
    ("C16","blind"): (
        "After 16 turns C sees the same test cues. The weights stay fixed.",
        "The motor copy was present in both branches. The visual input differed.",
        "The model clock follows each restored state. Recording time keeps advancing."),
    ("C64","free"): (
        "The lab restores C at 16 turns for 48 more free choices.",
        "Key result shows what the guest displayed before clearing.",
        "Check each completed window. The arrow links the guest result to the model input.",
        "Look for the empty effect map even when a key appeared on the desktop."),
    ("C64","blind"): (
        "This last test measures C after 64 free turns. Compare a and d with V at 64.",
        "The HJRT total counts 12 singles, four doubles and 12 mixed pairs.",
        "These tests track individual answers. They cannot establish an understanding of truth."),
}


def captions(folder, name, frames, rows, hz):
    starts = {}
    for i,mark in enumerate(frames):
        if mark.seen>=0:
            row = rows[mark.seen]
            starts.setdefault((row["arm"],row["phase"]),i)
    require(list(starts)==[(a,p) for a,_,p,*_ in revision.units()], "missing practice or test")
    chapters, subtitles, overlay = [], [], []
    for ((arm,phase),a),stop in zip(starts.items(),[*list(starts.values())[1:],len(frames)],strict=True):
        if arm=="B" or phase!="blind":
            t = a//hz if chapters else 0
            title = "Misleading examples and test W" if phase=="lesson" else f"{arm}   /   {ARMS[arm]}"
            chapters.append(f"{t//60:02}:{t%60:02} {title}")
        notes = NOTES[arm,phase]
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
    activity = [dict(metrics(r),arm=r["arm"],phase=r["phase"],j=r["j"],sent=r["sent"],
                     physical=r["answer"],observed=feedback(r),after_clear=control(r)) for r in rows]
    film.write(folder/"Activity.json",activity)
    results, report = {}, []
    for arm in ARMS:
        tests = [r for r in rows if r["arm"]==arm and r["phase"]=="blind"]
        by_cue = {r["cue"]:r["sent"] for r in tests}
        counts = scores(tests)
        own = [by_cue[c] for c in "ad"]
        controls = [by_cue[" "*n] for n in (1,2)]
        results[arm] = dict(immediate=counts,spaces=controls,own=own)
        groups = ("Own keys","x trials","HJRT singles","HJRT doubles","HJRT mixed","HJRT total")
        line = "   •   ".join(f"{h}/{n}" for h,n in (counts[g] for g in groups))
        replies = ", ".join(v or "silent" for v in [*own,*controls])
        report.append(f"{arm}   •   {line}\nReplies   •   {replies}")
    film.write(folder/"Blind.json",results)
    errors = [k for k,c in enumerate("ad") if results["B"]["own"][k]==c
              and results["W"]["own"][k]=="da"[k]]

    def restored(arm):
        return sum(results[arm]["own"][k]=="ad"[k] for k in errors)
    answer = []
    for name,factor in (("Full",1),("Guide",speed)):
        chapter_text = captions(folder,name,frames,rows,int(fps*factor))
        title = (f"Can Actions Undo a Misleading Lesson? | NERVA E10 • {meta['layout'].title()} "
                 f"• {meta['seed']} • {name}")
        description = (
            "Can a network recover the right response after watching the wrong key? This Debian "
            "recording follows one of the two pilot networks used to choose the lesson length and "
            "timing. It starts from E9f state K after 100 learning windows. The network has 33,924 "
            "cells including 32,768 additional cells wired with seed 101.\n\n"
            "The baseline test B includes a and d. Each should elicit the same key. The lab then "
            "alternates between showing a followed by d and d followed by a. After 36 misleading "
            "examples it saves W. Each test uses a frozen copy that is set aside afterwards.\n\n"
            "V and C start separately from W. In both branches the network makes its own choices "
            "with equal noise rates on the two motors. The camera records the actual result. In V "
            "the model receives that image. In C the lab clears the input line first and sends a "
            "fresh image of the cleared screen. Both branches retain a copy of each motor action. "
            "They are tested after 16 free turns and again after another 48.\n\n"
            "A new error is a correct response to a or d in B followed by the opposite key in W. "
            f"This run has {len(errors)} such errors. After 64 free turns V restored "
            f"{restored('V64')} and C restored {restored('C64')}. A difference could also reflect "
            "the extra visual activity. These observations concern visible responses. They do not "
            "show whether the network can judge a source. Later tests and the shifted image "
            "comparison are separate offline analyses.\n\n"
            "Outside the two own keys, one letter calls for a and two for d. The panel marks "
            "spaces with dots. Spaces alone have no score. Silence on a scored trial counts as a "
            "miss. Each test has four x trials and 28 trials using h, j, r and t. Hits and attempts "
            "are listed for own keys, x trials, HJRT singles, doubles, mixed pairs and HJRT total. "
            "Individual replies follow for a, d, one space and two spaces.\n\n" + "\n\n".join(report) +
            "\n\nModel times are microseconds from window start. The lesson presents the cue at 0 "
            "and example at 600. Tests present the cue alone at 300. Both read the motors at 620. "
            "Free turns read them at 10,000, present the visual effect at 42,000 and copy the "
            "action at 42,440. A unique maximum must exceed zero on free turns and 0.25 during "
            "the lesson and tests. Even residual activity can trigger a free key. The model clock follows "
            "the saved state. Desktop timing is independent.\n\n"
            "The map follows cell ID order. Purple indicates firing by readout, gold later and "
            "white in both periods. Active counts each added cell once per completed window. "
            "Device cards count presses and releases. CPU and RAM refer to the model process. "
            "GPU and VRAM cover the device.\n\n"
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
    label(d,42,207,"Can actions",99,bold=True,limit=730)
    label(d,43,330,"undo a",99,GOLD,bold=True)
    label(d,42,453,"lesson?",99,GOLD,bold=True)
    label(d,49,609,"Visible or cleared?",38,MUTED)
    preview = []
    for j,key in enumerate(("stimulus","demonstration")):
        digest = row[key]
        with Image.open(run/"frames"/(digest+".png")) as display:
            data = f"{display.width},{display.height}:".encode()+display.tobytes()
            require(display.mode=="RGB" and sha256(data).hexdigest()==digest,"changed example image")
            tile = display.crop((455,27,685,97)).resize((460,140),Image.Resampling.NEAREST)
        top = 174+257*j
        label(d,786,top-39,"False example" if j else "Cue",29,MUTED,bold=True)
        image.paste(tile,(786,top))
        preview.append(dict(sample=row["i"],field=key,image=digest))
    image.save(folder/"Thumbnail.jpg",quality=94,subsampling=0)
    return dict(display=preview)


def export(run, speed=1.5):
    meta = json.loads((run/"meta.json").read_text())
    lab = run.parent.parent
    require(meta.get("completed") and meta.get("revision") and meta["lags"]=={"wrong":600}
            and meta["hidden"]==previous.SIZE and meta["wiring"]==101
            and meta["binary"]==film.digest(lab/"09/echo-stop"), "expected a complete E10 recording")
    for key in ("K","W","V16","V64","C16","C64"):
        require(film.digest(run/(key+".nvm"))==meta["checkpoints"][key],f"changed checkpoint {key}")
    initial,texts = revision_audit.ancestry(lab,run.name,meta)
    actions = film.lines(run/"actions.jsonl","t")
    rows = film.lines(run/"journal.jsonl","decided")
    device = revision_audit.device(actions,rows,meta["clock"])
    proof = camera_evidence(run,meta,rows,actions)
    lesson.render(run,meta,speed,lambda rows,m: validate(rows,m,initial,texts),Layout,editions,thumbnail,
                  lesson=True,field=True,spacing=True,revision=True,lags=meta["lags"],
                  settled=meta["settled"],taps=device["taps"],camera_key_effects=proof,
                  hidden=previous.SIZE,wiring=meta["wiring"],parent_journal=meta["parent_journal"],
                  reference_journal=meta["reference_journal"],checkpoints=meta["checkpoints"],
                  controls="Own replies are ordered a then d. Spaces are unscored, one space then two.",
                  observation="Physical is the guest image at captured. Observed is the input to the "
                              "network. Free C turns observe the cleared guest at observed_at.",
                  model_offsets_us=dict(lesson=[0,600,620,720,8000],blind=[300,620,720,8000],
                                        free=[10000,42000,42440]),
                  activity="Distinct IDs from 1156 through 33923. The active fraction uses the union "
                           "of by_readout and after_readout. Readout time is relative to window start.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    args = parser.parse_args()
    export(args.run.resolve())
