"""E8 audit tests with synthetic RGB frames, device events and state forks."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from PIL import Image

from observatory import journal
from . import lesson_audit as audit
from .lesson import blind, units


def forks(dose):
    meta = dict(lesson=True,seed=7811,layout="normal",source="ai",model=audit.MODEL,digest=audit.DIGEST,
                units=[],checkpoints={},mislead=dose)
    rows, ends = [], {None:0}
    for pid,(arm,stage,phase,n,parent,child) in enumerate(units(dose),1):
        block = dict(arm=arm,stage=stage,phase=phase,start=len(rows),count=n,parent=parent,child=child,pid=pid)
        meta["units"].append(block)
        end = ends[parent]
        for j in range(n):
            net = dict(start=end+1,end=end+audit.WINDOW)
            rows.append(dict(i=len(rows),j=j,arm=arm,stage=stage,phase=phase,pid=pid,net=net))
            end = net["end"]
        if child:
            ends[child] = end
            meta["checkpoints"][child] = child
    meta["rows"] = len(rows)
    return meta, rows


def device_trial():
    row = dict(i=1,t=10,input_start=10,input_end=30,shown=60,shown_demo=70,seen=71,decided=80,
               captured=100,completed=110,sampled=120,feedback=dict(text="try a"),cue="x",
               example="a",sent="d",phase="lesson")
    events = []

    def tap(t,origin,*keys):
        for lag, values in enumerate((list(keys),[])):
            events.append(dict(t=t+lag,origin=origin,type="keys",values=values))

    for i,c in enumerate("try a"):
        tap(12+i*2,"teacher","spc" if c == " " else c)
    tap(32,"extern","ctrl","u")
    tap(40,"extern","x")
    tap(62,"demonstration","a")
    tap(82,"extern","ctrl","u")
    tap(86,"neuronal","d")
    tap(112,"extern","ctrl","u")
    return row,events


class LessonAuditTests(TestCase):
    def test_both_doses_have_sixteen_independent_blind_branches(self):
        for dose in (4,12):
            meta, rows = forks(dose)
            if dose == 4:
                del meta["mislead"]
            audit.check_units(meta,rows)
            self.assertEqual(len(meta["checkpoints"]),18)
            self.assertEqual(sum(r["phase"] == "blind" for r in rows),192)
            self.assertEqual(len(rows),532+dose)
            changed = deepcopy(meta)
            changed["units"][2]["pid"] = changed["units"][1]["pid"]
            with self.assertRaisesRegex(ValueError,"process boundary"):
                audit.check_units(changed,rows)
            changed = deepcopy(meta)
            changed["units"][3]["parent"] = "base"
            with self.assertRaisesRegex(ValueError,"process boundary"):
                audit.check_units(changed,rows)
            rows[44]["net"]["start"] += 12*audit.WINDOW
            with self.assertRaisesRegex(ValueError,"fork clock"):
                audit.check_units(meta,rows)
            meta["mislead"] = 8
            with self.assertRaisesRegex(ValueError,"settings"):
                audit.check_units(meta,rows)

    def test_no_example_or_teacher_in_a_probe(self):
        meta = dict(seed=7813,layout="reverse",units=[
            dict(arm="X",phase="blind",start=0,count=12)])
        rows = [dict(cue=cue,example=None,expected=audit.TARGET[cue],misleading=False,
                     feedback=None,reply_to=None) for cue in blind(7813)]
        audit.verify_schedule(meta,rows)
        for key,value in (("feedback",{}),("example","d"),("misleading",True),("reply_to",1)):
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,"stimulus policy"):
                audit.verify_schedule(meta,[dict(rows[0],**{key:value}),*rows[1:]])

    def test_feedback_requires_matching_prior_visible_reply_and_menu(self):
        f = dict(source="ai",selection="model",model=audit.MODEL,kind="correction",retry="x",
                 next_cue="x",text="look again one mark",
                 choices=["one mark matches a","look again one mark","try a for one mark"])
        self.assertEqual(audit.explanation("ai",f,{},"x","d",audit.TARGET),"x")
        with self.assertRaisesRegex(ValueError,"unoffered"):
            audit.explanation("ai",f,{},"x","a",audit.TARGET)
        with self.assertRaisesRegex(ValueError,"unoffered"):
            audit.explanation("ai",dict(f,text="try d"),{},"x","d",audit.TARGET)
        with self.assertRaisesRegex(ValueError,"unsafe"):
            audit.explanation("human",dict(f,text="ok\n",selection="manual"),{},"x","d",audit.TARGET)

    def test_timing_actor_and_key_boundaries(self):
        row, events = device_trial()
        result = audit.verify_actions(events,[row],0)
        self.assertEqual(result["taps"],dict(teacher=5,extern=4,demonstration=1,neuronal=1))
        for index,changes in ((0,dict(t=9)),(10,dict(t=28)),(12,dict(values=["d"])),
                              (16,dict(t=79)),(18,dict(origin="teacher")),(20,dict(t=109))):
            modified = deepcopy(events)
            modified[index].update(changes)
            with self.subTest(index=index),self.assertRaisesRegex(ValueError,"device timing"):
                audit.verify_actions(modified,[row],0)
        with self.assertRaisesRegex(ValueError,"unaccounted"):
            audit.verify_actions(events+events[-2:],[row],0)
        with self.assertRaisesRegex(ValueError,"missing press"):
            audit.verify_actions(events[:-1],[row],0)
        with self.assertRaisesRegex(ValueError,"chronology"):
            audit.verify_actions(events,[dict(row,input_end=row["shown"]+1)],0)

    def test_motor_readout_at_threshold_silence_and_spontaneous_choice(self):
        self.assertIsNone(audit.select([.25,.1],False))
        self.assertIsNone(audit.select([.8,.8],False))
        self.assertIsNone(audit.select([0.,0.],True))
        self.assertEqual(audit.select([.25,.1],True),0)
        with self.assertRaisesRegex(ValueError,"potential"):
            audit.select([float("nan"),1.],False)
        net = dict(start=1,drive=[.07,.03],choice=0)
        noise = dict(at=10001,drive=net["drive"],choice=0,arrivals=[[84,1],[9901,0]])
        row = dict(i=1,phase="free",net=net,port=0,sent="d",noise=noise)
        audit.verify_motor(row,"da")
        for changed in (dict(port=False),dict(sent="a"),dict(noise=dict(noise,at=1))):
            with self.assertRaisesRegex(ValueError,"motor decision"):
                audit.verify_motor(dict(row,**changed),"da")

    def test_stimulus_refractoriness_and_delayed_action_copy(self):
        views = [[1,3],[2,3],[2,4]]
        net = dict(start=1,views=views,active=[2,3],consequence=[1],
                   spikes=[[1,1],[1,3],[301,2],[601,4],[721,1153],[8001,1]])
        row = dict(net=net,phase="lesson",port=1,i=6)
        audit.check_spikes(row,views,[1])
        for extra in ([301,3],[601,2],[601,1152]):
            with self.assertRaisesRegex(ValueError,"spike timing"):
                audit.check_spikes(dict(row,net=dict(net,spikes=net["spikes"]+[extra])),views,[1])
        net["spikes"][4][0] = 610
        with self.assertRaisesRegex(ValueError,"spike timing"):
            audit.check_spikes(row,views,[1])

    def test_free_turn_can_select_an_action_without_current_noise(self):
        # The previous action anchor arrived 17,550 us before this sample.
        prior = dict(active=[],start=1,end=50000,spikes=[[42441,1152]])
        row = dict(phase="free",noise=dict(arrivals=[]),net=dict(start=50001))
        self.assertEqual(audit.independent_drive(row,[prior]),[3.924396188269928e-27,0.])
        self.assertEqual(audit.independent_drive(row,[]),[0.,0.])
        row["noise"]["arrivals"] = [[60001,1],[60001,1]]
        self.assertEqual(audit.independent_drive(row,[prior]),[3.924396188269928e-27,2.])
        # After a lesson the previous picture is too old for a binary32 residue.
        self.assertEqual(audit.potential({8001:[80.]},60001),0.)

    def test_blind_drive_from_input_weights_before_motor_and_effect(self):
        net = dict(start=1,spikes=[[301,34],[301,37],[721,1153],[8001,34]])
        row = dict(phase="blind",net=net)
        frozen = {(34,0):.25,(37,0):.75,(37,1):.5}
        self.assertEqual(audit.independent_drive(row,[],frozen),
                         [0.3678794503211975,0.18393972516059875])
        # An action selected after the readout cannot rescue a missing visual input.
        self.assertEqual(audit.independent_drive(row,[],{}),[0.,0.])

    def test_replay_never_feeds_an_answer_before_the_choice(self):
        calls = []
        row = dict(i=0,port=1,before="blank",after="blank",stimulus="x",demonstration="x",
                   answer="a",net={"choice":1})
        images = {k:k for k in ("blank","a","d","x")}

        def decide(*views):
            calls.append(views)
            return dict(choice=1,noise=None)

        def observe(effect):
            calls.append(effect)
            return dict(choice=1)

        audit.replay_turn(row,images,{"a":"a","d":"d"},"ad",decide,observe)
        self.assertEqual(calls,[("blank","blank","x","x"),"d"])
        with self.assertRaisesRegex(ValueError,"decision"):
            audit.replay_turn(dict(row,port=0),images,{},"ad",decide,observe)
        self.assertEqual(len(calls),3)

    def test_full_rgb_identity_and_wrapped_text(self):
        with TemporaryDirectory() as temp:
            images = {}
            for text in ("","a","d","ad","da"):
                picture = Image.new("RGB",(12,8))
                for i,key in enumerate((*text,None)):
                    line,col = divmod(1+i,3)
                    color = {"a":(240,10,20),"d":(10,20,240),None:(255,255,255)}[key]
                    picture.paste(color,(4*col,4*line,4*col+4,4*line+4))
                path = Path(temp)/("view-"+text+".ppm")
                picture.save(path)
                images[text] = path
            texts = {k:k for k in images}
            self.assertEqual(audit.glyph_grid(texts,images)["columns"],3)
            for x,y in ((0,0),(4,1),(0,5)):
                with Image.open(images["ad"]) as frame:
                    frame.putpixel((x,y),(10,240,20))
                    frame.save(Path(temp)/"changed.ppm")
                with self.assertRaisesRegex(ValueError,"RGB"):
                    audit.glyph_grid(texts,dict(images,ad=Path(temp)/"changed.ppm"))

    @patch("echo.lesson_audit.subprocess.check_output")
    def test_independent_reconstruction_of_new_synapses(self, inspect):
        net = dict(end=50000,spikes=[[301,34],[721,1153]],formed=1,removed=0,
                   increase=0,decrease=0,movement=0.)
        state = dict(next=50001,edges=[[audit.COPY+p,p,audit.f32(.1),False,10] for p in (0,1)])
        state["edges"].append([34,1,0.,True,10])
        inspect.return_value = journal.compact(state)
        self.assertEqual(audit.graph("echo","state",[net])["plastic"],1)
        state["edges"][-1][2] = .2
        inspect.return_value = journal.compact(state)
        with self.assertRaisesRegex(ValueError,"spike-derived"):
            audit.graph("echo","state",[net])
