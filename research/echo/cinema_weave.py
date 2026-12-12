"""Private E12 recordings. Compare two fixed orders with an external tutor."""
import argparse
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import textwrap

from PIL import Image, ImageDraw

from . import cinema as film
from . import cinema_contrast as previous
from . import cinema_lesson as lesson
from .cinema_revision import metrics
from . import field_audit, marker_audit
from .audit import require
from .cinema import BG, BLUE, GOLD, LILAC, MINT, MUTED, WHITE, label
from .cinema_text import timestamp

ARMS = {
    "B": "Baseline",
    "I": "Same order in every round",
    "J": "Reverse order in every round",
    "H": "Tutor chooses the order",
}
PRACTICE = previous.PRACTICE
SPACES = previous.SPACES
FRESH = "cfns"
GROUPS = {
    **{k:g for k,g in previous.GROUPS.items() if not k.startswith("HJRT")},
    "3-col singles": {c.rjust(i+1).ljust(3) for c in FRESH for i in range(3)},
    "3-col doubles": {c+" "+c for c in FRESH},
    "3-col mixed": {a+" "+b for a in FRESH for b in FRESH if a!=b},
}
SCORE_ORDER = ("3-col singles","3-col doubles","3-col mixed","3-col total",
               "Practice cues","Earlier CFNS","x trials","Own keys")
NEW = set.union(*(GROUPS[k] for k in SCORE_ORDER[:3]))


def scores(rows):
    counts = {}
    for name,cues in GROUPS.items():
        answers = [r["expected"]==r["sent"] for r in rows if r["cue"] in cues]
        counts[name] = sum(answers),len(answers)
    for name,groups in (("3-col total",SCORE_ORDER[:3]),
                        ("Earlier CFNS",("CFNS singles","CFNS doubles","CFNS mixed"))):
        counts[name] = tuple(map(sum,zip(*(counts[k] for k in groups))))
    return counts


