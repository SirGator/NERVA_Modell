"""Small controls for the crossed roles, independent state and terminal checks."""
import itertools
import unittest
from unittest.mock import patch

import numpy as np
from . import role_course as course, role_score as score, role_study as lab
from .follow_lines import STEP, digest


class Crossing(unittest.TestCase):
    def test_schedule(self):
        for arm in lab.TEST:
            entries=[(i,q,lab.desk.TRANSFER[i//2]) for a,i,_,_,q in lab.schedule() if a==arm]
            factors=[(q,pair[0][-1],pair[1][0].lower()) for i,q,pair in entries]
            self.assertCountEqual(factors,itertools.product((38,40),"xy","xy"))
            self.assertEqual([lab.desk.answer(pair,q) for i,q,pair in entries],list("yxyyxxyx"))
            self.assertEqual({name for pair in lab.desk.LESSON for name in pair} &
                             {name for _,_,pair in entries for name in pair},set())

    def test_full_field_check(self):
        check=course.Check()
        a=np.array([[71,72]],dtype=np.int16)
        b=np.array([[72,72]],dtype=np.int16)
        def step(x, event, units, hits, count, learn=True, fired=()):
            observed=dict(learn=learn,connected=not learn,varying=int(units==2),units=units,hits=hits,
                          contacts=units,confirmed=count,changes=int(event is not None),
                          fired=list(fired),quiet=False)
            check.observe(x,dict(local={"active":[1]},prediction={"optical":[] if event is None else [event]},
                                 binding=observed),learn,not learn)
        step(a,None,0,0,0)
        step(b,2,1,0,0)
        step(a,3,2,0,0)
        step(b,2,2,1,1)
        step(a,3,2,1,2,fired=[2])
        step(np.array([[72,71]]),None,2,1,2,False,[3])
        with self.assertRaisesRegex(ValueError,"independent"):
            step(np.array([[72,71]]),None,2,1,2,False,[2])

    def test_listing_rejects_replaced_originals(self):
        book=dict(home=[np.array([i]) for i in range(8)],
                  echo=np.zeros((STEP,3)),prompt=np.zeros((STEP,3)))
        first,last=np.arange(5),np.arange(5)+8
        screen=np.zeros((10*STEP,3))
        entries=[first,*book["home"],last]
        def check(data):
            with patch.object(course.visual,"words",side_effect=[data[::2],data[1::2]]):
                return course.listing(screen,book)
        self.assertIs(check(entries)[1],last)
        with self.assertRaisesRegex(ValueError,"old entries"):
            check([first,*reversed(book["home"]),last])

    def test_visual_and_motor_evidence_are_both_necessary(self):
        screen=np.zeros((10*STEP,3),np.uint8)
        text=np.array([42])
        result=screen.copy()
        result[3*STEP]=5
        a=np.arange(5)
        b=np.arange(5)+10
        letters={digest(result[3*STEP:4*STEP]):"y"}
        book=dict(prompt=screen[:STEP],typed=screen[:STEP],letters=letters)
        glyphs=[dict(x=digest(a[-1])),dict(y=digest(b[0]))]
        def run(keys,final):
            rows=[dict(i=i,trial=0,episode=0,slot=i,task=8 if i<9 else 38,image="start",after="start",
                       sent=[keys[i]] if i in keys else [],
                       net=dict(binding=dict(fired=[]),motor=[],quiet=dict(connected=False))) for i in range(17)]
            rows[-1]["after"]="end"
            with patch.object(score,"image",side_effect=lambda f,k:(text,final if k=="end" else screen)), \
                 patch.object(course,"listing",return_value=(a,b)):
                return score.evaluate(None,rows,book,glyphs,{38:text.tobytes()})
        valid={1:"l",2:"s",3:"ret",9:"y"}
        self.assertTrue(run(valid,result)["primary"])
        self.assertFalse(run(valid,screen)["primary"])
        self.assertFalse(run({9:"y"},result)["primary"])
        correction=run({**valid,10:"backspace",11:"y"},result)
        self.assertEqual(len(correction["corrections"]),1)
        self.assertFalse(correction["primary"])
