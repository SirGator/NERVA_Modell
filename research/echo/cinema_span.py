"""Private E14 films. Show model and guest timing separately at both demonstration lags."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import textwrap

from PIL import Image, ImageDraw

from . import cinema as film
from . import cinema_lesson as lesson
from . import cinema_revision as own
from . import field_audit, grid, lesson_audit, span
from .audit import require
from .cinema import BG, BLUE, GOLD, GRID, LILAC, MINT, MUTED, PANEL, WHITE, label
from .cinema_text import timestamp

SIDE = 256
START = field_audit.EXTRA
SIZE = SIDE*SIDE
LAGS = {"D":300,"L":600,"H":None,"N":None,"F":None}
ARMS = {
    "B": "Baseline",
    "D": "Examples   •   300 µs gap",
    "L": "Examples   •   600 µs gap",
    "H": "Examples after a first miss",
    "N": "Practice without examples",
    "F": "Free actions",
}
PRACTICE = grid.TRAIN
TRAINED = ("x "," x","xx")
SPACES = (" ","  ")
FRESH = set(span.FRESH)
GROUPS = {
    "Singles": {s for s in FRESH if len(s.strip())==1},
    "Doubles": {s for s in FRESH if len(s.strip())>1 and len(set(s.replace(" ","")))==1},
    "Mixed pairs": {s for s in FRESH if len(set(s.replace(" ","")))==2},
    "Practice": set(PRACTICE),
    "Earlier BKUV": set(grid.FRESH),
    "Old x cues": set(TRAINED),
    "Own keys": {"a","d"},
    "x alone": {"x"},
}
SCORE_ORDER = ("Singles","Doubles","Mixed pairs","All new",
               "Practice","Earlier BKUV","Old x cues","Own keys")


def scores(rows):
    counts = {}
    for name,cues in GROUPS.items():
        answers = [r["expected"]==r["sent"] for r in rows if r["cue"] in cues]
        counts[name] = sum(answers),len(answers)
    counts["All new"] = tuple(map(sum,zip(*(counts[k] for k in SCORE_ORDER[:3]))))
    return counts


def roles(arm,rows):
    """Match the second presentation to the first response to the same cue."""
    require(arm in ("D","L","H","N") and len(rows)==24,"wrong practice block")
    result = []
    for j,r in enumerate(rows):
        turn,position = divmod(j,12)
        cue = PRACTICE[position]
        target = "a" if len(cue.strip())==1 else "d"
        show = arm in ("D","L") or arm=="H" and turn and rows[position]["sent"]!=target
        expected = target if show else None
        require((r["arm"],r["j"],r["cue"],r["expected"],r["example"])==
                (arm,j,cue,target,expected),f"unexpected assistance at {arm} {j}")
        role = "example" if expected else "unaided"
        result.append(dict(round=turn,position=position,role=role,
                           first_index=rows[position]["i"] if turn else None))
    return result


def check_scores(rows):
    require([len(g) for g in GROUPS.values()]==[12,12,12,12,24,3,2,1],"wrong cue groups")
    displays = set.union(*GROUPS.values(),set(SPACES))
    require(len(displays)==80 and len(FRESH)==36 and set("".join(FRESH))==set("eimw "),
            "incorrect or overlapping cue groups")
    for arm in ARMS:
        blind = [r for r in rows if r["arm"]==arm and r["phase"]=="blind"]
        require(len(blind)==80 and {r["cue"] for r in blind}==displays,"incomplete test")
        if arm in ("D","L","H","N"):
            roles(arm,[r for r in rows if r["arm"]==arm and r["phase"]=="lesson"])


def offsets(row):
    if row["phase"]=="free":
        return dict(cue_us=None,example_us=None,readout_us=10_000,copy_us=42_440,effect_us=42_000)
    return dict(cue_us=0 if row["arm"]=="L" and row["phase"]=="lesson" else 300,
                example_us=600 if row["example"] else None,readout_us=620,copy_us=720,effect_us=8_000)


def metrics(row,image=None):
    """One pixel per added cell. Use the actual decision time as the inclusive boundary."""
    net = row["net"]
    timing = offsets(row)
    early,late = set(),set()
    for stamp,cell in net["spikes"]:
        if cell>=START:
            require(cell<START+SIZE and net["start"]<=stamp<=net["end"],"invalid field event")
            (early if stamp<=net["start"]+timing["readout_us"] else late).add(cell-START)
    if image is not None:
        raster = Image.new("RGB",(SIDE,SIDE),BG)
        d = ImageDraw.Draw(raster)
        for group,color in ((early-late,LILAC),(late-early,GOLD),(early&late,WHITE)):
            if group:
                d.point([(k%SIDE,k//SIDE) for k in group],fill=color)
        image.paste(raster,(1624,474))
    return dict(i=row["i"],**timing,by_readout=len(early),after_readout=len(late),
                both=len(early&late),active=len(early|late),population=SIZE,
                fraction=len(early|late)/SIZE)


def check_impulses(r,outgoing):
    net = r["net"]
    direct = [(t,s) for t,s in net["spikes"] if s<START]
    filtered = dict(r,net=dict(net,spikes=direct))
    gap = 600-offsets(r)["cue_us"] if r["phase"]!="free" else 300
    lesson_audit.check_spikes(filtered,net["views"],net["consequence"],gap=gap)
    sensory = [(t,s) for t,s in direct if s<field_audit.COPY]
    hidden = sorted((t,s) for t,s in net["spikes"] if s>=START)
    require(hidden==field_audit.field_spikes(outgoing,sensory),f"incorrect field activity at {r['i']}")


def validate(rows,meta,texts):
    from . import span_audit
    table = span_audit.schedule(meta,rows)
    check_scores(rows)
    outgoing = field_audit.projection(SIZE,meta["wiring"])
    snapshots = {None:(field_audit.Plasticity(),[])}
    for block in meta["units"]:
        state,following = deepcopy(snapshots[block["parent"]])
        start = block["start"]
        for r in rows[start:start+block["count"]]:
            net = r["net"]
            cue = r["cue"] or ""
            require((r["before"],r["after"],r["stimulus"],r["demonstration"],r["answer"])==
                    (texts[""],texts[""],texts[cue],texts[cue+(r["example"] or "")],texts[r["sent"] or ""]),
                    f"changed physical image at {r['i']}")
            require(bool(net["consequence"])==(r["answer"]!=meta["blank"])
                    and "observed" not in r and "observed_at" not in r,"unexpected visual effect")
            if r["phase"]=="lesson" and r["arm"] in ("D","L"):
                require(r["shown_demo"]-r["shown"]>=LAGS[r["arm"]]*1000,"short host interval")
            require(net["neurons"]==START+SIZE and net["synapses"]==2+3*SIZE+sum(net["edges"]),
                    "wrong population or wiring")
            check_impulses(r,outgoing)
            following = field_audit.motor(r,state.edges,following)
            if r["phase"]!="blind":
                state.advance(net)
        if block["child"]:
            snapshots[block["child"]] = (state,following)
    return table


class Layout(lesson.Layout):
    study = "E14"
    title = "Timing   /   66,692 cells"
    question = "When should an example appear?"
    intro = (
        ("A new network", "65,536 extra cells receive visual inputs."),
        ("Two keys", "The model can type a, d or stay silent."),
        ("A shared starting point", "32 free turns precede the first test."),
        ("Separate tests", "Every frozen test uses the same 80 displays."))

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
        detail = own.completed_label(row,self.meta) if row["phase"]=="free" else "65,536 added cells"
        label(d,1752,453,detail,18,WHITE,anchor="mm",limit=263)
        label(d,1352,489,"Sensors",18,MUTED)
        label(d,1485,489,"ON",16,MINT,bold=True)
        label(d,1544,489,"OFF",16,GOLD,bold=True)
        for j,(key,cells) in enumerate(zip(("Cue","Demo","Effect"),(*n["views"][1:],n["consequence"]),strict=True)):
            x = 1354+87*j
            tile = Image.new("RGB",(96,96),BG)
            lesson.dots(ImageDraw.Draw(tile),0,0,cells)
            image.paste(tile.resize((72,72),Image.Resampling.NEAREST),(x,510))
            label(d,x+36,600,key,16,WHITE,anchor="mm")
        m = metrics(row,image)
        for j,(key,value,color) in enumerate((
                ("By readout",m["by_readout"],LILAC),
                ("Later",m["after_readout"],GOLD),
                ("Both",m["both"],WHITE),
                ("Active",f"{m['fraction']:.2%}",WHITE))):
            y = 632+29*j
            label(d,1352,y,key,17,color,bold=True)
            label(d,1599,y,value,18,color,anchor="rm",bold=True)
        label(d,1352,755,"Motor potential",20,bold=True)
        label(d,1604,755,f"+{m['readout_us']:,} µs",17,MUTED,anchor="mm")
        label(d,1880,755,lesson.drive_note(row),18,LILAC if row["phase"]=="free" else BLUE,anchor="rm",limit=187)
        maximum = max(1,*n["drive"])
        for j,(letter,value) in enumerate(zip(self.table,n["drive"],strict=True)):
            y = 789+31*j
            color = MINT if n["choice"]==j else MUTED
            label(d,1358,y,letter,22,color,bold=True)
            d.rectangle((1395,y-7,1750,y+7),BG)
            if value>0:
                d.rectangle((1395,y-7,1395+round(355*value/maximum),y+7),color)
            label(d,1880,y,lesson.potential(value),20,color,anchor="rm",limit=115)
        for j,(name,value) in enumerate((("Sensor spikes",sum(c<1152 for _,c in n["spikes"])),
               ("Synapses",f"{n['synapses']:,}"),("New links",n["formed"]),
               ("Weight movement",f"{n['movement']:.4f}"))):
            x,y = 1352+275*(j%2),857+34*(j//2)
            label(d,x,y,name,17,MUTED,limit=155)
            label(d,x+249,y,value,19,limit=92,anchor="rm")
        return image


    def current(self,d,mark):
        if mark.seen<0:
            return super().current(d,mark)
        i = mark.seen
        row = self.rows[i]
        cue,arm,j = row["cue"],row["arm"],row["j"]
        free,training = row["phase"]=="free",row["phase"]=="lesson"
        if free:
            tint = MINT
            heading = "Initial free actions" if arm=="base" else "F   /   Free actions after restoring base"
            stage = f"Free turn {j+1} / {32 if arm=='base' else 24}"
            cards = own.free_cards(row,mark,self.meta)
        else:
            answer = (row["sent"] or "Silent") if mark.decided>=i else "…"
            tint = LILAC if training else BLUE
            state = "Learning" if training else "Frozen test"
            heading = f"{arm}   /   {ARMS[arm]}   •   {state}"
            turn,pos = divmod(j,12)
            stage = f"Pass {turn+1} / 2   •   Cue {pos+1} / 12" if training else f"Probe {j+1} / 80"
            middle = ("LAB EXAMPLE",row["example"] or "—",LILAC) if training else ("CURSOR COLUMN",len(cue),GOLD)
            cards = (("CUE",cue.replace(" ","·"),WHITE),middle,("CHOICE",answer,MINT))
        label(d,1312,105,heading,21,tint,bold=True,anchor="rm",limit=860)
        if i+1<len(self.rows) and self.rows[i+1]["t"]<=mark.captured:
            label(d,245,105,f"Preparing input {i+2}",17,GOLD,limit=195)
        label(d,1352,119,f"Input {i+1} / {len(self.rows)}",21,bold=True)
        label(d,1880,119,stage,20,tint,anchor="rm",bold=True,limit=303)
        for k,(head,value,ink) in enumerate(cards):
            x = 1352+180*k
            d.rounded_rectangle((x,149,x+168,247),10,fill=BG)
            label(d,x+84,173,head,15,MUTED,bold=True,anchor="mm")
            label(d,x+84,216,value,32,ink if value!="…" else MUTED,bold=True,anchor="mm",limit=149)
        block = self.rows[self.block[i]:min(i,mark.decided)+1]
        if free:
            label(d,1352,280,"The model sees the effect of its own key.",21,tint,bold=True,limit=525)
            label(d,1352,315,"Equal noise rates on both motors   •   No example",18,WHITE,limit=525)
            label(d,1352,358,"Recent choices in this block",17,MUTED)
            choices = "   ".join(r["sent"] or "–" for r in block[-12:])
            label(d,1352,393,choices or "—",21,MINT,bold=True,limit=524)
            return
        label(d,1352,270,"· means one space",17,BLUE,bold=True)
        if training:
            if turn:
                previous = self.rows[self.block[i]+pos]["sent"] or "Silent"
                label(d,1880,270,f"First choice here   •   {previous}",17,GOLD,anchor="rm",bold=True)
            times = offsets(row)
            example = "   •   Example +600" if row["example"] else ""
            note = f"Model   •   Cue +{times['cue_us']}{example}   •   Read +620 µs"
            label(d,1352,309,note,19,WHITE,bold=True,limit=523)
            timing = ("Guest capture gap   •   %.1f ms" % ((row["shown_demo"]-row["shown"])/1000)
                      if row["example"] else "Guest   •   Cue only")
            label(d,1352,345,timing,18,LILAC if row["example"] else MUTED)
            for k,kind in enumerate(("Unaided","With example")):
                hits = [r["sent"]==r["expected"] for r in block if bool(r["example"])==bool(k)]
                value = f"{sum(hits)} / {len(hits)}" if hits else "—"
                label(d,1352+265*k,390,f"{kind}   {value}",17,WHITE,bold=True,limit=261)
            return
        family = next((name for name,group in GROUPS.items() if cue in group),"Unscored control")
        totals = scores(block)
        if family=="x alone" and totals["x alone"][1]:
            family = f"x alone   •   {totals['x alone'][0]} / 1"
        label(d,1880,270,family,17,GOLD if cue in SPACES else BLUE,anchor="rm",bold=True)
        for k,key in enumerate(SCORE_ORDER):
            x,y = 1352+135*(k%4),302+64*(k//4)
            hits,total = totals[key]
            value = f"{hits} / {total}" if total else "—"
            active = family==key
            label(d,x,y,key,16,WHITE if active else MUTED,bold=active,limit=128)
            label(d,x,y+28,value,20,MINT,bold=True)


NOTES = {
    ("base","free"): (
        "A new network can type a, d or stay silent. Both motors receive equal noise rates.",
        "The model sees the result of its key. These 32 turns give every branch the same start."),
    ("B","blind"): (
        "B tests the starting state on 80 displays. No learning takes place during tests.",
        "One visible letter calls for a. Two letters call for d. The own keys a and d are copied.",
        "The new displays use e, i, m and w. All of them occupy three columns.",
        "One dot in the panel stands for one space on the desktop.",
        "The top row counts new singles, repeated letters, mixed pairs and their total.",
        "The next branch will show an example after every practice cue."),
    ("D","lesson"): (
        "D shows twelve exercises twice. Every cue uses g, l or both in three columns.",
        "On the model clock, each example appears 300 microseconds after the cue.",
        "The guest waits 300 milliseconds before typing the example. Captures include device time.",
        "The model chooses a key and sees its effect on a cleared line."),
    ("D","blind"): (
        "The examples have stopped. The same 80 displays return in the original order.",
        "D had 24 examples. Look at how the network responds to e, i, m and w.",
        "Each new letter appears on its own in the left, centre and right columns.",
        "Each pair appears against either edge and with one space between the two letters.",
        "A steady d scores all 24 pairs and misses every single letter.",
        "To balance the scores, we compare the same 12 singles with each type of pair."),
    ("L","lesson"): (
        "L starts from the same state as D. The practice cues and examples are identical.",
        "The model receives the cue at the start of the window, 300 microseconds earlier.",
        "The example still arrives at 600 microseconds. Motor readout follows at 620.",
        "On the guest clock, the lab waits 600 milliseconds before typing the example."),
    ("L","blind"): (
        "The L test uses the same timing as the D test. Only practice used the longer gap.",
        "Compare each answer with D. The report lists gains and losses on the same cues.",
        "Compare singles plus doubles and singles plus mixed pairs separately.",
        "Either constant key scores 12 out of 24 in both comparisons.",
        "Scoring above 12 in both comparisons requires responses to both types of pairs.",
        "The practice counter measures the twelve exercises themselves."),
    ("H","lesson"): (
        "H starts again. The first pass has no help. The teacher watches each answer.",
        "The next pass shows an example only after a miss on that same cue.",
        "The gold text recalls the first choice. Silence counts as a miss."),
    ("H","blind"): (
        "Now the network faces every exercise without help alongside the new displays.",
        "Compare unaided test answers with the first choices and the helped replies in H.",
        "The large map follows cell ID order. Purple points fired by motor readout.",
        "Gold points fired later. White points fired in both periods.",
        "The active fraction counts each of the 65,536 extra cells at most once per window.",
        "The three small maps show sensory changes for the cue, example and key effect."),
    ("N","lesson"): (
        "N starts from the same saved state. All 24 exercises appear without examples.",
        "The model still sees the effect of its own choice. Watch for changes on pass two."),
    ("N","blind"): (
        "Compare the N test with H. Both first passes were unaided.",
        "In all frozen tests the cue arrives at 300 microseconds and readout is at 620.",
        "The lower row includes 24 earlier displays with b, k, u and v.",
        "The x counter covers x with a space on either side and xx.",
        "An x by itself has a separate result. Spaces alone have no score.",
        "A correct answer to a key image means the network chose that same key."),
    ("F","free"): (
        "F starts from the saved state for 24 more free actions with visible results.",
        "The model receives no practice cues in F. Look for its keys on the desktop."),
    ("F","blind"): (
        "This final frozen test checks what changed with free actions alone.",
        "Compare the 36 new displays with B, the first test before branching.",
        "Every test used the same display order for this guest.",
        "The model clock follows each restored state. Recording time advances continuously.",
        "The lab records responses and scores. The network receives no scores.",
        "A better score on a fixed set of displays alone cannot establish general understanding."),
}


def captions(folder, name, frames, rows, hz):
    starts = {}
    for i,mark in enumerate(frames):
        if mark.seen>=0:
            row = rows[mark.seen]
            starts.setdefault((row["arm"],row["phase"]),i)
    require(list(starts)==list(NOTES), "missing practice or test")
    chapters, subtitles, overlay = [], [], []
    for ((arm,phase),a),stop in zip(starts.items(),[*list(starts.values())[1:],len(frames)],strict=True):
        t = a//hz if chapters else 0
        title = "Initial free actions" if arm=="base" else f"{arm}   /   {ARMS[arm]}"
        if phase=="blind" and arm!="B":
            title = f"{arm}   /   Frozen test"
        if not chapters or (t-previous>=10 and len(frames)//hz-t>=10):
            chapters.append(f"{t//60:02}:{t%60:02} {title}")
            previous = t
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


def positions(blind):
    """Hold each letter or pair fixed while varying its position across the three columns."""
    hits = {r["cue"]:r["sent"]==r["expected"] for r in blind if r["cue"] in FRESH}
    require(set(hits)==FRESH,"missing three-column probe")
    def count(items):
        triples = [[hits[s] for s in group] for group in items]
        return dict(by_position=list(map(sum,zip(*triples,strict=True))),
                    complete=sum(map(all,triples)))
    return dict(singles=count((c+"  "," "+c+" ","  "+c) for c in "eimw"),
                doubles=count((c+c+" ",c+" "+c," "+c+c) for c in "eimw"),
                mixed=count((a+b+" ",a+" "+b," "+a+b) for a,b in zip("eimw","imwe",strict=True)))


def paired_changes(rows):
    """For each branch and reference retain exact differences in both directions."""
    hits = {arm:{r["cue"] for r in rows if r["phase"]=="blind" and r["arm"]==arm
                 and r["cue"] in FRESH and r["sent"]==r["expected"]} for arm in ARMS}
    return {arm:{ref:dict(gained=sorted(hits[arm]-hits[ref]),lost=sorted(hits[ref]-hits[arm]))
                 for ref in ARMS if ref!=arm} for arm in ARMS}


def balanced(counts):
    singles,doubles,mixed = (counts[k][0] for k in SCORE_ORDER[:3])
    return dict(equal=singles+doubles,mixed=singles+mixed,total=2*singles+doubles+mixed,
                above_both=min(singles+doubles,singles+mixed)>12)


def editions(folder,frames,rows,meta,fps,speed):
    plan = {}
    results,report = {},[]
    pairs = paired_changes(rows)
    for arm in ARMS:
        blind = [r for r in rows if r["arm"]==arm and r["phase"]=="blind"]
        by_cue = {r["cue"]:r["sent"] for r in blind}
        counts = scores(blind)
        controls = [by_cue[c] for c in SPACES]
        own_keys = [by_cue[c] for c in "ad"]
        trained = [by_cue[c] for c in TRAINED]
        weighted = balanced(counts)
        results[arm] = dict(immediate=counts,spaces=controls,own=own_keys,trained=trained,
                            positions=positions(blind),balanced=weighted,
                            x=by_cue["x"],practised=[by_cue[c] for c in PRACTICE],
                            fresh_against=pairs[arm])
        score = "   •   ".join(f"{h}/{n}" for h,n in (counts[g] for g in SCORE_ORDER))
        replies = ", ".join(v or "silent" for v in [*own_keys,by_cue["x"],*controls])
        summary = (f"{arm}   •   {score}\nReplies   •   {replies}\nBalanced   •   "
                   f"{weighted['equal']}/24   •   {weighted['mixed']}/24   •   {weighted['total']}/48")
        if arm in ("D","L","H","N"):
            training = [r for r in rows if r["arm"]==arm and r["phase"]=="lesson"]
            for row,step in zip(training,roles(arm,training),strict=True):
                plan[row["i"]] = step
            results[arm]["practice"] = [
                dict(cue=cue,answers=[r["sent"] for r in training[j::12]],
                     examples=[r["example"] for r in training[j::12]],blind=by_cue[cue])
                for j,cue in enumerate(PRACTICE)]
            for aided,label_text in ((False,"Unaided"),(True,"With example")):
                hits = [r["sent"]==r["expected"] for r in training if bool(r["example"])==aided]
                if hits:
                    summary += f"\n{label_text} in practice   •   {sum(hits)}/{len(hits)}"
        report.append(summary)
    film.write(folder/"Blind.json",results)
    activity = [dict(metrics(r),arm=r["arm"],phase=r["phase"],j=r["j"],sent=r["sent"],
                     physical=r["answer"],observed=r["answer"],cue=r["cue"],example=r["example"],
                     host_gap_us=r["shown_demo"]-r["shown"] if r["example"] else None,
                     **plan.get(r["i"],dict(role=r["phase"]))) for r in rows]
    film.write(folder/"Activity.json",activity)
    long,short = (results[k]["balanced"]["total"] for k in "LD")
    gained,lost = len(pairs["L"]["D"]["gained"]),len(pairs["L"]["D"]["lost"])
    answer = []
    for name,factor in (("Full",1),("Guide",speed)):
        chapter_text = captions(folder,name,frames,rows,int(fps*factor))
        title = (f"When Should an Example Appear? | NERVA E14 • {meta['layout'].title()} "
                 f"• {meta['seed']} • {name}")
        description = (
            "Does the time between a cue and an example affect how the network responds to new "
            "letters? A fresh network has 66,692 cells including 65,536 extra visual cells wired "
            "with seed 101. Its first 32 free actions give every branch the same starting point. "
            "B tests that initial state. Each branch then gets 24 learning windows.\n\n"
            "D and L show each of twelve three-column exercises twice with an example. A dot "
            "in the panel represents one space. One visible letter calls for a and two for d. "
            "The model receives each cue 300 microseconds before the example in D and 600 before "
            "it in L. The guest waits an extra 300 or 600 milliseconds before typing the example. "
            "The displayed capture gap also includes device time.\n\n"
            "H gives no help on the first pass. The second pass gets an example only after a "
            "wrong or silent answer to that same exercise. N gives no help on either pass. F "
            "allows free actions with equal noise rates on the two motors. The network sees "
            "its own key effect in all branches.\n\n"
            "Each frozen test uses the same 80 displays. The new letters e, i, m and w each "
            "appear alone, doubled and in a mixed pair. Each has three positions. One comparison "
            "adds the 12 singles to the 12 doubles. The other adds the same singles to the 12 "
            "mixed pairs. A constant key scores 12/24 in each comparison and 24/48 combined. "
            "Both comparisons must exceed 12 to pass this test.\n\n"
            f"L scored {long}/48 and D scored {short}/48. Across the 36 distinct new displays, "
            f"L gained {gained} correct replies against D and lost {lost}. These results concern "
            "this guest and wiring. Other sizes and later tests run separately offline.\n\n"
            "Hits and attempts in order for new singles, doubles, mixed pairs, all new displays, "
            "practice cues, earlier BKUV displays, old x cues and own keys. Old x cues are x next "
            "to a space on either side and xx. The own keys a and d should reproduce themselves. "
            "Individual replies follow for a, d, x alone, one space and two spaces. Spaces alone "
            "are unscored. Silence counts as a miss. Balanced scores cover singles with doubles, "
            "singles with mixed pairs and their sum.\n\n"
            + "\n\n".join(report) +
            "\n\nModel times are microseconds from window start. In lessons and tests the cue arrives "
            "at 300 except in L practice where it arrives at 0. Any example arrives at 600. Motor "
            "readout at 620 needs a unique maximum above 0.25. Free turns read the motors at "
            "10,000 with a threshold of zero. The model clock follows each restored state. "
            "Recording time advances continuously.\n\n"
            "The large map follows cell ID order. Purple indicates firing by readout, gold later "
            "and white in both periods. Active counts each added cell once per completed window. "
            "Device cards count presses and releases. CPU and RAM refer to the model process. GPU "
            "and VRAM cover the device.\n\n"
            f"Silent {factor:g}× playback with all {len(frames):,} camera frames in order. "
            "English captions supplied.\n\nChapters\n"+chapter_text)
        (folder/f"{name}.txt").write_text(title+"\n\n"+description)
        answer.append(dict(edition=name,title=title,description=description,language="en",
                           release="Pending owner approval",thumbnail="Thumbnail.jpg"))
    return answer


def thumbnail(run,folder,rows):
    # The same exercise before and after the teacher appended the correct example.
    image = Image.new("RGB",(1280,720),BG)
    d = ImageDraw.Draw(image)
    label(d,48,70,"NERVA    /    DEBIAN LAB",31,MINT,bold=True)
    label(d,42,207,"When to",99,bold=True)
    label(d,43,330,"show an",99,GOLD,bold=True)
    label(d,42,453,"example?",99,GOLD,bold=True)
    label(d,49,609,"300 or 600 microseconds?",38,MUTED)
    preview = []
    for j,(arm,field) in enumerate((("D","stimulus"),("D","demonstration"))):
        row = next(r for r in rows if r["arm"]==arm and r["phase"]=="lesson" and r["j"]==1)
        digest = row[field]
        with Image.open(run/"frames"/(digest+".png")) as display:
            data = f"{display.width},{display.height}:".encode()+display.tobytes()
            require(display.mode=="RGB" and sha256(data).hexdigest()==digest,"changed sample")
            tile = display.crop((476,27,706,97)).resize((460,140),Image.Resampling.NEAREST)
        top = 174+257*j
        label(d,786,top-39,"Appended example" if j else "Exercise",29,MUTED,bold=True)
        image.paste(tile,(786,top))
        preview.append(dict(sample=row["i"],field=field,image=digest))
    image.save(folder/"Thumbnail.jpg",quality=94,subsampling=0)
    return dict(display=preview)


def export(run,speed=1.5):
    from . import span_audit
    meta = json.loads((run/"meta.json").read_text())
    lab = run.parent.parent
    require(meta.get("completed") and meta.get("span") and meta.get("settled")
            and meta["hidden"]==SIZE and meta["wiring"]==101 and meta["lags"]==LAGS
            and meta["binary"]==film.digest(lab/"14/echo-span"),"expected a complete E14 recording")
    for key in ("base",*span.ARMS):
        require(film.digest(run/(key+".nvm"))==meta["checkpoints"][key],f"changed checkpoint {key}")
    known = span_audit.ancestry(lab,run.name,meta)
    actions = film.lines(run/"actions.jsonl","t")
    rows = film.lines(run/"journal.jsonl","decided")
    device = span_audit.device(actions,rows,meta["clock"])
    proof = own.camera_evidence(run,meta,rows,actions)
    texts = span_audit.stable(run,meta,rows,known)
    incomplete = run/"incomplete.jsonl"
    lesson.render(run,meta,speed,lambda rows,m: validate(rows,m,texts),Layout,editions,thumbnail,
                  lesson=True,field=True,spacing=True,span=True,lags=LAGS,settled=meta["settled"],
                  taps=device["taps"],camera_key_effects=proof,stable_sha256=meta["hashes"]["stable.jsonl"],
                  reference_journal=meta["reference_journal"],
                  incomplete_sha256=film.digest(incomplete) if incomplete.exists() else None,
                  hidden=meta["hidden"],wiring=meta["wiring"],
                  checkpoints=meta["checkpoints"],practice_cues=PRACTICE,
                  controls="Own replies are ordered a then d. Spaces are unscored, one space then two.",
                  observation="Physical and observed both refer to the guest image at captured.",
                  teaching="Round, position and first_index start at zero. The index refers to the first "
                           "presentation of the same exercise. Guest capture gaps include device time.",
                  model_offsets_us=dict(lesson=[300,600,620,720,8000],lesson_L=[0,600,620,720,8000],
                                        blind=[300,620,720,8000],free=[10000,42000,42440]),
                  activity="Distinct IDs from 1156 through 66691. The active fraction uses the union "
                           "of by_readout and after_readout. Readout time is relative to window start.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    args = parser.parse_args()
    export(args.run.resolve())
