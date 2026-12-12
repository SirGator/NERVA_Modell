"""E9d. Independent timing boundaries, recurrent presynaptic updates and phase controls."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from . import delay, delay_audit as audit
from .marker_audit_test import fixture


class DelayAuditTests(TestCase):
    def test_schedule(self):
        for seed in (7811,7813):
            meta,rows = fixture(seed)
            config = dict(meta,delay=True,lead=1200)
            self.assertEqual(audit.schedule(config,rows),"ad" if seed==7811 else "da")
            for changes in (dict(delay=False),dict(lead=300),dict(lead=1000),dict(spacing=True)):
                with self.subTest(changes=changes),self.assertRaises(ValueError):
                    audit.schedule(dict(config,**changes),rows)
            rows[24]["example"] = "d"
            with self.assertRaises(ValueError):
                audit.schedule(config,rows)

    def test_refractory_boundary_is_inclusive_and_blocked_events_do_not_reset_it(self):
        views = [[7],[7,8],[7,8,9]]
        self.assertEqual(audit.LEADS,delay.LEADS)
        self.assertEqual(audit.sensory(views,300),[(0,7),(300,8),(600,9)])
        for lead in (700,999):
            self.assertEqual(audit.sensory(views,lead),[(0,7),(lead,8),(lead+300,7),(lead+300,9)])
        for lead in (1000,1200,3000):
            self.assertEqual(audit.sensory(views,lead),[(0,7),(lead,7),(lead,8),(lead+300,9)])
        for lead in (True,300.,301,0):
            with self.assertRaises(ValueError):
                audit.sensory(views,lead)

    def test_field_and_copy_times_are_relative_to_the_cue(self):
        outgoing = audit.field.projection(1,91)
        views = [[82,500],[82,500],[500,515]]
        spikes = [[1,82],[1,500],[11,1156],[1201,82],[1201,500],[1211,1156],
                  [1501,515],[1621,1153],[8901,82],[8901,500],[8911,1156]]
        net = dict(start=1,views=views,active=views[1],consequence=views[0],spikes=spikes)
        r = dict(net=net,i=1,phase="lesson",port=1,cue="x ",example="a",feedback=dict(text="p"))
        hidden = audit.check_impulses(r,views,views[0],outgoing,1200)
        self.assertEqual(hidden,[(11,1156),(1211,1156),(8911,1156)])
        trial, = audit.volleys([r],1200)
        self.assertEqual(trial["waves"]["cue"]["refractory"],0)
        self.assertEqual(trial["waves"]["example"]["refractory"],1)
        for i in (0,5,7,9):
            changed = deepcopy(r)
            changed["net"]["spikes"][i][0] -= 1
            with self.assertRaisesRegex(ValueError,"spike"):
                audit.check_impulses(changed,views,views[0],outgoing,1200)

    def test_second_emission_uses_weight_set_by_first_arrival(self):
        for source,t in ((82,0),(1156,10)):
            for confirmed in (True,False):
                state = audit.field.Plasticity()
                state.edges[source,1] = .5
                state.pending[source,1] = (1,confirmed)
                at = 50001+t
                next_weight = audit.update(.5,confirmed)
                impulses = {at+10:[.5],at+1210:[next_weight]}
                drive = audit.lesson.potential(impulses,51521)
                net = dict(start=50001,spikes=[[at,source],[at+1200,source]],drive=[0.,drive])
                r = dict(i=1,phase="lesson",net=net)
                result = audit.transmission(r,state,[],1200)
                self.assertEqual(result,dict(repeated_sources=1,changed_transmissions=1))
                self.assertEqual(state.edges,{(source,1):.5})
                self.assertEqual(state.pending,{(source,1):(1,confirmed)})
                stale = audit.lesson.potential({at+10:[.5],at+1210:[.5]},51521)
                net["drive"][1] = stale
                with self.assertRaisesRegex(ValueError,"readout"):
                    audit.motor(r,state,[],1200)

    def test_sample_includes_the_final_hidden_arrival_and_excludes_late_currents(self):
        state = audit.field.Plasticity()
        state.edges[1156,0] = .5
        state.edges[1157,0] = .75
        net = dict(start=1,spikes=[[1511,1156],[1512,1157],[1621,1152],[8901,1157]],drive=[.5,0.])
        r = dict(i=0,phase="lesson",net=net)
        self.assertEqual(audit.motor(r,state,[],1200),[])
        with self.assertRaisesRegex(ValueError,"readout"):
            audit.motor(r,state,[],1000)

    def test_blind_and_free_clocks_unchanged(self):
        state = audit.field.Plasticity()
        carry = [(0,1,.1)]
        with patch.object(audit.field,"motor",return_value=[]) as measure, \
                patch.object(audit.marker,"check_impulses",return_value=[]) as impulses:
            for phase in ("blind","free"):
                r = dict(phase=phase)
                audit.motor(r,state,carry,3000)
                measure.assert_called_with(r,state.edges,carry)
                audit.check_impulses(r,[[],[],[]],[],[],3000)
                impulses.assert_called_with(r,[[],[],[]],[],[])

    def test_control_aligns_only_lesson_spikes_without_hiding_different_choices(self):
        trial = dict(arm="N",phase="lesson",j=0,cue="xx",before="",after="",stimulus="x",
                     demonstration="x",sent="a",net=dict(drive=[1.,0.],spikes=[[301,7]]))
        old = [trial,dict(trial,phase="blind")]
        observed = deepcopy(old)
        observed[0]["net"]["spikes"] = [[1201,7]]
        observed[1]["net"] = dict(spikes=[[301,7]],drive=[0.,1.])
        observed[1]["sent"] = "d"
        result = audit.no_marker_control(observed,old,1200)
        self.assertEqual(result["lesson"]["aligned_net"],1)
        self.assertEqual(result["blind"]["aligned_net"],0)
        self.assertEqual(result["blind"]["choice"],0)
        self.assertEqual(result["blind"]["offset_us"],0)
