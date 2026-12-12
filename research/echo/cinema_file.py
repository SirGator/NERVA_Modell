"""Render archived F1 footage and captions locally. See cinema_file.md.

From research/ run python3 -B -m echo.cinema_file RUN [RUN ...]. Set NODE_PATH
to the directory containing @napi-rs/canvas 1.2.1 if it is installed separately.
"""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import subprocess
import tempfile
import textwrap

from PIL import Image, ImageDraw

from . import cinema, cinema_text, file_audit

HERE = Path(__file__).resolve().parent
REVIEW = "cinema_review.json"


def prepare(run, digest, start, count):
    """Create a blank edit sheet. Never infer task success from activity."""
    name = "Folder Listing" if run.name.endswith("contents") else "Folder Path"
    opened = run.name.startswith("open-")
    title = (f"What If the Instructions Are Already Open? A {name} Test" if opened else
             "Can NERVA Find a Desktop Task and List a Folder?" if name == "Folder Listing" else
             "Can NERVA Find a File and Show the Current Path?")
    # The reviewer can adjust both the suggested times and their text.
    cues = [[start + round((count-start)*k/7), ""] for k in range(1,7)]
    sheet = dict(guest_sha256=digest, title=title, result="", cues=cues)
    path = run/REVIEW
    with path.open("x") as out:
        json.dump(sheet,out,indent=2,ensure_ascii=False)
        out.write("\n")
    print("Review guest.mp4 and fill in the English result and frame captions in",path)


def captions(run, sheet, digest, start, count):
    if sheet["guest_sha256"] != digest:
        raise ValueError(f"{REVIEW} belongs to different camera footage")
    if not sheet["title"].strip() or not sheet["result"].strip() or len(sheet["cues"]) < 5:
        raise ValueError("Provide a reviewed English title, result and at least five captions")
    opened = run.name.startswith("open-")
    cues = [(0, "The experimenter opens a text editor. The network receives no images during setup."),
            (85, "The operator saves a plain text assignment as Aufgabe.txt on the Debian desktop."),
            (start, "Developmental test. The operator left the file open. NERVA now receives screen pixels."
             if opened else "Control passes to NERVA. The file is closed. Its contents are hidden from the network."),
            *sheet["cues"]]
    previous = -1
    for frame, text in cues:
        if type(frame) is not int or not previous < frame < count or not text.strip() or "\n" in text:
            raise ValueError(f"Expected ordered frame numbers and single-line captions in {REVIEW}")
        previous = frame
    return cues


def copywriting(folder, run, task, cues, frames, sheet):
    title, result = sheet["title"], sheet["result"]
    draft = []
    opened = run.name.startswith("open-")
    for edition, hz in (("Full", 10), ("Guide", 15)):
        # Vary playback speed without changing camera frame order or chapter anchors.
        marks = [(0,"External setup"), (cues[2][0],"Preopened file" if opened else "Closed file"),
                 (cues[4][0],"Neural activity and desktop actions"), (cues[-3][0],"Final attempts")]
        chapters = "\n".join(f"{frame//hz//60:02}:{frame//hz%60:02} {name}" for frame, name in marks)
        (folder/f"{edition}.chapters.txt").write_text(chapters+"\n")
        subtitles = []
        for j, ((frame, text), stop) in enumerate(zip(cues, [c[0] for c in cues[1:]]+[frames]), 1):
            t0 = cinema_text.timestamp(round(1000*frame/hz))
            t1 = cinema_text.timestamp(round(1000*stop/hz))
            subtitles.append(f"{j}\n{t0} --> {t1}\n"+textwrap.fill(text, 54)+"\n")
        (folder/f"{edition}.en.srt").write_text("\n".join(subtitles))
        task_type = ("This is a developmental test with the document already open. "
                     "It cannot establish independent navigation." if opened else
                     "The document is closed at handover. NERVA would have to find it first.")
        description = (
            f"An experimenter creates Aufgabe.txt in an offline Debian guest. The sentence reads “{task}” "
            f"{task_type}\n\n"
            f"The network runs outside the guest. After handover it receives a 64 × 64 grayscale view and "
            f"feedback on its actions. A fixed device adapter maps motor activity to keyboard and pointer "
            f"events. The title and annotations are for viewers only.\n\n"
            f"{result}\n\n"
            f"Each measurement spans 50 ms of model time. I means visual input, M means motor output and "
            f"C means action copy. The numbered regions are geometric partitions. The teal matrix shows "
            f"arrivals and the purple matrix counts synapses at the displayed snapshot step. Source "
            f"regions run down the rows. The lower plots show firing rates and absolute weight changes. "
            f"These are artificial network measurements.\n\n"
            f"The event strip distinguishes external setup from neural control. Pointer positions use "
            f"device coordinates. Resource values refer to the model process and the entire GPU. "
            f"Silent {hz/10:g}× playback keeps all {frames} frames in order. The clock follows the "
            f"recording. English annotations and captions included.\n\nChapters\n{chapters}")
        name = f"{title} | NERVA F1 • {edition}"
        draft.append(dict(edition=edition, title=name, description=description, language="en",
                          release="Pending owner approval", thumbnail="Thumbnail.jpg"))
        (folder/f"{edition}.txt").write_text(f"{name}\n\n{description}\n")
    cinema.write(folder/"Metadata.json", draft)


