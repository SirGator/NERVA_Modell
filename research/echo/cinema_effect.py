"""E7b retrospective film. Run python3 -m echo.cinema_effect E7_RUN EFFECT_RUN."""
import argparse
from bisect import bisect_right
from dataclasses import asdict, dataclass
import gzip
import json
from math import sqrt
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

from . import cinema, cinema_command, effect
from .cinema import BG, BLUE, GOLD, GRID, LILAC, MINT, MUTED, PANEL, WHITE, label
from .cinema_command import DIRECTORIES, PRACTICE, SNAPSHOTS
from .effect_score import ACTIVE, SIZE, WORDS, overlap

FPS = 10
END_FRAMES = 10 * FPS
MAP_MAX = 8
LEAD = effect.OBSERVE - effect.SAMPLE


@dataclass(frozen=True)
class View:
    """Only indices already available at this E7 camera exposure. Row IDs start at 160."""
    phase: str
    trial: int | None
    choice: int | None
    enter: int | None
    response: int | None
    scored: int
    action: int


def chronological(raw, rows):
    """Use actual learning traces, never the later frozen repeats of familiar views."""
    trace = raw["training"] + raw["tests"]["var"]
    prior = None
    for row, item in zip(rows[PRACTICE:], trace, strict=True):
        f = item["forecast"]
        if (row["i"] != item["row"] or row["net"] != item["motor"]
                or row["port"] != f["copy"] or len(f["drive"]) != SIZE
                or min(f["drive"]) < 0 or max(f["drive"]) > MAP_MAX
                or item["sent_ns"] > item["received_ns"]):
            raise ValueError("Inconsistent motor or effect record")
        if prior and (prior["received_ns"] >= item["sent_ns"]
                      or f["observed"] - prior["forecast"]["at"] != LEAD):
            raise ValueError("Forecast did not precede the following observation")
        prior = item
    return {item["row"]: item["forecast"] for item in trace}


