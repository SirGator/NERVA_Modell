"""Private E15 films. Trace short practice branches and their separate frozen tests."""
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
from . import cinema_span as prior
from . import field_audit, fork
from .audit import require
from .cinema import BG, BLUE, GOLD, LILAC, MINT, MUTED, WHITE, label
from .cinema_text import timestamp

ARMS = ("Z",*fork.ARMS)
PRACTICE = tuple(fork.TRAIN)
TASK = {"A":"  g","B":" gl"}
PARENT = {"Z":"base","K":"base","F":"K","U":"a","V":"b",**{a:"K" for a in "ABab"},
          **{pair:pair[0] for pair in ("AB","BA","Ab","Ba","aB","bA","ab","ba","aa","bb")}}
FRESH = set(fork.FRESH)
GROUPS = {
    "Singles": {s for s in FRESH if len(s.strip())==1},
    "Doubles": {s for s in FRESH if len(s.strip())>1 and len(set(s.replace(" ","")))==1},
    "Mixed pairs": {s for s in FRESH if len(set(s.replace(" ","")))==2},
    "Exercises": set(PRACTICE),
    "Own keys": {"a","d"},
}
SCORE_ORDER = ("Singles","Doubles","Mixed pairs","All new","Exercises","Own keys",
               "One + same","One + mixed")
DIRECT = {"K","A","B","AB","BA","aB","bA"}


def title(arm):
    special = {"Z":"Initial state","K":"Four examples","U":"Repeat g after branch a",
               "V":"Repeat gl after branch b","F":"Two free actions"}
    if arm in special:
        return special[arm]
    return "  →  ".join(TASK[ch.upper()].strip()+(" with help" if ch.isupper() else " unaided")
                       for ch in arm)


def scores(rows):
    counts = {}
    for key,cues in GROUPS.items():
        answers = [r["expected"]==r["sent"] for r in rows if r["cue"] in cues]
        counts[key] = sum(answers),len(answers)
    single,same,mixed = (counts[k] for k in SCORE_ORDER[:3])
    for key,parts in (("All new",(single,same,mixed)),("One + same",(single,same)),
                      ("One + mixed",(single,mixed))):
        counts[key] = tuple(map(sum,zip(*parts,strict=True)))
    return counts


def roles(rows):
    """Use only the first physical answer on the correct branch for U and V."""
    parents,plan = {},{}
    for r in rows:
        arm,i,j = r["arm"],r["i"],r["j"]
        phase = r["phase"]
        origin = "base" if arm=="Z" else arm if phase=="blind" else PARENT[arm]
        role = phase
        previous = None
        if phase=="lesson":
            if arm=="K":
                cue = PRACTICE[j]
            elif arm in ("U","V"):
                previous = parents[PARENT[arm]]
                cue = previous["cue"]
            else:
                cue = TASK[arm[-1].upper()]
            expected = "a" if len(cue.strip())==1 else "d"
            show = arm in DIRECT or (previous is not None and previous["sent"]!=expected)
            require((r["cue"],r["expected"],r["example"])==(cue,expected,expected if show else None),
                    f"incorrect exercise or demonstration at {i}")
            if arm in ("a","b"):
                parents[arm] = r
            role = "example" if show else "unaided"
        plan[i] = dict(role=role,parent=origin,first_index=previous["i"] if previous else None)
    return plan


def check_scores(rows):
    require(set(ARMS)==set(PARENT) and len(ARMS)==19,"wrong E15 branches")
    require([len(g) for g in GROUPS.values()]==[12,12,12,6,2],"wrong cue groups")
    displays = set.union(*GROUPS.values())
    require(len(displays)==44 and len(FRESH)==36 and set("".join(FRESH))==set("fjos ")
            and PRACTICE[4:]==tuple(TASK.values()),"incorrect or overlapping displays")
    for arm in ARMS:
        blind = [r for r in rows if r["arm"]==arm and r["phase"]=="blind"]
        require(len(blind)==44 and {r["cue"] for r in blind}==displays,"incomplete test")
    roles(rows)


