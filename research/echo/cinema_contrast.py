"""Private E11 recordings. Contrast conditional examples, fixed examples and exposure alone."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import textwrap

from PIL import Image, ImageDraw

from . import cinema as film
from . import cinema_lesson as lesson
from . import cinema_revision as previous
from . import field_audit, marker_audit
from .audit import require
from .cinema import BG, BLUE, GOLD, LILAC, MINT, MUTED, PANEL, WHITE, label
from .cinema_text import timestamp

ARMS = {
    "B": "Baseline",
    "A": "Examples after a missed first try",
    "D": "Five examples in every group",
    "U": "Same cues without examples",
    "F": "Free actions",
}
PRACTICE = ("g ","gl"," l","lg","l ","gg"," g","ll")
FRESH = "cfns"
GROUPS = {
    **previous.GROUPS,
    "Practice cues": set(PRACTICE),
    "CFNS singles": {s for c in FRESH for s in (c," "+c,c+" ")},
    "CFNS doubles": {c*2 for c in FRESH},
    "CFNS mixed": {a+b for a in FRESH for b in FRESH if a!=b},
}
SPACES = (" ","  ")
SCORE_ORDER = ("CFNS singles","CFNS doubles","CFNS mixed","CFNS total",
               "Practice cues","HJRT total","x trials","Own keys")


def scores(rows):
    counts = previous.scores(rows)
    for name in ("Practice cues","CFNS singles","CFNS doubles","CFNS mixed"):
        answers = [r["expected"]==r["sent"] for r in rows if r["cue"] in GROUPS[name]]
        counts[name] = sum(answers),len(answers)
    counts["CFNS total"] = tuple(map(sum,zip(*(counts[k] for k in SCORE_ORDER[:3]))))
    return counts


def roles(arm,rows):
    """Only the first response determines the five middle presentations in A."""
    require(arm in ("A","D","U") and len(rows)==7*len(PRACTICE),"wrong practice block")
    result = []
    for group,cue in enumerate(PRACTICE):
        first = rows[7*group]
        expected = "a" if len(cue.strip())==1 else "d"
        teach = arm=="D" or (arm=="A" and first["sent"]!=expected)
        for step in range(7):
            j = group*7+step
            row = rows[j]
            example = expected if 0<step<6 and teach else None
            role = ("first" if step==0 else "last" if step==6 else
                    "example" if example else "repeat")
            require((row["arm"],row["j"],row["cue"],row["expected"],row["example"])==
                    (arm,j,cue,expected,example),f"unexpected presentation at {arm} {j}")
            result.append(dict(group=group,step=step,role=role))
    return result


def practice_summary(rows):
    result = []
    for group,cue in enumerate(PRACTICE):
        block = rows[7*group:7*group+7]
        first,last = block[0],block[-1]
        result.append(dict(cue=cue,first=first["sent"],last=last["sent"],
                           first_hit=first["sent"]==first["expected"],last_hit=last["sent"]==last["expected"],
                           examples=sum(bool(r["example"]) for r in block)))
    return result


def check_scores(rows):
    require([len(g) for g in GROUPS.values()]==[2,4,12,4,12,8,12,4,12],"wrong cue groups")
    displays = set.union(*GROUPS.values(),set(SPACES))
    require(len(displays)==72,"overlapping cue groups")
    for arm in ARMS:
        blind = [r for r in rows if r["arm"]==arm and r["phase"]=="blind"]
        require(len(blind)==72 and {r["cue"] for r in blind}==displays,"incomplete test")
        if arm in ("A","D","U"):
            roles(arm,[r for r in rows if r["arm"]==arm and r["phase"]=="lesson"])


def validate(rows,meta,initial,carry,texts):
    from . import contrast_audit
    table = contrast_audit.schedule(meta,rows)
    check_scores(rows)
    width = meta["hidden"]
    outgoing = field_audit.projection(width,meta["wiring"])
    snapshots = {"V64":(initial,carry)}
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
            require(net["neurons"]==1156+width and net["synapses"]==2+3*width+sum(net["edges"]),
                    "wrong population or wiring")
            marker_audit.check_impulses(r,net["views"],net["consequence"],outgoing)
            following = field_audit.motor(r,state.edges,following)
            if r["phase"]!="blind":
                state.advance(net)
        if block["child"]:
            snapshots[block["child"]] = (state,following)
    return table


def verify_stable(run,rows,references):
    """Check all three samples on first presentation, including newly appended examples."""
    path = run/"stable.jsonl"
    samples = list(map(json.loads,path.read_text().splitlines()))
    texts = dict(references)
    require(len(texts)==37 and len(samples)==44,"missing original or new images")
    first = {}
    for r in rows:
        cue = r["cue"] or ""
        if cue not in texts:
            first.setdefault(cue,(r["t"],r["shown"],r["stimulus"]))
        if r["example"]:
            text = cue+r["example"]
            if text not in texts:
                first.setdefault(text,(r["shown"],r["shown_demo"],r["demonstration"]))
    require(len(first)==44,"missing first exposures")
    for record,(cue,(lo,hi,key)) in zip(samples,first.items(),strict=True):
        times,keys = zip(*record["samples"],strict=True)
        require(record["cue"]==cue and len(times)==3 and lo<=times[0]<times[1]<times[2]==hi
                and set(keys)=={key} and key not in texts.values(),"unstable or mistimed display")
        texts[cue] = key
    for key in texts.values():
        with Image.open(run/"frames"/(key+".png")) as display:
            data = f"{display.width},{display.height}:".encode()+display.tobytes()
            require(display.mode=="RGB" and sha256(data).hexdigest()==key,"changed guest image")
    return texts,film.digest(path)


class Layout(previous.Layout):
    study = "E11"
    title = "When to help   /   33,924 cells"
    question = "Which examples help learning?"
    intro = (
        ("One letter or two?", "One visible letter calls for a, two for d."),
        ("Eight groups", "Each cue appears seven times in a row."),
        ("Free actions", "F explores without cues or examples."),
        ("Frozen tests", "Each test includes 28 new displays of c, f, n and s."))

    def __init__(self,base,meta,rows,actions,table):
        # The shared panel uses E10 stage names. Replace its stage label below.
        panel_rows = [dict(r,stage="practice") if r["phase"]=="lesson" else r for r in rows]
        super().__init__(base,meta,panel_rows,actions,table)

    def panel(self,i):
        image = super().panel(i)
        if i>=0 and self.rows[i]["phase"]=="lesson":
            d = ImageDraw.Draw(image)
            d.rectangle((1610,434,1884,470),fill=PANEL)
            r = self.rows[i]
            name = "With example" if r["example"] else "Without example"
            label(d,1880,453,f"{r['arm']}   /   {name}",18,LILAC,anchor="rm",limit=265)
        return image

    def current(self,d,mark):
        if mark.seen<0:
            return super().current(d,mark)
        i = mark.seen
        row = self.rows[i]
        cue,arm,j = row["cue"],row["arm"],row["j"]
        free,training = row["phase"]=="free",row["phase"]=="lesson"
        visible = mark.decided>=i
        answer = (row["sent"] or "Silent") if visible else "…"
        tint = MINT if free else LILAC if training else BLUE
        state = "Learning" if free or training else "Frozen test"
        heading = f"{arm}   /   {ARMS[arm]}   •   {state}"
        label(d,1312,105,heading,21,tint,bold=True,anchor="rm",limit=860)
        if i+1<len(self.rows) and self.rows[i+1]["t"]<=mark.captured:
            label(d,245,105,f"Preparing input {i+2}",17,GOLD,limit=195)
        label(d,1352,119,f"Input {i+1} / {len(self.rows)}",21,bold=True)
        if free:
            stage = f"Free turn {j+1} / 56"
            cards = previous.free_cards(row,mark,self.meta)
        else:
            group,step = divmod(j,7)
            stage = f"Group {group+1} / 8   •   Turn {step+1} / 7" if training else f"Probe {j+1} / 72"
            middle = ("LAB EXAMPLE",row["example"] or "—",LILAC) if training else ("CURSOR COLUMN",len(cue),GOLD)
            cards = (("CUE",cue.replace(" ","·"),WHITE),middle,("CHOICE",answer,MINT))
        label(d,1880,119,stage,20,tint,anchor="rm",bold=True,limit=303)
        for k,(head,value,ink) in enumerate(cards):
            x = 1352+180*k
            d.rounded_rectangle((x,149,x+168,247),10,fill=BG)
            label(d,x+84,173,head,15,MUTED,bold=True,anchor="mm")
            label(d,x+84,216,value,32,ink if value!="…" else MUTED,bold=True,anchor="mm",limit=149)
        block = self.rows[self.block[i]:min(i,mark.decided)+1]
        if free:
            label(d,1352,280,"The model sees the results of its own actions.",21,MINT,bold=True,limit=525)
            label(d,1352,315,"Equal noise rates on both motors   •   No example",18,WHITE,limit=525)
            label(d,1352,358,"Recent choices in this block",17,MUTED)
            choices = "   ".join(r["sent"] or "–" for r in block[-12:])
            label(d,1352,393,choices or "—",21,MINT,bold=True,limit=524)
            return
        label(d,1352,270,"· means one space",17,BLUE,bold=True)
        if training:
            tag = ("First try" if not step else "Last try" if step==6 else
                   f"Example {step} / 5" if row["example"] else f"Repeat {step} / 5")
            label(d,1880,270,tag,17,LILAC,anchor="rm",bold=True)
            within = block[7*group:]
            for k in range(7):
                x = 1380+78*k
                label(d,x,307,"First" if k==0 else "Last" if k==6 else k,16,
                      WHITE if k==step else MUTED,anchor="mm",bold=True)
                if k<len(within):
                    turn = within[k]
                    color = LILAC if turn["example"] else MINT
                    label(d,x,336,turn["sent"] or "–",23,color,anchor="mm",bold=True)
                elif k==step:
                    label(d,x,336,"…",22,MUTED,anchor="mm")
            for k,(name,pos) in enumerate((("First hits",0),("Last hits",6))):
                hits = [r["sent"]==r["expected"] for r in block if r["j"]%7==pos]
                value = f"{sum(hits)} / {len(hits)}" if hits else "—"
                label(d,1352+183*k,388,f"{name}   {value}",17,WHITE,bold=True,limit=174)
            examples = sum(bool(r["example"]) for r in self.rows[self.block[i]:i+1])
            label(d,1880,388,f"Examples   {examples}",17,LILAC,bold=True,anchor="rm",limit=154)
            return
        family = next((name for name,group in GROUPS.items() if cue in group),"Unscored control")
        label(d,1880,270,family,17,GOLD if cue in SPACES else BLUE,anchor="rm",bold=True)
        totals = scores(block)
        for k,key in enumerate(SCORE_ORDER):
            x,y = 1352+135*(k%4),302+64*(k//4)
            hits,total = totals[key]
            value = f"{hits} / {total}" if total else "—"
            active = family==key or key=="HJRT total" and family.startswith("HJRT")
            label(d,x,y,key,16,WHITE if active else MUTED,bold=active,limit=128)
            label(d,x,y+28,value,20,MINT,bold=True)


NOTES = {
    ("B","blind"): (
        "B tests the network after 200 learning windows. It starts from E10 state V64.",
        "Look for g and l. They will be used in eight practice groups.",
        "A single visible g or l calls for a. Two letters call for d.",
        "Every practice cue occupies two columns. A dot in the panel means one space.",
        "The 28 displays of c, f, n and s occur only in tests.",
        "Each test uses a separate frozen copy. The lab sets it aside afterwards."),
    ("A","lesson"): (
        "A starts again from V64. Each group presents a single cue seven times.",
        "The first choice is unaided. A miss or silence triggers five examples.",
        "After a correct first choice the same cue appears five more times on its own.",
        "The last choice is always unaided. The seven positions show choices as they happen.",
        "Purple marks a choice made with an example. Green marks one made unaided.",
        "The cue arrives at 300 microseconds. If present, an example arrives at 600."),
    ("A","blind"): (
        "After 56 learning windows A takes a frozen test on all 72 displays.",
        "The eight practice cues now appear separately among the other displays.",
        "The CFNS total includes 12 singles, four doubles and 12 mixed pairs.",
        "A constant d would score 16 out of 28 in this set.",
        "Look at the mixed pairs separately. Each shows two different letters.",
        "The earlier HJRT displays provide another comparison with the baseline."),
    ("D","lesson"): (
        "D restores V64 and uses the same eight groups in the same order.",
        "Each group still starts and ends with an unaided choice.",
        "This time the teacher adds an example on all five middle turns.",
        "A correct first answer therefore still leads to five examples.",
        "The lab appends the example to the cue, then clears the line for the model.",
        "Compare first and last choices separately from the later frozen test."),
    ("D","blind"): (
        "D has received 40 examples in 56 turns. The test removes all examples.",
        "Look at the eight practice cues, then at the 28 CFNS displays.",
        "A single letter beside a space and a pair of letters place the cursor equally far.",
        "The own keys are scored separately. The network should copy a and d.",
        "One or two spaces alone have no target. The test records the reply either way.",
        "Silence on a scored trial counts as a miss."),
    ("U","lesson"): (
        "U restores the original network for the same 56 practice turns.",
        "Every cue is shown seven times. The teacher never appends an example.",
        "The network can still learn from the cue and from its own actions.",
        "First and last answers are measured in the same positions as before.",
        "Purple cells fired by the motor readout. Gold cells fired later."),
    ("U","blind"): (
        "Compare this test with A and D. All three saw each practice cue equally often.",
        "The groups are now gone. Each display appears once on a frozen copy.",
        "The motor bars show the most recently completed window.",
        "White points indicate cells that fired by readout and again later.",
        "The activity count includes each added cell only once in a window.",
        "The recording clock keeps advancing. The model clock follows each restored state."),
    ("F","free"): (
        "F starts from V64 for 56 free turns with no cue or example.",
        "Both motors receive noise at the same rate. Small residual signals can decide a key.",
        "The network sees the effect of its own action. The camera records the guest screen."),
    ("F","blind"): (
        "F now takes the same frozen test. Compare it with the original baseline.",
        "The earlier x trials include one and two letters and both positions beside a space.",
        "The counters update only after each decision. They are for viewers.",
        "Each branch used the same saved network and the same number of learning turns.",
        "The teacher supplied different amounts of help. Only F had no practice cues.",
        "Success on these displays alone cannot establish a general counting rule."),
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
        title = f"{arm}   /   Frozen test" if phase=="blind" and arm!="B" else f"{arm}   /   {ARMS[arm]}"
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


def paired_changes(rows):
    """Paired differences on the 28 test-only displays, preserving both directions."""
    fresh = set.union(*(GROUPS[k] for k in SCORE_ORDER[:3]))
    hits = {arm:{r["cue"] for r in rows if r["phase"]=="blind" and r["arm"]==arm
                 and r["cue"] in fresh and r["sent"]==r["expected"]} for arm in ARMS}
    return {arm:dict(gained=sorted(hits["A"]-hits[arm]),lost=sorted(hits[arm]-hits["A"]))
            for arm in ("U","D","F","B")}


def editions(folder,frames,rows,meta,fps,speed):
    plan = {}
    results,report = {},[]
    for arm in ARMS:
        blind = [r for r in rows if r["arm"]==arm and r["phase"]=="blind"]
        by_cue = {r["cue"]:r["sent"] for r in blind}
        counts = scores(blind)
        controls = [by_cue[c] for c in SPACES]
        own = [by_cue[c] for c in "ad"]
        trained = [by_cue[c] for c in PRACTICE]
        results[arm] = dict(immediate=counts,spaces=controls,own=own,trained=trained)
        score = "   •   ".join(f"{h}/{n}" for h,n in (counts[g] for g in SCORE_ORDER))
        replies = ", ".join(v or "silent" for v in [*own,*controls])
        summary = f"{arm}   •   {score}\nReplies   •   {replies}"
        if arm in ("A","D","U"):
            training = [r for r in rows if r["arm"]==arm and r["phase"]=="lesson"]
            for row,step in zip(training,roles(arm,training),strict=True):
                plan[row["i"]] = step
            groups = practice_summary(training)
            results[arm]["practice"] = groups
            first = sum(g["first_hit"] for g in groups)
            last = sum(g["last_hit"] for g in groups)
            examples = sum(g["examples"] for g in groups)
            summary += f"\nTeaching   •   First {first}/8   •   Last {last}/8   •   {examples} examples"
        report.append(summary)
    pairs = paired_changes(rows)
    results["A"]["cfns_against"] = pairs
    film.write(folder/"Blind.json",results)
    activity = [dict(previous.metrics(r),arm=r["arm"],phase=r["phase"],j=r["j"],sent=r["sent"],
                     physical=r["answer"],observed=r["answer"],example=r["example"],
                     **plan.get(r["i"],dict(role=r["phase"]))) for r in rows]
    film.write(folder/"Activity.json",activity)
    a,u = (results[k]["immediate"]["CFNS total"][0] for k in "AU")
    gained,lost = len(pairs["U"]["gained"]),len(pairs["U"]["lost"])
    answer = []
    for name,factor in (("Full",1),("Guide",speed)):
        chapter_text = captions(folder,name,frames,rows,int(fps*factor))
        title = (f"When Should a Teacher Step In? | NERVA E11 • {meta['layout'].title()} "
                 f"• {meta['seed']} • {name}")
        description = (
            "Does an example help more when it follows a mistake? Each branch restores the same "
            "network after 200 learning windows, starting from E10 state V64. It has 33,924 cells "
            "including 32,768 additional cells wired with seed 101. B tests this starting point. "
            "The other four branches have 56 learning windows each.\n\n"
            "A, D and U practise eight cues in this order. A dot stands for a space.\n"
            "g·   gl   ·l   lg   l·   gg   ·g   ll\n"
            "Every cue occupies two columns. One visible letter calls for a and two call for d. "
            "Each cue appears seven times. The first and last attempts are unaided. The middle "
            "five turns can include an example appended to the cue. In the choice history green "
            "means unaided and purple means an example was present.\n\n"
            "A gives five examples after an incorrect or silent first try. Otherwise it repeats "
            "the cue alone. D gives five examples in every group. U uses the same cues without "
            "examples. F lets the network act freely with equal noise rates on the two motors. "
            "The network chooses its own key and sees the result on the cleared input line.\n\n"
            "Each test presents 72 displays once each on a frozen copy. The 28 displays of c, f, "
            "n and s appear only in tests. They cover 12 singles, four doubles and 12 mixed pairs. "
            "A constant d would score 16 of 28. The earlier h, j, r and t set has the same structure. "
            "The two own keys should reproduce themselves. Spaces alone have no score. Silence "
            "on a scored trial counts as a miss.\n\n"
            f"In this recording A scored {a}/28 and U scored {u}/28 on the new displays. "
            f"A gained {gained} correct replies against U and lost {lost}. Later tests, the shifted "
            "teaching schedules and other networks are evaluated separately. Success here alone "
            "cannot establish a general counting rule.\n\n"
            "Hits and attempts in order for CFNS singles, doubles, mixed pairs and total, then "
            "the eight practice cues, HJRT total, x trials and own keys. Individual replies "
            "follow for a, d, one space and two spaces. First and last hits refer to the eight "
            "practice groups during learning.\n\n" + "\n\n".join(report) +
            "\n\nModel times are microseconds from window start. In practice the cue arrives at 300, "
            "an optional example at 600 and motor readout at 620. Tests retain the same cue and "
            "readout times. The unique maximum must exceed 0.25. Free turns read the motors at "
            "10,000 with a threshold of zero, so residual activity can trigger a choice. The model "
            "clock follows the restored state. Recording time advances continuously.\n\n"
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


def thumbnail(run, folder, rows):
    # The first fixed mixed demonstration is independent of every decision.
    row = next(r for r in rows if r["arm"]=="D" and r["cue"]=="gl" and r["example"])
    image = Image.new("RGB",(1280,720),BG)
    d = ImageDraw.Draw(image)
    label(d,48,70,"NERVA    /    DEBIAN LAB",31,MINT,bold=True)
    label(d,42,207,"When should",99,bold=True,limit=730)
    label(d,43,330,"a teacher",99,GOLD,bold=True)
    label(d,42,453,"step in?",99,GOLD,bold=True)
    label(d,49,609,"Eight groups, four approaches",38,MUTED)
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


def export(run,speed=1.5):
    from . import contrast_audit
    from .lesson_audit import verify_actions
    meta = json.loads((run/"meta.json").read_text())
    lab = run.parent.parent
    require(meta.get("completed") and meta.get("contrast") and meta.get("settled")
            and meta["hidden"]==32768 and meta["wiring"]==101
            and meta["binary"]==film.digest(lab/"09/echo-stop"),"expected a complete E11 recording")
    for key in ("V64","A","D","U","F"):
        require(film.digest(run/(key+".nvm"))==meta["checkpoints"][key],f"changed checkpoint {key}")
    state,carry,known = contrast_audit.ancestry(lab,run.name,meta)
    actions = film.lines(run/"actions.jsonl","t")
    rows = film.lines(run/"journal.jsonl","decided")
    device = verify_actions(actions,rows,meta["clock"])
    proof = previous.camera_evidence(run,meta,rows,actions)
    texts,stable = verify_stable(run,rows,known)
    require(stable==meta["hashes"]["stable.jsonl"],"changed display log")
    incomplete = run/"incomplete.jsonl"
    lesson.render(run,meta,speed,lambda rows,m: validate(rows,m,state,carry,texts),Layout,editions,thumbnail,
                  lesson=True,field=True,spacing=False,contrast=True,settled=meta["settled"],
                  taps=device["taps"],camera_key_effects=proof,stable_sha256=stable,
                  incomplete_sha256=film.digest(incomplete) if incomplete.exists() else None,
                  hidden=meta["hidden"],wiring=meta["wiring"],parent_journal=meta["parent_journal"],
                  checkpoints=meta["checkpoints"],practice_cues=PRACTICE,
                  controls="Own replies are ordered a then d. Spaces are unscored, one space then two.",
                  observation="Physical and observed both refer to the guest image at captured.",
                  teaching="Group and step start at zero. First and last answers are unaided. "
                           "Only the five middle steps can show examples.",
                  model_offsets_us=dict(lesson=[300,600,620,720,8000],blind=[300,620,720,8000],
                                        free=[10000,42000,42440]),
                  activity="Distinct IDs from 1156 through 33923. The active fraction uses the union "
                           "of by_readout and after_readout. Readout time is relative to window start.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    args = parser.parse_args()
    export(args.run.resolve())
