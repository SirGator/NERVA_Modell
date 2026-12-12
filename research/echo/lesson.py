"""E8. Record a visual-only classroom, forks and independent blind probes."""
import argparse
from contextlib import contextmanager
import http.client
import json
import os
from pathlib import Path
import random
import subprocess
import tempfile
import time

from observatory import journal
from observatory.live import versions
from observatory.monitor import Resources
from observatory.rig import Device, Recorder, now, request, session, snapshot
from .audit import require
from .run import ROOT, BINARY
from .tutor import Tutor, MODEL, ANSWERS, safe_text

ARMS = "FDCIMXR"
CUES = ("x", "xx", "o", "oo", "a", "d")
TARGET = {**ANSWERS, "a":"a", "d":"d"}
DIGEST = "a8b0c51577010a279d933d14c2a8ab4b268079d44c5c8830c0a93900f1827c67"


def verified_model(port):
    client = http.client.HTTPConnection("127.0.0.1",port,timeout=10)
    try:
        client.request("GET","/api/tags")
        with client.getresponse() as res:
            require(res.status == 200,"no local teacher")
            entries = json.loads(res.read(65536))["models"]
        require([m["digest"] for m in entries if m["name"]==MODEL] == [DIGEST],
                "unexpected teacher build")
        return DIGEST
    finally:
        client.close()


@contextmanager
def process(binary, source, phase, save=None, *, lag=None, field=None, lead=None):
    """Two request/response pairs per action. No host label or port can be sent."""
    if phase not in ("free","floor","lesson","blind") or (phase == "blind") != (save is None):
        raise ValueError("invalid checkpoint or mode")
    if type(source) is int and phase not in ("free","floor"):
        raise ValueError("start with exploration")
    args = [binary,"--lesson","new" if type(source) is int else "resume",str(source),
            "learn" if phase == "lesson" else phase]
    if field is not None:
        count,wiring = field
        if type(count) is not int or count not in (0,256,1024,4096,16384,32768,65536,131072) or \
                type(wiring) is not int or not 0<=wiring<2**64:
            raise ValueError("invalid sensory projection")
        if type(source) is int:
            if phase!="free":
                raise ValueError("start a new field in free exploration")
            args[2:4] = ["field",str(source),str(count),str(wiring)]
        else:
            args[2] = "field-resume"
    if lead is not None:
        if (phase!="lesson" or field is None or lag is not None or type(lead) is not int
                or lead not in (300,700,999,1000,1200,3000)):
            raise ValueError("invalid feedback interval")
        args[-1:] = ["delay",str(lead)]
    if lag is not None:
        if phase!="lesson" or type(lag) is not int or lag not in (50,150,300,450,600):
            raise ValueError("invalid display interval")
        args[-1:] = ["spaced",str(lag)]
    if save is not None:
        args.append(save)
    with subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as proc:
        def exchange(**images):
            print(journal.compact({k:str(v) for k,v in images.items()}),file=proc.stdin,flush=True)
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError("interrupted lesson")
            return json.loads(line)

        def decide(before, after, cue, example):
            return exchange(before=before,after=after,cue=cue,example=example)

        def observe(answer):
            return exchange(answer=answer)
        try:
            yield decide, observe, proc.pid
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError("lesson failed")


def units(mislead=4):
    """Fork from named, immutable states. Blind branches never have a successor."""
    require(type(mislead) is int and mislead in (4,12),"unregistered misinformation dose")
    yield "base","calibration","free",32,None,"base"
    yield "base","before","blind",12,"base",None
    yield "wrong","mislead","lesson",mislead,"base","wrong"
    yield "wrong","before","blind",12,"wrong",None
    for arm in ARMS:
        if arm in "MX":
            yield arm,"training","free",2,"wrong",arm+"-free"
            yield arm,"training","lesson",10,arm+"-free",arm
        else:
            yield arm,"training","free" if arm == "F" else "lesson",12,"wrong",arm
        yield arm,"immediate","blind",12,arm,None
        yield arm,"interval","free",32,arm,arm+"-late"
        yield arm,"delayed","blind",12,arm+"-late",None


def blind(seed):
    rng = random.Random(seed)
    return [s for _ in range(2) for s in rng.sample(CUES,len(CUES))]


def alternate(arm, offset, j):
    pair = ("a","d") if arm == "R" else ("x","xx")
    return pair[(offset+j)%2]


def example_for(arm, cue, j, feedback):
    if arm in ("wrong","D","R") or arm in "MX" and j < 2:
        show = True
    else:
        show = arm in "CMX" and feedback is not None and feedback["retry"] == cue
    if not show:
        return None
    key = TARGET[cue]
    return ("d" if key == "a" else "a") if arm in ("wrong","R","X") else key


def teach(arm, turns, offset, source, port, perform):
    """The teacher is scoped to this practice call and sees only the displayed reply."""
    teacher = None
    interactive = 2 if arm in "MX" else 0
    if arm in "CIMX":
        teacher = Tutor("environment" if arm=="C" else source,port,misleading=arm=="X")
    feedback = None
    for j in range(turns):
        cue = feedback["next_cue"] if feedback else alternate(arm,offset,j)
        example = example_for(arm,cue,j,feedback)
        visible = perform(j,cue,example,feedback)
        if teacher and j >= interactive and j+1 < turns:
            feedback = teacher.review(cue,visible)


