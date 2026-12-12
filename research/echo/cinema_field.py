"""E9b. Private films of the live 16,384-cell field, with verified spike rasters."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import textwrap

from PIL import Image, ImageDraw

from . import cinema as film
from . import cinema_lesson as lesson
from . import cinema_mixed as video
from . import field, field_audit, mixed
from .audit import require
from .cinema import BG, GOLD, LILAC, MINT, MUTED, PANEL, WHITE, label
from .cinema_spacing import capture_ms
from .cinema_text import timestamp

START = field_audit.EXTRA
SIZE = field.HIDDEN
SIDE = 128
NOTES = {
    "base": ("Can more processing cells help a network learn from examples?",
             "The two motors have equal noise rates. The network sees its own keystrokes."),
    "wrong": ("The lab deliberately reverses the examples for x and xx.",
              "The red warning is for viewers. Only the screen images reach the visual inputs."),
    "x0": ("The first branch now sees x with a and xx with d.",
           "Each added cell receives signals from three fixed visual sensors.",
           "The small square at the right shows all 16,384 added cells in ID order."),
    "x5": ("Now one x shares two columns with a space. The dot marks that space.",
           "A frozen copy sees 56 test displays without examples.",
           "Purple dots fired by the motor readout. Gold dots fired later.",
           "White dots fired in both periods. Each active cell counts once.",
           "The 28 new displays use b, e, k and w alone and in pairs."),
    "x12": ("Learning resumes from the saved state. The test ran on a separate copy.",
            "The main test follows twelve single letters beside spaces.",
            "Mixed pairs contain two different letters, such as be and eb.",
            "A correct choice for one letter is a. Two letters call for d.",
            "Space-only controls have no score. Silence on a scored trial is a miss."),
    "y0": ("The second branch restores the state after the misleading examples.",
           "This branch starts with two letters. The number of examples stays the same.",
           "A cue can reach the motor cells directly or through an added cell."),
    "y5": ("The fifth padded single arrives after ten examples in this order.",
           "Both routes can reach a motor cell by 620 microseconds.",
           "Each test presents the cue alone. The weights stay fixed.",
           "The last completed window shows the visual changes and the added cells.",
           "The own-key tests check whether the circuit can still copy a and d."),
    "y12": ("The final block completes the same 24 examples with spaces.",
            "This test repeats the 56 displays in the same order.",
            "Each new display counts once, including twelve mixed pairs.",
            "The earlier set contains 24 displays. Its score stays separate.",
            "These are immediate tests. Other network sizes and later recall are checked offline."),
}


def readout(row):
    return 10_000 if row["phase"]=="free" else 620


def activity(row):
    """Sets of zero-based added-cell indices on either side of the actual motor sample."""
    net = row["net"]
    at = net["start"]+readout(row)
    early, late = set(),set()
    for t,cell in net["spikes"]:
        if cell>=START:
            require(cell<START+SIZE and net["start"]<=t<=net["end"], "invalid field event")
            (early if t<=at else late).add(cell-START)
    return early,late


def metrics(row):
    a,b = activity(row)
    return dict(i=row["i"],readout_us=readout(row),by_readout=len(a),after_readout=len(b),
                both=len(a&b),active=len(a|b),population=SIZE,fraction=len(a|b)/SIZE)


def raster(row):
    """One pixel per cell. The layout encodes identifier order, not anatomical position."""
    early,late = activity(row)
    image = Image.new("RGB",(SIDE,SIDE),BG)
    draw = ImageDraw.Draw(image)
    for cells,color in ((early-late,LILAC),(late-early,GOLD),(early&late,WHITE)):
        if cells:
            draw.point([(k%SIDE,k//SIDE) for k in cells],fill=color)
    return image


def validate(rows,meta):
    table = field_audit.schedule(meta,rows)
    require(SIZE==SIDE*SIDE and meta["lags"]==field.LAGS, "unexpected size or timing")
    answers = {**meta["templates"],meta["blank"]:None}
    outgoing = field_audit.projection(SIZE,meta["wiring"])
    snapshots = {None:(field_audit.Plasticity(),[])}
    for block in meta["units"]:
        phase,pos = block["phase"],block["start"]
        state,carry = deepcopy(snapshots[block["parent"]])
        for r in rows[pos:pos+block["count"]]:
            net = r["net"]
            require(r["before"]==r["after"]==meta["blank"] and not net["views"][0]
                    and (r["stimulus"]!=r["demonstration"])==(phase=="lesson")
                    and answers[r["answer"]]==r["sent"], "unexpected visual evidence")
            if phase=="lesson":
                require(capture_ms(r)>=field.LAGS[r["arm"]], "premature example")
            require(net["neurons"]==START+SIZE and net["synapses"]==2+3*SIZE+sum(net["edges"]),
                    "wrong wiring or population size")
            field_audit.check_impulses(r,net["views"],net["consequence"],outgoing)
            carry = field_audit.motor(r,state.edges,carry)
            if phase!="blind":
                state.advance(net)
        if block["child"]:
            snapshots[block["child"]] = (state,carry)
    return table


class Layout(video.Layout):
    study = "E9b"
    title = "Added cells   /   17,540 neurons"
    question = "Do more cells help learning?"
    arms = {**lesson.ARMS, "x0":"Single first   •   Plain examples", "y0":"Double first   •   Plain examples"}
    intro = (
        ("Visual input", "Three sensors feed each of 16,384 added cells."),
        ("Two motor cells", "The network can choose a, d or silence."),
        ("Two starting orders", "The lab shows x with a and xx with d."),
        ("Independent tests", "A frozen copy sees 56 cues without examples."))

    @staticmethod
    def prompt(row):
        if row["phase"]=="free":
            return lesson.feedback_line(row)
        gap = field.LAGS[row["arm"]]
        return f"Example {row['j']+1} / {12 if row['misleading'] else 24}", (
            f"Model gap {gap} µs   •   Captures {capture_ms(row):.1f} ms apart"), "Learning"

    def current(self,d,mark):
        if mark.seen<0 or self.rows[mark.seen]["arm"] in mixed.ARMS:
            return super().current(d,mark)
        lesson.Layout.current(self,d,mark)
        i = mark.seen+1
        if i<len(self.rows) and self.rows[i]["t"]<=mark.captured:
            label(d,245,105,f"Preparing input {i+1}",17,GOLD,limit=195)

    def panel(self,i):
        image = super().panel(i)
        if i<0:
            return image
        # The field replaces the empty feedback map. Keep both motor bars
        # and all visual, device and resource readings on their release clocks.
        row = self.rows[i]
        n = row["net"]
        d = ImageDraw.Draw(image)
        d.rectangle((1343,474,1894,670),fill=PANEL)
        label(d,1352,489,"Sensor maps",18,MUTED)
        label(d,1552,489,"ON",16,MINT,bold=True)
        label(d,1610,489,"OFF",16,GOLD,bold=True)
        for j,(key,cells) in enumerate(zip(("Cue","Example","Own effect"),
                                           (*n["views"][1:],n["consequence"]),strict=True)):
            x = 1352+113*j
            lesson.dots(d,x,511,cells)
            label(d,x+48,627,key,17,WHITE,anchor="mm")
        label(d,1790,489,"16,384 added cells",17,WHITE,anchor="mm")
        image.paste(raster(row),(1726,505))
        m = metrics(row)
        label(d,1352,655,f"By readout {m['by_readout']}",17,LILAC,bold=True)
        label(d,1551,655,f"Later {m['after_readout']}",17,GOLD,bold=True)
        label(d,1880,655,f"Active {m['fraction']:.2%}",17,WHITE,bold=True,anchor="rm")
        label(d,1604,684,f"+{readout(row):,} µs",17,MUTED,anchor="mm")
        return image


def captions(folder, name, frames, rows, hz):
    starts = {}
    for i,mark in enumerate(frames):
        if mark.seen>=0:
            r = rows[mark.seen]
            starts.setdefault((r["arm"],r["phase"]),i)
    require(list(starts)==[(a,p) for a,_,p,*_ in field.units()],"missing practice or test")
    headings = {"base":"Free exploration and misleading examples",
                "x0":"Single first · Plain examples", "y0":"Double first · Plain examples"}
    chapters, subtitles, overlay = [], [], []
    for ((arm,phase),a),stop in zip(starts.items(),[*list(starts.values())[1:],len(frames)],strict=True):
        if arm!="wrong" and phase!="blind":
            t = a//hz if chapters else 0
            heading = headings[arm] if arm in headings else video.checkpoint(arm)
            chapters.append(f"{t//60:02}:{t%60:02} {heading}")
        notes = NOTES[arm]
        if arm in mixed.ARMS:
            notes = notes[1:] if phase=="blind" else notes[:1]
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
    for arm in mixed.ARMS:
        tests = [r for r in rows if r["arm"]==arm and r["phase"]=="blind"]
        counts = video.scores(tests)
        controls = [next(r["sent"] for r in tests if r["cue"]==" "*n) for n in (1,2)]
        results[arm] = dict(immediate=counts,spaces=controls)
        line = "   •   ".join(f"{h}/{n}" for h,n in counts.values())
        report.append(arm+"   •   "+line+"   •   "+", ".join(v or "silent" for v in controls))
    film.write(folder/"Blind.json",results)
    answer = []
    for name,factor in (("Full",1),("Guide",speed)):
        chapter_text = captions(folder,name,frames,rows,int(fps*factor))
        title = (f"Do 16,384 More Cells Help? | NERVA E9b • {meta['layout'].title()} "
                 f"• {meta['seed']} • {name}")
        description = (
            "This Debian recording follows a network with 17,540 cells from its first spontaneous "
            "keystrokes. Each of the 16,384 added cells receives signals from three fixed visual "
            "sensors. Its connections to the motors can grow through experience. Wiring seed 91 "
            "sets the visual connections. Other sizes and wirings are checked offline.\n\n"
            "The 128 by 128 square shows added cells in ID order. Purple marks cells that fired "
            "by the motor readout, gold marks later activity and white marks both. The two counts "
            "can overlap. Active is the percentage of distinct added cells that fired in the "
            "completed window. The other three maps show changes in the cue, example and result.\n\n"
            "Free choices use a unique positive maximum at 10,000 µs. A tiny residual voltage can "
            "select a key even without a new noise pulse. In practice and tests the circuit reads "
            "both motors at 620 µs. Only a unique maximum above 0.25 sends a key. The network "
            "receives screen images and copies of its own actions. All scores are for viewers.\n\n"
            "After twelve misleading examples the lab restores that same state for both starting "
            "orders. Each branch sees 24 correct examples followed by 24 examples with spaces "
            "beside single letters. In x branches practice starts with a single x and in y branches "
            "with xx. The panel marks a typed space with a dot. The lab example appears in purple "
            "or red and the network’s choice in green. Each blind test runs on a separate frozen copy "
            "after five or twelve padded singles. Learning resumes from the saved state.\n\n"
            "For b, e, k and w the 28 new displays comprise twelve single letters, four repeated "
            "letters and twelve mixed pairs. The lab expects a for one letter and d for two. "
            "Silence counts as a miss. The first three scores add to the last score.\n\n"
            "Hits on singles, doubles, mixed pairs, earlier set, own keys and all 28 new displays. "
            "The last two responses are to one and two spaces. These controls have no target.\n"
            + "\n".join(report) +
            "\n\nThe main test follows twelve padded singles. Full transfer requires all 28 new "
            "displays correct across both guests, both starting orders and all wirings of a given "
            "size. This recording covers one guest and one wiring. Retention is checked offline. "
            "Device cards count presses and releases. CPU and RAM refer to the model process. GPU "
            "and VRAM cover the device.\n\n"
            f"Silent {factor:g}× playback with all {len(frames):,} camera frames in order. "
            "English captions supplied.\n\nChapters\n"+chapter_text)
        (folder/f"{name}.txt").write_text(title+"\n\n"+description)
        answer.append(dict(edition=name,title=title,description=description,language="en",
                           release="Pending owner approval",thumbnail="Thumbnail.jpg"))
    return answer


def thumbnail(run, folder, rows):
    # First blind mixed pair, independent of the selected key.
    row = next(r for r in rows if r["phase"]=="blind" and r["cue"] in mixed.MIXED)
    key = row["stimulus"]
    with Image.open(run/"frames"/(key+".png")) as display:
        data = f"{display.width},{display.height}:".encode()+display.tobytes()
        require(display.mode=="RGB" and sha256(data).hexdigest()==key,"changed probe image")
        strip = display.crop((0,27,780,97))
    image = Image.new("RGB",(1280,720),BG)
    d = ImageDraw.Draw(image)
    label(d,48,70,"NERVA    /    DEBIAN LAB",31,MINT,bold=True)
    label(d,42,224,"16,384",135,GOLD,bold=True)
    label(d,46,360,"more cells",90,bold=True,limit=620)
    label(d,49,478,"Do they help?",52,WHITE)
    d.rectangle((30,563,708,680),fill="black")
    image.paste(strip.crop((0,0,650,70)),(45,586))
    image.paste(raster(row).resize((512,512),Image.Resampling.NEAREST),(736,60))
    label(d,992,626,"Recorded activity",31,MUTED,anchor="mm")
    image.save(folder/"Thumbnail.jpg",quality=94,subsampling=0)
    return dict(sample=row["i"],field="stimulus",image=key,raster="same completed window")


def export(run, speed=1.5):
    meta = json.loads((run/"meta.json").read_text())
    require(meta.get("completed") and meta.get("lesson") and meta.get("field") and meta.get("spacing")
            and meta["hidden"]==SIZE and meta["wiring"]==field.WIRING and meta["source"]=="demonstration"
            and set(meta["checkpoints"])==set(field.ARMS), "expected a complete E9b recording")
    for key in field.ARMS:
        require(film.digest(run/(key+".nvm"))==meta["checkpoints"][key],f"changed checkpoint {key}")
    lesson.render(run,meta,speed,validate,Layout,editions,thumbnail,lesson=True,field=True,spacing=True,
                  hidden=SIZE,wiring=meta["wiring"],lags=meta["lags"],parent_journal=meta["parent_journal"],
                  calibration_journal=meta["calibration_journal"],checkpoints=meta["checkpoints"],
                  controls="Spaces are unscored. One space, then two.",
                  activity="Distinct IDs from 1156 through 17539. The active fraction uses the union "
                           "of by_readout and after_readout. Readout time is relative to window start.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    args = parser.parse_args()
    export(args.run.resolve())