def tutor(history):
    """Reconstruct H from earlier visible replies only, before seeing the current response."""
    require(8<=len(history)<48,"the external tutor runs in the five middle rounds")
    answers = [r["sent"] for r in history]
    a,d = answers.count("a"),answers.count("d")
    sought = "a" if a<d or a==d and answers[-1]=="d" else "d"
    used = {r["cue"] for r in history[8*(len(history)//8):]}
    estimates = {}
    for cue in PRACTICE[::-1]:
        if cue not in used:
            seen = [r["sent"] for r in history if r["cue"]==cue]
            estimates[cue] = (1+seen.count(sought),3+len(seen))
    selected = max(estimates,key=lambda cue:Fraction(*estimates[cue]))
    numerator,denominator = estimates[selected]
    return dict(cue=selected,sought=sought,numerator=numerator,denominator=denominator)


def roles(arm,rows):
    """The first response to each cue fixes all five example decisions for that cue."""
    require(arm in ("I","J","H") and len(rows)==7*len(PRACTICE),"wrong practice block")
    result,first = [],{}
    for turn in range(7):
        group = rows[8*turn:8*turn+8]
        order = tuple(r["cue"] for r in group)
        require(set(order)==set(PRACTICE),"each round must contain every exercise exactly once")
        if arm!="H" or turn in (0,6):
            require(order==(PRACTICE if arm=="I" else PRACTICE[::-1]),"wrong fixed order")
        for position,r in enumerate(group):
            j = turn*8+position
            cue = r["cue"]
            expected = "a" if len(cue.strip())==1 else "d"
            if not turn:
                first[cue] = r["sent"]
            example = expected if 0<turn<6 and first[cue]!=expected else None
            role = ("first" if not turn else "last" if turn==6 else
                    "example" if example else "repeat")
            require((r["arm"],r["j"],r["expected"],r["example"])==
                    (arm,j,expected,example),f"unexpected presentation at {arm} {j}")
            choice = None
            if arm=="H" and 0<turn<6:
                choice = tutor(rows[:j])
                require(choice["cue"]==cue,"incorrect tutor order")
            result.append(dict(round=turn,position=position,role=role,tutor=choice))
    return result


def practice_summary(rows):
    result = []
    for cue in PRACTICE:
        visits = [r for r in rows if r["cue"]==cue]
        first,last = visits[0],visits[-1]
        result.append(dict(cue=cue,first=first["sent"],last=last["sent"],
                           first_hit=first["sent"]==first["expected"],last_hit=last["sent"]==last["expected"],
                           examples=sum(bool(r["example"]) for r in visits)))
    return result


def check_scores(rows):
    require([len(g) for g in GROUPS.values()]==[2,4,8,12,4,12,12,4,12],"wrong cue groups")
    displays = set.union(*GROUPS.values(),set(SPACES))
    require(len(displays)==72,"overlapping cue groups")
    counts = {}
    for arm in ARMS:
        blind = [r for r in rows if r["arm"]==arm and r["phase"]=="blind"]
        require(len(blind)==72 and {r["cue"] for r in blind}==displays,"incomplete test")
        if arm!="B":
            training = [r for r in rows if r["arm"]==arm and r["phase"]=="lesson"]
            roles(arm,training)
            counts[arm] = [(g["first"],g["examples"]) for g in practice_summary(training)]
    require(counts["J"]==counts["H"],"different first responses or example counts in J and H")


def validate(rows,meta,initial,carry,texts):
    from . import weave_audit
    table = weave_audit.schedule(meta,rows)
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
    """Only the new three-column displays require three matching guest reads."""
    path = run/"stable.jsonl"
    samples = list(map(json.loads,path.read_text().splitlines()))
    texts = dict(references)
    require(len(texts)==len(set(texts.values()))==81 and not NEW.intersection(texts),
            "missing or ambiguous E11 references")
    first = {}
    for r in rows:
        if r["cue"] in NEW:
            first.setdefault(r["cue"],r)
    require(set(first)==NEW and len(samples)==28,"missing new display")
    for record,(cue,r) in zip(samples,first.items(),strict=True):
        times,keys = zip(*record["samples"],strict=True)
        key = r["stimulus"]
        require(record["cue"]==cue and len(times)==3 and r["t"]<=times[0]<times[1]<times[2]==r["shown"]
                and set(keys)=={key} and key not in texts.values(),"unstable or mistimed display")
        texts[cue] = key
    # The guest stores only images used in this experiment, excluding unused E11 references.
    for key in {r[k] for r in rows for k in ("before","after","stimulus","demonstration","answer")}:
        with Image.open(run/"frames"/(key+".png")) as display:
            data = f"{display.width},{display.height}:".encode()+display.tobytes()
            require(display.mode=="RGB" and sha256(data).hexdigest()==key,"changed guest image")
    return texts,film.digest(path)


class Layout(previous.Layout):
    study = "E12"
    title = "Cue order   /   33,924 cells"
    question = "Does the order of practice matter?"
    intro = (
        ("Seven rounds", "Each round visits the eight practice cues once."),
        ("First and last", "Both rounds are unaided in every branch."),
        ("Two fixed orders and one tutor", "The tutor can change the order in rounds 2 to 6."),
        ("Frozen tests", "Every test includes 28 new three-column displays."))

    def current(self,d,mark):
        if mark.seen<0:
            return super().current(d,mark)
        i = mark.seen
        row = self.rows[i]
        cue,arm,j = row["cue"],row["arm"],row["j"]
        training = row["phase"]=="lesson"
        answer = (row["sent"] or "Silent") if mark.decided>=i else "…"
        tint = LILAC if training else BLUE
        state = "Learning" if training else "Frozen test"
        heading = f"{arm}   /   {ARMS[arm]}   •   {state}"
        label(d,1312,105,heading,21,tint,bold=True,anchor="rm",limit=860)
        if i+1<len(self.rows) and self.rows[i+1]["t"]<=mark.captured:
            label(d,245,105,f"Preparing input {i+2}",17,GOLD,limit=195)
        label(d,1352,119,f"Input {i+1} / {len(self.rows)}",21,bold=True)
        turn,position = divmod(j,8)
        stage = f"Round {turn+1} / 7   •   Cue {position+1} / 8" if training else f"Probe {j+1} / 72"
        middle = ("LAB EXAMPLE",row["example"] or "—",LILAC) if training else ("CURSOR COLUMN",len(cue),GOLD)
        cards = (("CUE",cue.replace(" ","·"),WHITE),middle,("CHOICE",answer,MINT))
        label(d,1880,119,stage,20,tint,anchor="rm",bold=True,limit=303)
        for k,(head,value,ink) in enumerate(cards):
            x = 1352+180*k
            d.rounded_rectangle((x,149,x+168,247),10,fill=BG)
            label(d,x+84,173,head,15,MUTED,bold=True,anchor="mm")
            label(d,x+84,216,value,32,ink if value!="…" else MUTED,bold=True,anchor="mm",limit=149)
        block = self.rows[self.block[i]:min(i,mark.decided)+1]
        label(d,1352,270,"· means one space",17,BLUE,bold=True)
        if training:
            tag = ("First round   •   Unaided" if not turn else "Last round   •   Unaided" if turn==6 else
                   "Tutor order" if arm=="H" else "Fixed order")
            if arm=="H" and 0<turn<6:
                choice = tutor(self.rows[self.block[i]:i])
                probability = f"{choice['numerator']} / {choice['denominator']}"
                tag = f"Tutor seeks {choice['sought']}   •   Estimate {probability}"
            label(d,1880,270,tag,17,LILAC,anchor="rm",bold=True,limit=335)
            # Reveal only the prefix actually shown, even when the order was fixed in advance.
            shown = self.rows[i-position:i+1]
            for k in range(8):
                x = 1383+66*k
                if k>=len(shown):
                    label(d,x,307,"—",18,MUTED,anchor="mm")
                    continue
                r = shown[k]
                label(d,x,307,r["cue"].replace(" ","·"),18,WHITE if k==position else MUTED,
                      anchor="mm",bold=True)
                if r["i"]<=mark.decided:
                    color = LILAC if r["example"] else MINT
                    label(d,x,336,r["sent"] or "–",23,color,anchor="mm",bold=True)
                else:
                    label(d,x,336,"…",22,MUTED,anchor="mm")
            for k,(name,pos) in enumerate((("First hits",0),("Last hits",6))):
                hits = [r["sent"]==r["expected"] for r in block if r["j"]//8==pos]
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
            active = family==key or key=="Earlier CFNS" and family.startswith("CFNS")
            label(d,x,y,key,16,WHITE if active else MUTED,bold=active,limit=128)
            label(d,x,y+28,value,20,MINT,bold=True)


NOTES = {
    ("B","blind"): (
        "B tests E10 state V64 after 200 learning windows. Each branch will start here.",
        "A dot in the panel stands for one space on the desktop.",
        "Watch the new three-column displays. A single letter may appear in any position.",
        "Pairs put one letter at each end with a space in the middle.",
        "One visible letter calls for a and two for d. The own keys a and d are copied.",
        "The cursor reaches the same column for every new display, regardless of the answer."),
    ("I","lesson"): (
        "I repeats the original order in all seven rounds. Each round visits eight cues.",
        "The first round has no examples. A wrong or silent answer flags that cue.",
        "Flagged cues get an example on each visit in rounds two through six.",
        "The lab appends the example to the cue, then clears the line for the model.",
        "The row shows each cue and choice. Purple means an example was present.",
        "In the last round the network answers all eight cues without help."),
    ("I","blind"): (
        "After 56 learning windows I takes the same frozen test as B.",
        "All 72 displays appear once each. The order stays fixed for this guest.",
        "The new total covers 12 singles, four doubles and 12 mixed pairs.",
        "Mixed pairs contain two different letters. Doubles repeat the same letter.",
        "Always choosing d would score 16 out of 28 on these new displays.",
        "The shorter displays of c, f, n and s have a separate score."),
    ("J","lesson"): (
        "J restores the starting network and visits the eight cues in reverse order.",
        "The network answers every cue unaided once before examples begin.",
        "Only first-round misses get examples. The next five visits follow that decision.",
        "The network still chooses its own key when an example appears.",
        "The model receives the cue at 300 microseconds and any example at 600.",
        "The last round uses the same reverse order without examples."),
    ("J","blind"): (
        "This test measures J. No answer from a frozen test changes a later lesson.",
        "Look for a difference between the practice score and the three-column score.",
        "The large map follows cell ID order. Purple points fired by motor readout.",
        "Gold points fired later. White points fired in both periods.",
        "The active count includes each extra cell once per completed window.",
        "The next branch also starts in reverse order. A tutor can reorder the middle rounds."),
    ("H","lesson"): (
        "H starts from the same saved network. Its first round matches J.",
        "An external tutor can change the order in rounds two through six.",
        "It favours a cue likely to elicit the less frequent key, based on earlier replies.",
        "The fraction on the panel is the tutor’s estimate for that key on this cue.",
        "H keeps the same number of examples for each cue as J.",
        "The unaided final round returns to the fixed reverse order."),
    ("H","blind"): (
        "Compare H with J on the new displays. Both started with the same first round.",
        "The tutor receives no test results. The network is frozen for this entire test.",
        "Compare the three-column singles with the doubles and mixed pairs.",
        "Spaces alone have no score. Silence on a scored trial counts as a miss.",
        "The counters reflect decisions already made. They are for viewers.",
        "These tests track responses to visible patterns. They cannot establish a counting rule."),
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
    """Report changes in both directions for each new layout, even with equal totals."""
    hits = {arm:{r["cue"] for r in rows if r["phase"]=="blind" and r["arm"]==arm
                 and r["cue"] in NEW and r["sent"]==r["expected"]} for arm in ARMS}
    return {arm:dict(gained=sorted(hits["H"]-hits[arm]),lost=sorted(hits[arm]-hits["H"]))
            for arm in ("J","I","B")}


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
        if arm!="B":
            training = [r for r in rows if r["arm"]==arm and r["phase"]=="lesson"]
            for row,step in zip(training,roles(arm,training),strict=True):
                plan[row["i"]] = step
            cues = practice_summary(training)
            results[arm]["practice"] = cues
            results[arm]["rounds"] = [[r["cue"] for r in training[i:i+8]] for i in range(0,56,8)]
            first = sum(c["first_hit"] for c in cues)
            last = sum(c["last_hit"] for c in cues)
            examples = sum(c["examples"] for c in cues)
            summary += f"\nTeaching   •   First {first}/8   •   Last {last}/8   •   {examples} examples"
        report.append(summary)
    pairs = paired_changes(rows)
    results["H"]["new_against"] = pairs
    film.write(folder/"Blind.json",results)
    activity = [dict(metrics(r),arm=r["arm"],phase=r["phase"],j=r["j"],sent=r["sent"],
                     physical=r["answer"],observed=r["answer"],cue=r["cue"],example=r["example"],
                     **plan.get(r["i"],dict(role=r["phase"]))) for r in rows]
    film.write(folder/"Activity.json",activity)
    h,j = (results[k]["immediate"]["3-col total"][0] for k in "HJ")
    gained,lost = len(pairs["J"]["gained"]),len(pairs["J"]["lost"])
    changed = sum(a!=b for a,b in zip(results["H"]["rounds"],results["J"]["rounds"],strict=True))
    answer = []
    for name,factor in (("Full",1),("Guide",speed)):
        chapter_text = captions(folder,name,frames,rows,int(fps*factor))
        title = (f"Does Practice Order Matter? | NERVA E12 • {meta['layout'].title()} "
                 f"• {meta['seed']} • {name}")
        description = (
            "Can an external tutor improve learning by changing the order of the cues? Each "
            "branch restores E10 state V64 after 200 learning windows. The network has 33,924 "
            "cells including 32,768 additional cells wired with seed 101. B tests this starting "
            "point. I, J and H each practise for 56 windows before their immediate tests.\n\n"
            "Each round visits the same eight cues once. A dot stands for a space. The order in I is\n"
            "g·   gl   ·l   lg   l·   gg   ·g   ll\n"
            "J uses the reverse order. H starts and ends like J. In the five middle rounds an "
            "external tutor uses visible replies to choose the order. The tutor aims to reduce "
            "the tendency to choose one key repeatedly. It favours a cue likely to elicit the "
            "less frequent key. With equal counts it prefers the opposite of the last key, or d "
            "after silence. The estimate adds one to the number of earlier replies with that key "
            "and three to all earlier attempts on the cue, including silence. Ties follow J. The "
            "tutor sees only practice replies. The displayed fraction is for viewers.\n\n"
            "The first and last rounds are unaided. A wrong or silent first response to a cue "
            "leads to five examples, one per visit in the middle rounds. The teacher appends a "
            "for one visible letter and d for two. The network makes its own choice and sees "
            "the result on a cleared line. Green in the choice history marks unaided turns and "
            "purple marks examples. J and H receive the same number of examples per cue.\n\n"
            "Each frozen test uses 72 displays. The new displays of c, f, n and s all advance "
            "the cursor by three columns. A single letter can occupy any position. A pair has "
            "a space in the middle. There are 12 singles, four doubles and 12 mixed pairs. A "
            "constant d scores 16 of 28. The earlier, shorter CFNS displays are scored separately. "
            "The network should reproduce a and d themselves. Spaces alone have no target. "
            "Silence on a scored display counts as a miss.\n\n"
            f"The order in H differed from J in {changed} of the five middle rounds. H scored "
            f"{h}/28 and J scored {j}/28 on the new displays. H gained {gained} correct replies "
            f"against J and lost {lost}. Later tests and the main comparison with the grouped lessons "
            "from E11 use recorded images offline. These displays "
            "alone cannot establish a general counting rule.\n\n"
            "Hits and attempts in order for three-column singles, doubles, mixed pairs and total, "
            "then practice cues, earlier CFNS, x trials and own keys. Individual replies follow "
            "for a, d, one space and two spaces. First and last hits refer to the first and last "
            "practice rounds.\n\n" + "\n\n".join(report) +
            "\n\nModel times are microseconds from window start. The cue arrives at 300, an optional "
            "example at 600 and motor readout at 620. A unique maximum above 0.25 sends a key. "
            "The model clock follows the restored state. Recording time advances continuously.\n\n"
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
    # Two equal-width baseline displays chosen without reference to either answer.
    image = Image.new("RGB",(1280,720),BG)
    d = ImageDraw.Draw(image)
    label(d,48,70,"NERVA    /    DEBIAN LAB",31,MINT,bold=True)
    label(d,42,207,"Does the",99,bold=True)
    label(d,43,330,"order",99,GOLD,bold=True)
    label(d,42,453,"matter?",99,GOLD,bold=True)
    label(d,49,609,"Three ways to practise",38,MUTED)
    preview = []
    for j,cue in enumerate((" c ","c f")):
        row = next(r for r in rows if r["arm"]=="B" and r["cue"]==cue)
        digest = row["stimulus"]
        with Image.open(run/"frames"/(digest+".png")) as display:
            data = f"{display.width},{display.height}:".encode()+display.tobytes()
            require(display.mode=="RGB" and sha256(data).hexdigest()==digest,"changed test image")
            tile = display.crop((455,27,685,97)).resize((460,140),Image.Resampling.NEAREST)
        top = 174+257*j
        label(d,786,top-39,"Two letters" if j else "One letter",29,MUTED,bold=True)
        image.paste(tile,(786,top))
        preview.append(dict(sample=row["i"],field="stimulus",image=digest))
    image.save(folder/"Thumbnail.jpg",quality=94,subsampling=0)
    return dict(display=preview)


def export(run,speed=1.5):
    from . import weave_audit
    from .lesson_audit import verify_actions
    meta = json.loads((run/"meta.json").read_text())
    lab = run.parent.parent
    require(meta.get("completed") and meta.get("weave") and meta.get("settled")
            and meta["hidden"]==32768 and meta["wiring"]==101
            and meta["binary"]==film.digest(lab/"09/echo-stop"),"expected a complete E12 recording")
    for key in ("V64","I","J","H"):
        require(film.digest(run/(key+".nvm"))==meta["checkpoints"][key],f"changed checkpoint {key}")
    state,carry,known = weave_audit.ancestry(lab,run.name,meta)
    actions = film.lines(run/"actions.jsonl","t")
    rows = film.lines(run/"journal.jsonl","decided")
    device = verify_actions(actions,rows,meta["clock"])
    texts,stable = verify_stable(run,rows,known)
    require(stable==meta["hashes"]["stable.jsonl"],"changed display log")
    incomplete = run/"incomplete.jsonl"
    lesson.render(run,meta,speed,lambda rows,m: validate(rows,m,state,carry,texts),Layout,editions,thumbnail,
                  lesson=True,field=True,spacing=False,weave=True,settled=meta["settled"],
                  taps=device["taps"],stable_sha256=stable,reference_journal=meta["reference_journal"],
                  incomplete_sha256=film.digest(incomplete) if incomplete.exists() else None,
                  hidden=meta["hidden"],wiring=meta["wiring"],parent_journal=meta["parent_journal"],
                  checkpoints=meta["checkpoints"],practice_cues=PRACTICE,
                  controls="Own replies are ordered a then d. Spaces are unscored, one space then two.",
                  observation="Physical and observed both refer to the guest image at captured.",
                  teaching="Round and position start at zero. First and last rounds are unaided. "
                           "Tutor estimates use only earlier practice replies in H.",
                  model_offsets_us=dict(lesson=[300,600,620,720,8000],blind=[300,620,720,8000]),
                  activity="Distinct IDs from 1156 through 33923. The active fraction uses the union "
                           "of by_readout and after_readout. Readout time is relative to window start.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    args = parser.parse_args()
    export(args.run.resolve())