class Screen:
    """Only RGB and key presses on the private offline live desktop."""
    def __init__(self, stream, camera, folder, work, actions):
        self.stream, self.camera, self.folder, self.work = stream,camera,folder,work
        self.device = Device(stream,lambda e: print(journal.compact(e),file=actions,flush=True))
        self.templates = {}
        self.blank = None

    def grab(self, field):
        self.camera.check()
        path = self.work/(field+".ppm")
        request(self.stream,"screendump",filename=str(path))
        at = now()
        return path,at,journal.save_frame(self.folder,path)

    def write(self, text, origin):
        require(safe_text(text),"disallowed displayed text")
        for letter in text:
            self.device.tap(["spc" if letter==" " else letter],origin,.025)
        time.sleep(.105)

    def write_cue(self, cue):
        require(cue in CUES,"unexpected stimulus")
        self.write(cue,"extern")

    def clear(self):
        self.device.tap(["ctrl","u"],"extern",.035)
        time.sleep(.095)

    def empty(self):
        for _ in range(4):
            path,t,key = self.grab("before")
            if self.blank is None:
                self.blank = key
            if key == self.blank:
                return path,t,key
            time.sleep(.12)
        raise ValueError("blank input display changed")

    def turn(self, decide, observe, phase, cue, example, feedback, calibration, lag=None,
             *, sample_after_clear=False,hold_effect=False):
        free = phase == "free"
        require(free == (cue is None), "invalid exercise")
        require(not sample_after_clear or (free and not calibration),"invalid delayed observation")
        require(phase=="lesson" or (example is None and feedback is None),"teacher in probe")
        before,t,b = self.empty()
        after,end,a = before,t,b
        if feedback:
            self.write(feedback["text"],"teacher")
            after,end,a = self.grab("after")
            require(a != b,"missing explanation")
            time.sleep(.25)
            self.clear()
            self.empty()
        prompt,shown,c = before,t,b
        if cue:
            self.write_cue(cue)
            prompt,shown,c = self.grab("cue")
            require(c != b,"missing cue")
        demo,shown_demo,d = prompt,shown,c
        if example:
            require(example in ("a","d"),"unexpected example")
            if lag is not None:
                time.sleep(lag/1000)
            self.write(example,"demonstration")
            demo,shown_demo,d = self.grab("example")
            require(d != c,"missing example")
        seen = now()
        choice = decide(before,after,prompt,demo)
        decided = now()
        if cue:
            self.clear()
            self.empty()
        port = choice["choice"]
        sent = None if port is None else self.table[port]
        if sent:
            self.write(sent,"spontaneous" if free else "neuronal")
        else:
            time.sleep(.14)
        answer,captured,result = self.grab("answer")
        if calibration:
            require(result != b or sent is None,"missing spontaneous letter")
            require(result == b or sent is not None,"unexpected spontaneous letter")
            self.templates.setdefault(result,sent)
        require(result in self.templates or result==b, "unrecognized physical response")
        visible = self.templates.get(result)
        require(visible==sent,"displayed reply differs from motor action")
        observation = {}
        if hold_effect:
            time.sleep(.20)
        if sample_after_clear:
            # The physical key and its effect have already been recorded. Read
            # the real guest again after the normal clear, never a synthetic mask.
            if sent:
                self.clear()
            if hold_effect:
                time.sleep(.20)
            answer,at,image = self.empty()
            require(image==b and at>captured,"expected a fresh empty screen")
            observation = dict(observed_at=at,observed=image)
        net = observe(answer)
        completed = now()
        require(net["choice"]==port, "motor changed after exposure")
        if sent and not sample_after_clear:
            self.clear()
        record = dict(t=t,input_start=t,input_end=end,shown=shown,shown_demo=shown_demo,seen=seen,
                      decided=decided,captured=captured,completed=completed,port=port,sent=sent,
                      before=b,after=a,stimulus=c,demonstration=d,answer=result,net=net,**observation)
        if free:
            record["noise"] = choice["noise"]
        return record,visible


def run(state, folder, seed, layout, *, source="ai", port=19873, binary=BINARY, mislead=4):
    os.umask(0o077)
    schedule = list(units(mislead))
    require(layout in ("normal","reverse") and source in ("ai","environment","human"),
            "invalid wiring or teacher")
    require((state/"machine.qcow2").is_file() and not (state/"classroom.sha256").exists(),
            "use an isolated desktop lab without a dialogue channel")
    folder.mkdir(parents=True)
    (folder/"frames").mkdir()
    sources = ("echo/E8.md","echo/lesson.py","echo/tutor.py","examples/echo.rs",
               "examples/echo/lesson.rs","examples/echo/retina.rs","examples/echo/pulses.rs",
               "observatory/rig.py","Cargo.lock")
    if mislead == 12:
        sources += ("echo/E8b.md",)
    meta = dict(seed=seed,layout=layout,lesson=True,mislead=mislead,source=source,model=MODEL if source=="ai" else None,
                digest=verified_model(port) if source=="ai" else None,created=time.time(),
                iso=(state/"iso.sha256").read_text().split()[0],binary=journal.fingerprint(binary),
                revisions=versions(),sources={k:journal.fingerprint(ROOT/k) for k in sources},
                checkpoints={},units=[])
    def practice(arm,count,perform):
        teach(arm,count,int(layout=="reverse"),source,port,perform)
    record(state,folder,binary,meta,schedule,practice)


