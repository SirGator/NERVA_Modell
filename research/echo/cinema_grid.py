"""Private E13 recordings. Keep the previous answer, visible mark and example distinct."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import textwrap

from PIL import Image, ImageDraw

from . import cinema as film
from . import cinema_contrast as previous
from . import cinema_lesson as lesson
from . import cinema_revision as own
from . import field_audit, grid, marker_audit
from .audit import require
from .cinema import BG, BLUE, GOLD, LILAC, MINT, MUTED, PANEL, WHITE, label
from .cinema_text import timestamp

ARMS = {
    "B": "Baseline",
    "D": "Fixed examples",
    "C": "Examples after a miss",
    "I": "Marks alone",
    "M": "Marks and corrective examples",
    "F": "Free actions",
}
PRACTICE = grid.TRAIN
TRAINED = ("x "," x","xx")
SPACES = (" ","  ")
PAIRS = ("bk","ku","uv","vb")
GROUPS = {
    "BKUV singles": {c.rjust(i+1).ljust(3) for c in "bkuv" for i in range(3)},
    "Side pairs": {s for pair in PAIRS for s in (" "+pair,pair+" ")},
    "Split pairs": {a+" "+b for a,b in PAIRS},
    "Practice": set(PRACTICE),
    "Earlier CFNS": set(grid.NEW),
    "Old x cues": set(TRAINED),
    "Own keys": {"a","d"},
    "x alone": {"x"},
}
SCORE_ORDER = ("BKUV singles","Side pairs","Split pairs","BKUV total",
               "Practice","Earlier CFNS","Old x cues","Own keys")
FRESH = set.union(*(GROUPS[k] for k in SCORE_ORDER[:3]))


def scores(rows):
    counts = {}
    for name,cues in GROUPS.items():
        answers = [r["expected"]==r["sent"] for r in rows if r["cue"] in cues]
        counts[name] = sum(answers),len(answers)
    counts["BKUV total"] = tuple(map(sum,zip(*(counts[k] for k in SCORE_ORDER[:3]))))
    return counts


def marker(row):
    return row["feedback"]["text"] if row["feedback"] else None


def roles(arm,rows):
    """Turns two and four refer only to the immediately preceding unaided attempt."""
    require(arm in ("D","C","I","M") and len(rows)==60,"wrong practice block")
    result = []
    for j,r in enumerate(rows):
        group,step = divmod(j,5)
        cue = PRACTICE[group]
        target = "a" if len(cue.strip())==1 else "d"
        review = step in (1,3)
        missed = review and rows[j-1]["sent"]!=target
        example = target if review and (arm=="D" or arm in ("C","M") and missed) else None
        text = ("q" if missed else "p") if review and arm in ("I","M") else None
        reply_to = rows[j-1]["i"] if text else None
        require((r["arm"],r["j"],r["cue"],r["expected"],r["example"],marker(r),r["reply_to"])==
                (arm,j,cue,target,example,text,reply_to),f"unexpected assistance at {arm} {j}")
        role = ("first","review","middle","review","last")[step]
        result.append(dict(group=group,step=step,role=role))
    return result


def practice_summary(rows):
    result = []
    for group,cue in enumerate(PRACTICE):
        batch = rows[5*group:5*group+5]
        answers = [r["sent"] for r in batch]
        judged = [r["sent"]==r["expected"] for r in batch[::2]]
        result.append(dict(cue=cue,answers=answers,unaided_hits=judged,
                           examples=[r["example"] for r in batch],marks=[marker(r) for r in batch]))
    return result


def check_scores(rows):
    require([len(g) for g in GROUPS.values()]==[12,8,4,12,28,3,2,1],"wrong cue groups")
    displays = set.union(*GROUPS.values(),set(SPACES))
    require(len(displays)==72 and FRESH==set(grid.FRESH),"overlapping or incorrect cue groups")
    for arm in ARMS:
        blind = [r for r in rows if r["arm"]==arm and r["phase"]=="blind"]
        require(len(blind)==72 and {r["cue"] for r in blind}==displays,"incomplete test")
        if arm in ("D","C","I","M"):
            roles(arm,[r for r in rows if r["arm"]==arm and r["phase"]=="lesson"])


def validate(rows,meta,initial,carry,texts):
    from . import grid_audit
    table = grid_audit.schedule(meta,rows)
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
                    (texts[""],texts[marker(r) or ""],texts[cue],texts[cue+(r["example"] or "")],texts[r["sent"] or ""]),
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


def marker_evidence(folder,meta,windows,texts):
    """Match the mark preceding each assisted turn to an actual camera exposure."""
    require(len(windows)==48,"incomplete marker sequence")
    report = folder.parent.parent/"12"/f"audit-{meta['seed']}.json"
    grid_spec = json.loads(report.read_text())["pixels"]["grid"]
    from .grid_score import marker_sources
    references = dict(texts)
    sources = marker_sources(folder.parent.parent,folder.name,meta,references)
    visual = dict(grid=grid_spec,displays=references)
    images = {references[s]:sources[s]/"frames"/(references[s]+".png") for s in ("","p","q")}
    frames = film.lines(folder/"clock.jsonl","captured")[-1]["frame"]+1
    matches = marker_audit.marker_video(folder,windows,images,visual,frames)
    return [dict(w,**m) for w,m in zip(windows,matches,strict=True)]


class Layout(previous.Layout):
    study = "E13"
    title = "Visible help   /   33,924 cells"
    question = "Which kind of help transfers?"
    intro = (
        ("Twelve cues", "Each practice cue appears five times in a row."),
        ("Previous choice", "A mark refers to the previous unaided answer."),
        ("Current cue", "An example is appended to the current cue."),
        ("Frozen tests", "The 24 new displays use b, k, u and v."))

    def panel(self,i):
        image = super().panel(i)
        if i<0:
            return image
        # The four retinal maps fit to the left of the original 256 × 128 spike map.
        d = ImageDraw.Draw(image)
        d.rectangle((1343,505,1617,641),fill=PANEL)
        r = self.rows[i]
        n = r["net"]
        for j,(name,cells) in enumerate(zip(("Mark","Cue","Demo","Effect"),
                                           (*n["views"],n["consequence"]),strict=True)):
            x = 1356+65*j
            tile = Image.new("RGB",(96,96),BG)
            lesson.dots(ImageDraw.Draw(tile),0,0,cells)
            image.paste(tile.resize((48,48),Image.Resampling.NEAREST),(x,532))
            label(d,x+24,606,name,16,WHITE,anchor="mm")
        if r["phase"]=="lesson":
            d.rectangle((1610,434,1884,470),fill=PANEL)
            help_seen = [name for name,seen in (("Mark",marker(r)),("Example",r["example"])) if seen]
            note = " + ".join(help_seen) or "Unaided"
            label(d,1880,453,f"{r['arm']}   /   {note}",18,LILAC,anchor="rm",limit=265)
        return image

    def current(self,d,mark):
        if mark.seen<0:
            return super().current(d,mark)
        if self.rows[mark.seen]["phase"]=="free":
            super().current(d,mark)
            d.rectangle((1585,97,1884,141),fill=PANEL)
            stage = f"Free turn {self.rows[mark.seen]['j']+1} / 60"
            label(d,1880,119,stage,20,MINT,anchor="rm",bold=True)
            return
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
        group,step = divmod(j,5)
        stage = f"Group {group+1} / 12   •   Turn {step+1} / 5" if training else f"Probe {j+1} / 72"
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
            tag = f"Mark {marker(row)} for choice {i}" if marker(row) else "No mark"
            label(d,1880,270,tag,17,GOLD if marker(row) else MUTED,anchor="rm",bold=True)
            shown = self.rows[i-step:i+1]
            for k in range(5):
                x = 1404+105*k
                r = shown[k] if k<len(shown) else None
                mark_text = marker(r) if r else None
                head = f"{k+1}   •   {mark_text}" if mark_text else k+1
                label(d,x,307,head,18,GOLD if mark_text else WHITE if k==step else MUTED,
                      anchor="mm",bold=True)
                if r:
                    text = (r["sent"] or "–") if r["i"]<=mark.decided else "…"
                    color = MUTED if text=="…" else LILAC if r["example"] else MINT
                    label(d,x,336,text,23,color,anchor="mm",bold=True)
            for k,pos in enumerate((0,2,4)):
                hits = [r["sent"]==r["expected"] for r in block if r["j"]%5==pos]
                value = f"{sum(hits)} / {len(hits)}" if hits else "—"
                label(d,1352+180*k,388,f"Turn {pos+1}   {value}",17,WHITE,bold=True,limit=168)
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
    ("B","blind"): (
        "B tests E10 state V64 after 200 learning windows. Each branch will start here.",
        "The new test uses b, k, u and v. Watch for one letter or a pair.",
        "One letter calls for a. Two letters call for d. The own keys a and d are copied.",
        "A dot in the panel stands for one space on the desktop.",
        "The new cues all occupy three columns, even when only one letter is visible.",
        "The network is frozen during tests. A test never leads to further practice."),
    ("D","lesson"): (
        "D uses twelve practice cues. Each one appears five times in a row.",
        "The teacher appends an example to the second and fourth presentations.",
        "The network still chooses a key and sees the result on a cleared line.",
        "The choice history uses purple when there was an example and green otherwise.",
        "The counters track unaided responses on turns one, three and five.",
        "These twelve cues use only g and l. They include pairs and padded single letters."),
    ("D","blind"): (
        "D received 24 examples. The next 72 displays appear without help.",
        "The BKUV total covers 12 single letters and 12 pairs.",
        "Each pair appears against either edge and with one space between the letters.",
        "Side pairs have neighbouring letters. Split pairs have a gap in the middle.",
        "A fixed choice of a or d would score 12 out of 24.",
        "The three-column displays of c, f, n and s from E12 are scored separately."),
    ("C","lesson"): (
        "C starts again from V64. Each group still lasts five turns.",
        "The second turn gets an example only after a wrong or silent first response.",
        "The fourth turn follows the same rule for the response on turn three.",
        "The teacher bases that decision on the previous answer visible on the guest.",
        "The model receives the cue at 300 microseconds and any example at 600.",
        "The motor readout follows at 620 microseconds. The desktop has its own clock."),
    ("C","blind"): (
        "Compare C with D. The practice cues were identical and the examples were conditional.",
        "All branches see the same test order for this guest.",
        "The three older practice cues are x next to a space in either position and xx.",
        "An x by itself has a separate result. Spaces alone have no score.",
        "Silence on any scored display counts as a miss.",
        "The next branch will receive a mark for the previous answer."),
    ("I","lesson"): (
        "I sees a mark before turns two and four. The teacher never appends an example.",
        "A p follows a correct response. A q follows a wrong key or silence.",
        "The lab clears the mark before typing the next cue. Both images reach the network.",
        "The gold letter refers to the previous unaided answer in this group.",
        "The motor bars describe the most recent completed window.",
        "Green in the history means no example was appended, even when a mark appeared."),
    ("I","blind"): (
        "The test removes all marks. Compare the new displays with the initial baseline.",
        "The large map follows cell ID order. Purple points fired by motor readout.",
        "Gold points fired later. White points fired in both periods.",
        "The active count includes each extra cell once per completed window.",
        "The small maps show the mark, cue, example and result of the model's action.",
        "The next branch combines marks with corrective examples."),
    ("M","lesson"): (
        "M starts from the same saved network. Turn one is always unaided.",
        "On turn two the mark refers to turn one. On turn four it refers to turn three.",
        "After a miss, the teacher shows q separately and appends the correct example.",
        "After a hit the teacher shows p and then the cue alone.",
        "Watch the next unaided answer. Does it change after seeing a mark and example?",
        "The mark and the example are both screen images. The network chooses its own key."),
    ("M","blind"): (
        "Compare M with C on the 24 BKUV displays. Both used the same rule for examples.",
        "A difference in earlier choices can change how many examples were shown.",
        "The first and fifth responses in practice are separate from these frozen test results.",
        "The test on g and l checks the twelve practice cues themselves.",
        "The own keys are measured separately from the one-letter and two-letter rule.",
        "The counters are for viewers. The model receives no test scores."),
    ("F","free"): (
        "F starts from V64 for 60 free turns. There are no cues, examples or marks.",
        "Both motors receive noise at the same rate. Small residual signals can decide a key.",
        "The network sees the result of its own action. The camera records the guest screen."),
    ("F","blind"): (
        "This final frozen test measures the network after free actions alone.",
        "Compare the BKUV results with those after guided practice.",
        "The three-column singles appear at the left, centre and right.",
        "The new pairs use two different letters in one of four fixed combinations.",
        "The recording clock keeps advancing. The model clock follows each restored state.",
        "Changes in these choices alone cannot establish that the network understood the marks."),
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


def positions(blind):
    """Hold each letter or pair fixed while varying its position across the three columns."""
    hits = {r["cue"]:r["sent"]==r["expected"] for r in blind if r["cue"] in FRESH}
    require(set(hits)==FRESH,"missing three-column probe")
    def count(items):
        triples = [[hits[s] for s in group] for group in items]
        return dict(by_position=list(map(sum,zip(*triples,strict=True))),
                    complete=sum(map(all,triples)))
    return dict(singles=count((c+"  "," "+c+" ","  "+c) for c in "bkuv"),
                pairs=count((a+b+" ",a+" "+b," "+a+b) for a,b in PAIRS))


def paired_changes(rows):
    """For each branch and reference retain exact differences in both directions."""
    hits = {arm:{r["cue"] for r in rows if r["phase"]=="blind" and r["arm"]==arm
                 and r["cue"] in FRESH and r["sent"]==r["expected"]} for arm in ARMS}
    return {arm:{ref:dict(gained=sorted(hits[arm]-hits[ref]),lost=sorted(hits[ref]-hits[arm]))
                 for ref in ARMS if ref!=arm} for arm in ARMS}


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
        detail = positions(blind)
        results[arm] = dict(immediate=counts,spaces=controls,own=own_keys,trained=trained,
                            positions=detail,
                            x=by_cue["x"],practised=[by_cue[c] for c in PRACTICE],
                            fresh_against=pairs[arm])
        score = "   •   ".join(f"{h}/{n}" for h,n in (counts[g] for g in SCORE_ORDER))
        replies = ", ".join(v or "silent" for v in [*own_keys,by_cue["x"],*controls])
        summary = f"{arm}   •   {score}\nReplies   •   {replies}"
        for family in ("singles","pairs"):
            line = ", ".join(f"{h}/4" for h in detail[family]["by_position"])
            summary += f"\n{family.title()}   •   {line}   •   All three {detail[family]['complete']}/4"
        if arm in ("D","C","I","M"):
            training = [r for r in rows if r["arm"]==arm and r["phase"]=="lesson"]
            for row,step in zip(training,roles(arm,training),strict=True):
                plan[row["i"]] = step
            groups = practice_summary(training)
            results[arm]["practice"] = groups
            first,middle,last = map(sum,zip(*(g["unaided_hits"] for g in groups),strict=True))
            examples = sum(bool(r["example"]) for r in training)
            marks = sum(bool(marker(r)) for r in training)
            summary += (f"\nTurns 1, 3, 5   •   {first}/12, {middle}/12, {last}/12"
                        f"   •   {examples} examples   •   {marks} marks")
        report.append(summary)
    film.write(folder/"Blind.json",results)
    activity = [dict(own.metrics(r),arm=r["arm"],phase=r["phase"],j=r["j"],sent=r["sent"],
                     physical=r["answer"],observed=r["answer"],cue=r["cue"],example=r["example"],
                     mark=marker(r),reply_to=r["reply_to"],**plan.get(r["i"],dict(role=r["phase"])))
                for r in rows]
    film.write(folder/"Activity.json",activity)
    m,c = (results[k]["immediate"]["BKUV total"][0] for k in "MC")
    gained,lost = len(pairs["M"]["C"]["gained"]),len(pairs["M"]["C"]["lost"])
    answer = []
    for name,factor in (("Full",1),("Guide",speed)):
        chapter_text = captions(folder,name,frames,rows,int(fps*factor))
        title = (f"Examples or Feedback? | NERVA E13 • {meta['layout'].title()} "
                 f"• {meta['seed']} • {name}")
        description = (
            "Can examples and visible feedback change the way a network responds to other "
            "letters? Each branch restores E10 state V64 after 200 learning windows. It has "
            "33,924 cells including 32,768 additional cells wired with seed 101. B tests this "
            "starting point. D, C, I, M and F get 60 learning windows each.\n\n"
            "The four lessons use twelve three-column exercises with g and l. Each appears five "
            "times in a row. A dot in the panel stands for one space. One visible letter calls "
            "for a and two call for d. The first, third and fifth turns are always unaided. "
            "Assistance on turns two and four refers to the previous unaided answer in that group. "
            "The network still chooses a key and sees the result on a cleared line.\n\n"
            "D appends an example to every second and fourth presentation. C appends one only "
            "after a wrong or silent answer. I supplies only a visible mark, p after a hit or q "
            "after a miss. M combines the marks with the rule used in C. The lab clears a mark "
            "before presenting the cue. Gold letters above the choices indicate marks. Purple "
            "responses had an example and green responses had none. F uses free actions with "
            "equal noise rates on the two motors.\n\n"
            "Each frozen test uses 72 displays. The 24 new displays use b, k, u and v. There "
            "are 12 singles, eight adjacent pairs against either edge and four pairs with a gap. "
            "The letter combinations are bk, ku, uv and vb. A constant key scores 12 of 24. "
            "The 28 three-column displays of c, f, n and s from E12 are scored separately. The "
            "own keys a and d should reproduce themselves. Spaces alone have no target. Silence "
            "on a scored display counts as a miss.\n\n"
            "The main comparison with unaided practice N runs offline. In this recording "
            f"M scored {m}/24 and C scored {c}/24 on the new displays. M gained {gained} correct "
            f"replies against C and lost {lost}. Differences in earlier choices can affect the "
            "number of examples. Other controls and later tests use recorded images offline. "
            "A change in responses alone cannot establish that the network understood the marks.\n\n"
            "Hits and attempts in order for BKUV singles, side pairs, split pairs and total, "
            "then practice cues, earlier CFNS, old x cues and own keys. Old x cues are x next "
            "to a space in either position and xx. Individual replies follow for a, d, x alone, "
            "one space and two spaces. Position scores run left, centre and right for singles, "
            "then left, split and right for pairs. All three counts how many letters or pairs "
            "received a correct response in every position. Practice hits cover turns one, three "
            "and five.\n\n"
            + "\n\n".join(report) +
            "\n\nModel times are microseconds from window start. In lessons an optional mark "
            "arrives at 0, the cue at 300, an optional example at 600 and motor readout at 620. "
            "Tests retain the same cue and readout times. The unique maximum must exceed 0.25. "
            "Free turns read the motors at 10,000 with a threshold of zero. The model clock follows "
            "the restored state. Recording time advances continuously.\n\n"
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
    # Both samples come from turn two of the first practice group in their branch.
    image = Image.new("RGB",(1280,720),BG)
    d = ImageDraw.Draw(image)
    label(d,48,70,"NERVA    /    DEBIAN LAB",31,MINT,bold=True)
    label(d,42,207,"Examples",99,bold=True)
    label(d,43,330,"or",99,GOLD,bold=True)
    label(d,42,453,"feedback?",99,GOLD,bold=True)
    label(d,49,609,"Five ways to practise",38,MUTED)
    preview = []
    for j,(arm,field) in enumerate((("D","demonstration"),("I","after"))):
        row = next(r for r in rows if r["arm"]==arm and r["phase"]=="lesson" and r["j"]==1)
        digest = row[field]
        with Image.open(run/"frames"/(digest+".png")) as display:
            data = f"{display.width},{display.height}:".encode()+display.tobytes()
            require(display.mode=="RGB" and sha256(data).hexdigest()==digest,"changed sample")
            tile = display.crop((476,27,706,97)).resize((460,140),Image.Resampling.NEAREST)
        top = 174+257*j
        label(d,786,top-39,"Feedback mark" if j else "Appended example",29,MUTED,bold=True)
        image.paste(tile,(786,top))
        preview.append(dict(sample=row["i"],field=field,image=digest))
    image.save(folder/"Thumbnail.jpg",quality=94,subsampling=0)
    return dict(display=preview)


def export(run,speed=1.5):
    from . import grid_audit
    meta = json.loads((run/"meta.json").read_text())
    lab = run.parent.parent
    require(meta.get("completed") and meta.get("grid") and meta.get("settled")
            and meta["hidden"]==32768 and meta["wiring"]==101
            and meta["binary"]==film.digest(lab/"09/echo-stop"),"expected a complete E13 recording")
    for key in ("V64",*grid.ARMS):
        require(film.digest(run/(key+".nvm"))==meta["checkpoints"][key],f"changed checkpoint {key}")
    state,carry,known = grid_audit.ancestry(lab,run.name,meta)
    actions = film.lines(run/"actions.jsonl","t")
    rows = film.lines(run/"journal.jsonl","decided")
    device = grid_audit.device(actions,rows,meta["clock"])
    proof = own.camera_evidence(run,meta,rows,actions)
    texts = grid_audit.stable(run,meta,rows,known)
    stable = film.digest(run/"stable.jsonl")
    require(stable==meta["hashes"]["stable.jsonl"],"changed display log")
    marks = marker_evidence(run,meta,device["windows"],texts)
    incomplete = run/"incomplete.jsonl"
    lesson.render(run,meta,speed,lambda rows,m: validate(rows,m,state,carry,texts),Layout,editions,thumbnail,
                  lesson=True,field=True,spacing=False,grid=True,settled=meta["settled"],
                  taps=device["taps"],camera_key_effects=proof,camera_marks=marks,stable_sha256=stable,
                  reference_journal=meta["reference_journal"],
                  incomplete_sha256=film.digest(incomplete) if incomplete.exists() else None,
                  hidden=meta["hidden"],wiring=meta["wiring"],parent_journal=meta["parent_journal"],
                  checkpoints=meta["checkpoints"],practice_cues=PRACTICE,
                  controls="Own replies are ordered a then d. Spaces are unscored, one space then two.",
                  observation="Physical and observed both refer to the guest image at captured.",
                  teaching="Group and step start at zero. Steps zero, two and four are unaided. "
                           "Marks refer to the preceding unaided response. Reply indices start at zero.",
                  model_offsets_us=dict(lesson=[0,300,600,620,720,8000],blind=[300,620,720,8000],
                                        free=[10000,42000,42440]),
                  activity="Distinct IDs from 1156 through 33923. The active fraction uses the union "
                           "of by_readout and after_readout. Readout time is relative to window start.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    args = parser.parse_args()
    export(args.run.resolve())
