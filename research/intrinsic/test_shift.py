"""Small tests of the displaced observer's independent audit and the two guest designs."""
import itertools
import unittest
from unittest.mock import patch

import numpy as np
from . import edge_audit as edge, shift_audit as shift


class Shift(unittest.TestCase):
    def test_positions_cross_both_questions_and_pairs(self):
        lab=shift.lab
        self.assertCountEqual(((p,lab.canonical(q),lab.spaces(q)) for p,q in lab.CASES),
                              itertools.product((0,3),(43,44),range(4)))
        for p,q in lab.CASES:
            self.assertEqual(lab.TASKS[q]," "*lab.spaces(q)+lab.TASKS[lab.canonical(q)])
        for first in range(0,16,4):
            self.assertCountEqual([lab.spaces(q) for _,q in lab.CASES[first:first+4]],range(4))
        with self.assertRaises(ValueError):
            lab.spaces(51)

    def test_known_indentation_cannot_mask_a_typo(self):
        before=np.full((55,1280,3),255,np.uint8)
        before[7:18,4:18]=0
        x,bits=shift.lab.position(before.tobytes())
        after=np.roll(before,44,axis=1)
        y,copy=shift.lab.position(after.tobytes())
        self.assertEqual(y-x,44)
        self.assertTrue(np.array_equal(copy,bits))
        after[8,51]=255
        self.assertFalse(np.array_equal(shift.lab.position(after.tobytes())[1],bits))

    def test_multiple_offsets_and_no_wrap(self):
        image=np.array([[1,0,1,0,1],[0,0,0,0,0]],bool)
        templates=np.array([[1,0],[1,1]],bool)
        loc=shift.placements(image,templates,np.array([0,0]),np.array([2,3]),[np.arange(2)],2)
        self.assertEqual(loc,[dict(unit=0,offsets=[[-2,0]])])
        self.assertEqual(shift.placements(image,np.ones((1,1),bool),np.array([1]),np.array([0]),
                                         [np.arange(1)],2),[])

    def test_reject_incomplete_displacement_history(self):
        r=object.__new__(shift.Readout)
        r.y,r.x=np.array([0]),np.array([1])
        r.groups=[np.arange(1)]
        r.templates=np.array([[True]])
        r.weights=[{2:2,shift.course.P:2}]
        data=dict(displacement=dict(radius=64,gap=128,groups=[1],matches=[dict(unit=0,offsets=[[-1,1]])]),
                  binding=dict(learn=False,connected=True,units=1,hits=1,varying=1,contacts=2,changes=0,
                               confirmed=2,fired=[2],quiet=True))
        gray=np.array([[71,72,71]])
        self.assertTrue(r.observe(gray,data,False,True)["quiet"])
        data["displacement"]["matches"][0]["offsets"]=[[-1]]
        with self.assertRaisesRegex(ValueError,"locations"):
            r.observe(gray,data,False,True)

    def test_role_rubric_receives_the_recorded_task(self):
        rows=[dict(trial=2,episode=2,task=8 if i<9 else 48,slot=i) for i in range(17)]
        with patch.object(shift.score,"evaluate_pair",return_value={}) as check:
            result=shift.evaluate(None,rows,None,None,None)
        self.assertIs(check.call_args.args[1],rows)
        self.assertEqual(check.call_args.args[5:7],(("Brinx","Ymint"),40))
        self.assertEqual((result["task"],result["spaces"]),(48,2))
        rows[9]["task"]=44
        with self.assertRaisesRegex(ValueError,"original task"):
            shift.evaluate(None,rows,None,None,None)

    def test_edge_design_controls_the_sixth_letter(self):
        lab=edge.lab
        self.assertCountEqual(lab.CASES,itertools.product(range(6),(43,44)))
        self.assertTrue(all(len(a)==6 and len(b)==5 for a,b in lab.PAIRS))
        for i,j in ((0,3),(1,2),(4,7),(5,6)):
            (p,u),(q,v)=lab.CASES[i],lab.CASES[j]
            a,b=lab.PAIRS[p],lab.PAIRS[q]
            self.assertEqual((a[0][:-1],a[1],u),(b[0][:-1],b[1],v))
            self.assertNotEqual(a[0][-1],b[0][-1])

    def test_terminal_second_character_and_cursor(self):
        single={v:np.zeros((19,802,3),np.uint8) for v in "xy"}
        for n,line in enumerate(single.values()):
            line[:,151:161]=n+1
            line[:,161:171]=255
        pair=single["y"].copy()
        pair[:,161:171]=1
        self.assertIsNone(edge.prompt_letters(pair,single))
        pair[:,171:181]=255
        self.assertEqual(edge.prompt_letters(pair,single),"yx")
        self.assertEqual(edge.prompt_letters(single["y"],single),"y")