def packet(row,state,carry,outgoing,texts):
    net = row["net"]
    cue = row["cue"] or ""
    require((row["before"],row["after"],row["stimulus"],row["demonstration"],row["answer"])==
            (texts[""],texts[""],texts[cue],texts[cue+(row["example"] or "")],texts[row["sent"] or ""]),
            f"changed physical image at {row['i']}")
    require(bool(net["consequence"])==(row["answer"]!=texts[""]) and
            "observed" not in row and "observed_at" not in row,"unexpected observation")
    require(net["neurons"]==prior.START+prior.SIZE and net["synapses"]==2+3*prior.SIZE+sum(net["edges"]),
            "wrong population or wiring")
    prior.check_impulses(row,outgoing)
    following = field_audit.motor(row,state.edges,carry)
    if row["phase"]!="blind":
        state.advance(net)
    return following


def validate(rows,meta,texts,base):
    from . import fork_audit
    table = fork_audit.schedule(meta,rows)
    check_scores(rows)
    outgoing = field_audit.projection(prior.SIZE,meta["wiring"])
    state,carry = field_audit.Plasticity(),[]
    require(len(base)==32,"missing initial exploration")
    for j,r in enumerate(base):
        require((r["i"],r["arm"],r["phase"])==(j,"base","free"),"changed E14 start")
        carry = packet(r,state,carry,outgoing,texts)
    snapshots = {"base":(state,carry)}
    for block in meta["units"]:
        state,carry = deepcopy(snapshots[block["parent"]])
        start = block["start"]
        for r in rows[start:start+block["count"]]:
            if r["phase"]=="lesson" and r["arm"] in DIRECT:
                require(r["shown_demo"]-r["shown"]>=300_000,"short guest interval")
            carry = packet(r,state,carry,outgoing,texts)
        if block["child"]:
            snapshots[block["child"]] = (state,carry)
    return table