def timeline(marks, rows, actions):
    """The camera clock governs disclosure. Repeated frames retain the preceding view."""
    starts = [r["t"] for r in rows[PRACTICE:]]
    phases = [(i, phase) for i,a in enumerate(actions) for phase, name in SNAPSHOTS.items()
              if a["type"] == "snapshot" and a["values"] == [name]]
    if [p for _,p in phases] != list(DIRECTORIES):
        raise ValueError("Missing or out-of-order terminal restore")
    first = next(i for i,m in enumerate(marks) if m.captured >= starts[0])
    views = []
    enter = None
    observed_trials = set()
    last = PRACTICE-1
    for mark in marks[first:]:
        phase = next(p for i,p in reversed(phases) if i <= mark.action)
        begun = rows[PRACTICE - 1 + bisect_right(starts, mark.captured)]
        trial = begun["trial"] if begun["phase"] == phase else None
        row = rows[mark.sample]
        if mark.sample != last:
            if mark.sample != last+1 or row["decided"] > mark.captured or row["phase"] != phase:
                raise ValueError("Early or skipped decision")
            last = mark.sample
            if row["sent"] == "ret":
                enter = last
        if enter is not None and rows[enter]["phase"] != phase:
            enter = None
        response = None
        if enter is not None and last > enter:
            response = enter+1
            r = rows[response]
            if (r["trial"] != rows[enter]["trial"] or r["phase"] != phase or r["copy"] != 26
                    or r["decided"] > mark.captured or r["decided"] <= rows[enter]["captured"]
                    or len(r["net"]["active"]) != ACTIVE):
                raise ValueError("Missing or premature post-Enter observation")
            # This film reports only the frozen transfer test. Each block needs all four images.
            if phase == "var":
                observed_trials.add(r["trial"])
        choice = last if (row["phase"], row["trial"]) == (phase, trial) else None
        views.append(View(phase, trial, choice, enter, response, len(observed_trials)//4, mark.action))
    if last != len(rows)-1:
        raise ValueError("Missing last decision")
    return first, views


def rgb(value):
    return tuple(bytes.fromhex(value[1:]))


def tint(value):
    return tuple(round(a+(b-a)*sqrt(value/MAP_MAX)) for a,b in zip(rgb(BG), rgb(LILAC)))


def retina(draw, x, y, side, sign, *, vector=None, active=None, placeholder=None):
    """Preserve both 24 × 24 layers, including conflicts in their spatial projection."""
    d = side//24
    draw.rectangle((x,y,x+side,y+side), BG, outline=GRID)
    if placeholder:
        label(draw, x+side//2, y+side//2, placeholder, 18, MUTED, anchor="mm")
        return
    if side >= 144:
        for i in range(1,4):
            t = i*6*d
            draw.line((x+t,y,x+t,y+side), GRID)
            draw.line((x,y+t,x+side,y+t), GRID)
    offset = 576*sign
    if active is not None:
        pixels = ((i-offset, MINT) for i in active if offset <= i < offset+576)
    else:
        pixels = ((i,tint(v)) for i,v in enumerate(vector[offset:offset+576]) if v)
    for i, color in pixels:
        a, b = x+i%24*d, y+i//24*d
        draw.rectangle((a,b,a+d-1,b+d-1), color)


def keyname(key):
    return "Silence" if key is None else "Enter" if key == "ret" else key.upper()


def device(actions, index):
    event = actions[index]
    if event["type"] == "snapshot":
        return "Lab  ·  Restore terminal", GOLD
    key = event if event["values"] else actions[index-1]
    command = " + ".join(keyname(k) for k in key["values"])
    neural = event["origin"] == "neuronal"
    verb = "down" if event["values"] else "released"
    return f"{'Network' if neural else 'Lab'}  ·  {command} {verb}", MINT if neural else GOLD


def recorded(folder, effects):
    """Revalidate camera, input hashes, model state, forecasts, action log and frozen scores."""
    effect.verify(folder, effects, folder.parent/"echo-effect", folder.parent/"echo")
    meta = json.loads((folder/"meta.json").read_bytes())
    rows = cinema.lines(folder/"journal.jsonl", "t")
    actions = cinema.lines(folder/"actions.jsonl", "t")
    cinema_command.validate(rows, actions, meta["layout"])
    marks = cinema.timeline(cinema.lines(folder/"clock.jsonl", "captured"), rows, actions)
    first, views = timeline(marks, rows, actions)
    with gzip.open(effects/(effect.PRIMARY+".json.gz")) as stream:
        forecasts = chronological(json.load(stream), rows)
    results = json.loads((effects/"results.json").read_bytes())
    scores = {name:results["conditions"][name]["scores"]["var"] for name in (effect.PRIMARY, "n0")}
    for test in scores.values():
        if not test["complete"] or views[-1].scored != len(test["blocks"]):
            raise ValueError("Incomplete transfer comparison")
        for number, block in enumerate(test["blocks"], 1):
            reveal = next(view for view in views if view.scored == number)
            if reveal.response != max(t["observation_row"] for t in block["trials"]):
                raise ValueError("Transfer result released before all responses")
    source = cinema.probe(folder/"guest.mp4",len(marks),FPS,cinema.SCREEN[2:])
    if source["sha256"] != meta["hashes"]["guest.mp4"]:
        raise ValueError("Changed E7 camera recording")
    return first, marks[first:], views, Layout(meta, rows, actions, forecasts, scores)


class Layout:
    def __init__(self, meta, rows, actions, forecasts, scores):
        self.meta, self.rows, self.actions = meta, rows, actions
        self.forecasts = forecasts
        self.primary, self.baseline = scores[effect.PRIMARY], scores["n0"]

    def panel(self, view):
        im = Image.new("RGB", cinema.SIZE, BG)
        d = ImageDraw.Draw(im)
        label(d,32,42,"NERVA",32,MINT,bold=True)
        label(d,172,42,"E7b    /    Forecasting visual change",32,bold=True)
        label(d,1886,42,"OFFLINE REPLAY     •     Aligned to the E7 recording",23,LILAC,
              bold=True,anchor="rm")
        d.line((32,77,1888,77),GRID,2)
        label(d,32,105,f"E7    /    Guest {self.meta['seed']}    ·    {self.meta['layout']} layout",21,
              MUTED,bold=True)
        trial = "Restoring" if view.trial is None else f"Trial {view.trial+1} of 8"
        label(d,448,105,f"{DIRECTORIES[view.phase]}    ·    {trial}",21,bold=True)
        text, ink = device(self.actions, view.action)
        label(d,1078,105,text,20,ink,bold=True,anchor="rm",limit=350)
        d.rectangle((1336,93,1888,932),PANEL)
        learning = view.phase != "var"
        label(d,1356,122,"Learning" if learning else "Frozen test",22,
              GOLD if learning else BLUE,bold=True)
        label(d,1868,122,"4,096 context cells",20,MUTED,anchor="rm")
        self.submission(d,view)
        self.decision(d,view)
        self.results(d,view)
        return im

    def submission(self,d,v):
        enter = self.rows[v.enter] if v.enter is not None else None
        forecast = self.forecasts[v.enter] if enter else None
        active = self.rows[v.response]["net"]["active"] if v.response is not None else None
        title = "Waiting for Enter"
        if enter:
            word = "".join(r["sent"] for r in self.rows[v.enter-enter["slot"]:v.enter] if r["sent"])
            title = f"Last Enter    /    {word}    ·    Trial {enter['trial']+1}"
        label(d,1356,170,title,26,bold=True)
        for x,title,ink in [(1481,"Forecast",LILAC),(1744,"Observed",MINT)]:
            label(d,x,218,title,23,ink,anchor="mm",bold=True)
        for sign, y in enumerate((253,515)):
            retina(d,1373,y,216,sign,vector=forecast["drive"] if forecast else None,
                   placeholder=None if forecast else "No submission")
            retina(d,1636,y,216,sign,active=active,placeholder=None if active else "Awaiting input")
            label(d,1612,y+108,("ON","OFF")[sign],15,MUTED,anchor="mm",bold=True)
        label(d,1612,492,"Positive contrast",17,MUTED,anchor="mm")
        label(d,1612,754,"Negative contrast",17,MUTED,anchor="mm")
        for x in range(160):
            d.line((1373+x,788,1373+x,800),tint(MAP_MAX*x/159))
        label(d,1544,795,"0 – 8",16,LILAC,bold=True)
        d.rectangle((1636,788,1649,801),MINT)
        label(d,1662,795,"Active channel",18,MINT)
        label(d,1481,828,"√ potential scale",17,MUTED,anchor="mm")
        label(d,1744,828,"Binary response",17,MUTED,anchor="mm")
        d.line((1356,852,1868,852),GRID)
        if active is not None:
            shared = overlap(forecast["drive"],active)
            label(d,1356,892,"Top 80 overlap  ·  ties shared",20,MUTED)
            label(d,1868,892,f"{shared:.1f} / {len(active)}",24,MINT,anchor="rm",bold=True)
        else:
            text = "Next observation pending" if forecast else "Maps update at each Enter decision"
            label(d,1612,892,text,21,MUTED,anchor="mm")

    def decision(self,d,v):
        d.rectangle((32,949,1312,1058),PANEL)
        row = self.rows[v.choice] if v.choice is not None else None
        forecast = self.forecasts[v.choice] if row else None
        label(d,50,976,"E7 motor choice",19,MUTED)
        label(d,50,1019,keyname(row["sent"]) if row else "Pending",27,MINT,bold=True)
        for i in range(6):
            x = 248+i*47
            past = row and i <= row["slot"]
            current = row and i == row["slot"]
            d.rounded_rectangle((x,964,x+40,1005),6,fill=BG,outline=MINT if current else GRID)
            value = cinema_command.symbol(self.rows[v.choice-row["slot"]+i]["sent"]) if past else "·"
            label(d,x+20,984,value,22,MINT if past else MUTED,anchor="mm",bold=True)
        label(d,248,1031,"↵  Enter       —  Silence",17,MUTED)
        label(d,560,976,"E7b forecast",19,LILAC,bold=True)
        if forecast:
            label(d,560,1006,f"Peak {max(forecast['drive']):.3f}",20)
            label(d,560,1033,f"Row {v.choice}",17,MUTED)
        for sign,x in enumerate((743,884)):
            if forecast:
                retina(d,x,956,96,sign,vector=forecast["drive"])
            else:
                d.rectangle((x,956,x+96,1052),BG,outline=GRID)
            label(d,x+117,1004,("ON","OFF")[sign],15,MUTED,anchor="mm",bold=True)
        label(d,1044,977,"Model time",18,MUTED)
        label(d,1044,1007,f"{forecast['at']:,} µs" if forecast else "Pending",22,WHITE,bold=True)
        detail = "End of input" if v.choice == len(self.rows)-1 else f"{LEAD} µs before next input"
        label(d,1044,1034,detail,17,MUTED)

    def results(self,d,v):
        d.rectangle((1336,949,1888,1058),PANEL)
        if v.phase != "var":
            label(d,1356,979,"The motor network stays frozen.",20,bold=True)
            label(d,1356,1022,"Only the visual predictor is learning.",20,MUTED)
            return
        label(d,1356,976,"Strict /var matches",20,bold=True)
        label(d,1356,1007,"Context cells",18,LILAC)
        label(d,1356,1035,"No context cells",18,MUTED)
        for i,x in enumerate((1678,1818)):
            label(d,x,976,f"Block {i+1}",17,MUTED,anchor="mm")
            for y,arm,ink in ((1007,self.primary,LILAC),(1035,self.baseline,MUTED)):
                # Do not even read the scores until all four responses are recorded.
                count = f"{arm['blocks'][i]['hits']} / 4" if i<v.scored else "Pending"
                label(d,x,y,count,19,ink,bold=True,anchor="mm")

    def endcard(self):
        im = Image.new("RGB",cinema.SIZE,BG)
        d = ImageDraw.Draw(im)
        label(d,70,72,"NERVA    /    E7b",30,MINT,bold=True)
        label(d,1850,72,f"END OF RECORDING    /    Guest {self.meta['seed']}",24,MUTED,
              anchor="rm",bold=True)
        d.line((70,114,1850,114),GRID,2)
        label(d,70,180,"Visual forecasts in /var",48,bold=True)
        label(d,70,252,"Each forecast competes against four observed responses in the same block.",29,MUTED)
        label(d,70,305,"A strict match means the true response has the highest summed potential, with no tie.",29,MUTED)
        for x,title,arm,ink in ((70,"4,096 context cells",self.primary,LILAC),
                                (970,"No context cells",self.baseline,BLUE)):
            d.rounded_rectangle((x,373,x+880,864),18,fill=PANEL)
            label(d,x+36,432,title,31,ink,bold=True)
            label(d,x+836,432,f"{arm['hits']} / 8",43,ink,anchor="rm",bold=True)
            for i,block in enumerate(arm["blocks"]):
                y = 538+i*109
                label(d,x+36,y,f"Block {i+1}",24,MUTED,bold=True)
                for j,word in enumerate(WORDS):
                    test = next(t for t in block["trials"] if t["word"]==word)
                    prediction = "tie" if len(test["leaders"])>1 else test["leaders"][0]
                    label(d,x+288+j*156,y,f"{word} → {prediction}",24,
                          MINT if test["hit"] else GOLD,bold=True,anchor="mm")
            d.line((x+36,727,x+844,727),GRID,2)
            label(d,x+36,793,"Mean overlap among top 80",26,MUTED)
            label(d,x+838,793,f"{arm['overlap']:.2f} / 80",33,WHITE,anchor="rm",bold=True)
        label(d,70,924,"Arrows link each submitted line to the response that scored highest.",26,MUTED)
        label(d,70,991,"The repeated trials share the same patterns. This test measures visual matching only.",28,
              bold=True)
        return im


def encode(source, movie, first, marks, views, layout):
    # The source MP4 can start at a nonzero timestamp. Align by decoded frame number.
    align = f"settb=1/{FPS},setpts=N"
    x,y = cinema.SCREEN[:2]
    graph = (f"[0:v]{align},format=yuv420p[panel];[1:v]trim=start_frame={first},{align}[guest];"
             f"[panel][guest]overlay={x}:{y}:eof_action=pass:repeatlast=0[out]")
    command = ["ffmpeg","-v","error","-nostdin","-n","-f","rawvideo","-pix_fmt","rgb24",
               "-video_size","1920x1080","-framerate",str(FPS),"-i","pipe:0","-threads","1","-i",source,
               "-filter_complex_threads","2","-filter_complex",graph,"-map","[out]","-c:v","libx264",
               "-threads","3","-crf","16","-preset","veryfast","-pix_fmt","yuv420p","-fps_mode",
               "passthrough","-movflags","+faststart",movie]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        previous = None
        for mark, view in zip(marks,views,strict=True):
            if view != previous:
                panel = layout.panel(view)
                previous = view
            label(ImageDraw.Draw(panel),1309,105,"E7  "+cinema.seconds(mark.captured-layout.meta["clock"]),
                  20,WHITE,anchor="rm",bold=True)
            encoder.stdin.write(panel.tobytes())
            ImageDraw.Draw(panel).rectangle((1095,84,1312,129),BG)
        end = layout.endcard().tobytes()
        for _ in range(END_FRAMES):
            encoder.stdin.write(end)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("E7b film encoding failed")


def fidelity(source, movie, first, length):
    """Check all camera frames against the exact crop. Omit only the results card."""
    x,y,w,h = cinema.SCREEN
    align = f"settb=1/{FPS},setpts=N"
    graph = (f"[0:v]trim=start_frame={first},{align}[a];"
             f"[1:v]trim=end_frame={length},crop={w}:{h}:{x}:{y},{align}[b];"
             "[a][b]ssim=stats_file=-")
    output = subprocess.check_output(["ffmpeg","-v","error","-nostdin","-threads","2","-i",source,
            "-threads","2","-i",movie,"-filter_complex_threads","2","-filter_complex",graph,
            "-f","null","-"],text=True)
    values = [float(line.split("All:")[1].split()[0]) for line in output.splitlines()]
    if len(values) != length or min(values)<0.999:
        raise ValueError(f"Check E7 guest alignment and fidelity ({len(values)} frames, {min(values)})")
    return dict(ssim_min=min(values),ssim_mean=sum(values)/length)


def guide(path, layout, views):
    anchors = [next(i for i,v in enumerate(views) if v.phase==key) for key in DIRECTORIES]+[len(views)]
    script = (
        ("This is an offline replay. The guest video follows the original E7 clock.",
         "The lab briefly shows one letter and erases it. The network makes six choices.",
         "The strip below the guest shows each choice and its visual forecast.",
         "The larger maps hold the forecast made when the network chose Enter.",
         "The green maps wait for the following observation. Purple shows predicted activity.",
         "Each map has 24 by 24 channels. ON and OFF encode opposite contrast changes.",
         "The predictor learns from recorded actions and visual changes. It cannot press keys."),
        ("The lab restores a terminal in /usr. The predictor keeps learning.",
         "The frozen motor network repeats its decisions from the original recording.",
         "The clocks differ. Forecasts are aligned to the recorded motor decisions.",
         "In model time each forecast precedes its next sensory input by 490 microseconds.",
         "The camera may already show the effect before the model processes it.",
         "Overlap counts shared channels among the strongest 80, sharing ties fairly.",
         "The transfer test will compare each Enter forecast with four responses."),
        ("The lab restores /var. The predictor now runs with learning frozen.",
         "Each block contains four submissions. The score waits for all four responses.",
         "Each response selects 80 channels. We sum the forecast over those channels.",
         "The actual response must beat all three alternatives. A tie earns no match.",
         "The control predictor has no extra context cells. Its motor choices are identical.",
         "Overlap and strict matching answer different questions.",
         "These results measure visual changes. They cannot establish command understanding."),
    )
    def stamp(frame):
        ms = frame*1000//FPS
        return f"00:{ms//60000:02d}:{ms//1000%60:02d},{ms%1000:03d}"
    captions = []
    for start, stop, lines in zip(anchors, anchors[1:], script):
        for j,text in enumerate(lines):
            a = start+(stop-start)*j//len(lines)
            b = start+(stop-start)*(j+1)//len(lines)
            captions.append(f"{len(captions)+1}\n{stamp(a)} --> {stamp(b)}\n{text}\n")
    (path/"Replay.en.srt").write_text("\n".join(captions))
    chapters = ("Learning in Home","Learning in /usr","Frozen transfer to /var","Measured comparison")
    summary = (f"NERVA E7b | Forecasting visual change | Guest {layout.meta['seed']}\n\n"
               "An offline forecast replay synchronized to the recorded E7 motor decisions. "
               "The first two directories use the original E7b learning trace. The /var trial "
               "uses the frozen predictor. Each Enter forecast is held until the next submission. "
               "The right-hand maps show the next encoded observation only after that E7 window "
               "has closed. The small maps cover every decision, including silence.\n\n")
    summary += "\n".join(f"{frame//FPS//60:02d}:{frame//FPS%60:02d} {title}"
                         for frame,title in zip(anchors,chapters,strict=True))
    (path/"Replay.txt").write_text(summary+"\n")


def export(folder,effects):
    destination = effects/"cinema"
    if destination.exists():
        raise FileExistsError(destination)
    first, marks, views, layout = recorded(folder,effects)
    source = folder/"guest.mp4"
    with TemporaryDirectory(dir=effects,prefix=".film-") as work:
        path = Path(work)
        movie = path/"Replay.mp4"
        encode(source,movie,first,marks,views,layout)
        info = cinema.probe(movie,len(views)+END_FRAMES,FPS,cinema.SIZE)
        info.update(fidelity(source,movie,first,len(views)))
        # Preview the first held-out observation, irrespective of how well it scored.
        thumbnail = next(i for i,v in enumerate(views) if v.phase=="var" and v.response is not None)
        subprocess.run(["ffmpeg","-v","error","-nostdin","-threads","1","-i",movie,"-vf",
                        f"select=eq(n\\,{thumbnail})","-frames:v","1","-threads","1",path/"Preview.png"],
                       check=True)
        guide(path,layout,views)
        info.update(guest=layout.meta["seed"], e7=layout.meta["hashes"], fps=FPS,
                    effect_sha256=cinema.digest(effects/"results.json"), first_source_frame=first,
                    thumbnail=thumbnail, camera_frames=len(views), endcard_frames=END_FRAMES,
                    lead_us=LEAD, branches=["training","tests.var"])
        timeline = [dict(frame=i,source_frame=first+i,captured=mark.captured,**asdict(view))
                    for i,(mark,view) in enumerate(zip(marks,views,strict=True))]
        cinema.write(path/"Timeline.json",dict(**info,frames=timeline))
        path.rename(destination)
    return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path,help="E7 terminal run, beside its echo and echo-effect builds")
    parser.add_argument("effects",type=Path,help="matching E7b archive without an existing cinema subdirectory")
    args = parser.parse_args()
    print(json.dumps(export(args.folder,args.effects)))
