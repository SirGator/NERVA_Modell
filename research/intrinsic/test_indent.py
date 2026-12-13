"""Checks on the paired change in the editor and the independent scoring view."""
import unittest
from unittest.mock import patch

import numpy as np
from . import indent_study as lab, indent_audit as audit


class Indent(unittest.TestCase):
    def test_exact_contrasts(self):
        for j in (0,3):
            self.assertCountEqual([q for index,q in lab.CASES if index==j],range(43,47))
        for q in (43,44):
            old=lab.TASKS[audit.canonical(q)]
            self.assertEqual(old[:4],"Type")
            self.assertEqual(lab.TASKS[q],"Give"+old[4:])
            self.assertEqual(lab.TASKS[q+2]," "+lab.TASKS[q])
            self.assertEqual(audit.canonical(q+2),audit.canonical(q))
        with self.assertRaises(ValueError):
            audit.canonical(42)

    def test_strict_pixel_comparison(self):
        a=np.full((800,1280),72,np.int16)
        a[90,1:4]=71
        b=a.copy()
        b[90,1:3]=72
        b[90,3]=70
        mask=np.zeros(a.size,bool)
        mask[90*1280+2]=True
        self.assertEqual(audit.compare_pixels(a,b,mask),dict(changed=3,binary=2,inside=1,left=[1,3]))
        b[135,1]=71
        with self.assertRaisesRegex(ValueError,"outside question"):
            audit.compare_pixels(a,b,mask)

    def test_real_calibration_and_unmodified_archive(self):
        bands=list(range(47))
        for j,(index,task) in enumerate(lab.CASES):
            rows=[dict(trial=j,episode=j,slot=i,task=task if i>=9 else 8) for i in range(17)]
            before=[dict(r) for r in rows]
            with patch.object(audit.score,"evaluate",return_value=dict(previous={})) as check:
                result=audit.evaluate(None,rows,None,None,bands)
            _,view,_,_,lines=check.call_args.args
            self.assertEqual((view[9]["episode"]//2,lines[view[9]["task"]]),(index,task))
            self.assertEqual((result["episode"],result["previous"]["episode"],result["task"]),(j,j,task))
            self.assertEqual(rows,before)
            self.assertEqual(bands,list(range(47)))
            rows[9]["task"]=audit.canonical(task)
            with self.assertRaisesRegex(ValueError,"original task history"):
                audit.evaluate(None,rows,None,None,bands)

    def test_previous_sensor_and_network_must_match(self):
        old=[dict(sensor=1,image=1,sent=[],executed=[],after=1,net=dict(bins=[])) for _ in range(272)]
        new=[dict(r) for r in old[:136]]
        from pathlib import Path
        with patch.object(audit,"archive",return_value=(None,{"arms":{"joined":{"primary":8}}},old)):
            new[8]["sensor"]=2
            with self.assertRaisesRegex(ValueError,"different history"):
                audit.compare(Path("H252"),new,None)
            new[8].update(sensor=1,net=dict(bins=[],changed=True))
            with self.assertRaisesRegex(ValueError,"different history"):
                audit.compare(Path("H252"),new,None)

    def test_mistyped_experiment_rejected(self):
        rows=[dict(i=111,task=46,image="bad"),dict(i=128,task=45,image="good")]
        with patch.object(audit.k,"images",return_value={"matching_task_band":1}), \
             patch.object(audit.k,"pixels",side_effect=[b"folde r",b"folder"]), \
             patch.object(audit.k,"BAND",slice(None)):
            with self.assertRaisesRegex(ValueError,r"inputs \[111\]"):
                audit.verified_screens(None,rows,{45:b"folder",46:b"folder"})