def record(state,folder,binary,meta,schedule,practice,*,screen_type=Screen,probes=blind,
           expected=TARGET.get,after_clear=(),hold_free=False):
    """Reuse the same isolated screen, release times and blind process boundary."""
    layout,seed = meta["layout"],meta["seed"]
    journal.store(folder/"meta.json",meta)
    with session(state/"qmp.sock",timeout=900) as stream, tempfile.TemporaryDirectory() as work, \
            (folder/"actions.jsonl").open("x") as actions, (folder/"journal.jsonl").open("x") as log:
        snapshot(stream,name="large")
        camera = Recorder(state,folder)
        screen = screen_type(stream,camera,folder,Path(work),actions)
        screen.table = "ad" if layout=="normal" else "da"
        screen.blank = meta.get("blank")
        screen.templates = dict(meta.get("templates",{}))
        i = 0
        with camera.capture():
            meta["clock"] = camera.start
            time.sleep(.8)
            try:
                for arm,stage,phase,count,parent,child in schedule:
                    initial = folder/(parent+".nvm") if parent else seed
                    if parent:
                        require(journal.fingerprint(initial)==meta["checkpoints"][parent],"parent changed")
                    save = folder/(child+".nvm") if child else None
                    lag = meta["lags"][arm] if phase=="lesson" and meta.get("spacing") else None
                    field = (meta["hidden"],meta["wiring"]) if meta.get("field") else None
                    lead = meta["lead"] if phase=="lesson" and meta.get("delay") else None
                    with process(binary,initial,phase,save,lag=lag,field=field,lead=lead) as (decide,observe,pid):
                        resources = Resources(pid)
                        meta["units"].append(dict(arm=arm,stage=stage,phase=phase,start=i,count=count,
                                                  parent=parent,child=child,pid=pid))

                        def perform(j,cue=None,example=None,feedback=None):
                            nonlocal i
                            result,visible = screen.turn(decide,observe,phase,cue,example,feedback,
                                                         stage=="calibration",lag,
                                                         sample_after_clear=phase=="free" and arm in after_clear,
                                                         hold_effect=phase=="free" and hold_free)
                            row = dict(i=i,j=j,arm=arm,stage=stage,phase=phase,pid=pid,cue=cue,
                                       example=example,feedback=feedback,expected=expected(cue),
                                       misleading=(phase=="lesson" and not meta.get("repeat")
                                                   and arm in ("wrong","X","R")),
                                       reply_to=i-1 if feedback else None,system=resources.read(),
                                       sampled=now(),**result)
                            print(journal.compact(row),file=log,flush=True)
                            i += 1
                            return visible

                        if phase == "lesson":
                            used = practice(arm,count,perform)
                            block = meta["units"][-1]
                            actual = i-block["start"]
                            require(actual==(count if used is None else used) and 0<actual<=count,
                                    "lesson length differs from observed activity")
                            block["count"] = actual
                        elif phase == "blind":
                            for j,cue in enumerate(probes(seed)):
                                perform(j,cue)
                        else:
                            for j in range(count):
                                perform(j)
                    if stage=="calibration":
                        require(set(screen.templates.values()) >= {"a","d"},"both ports need free experience")
                        meta["templates"] = screen.templates
                        meta["blank"] = screen.blank
                    if child:
                        meta["checkpoints"][child] = journal.fingerprint(save)
                    journal.store(folder/"meta.json",meta)
                    print(folder.name,i,arm,stage,phase,flush=True)
            finally:
                screen.device.release()
            time.sleep(.8)
    files = ("actions.jsonl","journal.jsonl","clock.jsonl","guest.mp4")
    if meta.get("stop") or meta.get("contrast") or meta.get("weave") or meta.get("grid") or meta.get("span"):
        files += ("stable.jsonl",)
    meta.update(completed=time.time(),rows=i,hashes={f:journal.fingerprint(folder/f) for f in files})
    journal.store(folder/"meta.json",meta)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state",type=Path)
    parser.add_argument("folder",type=Path)
    parser.add_argument("seed",type=int)
    parser.add_argument("layout",choices=("normal","reverse"))
    parser.add_argument("--source",choices=("ai","human","environment"),default="ai")
    parser.add_argument("--port",type=int,default=19873)
    parser.add_argument("--mislead",type=int,choices=(4,12),default=4)
    parser.add_argument("--binary",type=Path,default=BINARY)
    args = parser.parse_args()
    run(args.state.resolve(),args.folder.resolve(),args.seed,args.layout,source=args.source,
        port=args.port,binary=args.binary.resolve(),mislead=args.mislead)