def thumbnail(run, folder):
    # The upper crop is the real document in Mousepad before handover. The
    # lower crops show the real outcome and instrumentation of the final frame.
    cover = Image.new("RGB", (1280,720), cinema.BG)
    d = ImageDraw.Draw(cover)
    opened = run.name.startswith("open-")
    path = run.name.endswith("location")
    cinema.label(d,42,49,"NERVA    /    FILE TEST",32,cinema.MINT,bold=True)
    label = "PREOPENED FILE" if opened else "CLOSED FILE"
    cinema.label(d,1237,49,label,30,cinema.GOLD,bold=True,anchor="rm")
    cinema.label(d,40,152,"Can it show the path?" if path else "Can it list the folder?",
                 99,cinema.WHITE,bold=True,limit=1200)
    with Image.open(run/"saved.png") as screen:
        cover.paste(screen.crop((0,81,640,113)).resize((1200,60), Image.Resampling.LANCZOS),(40,238))
    frame = subprocess.check_output(["ffmpeg","-v","error","-sseof","-0.1","-i",folder/"Full.mp4",
                                     "-frames:v","1","-pix_fmt","rgb24","-f","rawvideo","pipe:1"])
    final = Image.frombytes("RGB", (2560,1440), frame)
    cover.paste(final.crop((48,212,1328,1012)).resize((592,370), Image.Resampling.LANCZOS),(40,323))
    cover.paste(final.crop((1370,388,1962,758)),(648,323))
    cover.save(folder/"Thumbnail.jpg",quality=95,subsampling=0)


def render(run, work, folder, count):
    # Give the guest and the panel the same origin before compositing. Some
    # fragmented MP4s have a nonzero initial presentation timestamp.
    graph = ("[0:v]fps=10,settb=1/10,setpts=N,format=yuv420p[chart];"
             "[1:v]settb=1/10,setpts=N[vm];[chart][vm]overlay=48:212:shortest=1,"
             "drawtext=font=monospace:fontsize=32:fontcolor=0x0b2031:x=2220:y=64:"
             "text='%{pts\\:hms}',split[plain][short];"
             "[plain]drawtext=font=sans:fontsize=21:fontcolor=0x446174:"
             "x=2220:y=26:text='RECORDING   /   1×'[full];"
             "[short]settb=1/15,setpts=N,fps=15,drawtext=font=sans:fontsize=21:"
             "fontcolor=0x446174:x=2220:y=26:text='RECORDING   /   1.5×'[guide]")
    cmd = ["ffmpeg","-nostdin","-v","error","-n","-threads","2","-f","concat",
           "-safe","0","-i","panels.ffconcat","-threads","2","-i",run/"guest.mp4",
           "-filter_complex_threads","3","-filter_complex",graph]
    for name,hz in (("Full",10),("Guide",15)):
        cmd.extend(["-map",f"[{name.lower()}]","-c:v","libx264","-threads","4","-preset","veryfast",
                    "-crf","15","-pix_fmt","yuv420p","-enc_time_base",f"1:{hz}",
                    "-fps_mode","passthrough","-frames:v",str(count),"-movflags","+faststart",folder/(name+".mp4")])
    subprocess.run(cmd,cwd=work,check=True)
    films = {}
    for name,hz in (("Full",10),("Guide",15)):
        path = folder/(name+".mp4")
        info = cinema.probe(path,count,hz,(2560,1440))
        result = subprocess.check_output([
            "ffmpeg","-nostdin","-v","error","-threads","2","-i",run/"guest.mp4","-threads","2","-i",path,
            "-filter_complex_threads","2","-filter_complex",
            "[0:v]settb=1/10,setpts=N[s];[1:v]crop=1280:800:48:212,settb=1/10,setpts=N[t];"
            "[s][t]ssim=stats_file=-","-f","null","-"],text=True)
        scores = [float(line.split("All:")[1].split()[0]) for line in result.splitlines()]
        if len(scores)!=count or min(scores)<0.99:
            raise ValueError(f"{name} guest mismatch, minimum SSIM {min(scores)}")
        films[name] = dict(info,ssim_min=min(scores),ssim_mean=sum(scores)/count)
    return films


