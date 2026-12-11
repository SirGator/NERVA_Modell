"""Decode the seven visible positions independently of the QMP trace."""
import json
import subprocess as sp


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
