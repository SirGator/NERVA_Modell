"""Verifiziere die sichtbaren Zustände und ergänze die ungekürzte Aufnahme um Messwerte."""
import csv
import statistics
import subprocess as sp
from pathlib import Path
import os
import sys
from PIL import Image
from task_video import info, states

if not __debug__:
    raise RuntimeError("run without -O")
os.chdir(Path(sys.argv[1]).resolve())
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
