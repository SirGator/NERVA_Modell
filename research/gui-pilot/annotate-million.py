"""Verifiziere die sichtbaren Zustände und ergänze die ungekürzte Aufnahme um Messwerte."""
import csv
import json
import statistics
import subprocess as sp
from pathlib import Path
import os
import sys
from PIL import Image

os.chdir(Path(sys.argv[1]).resolve())
def info(file):
    return json.loads(sp.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries",
         "stream=width,height,duration,nb_frames,r_frame_rate","-of","json",file]))["streams"][0]

def states(file):
    # Die Bildmitten der sieben Felder liegen bei (309+112*j,448).
    proc = sp.Popen(["ffmpeg","-v","error","-i",file,"-vf","crop=800:4:244:446",
                     "-pix_fmt","rgb24","-f","rawvideo","-"], stdout=sp.PIPE)
    frames, changes = 0, []
    while data := proc.stdout.read(800*4*3):
        assert len(data) == 800*4*3
        def rgb(j,dx):
            i = (1600+65+112*j+dx)*3
            return data[i:i+3]
        pos,goal = [],[]
        for j in range(7):
            r,g,b = rgb(j,0)
            if r>200 and r-g>65 and b<150:
                pos.append(j)
            r,g,b = rgb(j,42)
            if g>184 and g-r>24 and b>144:
                goal.append(j)
        if len(pos)==len(goal)==1:
            val = (pos[0],goal[0])
            if not changes or changes[-1][1]!=val:
                changes.append((frames/10,val))
        frames+=1
    assert proc.wait()==0
    return frames, changes

source = "desktop.mp4"
dest = "NERVA-1M-Debian13.mp4"
src = info(source)
assert (src["width"],src["height"],src["r_frame_rate"]) == (1280,800,"10/1")
length = float(src["duration"])
frames, changes = states(source)
print(src,changes,flush=True)
assert int(src["nb_frames"]) == frames
with open("trace.csv") as f:
    rows = list(csv.DictReader(f))
trials = [(3,0),(3,0),(3,6),(3,6),(3,5),(2,1),(4,5),(3,2),(3,1),(2,3),(4,3),(3,4)]
expected, offsets = [],[]
for ep,(x,g) in enumerate(trials):
    expected.append((x,g))
    for row in [r for r in rows if int(r["episode"])==ep]:
        step = int(row["step"])
        with Image.open(f"{ep:02}-{step:02}.ppm") as im:
            assert im.size == (64,64)
            cursor = [j for j in range(7) if im.getpixel((8+8*j,28)) == (255,113,72)]
            target = [j for j in range(7) if im.getpixel((5+8*j,28)) == (175,249,207)]
            assert (cursor,target)==([x],[g]), (ep,step,cursor,target)
        k = row["executed"]
        if ep >= 4:
            assert k == row["key"]
            assert all(int(row[key]) == 0 for key in ("weight_changes","formed","pruned"))
        if k != "none":
            nxt = max(0,min(6,x+{"a":-1,"d":1}[k]))
            if nxt != x:
                if ep < 4:
                    offsets.append(changes[len(expected)][0]-float(row["elapsed_s"]))
                expected.append((nxt,g))
                x = nxt
assert len(offsets) == 12
assert expected == [v for _,v in changes]
# Synchronisierung an den sichtbaren Reaktionen auf die Übungstasten.
offset = statistics.median(offsets)
assert max(abs(i-offset) for i in offsets) < 0.3
print("Sichtbare Stellungen geprüft. Zeitversatz",offset,flush=True)
def stamp(t):
    s,c=divmod(round(100*t),100)
    return f"0:{s//60:02}:{s%60:02}.{c:02}"
def de(x):
    return f"{x:,}".replace(",",".")
ass = """[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 912
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Label,Inter,19,&H00C9B2A0,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: Value,Inter,30,&H00FCF5F1,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: Green,Inter,30,&H00CFF9AF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
def line(a,b,style,x,y,text):
    global ass
    ass+=f"Dialogue: 0,{stamp(a)},{stamp(b)},{style},,0,0,0,,{{\\pos({x},{y})}}{text}\n"
cols = [36,412,606,825,1054]
for x,label in zip(cols, ["NERVA    /    DEBIAN 13","50-ms-Fenster","Kernsynapsen","Kernimpulse gesamt","Motorimpulse gesamt"]):
    line(0,length,"Label",x,822,label)
line(0,length,"Green",cols[0],853,"1 Mio. Verarbeitungszellen")
totals = [(0,[0,4000000,0,0])]
for i,r in enumerate(rows,1):
    _,_,c,m = totals[-1][1]
    totals.append((offset+float(r["elapsed_s"]),[i,int(r["core_synapses"]),c+int(r["core"]),m+int(r["motor"])]))
for (a,(t,s,c,m)),(b,_) in zip(totals,totals[1:]+[(length,[])]):
    for x,val in zip(cols[1:],[de(t),de(s),de(c),de(m)]):
        line(a,b,"Value",x,853,val)
Path("messwerte.ass").write_text(ass)
sp.run(["ffmpeg","-v","error","-nostdin","-n","-i",source,"-vf",
        "pad=1280:912:0:0:color=0x101926,drawbox=x=0:y=800:w=1280:h=2:color=0x334a60:t=fill,ass=messwerte.ass",
        "-c:v","libx264","-crf","22","-preset","slow","-threads","6","-pix_fmt","yuv420p","-movflags","+faststart",dest],check=True)
out=info(dest)
assert all(src[k]==out[k] for k in ("nb_frames","duration","r_frame_rate"))
assert states(dest) == (frames,changes)
print("Video geprüft",out)