def export(run, *, prepare_only=False, verify=False):
    if run.name not in file_audit.ARMS:
        raise ValueError(f"Unknown F1 condition {run.name}")
    target = run / "cinema"
    if target.exists() and not (prepare_only or verify):
        raise FileExistsError(target)
    if verify and not target.is_dir():
        raise FileNotFoundError(target)
    clock = cinema.lines(run/"clock.jsonl","captured")
    actions = cinema.lines(run/"actions.jsonl","t")
    meta = json.loads((run/"meta.json").read_text())
    with tempfile.TemporaryDirectory(prefix=".edit-",dir=run) as temp:
        work = Path(temp)
        result, rows = file_audit.audit(run,work)
        task = f"Show the {run.name.split('-')[1]} of the current folder in the terminal."
        handover, = [j for j,a in enumerate(actions) if a["type"]=="handover"]
        frames = cinema.timeline(clock,rows,actions)
        start = next(i for i, f in enumerate(frames) if f.action >= handover)
        digest = result["camera"]["sha256"]
        if prepare_only:
            prepare(run,digest,start,len(frames))
            return
        review = run/REVIEW
        if not review.is_file():
            raise FileNotFoundError(f"No {review}. Run --prepare and review the recording first.")
        sheet = json.loads(review.read_text())
        cues = captions(run,sheet,digest,start,len(frames))
        events = [dict(external=a["origin"]=="extern",label=t,time=cinema.seconds(a["t"]-meta["clock"]))
                  for a,t in zip(actions,cinema.actions_text(actions))]
        plan = dict(task=task, open=meta["document"]["preopened"], handover=handover,
                    frames=[asdict(m) for m in frames],events=events,cues=cues)
        folder = work/"cinema"
        folder.mkdir()
        cinema.write(work/"edit.json", plan)
        cinema.write(folder/"Frames.json",plan["frames"])
        copywriting(folder,run,task,cues,len(frames),sheet)
        subprocess.run(["node",HERE/"cinema_file.cjs",run,work],check=True)
        videos = render(run,work,folder,len(frames))
        thumbnail(run,folder)
        sources = [HERE/name for name in ("cinema.py","cinema_text.py","cinema_file.py","cinema_file.cjs",
                                          "file_audit.py","../observatory/movie.cjs")]
        hashes = {p.name:cinema.digest(p) for p in sorted(folder.iterdir())}
        if verify:
            changes = [name for name,sha in hashes.items()
                       if not (target/name).is_file() or cinema.digest(target/name) != sha]
            if changes:
                raise ValueError(f"Export differs for {run.name}: {changes}")
            print(target, "reproduced", len(hashes), "files, identical SHA-256",flush=True)
            return
        cinema.write(folder/"Provenance.json",dict(
            measurement=result, binary=meta["binary"], iso=meta["iso"], revisions=meta["revisions"],
            review_sha256=cinema.digest(review),
            renderer={p.name:cinema.digest(p) for p in sources}, guest_box_xywh=[48,212,1280,800],
            frames="Zero based. Last sample, event and resource record shown. -1 means none. "
                   "Process and GPU samples appear at the next window start or the final exposure.",
            files=videos, sha256=hashes))
        folder.rename(target)
    print(target,videos,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path,nargs="+")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prepare",action="store_true",help="write an empty local editorial review")
    mode.add_argument("--verify",action="store_true",help="render again and compare all deliverables")
    args=parser.parse_args()
    for trial in args.run:
        export(trial.resolve(),prepare_only=args.prepare,verify=args.verify)