class Layout(prior.Layout):
    study = "E15"
    title = "Order   /   66,692 cells"
    question = "What changes after one more example?"
    intro = (
        ("Start at base", "E14 supplies a state after 32 free turns."),
        ("Two tasks", "Right-aligned g calls for a and gl calls for d."),
        ("Separate branches", "Each lesson resumes a named saved state."),
        ("Frozen tests", "Every test uses the same 44 displays."))

    def __init__(self,base,meta,rows,actions,table):
        super().__init__(base,meta,rows,actions,table)
        self.plan = roles(rows)

    def current(self,d,mark):
        if mark.seen<0:
            return super().current(d,mark)
        i = mark.seen
        row = self.rows[i]
        cue,arm,j = row["cue"],row["arm"],row["j"]
        free,training = row["phase"]=="free",row["phase"]=="lesson"
        origin = self.plan[i]["parent"]
        if free:
            tint = MINT
            heading = "F   /   Two free actions after restoring K"
            stage = f"Free turn {j+1} / 2"
            cards = own.free_cards(row,mark,self.meta)
        else:
            answer = (row["sent"] or "Silent") if mark.decided>=i else "…"
            tint = LILAC if training else BLUE
            state = "Learning" if training else "Frozen test"
            heading = f"{arm}   /   {title(arm)}   •   {state}"
            if training:
                stage = f"From {origin}   •   Turn {j+1} / {4 if arm=='K' else 1}"
            else:
                stage = f"State {origin}   •   Probe {j+1} / 44"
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
            label(d,1352,358,"Free choices after loading K",17,MUTED)
            choices = "   ".join(r["sent"] or "–" for r in block[-12:])
            label(d,1352,393,choices or "—",21,MINT,bold=True,limit=524)
            return
        label(d,1352,270,"· means one space",17,BLUE,bold=True)
        if training:
            ref = self.plan[i]["first_index"]
            if ref is not None:
                previous = self.rows[ref]["sent"] or "Silent"
                label(d,1880,270,f"Choice in {origin}   •   {previous}",17,GOLD,anchor="rm",bold=True)
            example = "   •   Example +600" if row["example"] else ""
            note = f"Model   •   Cue +300{example}   •   Read +620 µs"
            label(d,1352,309,note,19,WHITE,bold=True,limit=523)
            timing = ("Guest capture gap   •   %.1f ms" % ((row["shown_demo"]-row["shown"])/1000)
                      if row["example"] else "Guest   •   Cue only")
            label(d,1352,345,timing,18,LILAC if row["example"] else MUTED)
            note = ("Example after a miss" if row["example"] else "Previous choice was correct") if ref is not None else (
                "Scheduled example" if row["example"] else "Unaided choice")
            label(d,1352,390,note,18,WHITE,bold=True)
            return
        family = next(name for name,group in GROUPS.items() if cue in group)
        totals = scores(block)
        label(d,1880,270,family,17,BLUE,anchor="rm",bold=True)
        for k,key in enumerate(SCORE_ORDER):
            x,y = 1352+135*(k%4),302+64*(k//4)
            hits,total = totals[key]
            value = f"{hits} / {total}" if total else "—"
            active = family==key
            label(d,x,y,key,16,WHITE if active else MUTED,bold=active,limit=128)
            label(d,x,y+28,value,20,MINT,bold=True)


NOTES = {
    "Z": (
        "Z tests the saved E14 state after 32 free actions. Its weights stay frozen.",
        "One visible letter calls for a. Two call for d. The own keys a and d are copied.",
        "The new displays use f, j, o and s. A dot in the panel stands for one space.",
        "The lab checks the same 44 displays after each branch. Every test ends here."),
    "K": (
        "K adds four examples with g and l. This gives the later branches a shared start.",
        "The network chooses its own key and sees the result on a cleared line.",
        "The new letters appear alone, in repeated pairs and in mixed pairs.",
        "The exercise counter includes all six g and l displays, even before practice."),
    "A": (
        "A adds one example to K. The lab shows g in the third column and appends a.",
        "A capital A or B in a practice path means the lab showed an example.",
        "The example arrives 300 microseconds after the cue on the model clock.",
        "During testing the lab supplies only the cue. Does the response persist?"),
    "B": (
        "B starts again from K. The lab shows gl on the right and appends d.",
        "Each line spans three columns. A space can come before, between or after letters.",
        "Each new letter appears by itself on the left, in the centre and on the right.",
        "The two-letter displays use left, split and right positions."),
    "a": (
        "Branch a starts from K and shows the rightmost g without help.",
        "Lowercase letters in a path mean the lab left out the example.",
        "The teacher saves this first visible answer for a later choice about help.",
        "The network receives screen images. The counters are for viewers."),
    "b": (
        "Branch b starts from K and shows gl on the right without help.",
        "Its first visible answer will determine whether V gets an example.",
        "The first three counters track singles, repeated letters and mixed pairs.",
        "All new combines those three groups into 36 distinct displays."),
    "AB": (
        "AB resumes A and adds the gl example. The network has now seen both examples.",
        "The earlier test used a separate copy. Its answers do not change this network.",
        "One comparison adds the twelve singles to the twelve repeated pairs.",
        "The other adds the same singles to the twelve mixed pairs."),
    "BA": (
        "BA resumes B and adds the g example. This reverses the order used in AB.",
        "Compare these replies with AB on the same 44 displays.",
        "Either constant key scores 12 out of 24 in both comparisons.",
        "The report also tracks which correct answers were gained and lost."),
    "Ab": (
        "Ab resumes A and shows gl without help. Only the g example was visible.",
        "Compare Ab with AB. Both branches start this step from exactly the same state.",
        "A correct choice during a demonstration may disappear once the cue appears alone.",
        "Silence counts as a miss in each frozen test."),
    "Ba": (
        "Ba resumes B and shows g without help. Only the gl example was visible.",
        "Compare Ba with BA to see what happened without the second example.",
        "The large map follows cell ID order. Purple points fired by motor readout.",
        "Gold points fired later. White points fired in both periods."),
    "aB": (
        "aB resumes the unaided g turn and shows the gl example.",
        "Compare aB with Ba. Both paths show only the gl example.",
        "The map counts each of the 65,536 extra cells once per active window.",
        "Small maps show input changes for the cue, example and own key effect."),
    "bA": (
        "bA resumes the unaided gl turn and shows the g example.",
        "Compare bA with Ab. Both paths show only the g example.",
        "The motor bars show the most recent completed window.",
        "The upper cards reveal each new choice when the model releases it."),
    "ab": (
        "Both turns in ab are unaided. The g display comes first and gl follows.",
        "The model still sees the effect of its own action after each choice.",
        "The next branch will reverse the order with the same two exercises.",
        "The display sequence in each test stays fixed for this guest."),
    "ba": (
        "Both turns in ba are unaided. This time gl comes first and g follows.",
        "Compare ba with ab. Either order may favour the same key.",
        "The own key counter checks the responses to a and d separately.",
        "Questions about the meaning of letters need evidence beyond these tests."),
    "aa": (
        "aa gives the model the same rightmost g twice without an example.",
        "This repeat will serve as a comparison for U.",
        "The network returns to its saved state after the first unaided g turn.",
        "The model clock follows each restored state. Recording time keeps advancing."),
    "bb": (
        "bb gives the model the same right-aligned gl twice without an example.",
        "This repeat will serve as a comparison for V.",
        "The lab always tests the resulting state in a separate process.",
        "The next two branches use the first visible choice to decide on help."),
    "U": (
        "U repeats g from branch a. The teacher helps only after a wrong or silent answer.",
        "The first choice for this exercise comes from a, even after intervening tests.",
        "The guest adds no extra wait for a conditional example.",
        "Compare U with aa on the six exercises and the new letters."),
    "V": (
        "V repeats gl from branch b. The teacher checks the first visible response to gl.",
        "Any example still arrives at 600 microseconds on the model clock.",
        "The time between guest captures includes the actual key and display delays.",
        "Compare V with bb. Only the conditional rule can add help here."),
    "F": (
        "F gives the network two free turns from K. Both motors have equal noise rates.",
        "The model sees the results of its own keys. There are no exercises in those turns.",
        "The final frozen test checks the same 44 displays.",
        "Later checks after more free turns run separately from this recording."),
}


def captions(folder,name,frames,rows,hz):
    starts = {}
    for i,mark in enumerate(frames):
        if mark.seen>=0:
            starts.setdefault(rows[mark.seen]["arm"],i)
    require(list(starts)==list(NOTES)==list(ARMS),"missing practice branch or test")
    chapters,subtitles,overlay = [],[],[]
    for (arm,a),stop in zip(starts.items(),[*list(starts.values())[1:],len(frames)],strict=True):
        t = a//hz if chapters else 0
        chapters.append(f"{t//60:02}:{t%60:02} {arm}   /   {title(arm)}")
        notes = NOTES[arm]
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
    return dict(singles=count((c+"  "," "+c+" ","  "+c) for c in "fjos"),
                doubles=count((c+c+" ",c+" "+c," "+c+c) for c in "fjos"),
                mixed=count((a+b+" ",a+" "+b," "+a+b) for a,b in zip("fjos","josf",strict=True)))


def paired_changes(rows):
    """For each branch and reference retain exact differences in both directions."""
    hits = {arm:{r["cue"] for r in rows if r["phase"]=="blind" and r["arm"]==arm
                 and r["cue"] in FRESH and r["sent"]==r["expected"]} for arm in ARMS}
    return {arm:{ref:dict(gained=sorted(hits[arm]-hits[ref]),lost=sorted(hits[ref]-hits[arm]))
                 for ref in ARMS if ref!=arm} for arm in ARMS}


def editions(folder,frames,rows,meta,fps,speed):
    plan = roles(rows)
    results,report = {},[]
    pairs = paired_changes(rows)
    for arm in ARMS:
        blind = [r for r in rows if r["arm"]==arm and r["phase"]=="blind"]
        by_cue = {r["cue"]:r["sent"] for r in blind}
        counts = scores(blind)
        weighted = prior.balanced(counts)
        training = [r for r in rows if r["arm"]==arm and r["phase"]!="blind"]
        lesson_rows = [dict(i=r["i"],cue=r["cue"],example=r["example"],sent=r["sent"],
                            **plan[r["i"]]) for r in training]
        results[arm] = dict(immediate=counts,positions=positions(blind),balanced=weighted,
                            own=[by_cue[k] for k in "ad"],practised=[by_cue[c] for c in PRACTICE],
                            learning=lesson_rows,replies=by_cue,fresh_against=pairs[arm])
        if arm in ("U","V"):
            r, = training
            cue = r["cue"]
            first = rows[plan[r["i"]]["first_index"]]
            control = PARENT[arm]*2
            results[arm]["repeat"] = dict(first=first["sent"],example=r["example"],
                                          second=r["sent"],target=r["expected"],blind=by_cue[cue],
                                          control=control,control_blind=results[control]["replies"][cue])
        score = "  ".join(str(counts[k][0]) for k in SCORE_ORDER)
        report.append(f"{arm}   •   {score}   •   {weighted['total']}/48")
    film.write(folder/"Blind.json",results)
    activity = [dict(prior.metrics(r),arm=r["arm"],phase=r["phase"],j=r["j"],sent=r["sent"],
                     physical=r["answer"],observed=r["answer"],cue=r["cue"],example=r["example"],
                     host_gap_us=r["shown_demo"]-r["shown"] if r["example"] else None,
                     **plan[r["i"]]) for r in rows]
    film.write(folder/"Activity.json",activity)
    ab,ba = (results[k]["balanced"]["total"] for k in ("AB","BA"))
    gained,lost = len(pairs["BA"]["AB"]["gained"]),len(pairs["BA"]["AB"]["lost"])
    answer = []
    for name,factor in (("Full",1),("Guide",speed)):
        chapter_text = captions(folder,name,frames,rows,int(fps*factor))
        heading = (f"Which Example Comes Last? | NERVA E15 • {meta['layout'].title()} "
                   f"• {meta['seed']} • {name}")
        description = (
            "Does the order of two examples change the replies to new letters? This recording "
            "resumes a network with 66,692 cells and wiring seed 101 after the 32 free turns of "
            "E14. Z tests that starting point. K gives four examples with g and l. Each test "
            "uses a separate frozen copy. The next lesson loads a named saved state.\n\n"
            "After K the lab shows g or gl against the right edge of three columns. A dot "
            "in the panel represents one space. A and B mean the lab appends an example to g "
            "and gl respectively. Lowercase a and b denote the same exercises without examples. "
            "The network chooses its own key and sees its effect on a cleared line. A visible "
            "single letter calls for a and a pair calls for d. The own keys a and d are copied.\n\n"
            "AB and BA show both examples in opposite orders. Ab and bA show only the g "
            "example. aB and Ba show only the gl example. Neither ab nor ba uses examples. "
            "The controls aa and bb repeat an exercise without help. U and V repeat the exercise "
            "from a or b and add an example only after a wrong or silent first choice. "
            "F gives two free turns from K. Later checks after 60 free actions run offline.\n\n"
            "Each test has 44 displays. The new letters f, j, o and s appear alone, doubled "
            "and in mixed pairs fj, jo, os and sf. Each item has three positions. One comparison "
            "adds the twelve singles to the twelve doubles. The other adds the same singles to "
            "the twelve mixed pairs. Either constant key scores 12/24 in each comparison. "
            "Both must exceed 12 to pass. Silence counts as a miss.\n\n"
            f"AB scored {ab}/48 and BA scored {ba}/48. BA minus AB was {ba-ab:+d} points. "
            f"Across 36 distinct new displays BA gained {gained} correct replies against AB and "
            f"lost {lost}. The swap also changes the final exercise and example. This comparison "
            "concerns one recorded network.\n\n"
            "Rows give hits in panel order on singles, doubles, mixed pairs, all new displays, "
            "six exercises, own keys and the two comparisons. The final score adds both "
            "comparisons, counting each single twice.\n\n"
            + "\n".join(report) +
            "\n\nModel times are microseconds from window start. The cue arrives at 300, any "
            "example at 600 and motor readout at 620. A unique maximum must exceed 0.25. Free "
            "turns read both motors at 10,000 with a threshold of zero. For scheduled examples "
            "the guest waits an extra 300 milliseconds. U and V use the normal guest clock. "
            "The displayed capture gap includes device time.\n\n"
            "The large map follows cell ID order. Purple indicates firing by readout, gold later "
            "and white in both periods. Active counts each added cell once per completed window. "
            "Device cards count presses and releases. CPU and RAM refer to the model process. GPU "
            "and VRAM cover the device.\n\n"
            f"Silent {factor:g}× playback with all {len(frames):,} camera frames in order. "
            "English captions supplied.\n\nChapters\n"+chapter_text)
        (folder/f"{name}.txt").write_text(heading+"\n\n"+description)
        answer.append(dict(edition=name,title=heading,description=description,language="en",
                           release="Pending owner approval",thumbnail="Thumbnail.jpg"))
    return answer


def thumbnail(run,folder,rows):
    image = Image.new("RGB",(1280,720),BG)
    d = ImageDraw.Draw(image)
    label(d,48,70,"NERVA    /    DEBIAN LAB",31,MINT,bold=True)
    label(d,42,207,"Which",99,bold=True)
    label(d,42,330,"example",99,GOLD,bold=True)
    label(d,42,453,"comes last?",99,GOLD,bold=True)
    label(d,49,609,"AB or BA",38,MUTED)
    preview = []
    for j,arm in enumerate(("A","B")):
        row, = [r for r in rows if r["arm"]==arm and r["phase"]=="lesson"]
        digest = row["demonstration"]
        with Image.open(run/"frames"/(digest+".png")) as display:
            data = f"{display.width},{display.height}:".encode()+display.tobytes()
            require(display.mode=="RGB" and sha256(data).hexdigest()==digest,"changed sample")
            tile = display.crop((496,27,726,97)).resize((460,140),Image.Resampling.NEAREST)
        top = 174+257*j
        label(d,786,top-39,"B   /   Two letters" if j else "A   /   One letter",29,MUTED,bold=True)
        image.paste(tile,(786,top))
        preview.append(dict(sample=row["i"],field="demonstration",image=digest))
    image.save(folder/"Thumbnail.jpg",quality=94,subsampling=0)
    return dict(display=preview)


def export(run,speed=1.5):
    from . import fork_audit
    meta = json.loads((run/"meta.json").read_text())
    lab = run.parent.parent
    require(meta.get("completed") and meta.get("fork") and meta.get("settled")
            and meta["hidden"]==prior.SIZE and meta["wiring"]==101 and meta["lags"]==fork.LAGS
            and meta["binary"]==film.digest(lab/"14/echo-span"),"expected a complete E15 recording")
    for key in ("base",*fork.ARMS):
        require(film.digest(run/(key+".nvm"))==meta["checkpoints"][key],f"changed checkpoint {key}")
    parent = lab/"14"/run.name
    require(film.digest(parent/"base.nvm")==meta["checkpoints"]["base"] and
            film.digest(parent/"journal.jsonl")==meta["reference_journal"],"changed E14 calibration")
    with (parent/"journal.jsonl").open() as source:
        base = [json.loads(next(source)) for _ in range(32)]
    known = fork_audit.ancestry(lab,run.name,meta)
    actions = film.lines(run/"actions.jsonl","t")
    rows = film.lines(run/"journal.jsonl","decided")
    device = fork_audit.device(actions,rows,meta["clock"])
    proof = own.camera_evidence(run,meta,rows,actions)
    texts = fork_audit.stable(run,meta,rows,known)
    incomplete = run/"incomplete.jsonl"
    lesson.render(run,meta,speed,lambda rows,m: validate(rows,m,texts,base),Layout,editions,thumbnail,
                  lesson=True,field=True,spacing=True,fork=True,lags=fork.LAGS,settled=meta["settled"],
                  taps=device["taps"],camera_key_effects=proof,stable_sha256=meta["hashes"]["stable.jsonl"],
                  reference_journal=meta["reference_journal"],
                  incomplete_sha256=film.digest(incomplete) if incomplete.exists() else None,
                  hidden=meta["hidden"],wiring=meta["wiring"],
                  checkpoints=meta["checkpoints"],practice_cues=PRACTICE,
                  controls="Own replies are ordered a then d. Exercises follow the protocol order.",
                  observation="Physical and observed both refer to the guest image at captured.",
                  teaching="Indices start at zero. For U and V first_index names the earlier exercise. "
                           "Each parent identifies the loaded state. Guest capture gaps include device time.",
                  model_offsets_us=dict(lesson=[300,600,620,720,8000],blind=[300,620,720,8000],
                                        free=[10000,42000,42440]),
                  activity="Distinct IDs from 1156 through 66691. The active fraction uses the union "
                           "of by_readout and after_readout. Readout time is relative to window start.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    args = parser.parse_args()
    export(args.run.resolve())
